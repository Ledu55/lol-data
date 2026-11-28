"""Partidas de solo queue de todos os elos, de Ferro a Desafiante, para medir campeões por faixa de elo.

Banco próprio (data/elos.sqlite), separado do lol.sqlite dos testes A, B e C, para não mudar as amostras deles.
Todas as etapas são retomáveis: rode de novo e ela continua de onde parou.

  python -m lolflex.elos coletar [--por-divisao=60] [--por-apex=80] [--partidas=8] [--dias=30]
  python -m lolflex.elos linhas        # data/elos_linhas.parquet, uma linha por jogador e partida

Amostra: em cada divisão (Ferro IV a Diamante I), jogadores sorteados de uma página da lista da Riot; em Mestre,
Grão-Mestre e Desafiante, sorteados da liga inteira. De cada um, as últimas partidas de solo. O elo da partida é o
do jogador que a trouxe (o pareamento junta elos próximos). As partidas são baixadas alternando os elos, então uma
coleta interrompida continua equilibrada.
"""
import argparse
import datetime as dt
import random
import sqlite3
from collections import defaultdict

from tqdm import tqdm

from . import config
from .config import DATA_DIR
from .db import pack, unpack
from .riot import RiotClient

DB = DATA_DIR / "elos.sqlite"
FILA = config.SOLO
FILA_ID = config.QUEUE_IDS[FILA]
TIERS = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND"]
APEX = ["MASTER", "GRANDMASTER", "CHALLENGER"]
DIVISOES = ["IV", "III", "II", "I"]
ORDEM = TIERS + APEX
SEMENTE = 42
MIN_PARTIDAS_JOGADOR = 20

SCHEMA = """
CREATE TABLE IF NOT EXISTS jogadores (puuid TEXT PRIMARY KEY, tier TEXT, divisao TEXT, lp INT, vitorias INT,
    derrotas INT, coletado TEXT);
CREATE TABLE IF NOT EXISTS amostra (puuid TEXT PRIMARY KEY, tier TEXT, divisao TEXT);
CREATE TABLE IF NOT EXISTS divisao_feita (tier TEXT, divisao TEXT, PRIMARY KEY (tier, divisao));
CREATE TABLE IF NOT EXISTS listas (puuid TEXT, match_id TEXT, PRIMARY KEY (puuid, match_id));
CREATE TABLE IF NOT EXISTS lista_feita (puuid TEXT PRIMARY KEY, coletado TEXT);
CREATE TABLE IF NOT EXISTS partidas (match_id TEXT PRIMARY KEY, tier TEXT, divisao TEXT, data BLOB);
CREATE TABLE IF NOT EXISTS partida_vazia (match_id TEXT PRIMARY KEY);
"""


def _agora() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def conectar() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    return con


def _cliente() -> RiotClient:
    return RiotClient(config.api_key(), config.PLATFORM, config.REGION, config.RATE_SPEC)


def _guardar(con, rng, entradas, tier, divisao, n) -> None:
    ativos = [e for e in entradas if e["wins"] + e["losses"] >= MIN_PARTIDAS_JOGADOR]
    con.executemany("INSERT OR REPLACE INTO jogadores VALUES (?,?,?,?,?,?,?)",
                    [(e["puuid"], tier, divisao, e["leaguePoints"], e["wins"], e["losses"], _agora())
                     for e in ativos])
    escolhidos = rng.sample(ativos, min(n, len(ativos)))
    con.executemany("INSERT OR IGNORE INTO amostra VALUES (?,?,?)", [(e["puuid"], tier, divisao) for e in escolhidos])
    con.execute("INSERT OR REPLACE INTO divisao_feita VALUES (?,?)", (tier, divisao))
    con.commit()


def sortear_jogadores(cli, con, por_divisao: int, por_apex: int) -> None:
    feitas = set(con.execute("SELECT tier, divisao FROM divisao_feita"))
    rng = random.Random(SEMENTE)
    for tier in TIERS:
        for divisao in DIVISOES:
            pagina = rng.randint(1, 3)  # sorteia antes de pular, para a sequência não depender do que já foi feito
            if (tier, divisao) in feitas:
                continue
            entradas = cli._get(cli.platform, f"/lol/league/v4/entries/{FILA}/{tier}/{divisao}", {"page": pagina})
            if not entradas:
                entradas = cli._get(cli.platform, f"/lol/league/v4/entries/{FILA}/{tier}/{divisao}", {"page": 1}) or []
            _guardar(con, rng, entradas, tier, divisao, por_divisao)
            print(f"{tier:12} {divisao:3} página {pagina}: {len(entradas)} jogadores")
    for tier in APEX:
        if (tier, "I") in feitas:
            continue
        liga = cli.apex_league(tier.lower(), FILA) or {"entries": []}
        _guardar(con, rng, liga["entries"], tier, "I", por_apex)
        print(f"{tier:12}     {len(liga['entries'])} jogadores")


def listar_partidas(cli, con, partidas: int, dias: int) -> None:
    inicio = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)).timestamp())
    pendentes = [r[0] for r in con.execute(
        "SELECT puuid FROM amostra WHERE puuid NOT IN (SELECT puuid FROM lista_feita) ORDER BY puuid")]
    for puuid in tqdm(pendentes, desc="listas de partidas"):
        ids = cli.match_ids(puuid, FILA_ID, partidas, inicio)
        con.executemany("INSERT OR IGNORE INTO listas VALUES (?,?)", [(puuid, m) for m in ids])
        con.execute("INSERT OR REPLACE INTO lista_feita VALUES (?,?)", (puuid, _agora()))
        con.commit()


def baixar_partidas(cli, con) -> None:
    # Cada partida fica com o elo do primeiro jogador da amostra que a trouxe (pela ordem dos elos).
    filas = defaultdict(list)
    vistos = set(r[0] for r in con.execute("SELECT match_id FROM partidas UNION SELECT match_id FROM partida_vazia"))
    linhas = con.execute("SELECT l.match_id, a.tier, a.divisao FROM listas l JOIN amostra a USING (puuid) "
                         "ORDER BY l.match_id, a.puuid").fetchall()
    for match_id, tier, divisao in sorted(linhas, key=lambda r: (r[0], ORDEM.index(r[1]))):
        if match_id not in vistos:
            vistos.add(match_id)
            filas[tier].append((match_id, divisao))
    # Alterna os elos: um de cada, em rodízio.
    ordem = []
    while any(filas.values()):
        for tier in ORDEM:
            if filas[tier]:
                ordem.append((filas[tier].pop(0), tier))
    for (match_id, divisao), tier in tqdm(ordem, desc="partidas"):
        m = cli.match(match_id)
        if m and m["info"].get("queueId") == FILA_ID:
            con.execute("INSERT OR REPLACE INTO partidas VALUES (?,?,?,?)", (match_id, tier, divisao, pack(m)))
        else:
            con.execute("INSERT OR REPLACE INTO partida_vazia VALUES (?)", (match_id,))
        con.commit()


def coletar(por_divisao: int, por_apex: int, partidas: int, dias: int) -> None:
    cli, con = _cliente(), conectar()
    sortear_jogadores(cli, con, por_divisao, por_apex)
    listar_partidas(cli, con, partidas, dias)
    baixar_partidas(cli, con)
    print(resumo(con))


def resumo(con) -> str:
    jog = dict(con.execute("SELECT tier, COUNT(*) FROM amostra GROUP BY tier"))
    par = dict(con.execute("SELECT tier, COUNT(*) FROM partidas GROUP BY tier"))
    return "\n".join(["tier          jogadores  partidas"] +
                     [f"{t:12} {jog.get(t, 0):10} {par.get(t, 0):9}" for t in ORDEM])


def linhas() -> None:
    import pandas as pd

    con = conectar()
    rows = []
    for match_id, tier, divisao, data in con.execute("SELECT match_id, tier, divisao, data FROM partidas"):
        info = unpack(data)["info"]
        minutos = info["gameDuration"] / 60
        if minutos < 5:  # remake
            continue
        versao = ".".join(info["gameVersion"].split(".")[:2])
        for p in info["participants"]:
            rows.append({"match_id": match_id, "tier": tier, "divisao": divisao, "patch": versao,
                         "criada": info["gameCreation"], "duracao_min": minutos, "time": p["teamId"],
                         "puuid": p["puuid"], "rota": p["teamPosition"], "campeao": p["championName"],
                         "vitoria": int(p["win"])})
    df = pd.DataFrame(rows)
    df.to_parquet(DATA_DIR / "elos_linhas.parquet", index=False)
    print(f"{df.match_id.nunique()} partidas, {len(df)} linhas")
    print(df.groupby("tier").match_id.nunique().reindex(ORDEM).dropna().astype(int).to_string())
    print(df.patch.value_counts().sort_index().to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="python -m lolflex.elos")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("coletar")
    p.add_argument("--por-divisao", type=int, default=60)
    p.add_argument("--por-apex", type=int, default=80)
    p.add_argument("--partidas", type=int, default=8)
    p.add_argument("--dias", type=int, default=30)
    sub.add_parser("linhas")
    sub.add_parser("resumo")
    a = ap.parse_args()
    if a.cmd == "coletar":
        coletar(a.por_divisao, a.por_apex, a.partidas, a.dias)
    elif a.cmd == "linhas":
        linhas()
    else:
        print(resumo(conectar()))
