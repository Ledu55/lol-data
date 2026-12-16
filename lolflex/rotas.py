"""Qual rota sobe mais fácil na solo queue brasileira? Rota principal de cada jogador do topo do ranking BR.

Banco próprio (data/rotas.sqlite). Os elos de Ferro a Diamante vêm da coleta de elos (data/elos.sqlite, lolflex.elos);
aqui entra o topo: o Desafiante e o Grão-Mestre inteiros e uma amostra do Mestre, com as últimas partidas de solo de
cada um para saber a rota principal. Retomável: rode de novo e continua de onde parou.

  python -m lolflex.rotas coletar [--mestre=300] [--partidas=15] [--dias=45]
  python -m lolflex.rotas analisar     # EXPORT_DIR/rotas.json
"""
import argparse
import datetime as dt
import random
import sqlite3
from collections import Counter, defaultdict

from tqdm import tqdm

from . import config
from .config import DATA_DIR
from .db import pack, unpack
from .procedencia import gravar_export
from .riot import RiotClient

DB = DATA_DIR / "rotas.sqlite"
DB_ELOS = DATA_DIR / "elos.sqlite"
FILA = config.SOLO
FILA_ID = config.QUEUE_IDS[FILA]
APEX = ["MASTER", "GRANDMASTER", "CHALLENGER"]
ORDEM = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND"] + APEX
ROTAS = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]
SEMENTE = 42
MIN_PARTIDAS_TEMPORADA = 20
MIN_PARTIDAS_ROTA = 5  # partidas recentes para dizer a rota principal
MIN_MINUTOS = 15

SCHEMA = """
CREATE TABLE IF NOT EXISTS jogadores (puuid TEXT PRIMARY KEY, tier TEXT, lp INT, vitorias INT, derrotas INT,
    amostrado INT, coletado TEXT);
CREATE TABLE IF NOT EXISTS tier_feito (tier TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS listas (puuid TEXT, match_id TEXT, PRIMARY KEY (puuid, match_id));
CREATE TABLE IF NOT EXISTS lista_feita (puuid TEXT PRIMARY KEY, coletado TEXT);
CREATE TABLE IF NOT EXISTS partidas (match_id TEXT PRIMARY KEY, data BLOB);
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


def sortear(cli, con, mestre: int) -> None:
    feitos = {r[0] for r in con.execute("SELECT tier FROM tier_feito")}
    rng = random.Random(SEMENTE)
    for tier in APEX:
        if tier in feitos:
            continue
        liga = cli.apex_league(tier.lower(), FILA) or {"entries": []}
        ativos = [e for e in liga["entries"] if e["wins"] + e["losses"] >= MIN_PARTIDAS_TEMPORADA]
        escolhidos = {e["puuid"] for e in (rng.sample(ativos, min(mestre, len(ativos))) if tier == "MASTER" else ativos)}
        con.executemany("INSERT OR REPLACE INTO jogadores VALUES (?,?,?,?,?,?,?)",
                        [(e["puuid"], tier, e["leaguePoints"], e["wins"], e["losses"], int(e["puuid"] in escolhidos),
                          _agora()) for e in ativos])
        con.execute("INSERT OR REPLACE INTO tier_feito VALUES (?)", (tier,))
        con.commit()
        print(f"{tier:12} {len(liga['entries'])} na liga, {len(ativos)} ativos, {len(escolhidos)} na amostra")


def listar(cli, con, partidas: int, dias: int) -> None:
    inicio = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)).timestamp())
    # Do topo para baixo, para uma coleta interrompida já ter o Desafiante completo.
    pendentes = [r[0] for r in con.execute(
        "SELECT puuid FROM jogadores WHERE amostrado = 1 AND puuid NOT IN (SELECT puuid FROM lista_feita) "
        "ORDER BY CASE tier WHEN 'CHALLENGER' THEN 0 WHEN 'GRANDMASTER' THEN 1 ELSE 2 END, lp DESC")]
    for puuid in tqdm(pendentes, desc="listas de partidas"):
        ids = cli.match_ids(puuid, FILA_ID, partidas, inicio)
        con.executemany("INSERT OR IGNORE INTO listas VALUES (?,?)", [(puuid, m) for m in ids])
        con.execute("INSERT OR REPLACE INTO lista_feita VALUES (?,?)", (puuid, _agora()))
        con.commit()


def baixar(cli, con) -> None:
    vistos = {r[0] for r in con.execute("SELECT match_id FROM partidas UNION SELECT match_id FROM partida_vazia")}
    # Partidas pedidas por mais jogadores primeiro: rendem a rota de mais gente por chamada.
    pedidas = Counter(r[0] for r in con.execute("SELECT match_id FROM listas"))
    ordem = [m for m, _ in pedidas.most_common() if m not in vistos]
    for match_id in tqdm(ordem, desc="partidas"):
        m = cli.match(match_id)
        if m and m["info"].get("queueId") == FILA_ID:
            con.execute("INSERT OR REPLACE INTO partidas VALUES (?,?)", (match_id, pack(m)))
        else:
            con.execute("INSERT OR REPLACE INTO partida_vazia VALUES (?)", (match_id,))
        con.commit()


def coletar(mestre: int, partidas: int, dias: int) -> None:
    cli = RiotClient(config.api_key(), config.PLATFORM, config.REGION, config.RATE_SPEC)
    con = conectar()
    sortear(cli, con, mestre)
    listar(cli, con, partidas, dias)
    baixar(cli, con)
    print(dict(con.execute("SELECT j.tier, COUNT(DISTINCT l.puuid) FROM listas l JOIN jogadores j USING (puuid) "
                           "GROUP BY j.tier")), con.execute("SELECT COUNT(*) FROM partidas").fetchone()[0], "partidas")


# --- análise -------------------------------------------------------------------------------------------------------

def _participacoes(con, filtro_puuids=None):
    """(puuid, rota, vitória, partida, campeão, challenges) das partidas de solo com 15+ minutos."""
    for match_id, data in con.execute("SELECT match_id, data FROM partidas"):
        info = unpack(data)["info"]
        if info["gameDuration"] < MIN_MINUTOS * 60:
            continue
        for p in info["participants"]:
            if p["teamPosition"] not in ROTAS:
                continue
            if filtro_puuids is not None and p["puuid"] not in filtro_puuids:
                continue
            yield match_id, p


def _rota_principal(contagem: Counter):
    total = sum(contagem.values())
    if total < MIN_PARTIDAS_ROTA:
        return None
    rota, n = contagem.most_common(1)[0]
    return rota, n / total


def _distribuicao(principais):
    n = len(principais)
    cont = Counter(principais)
    return {"jogadores": n, "parcela": {r: round(cont[r] / n, 4) if n else None for r in ROTAS}}


def analisar() -> None:
    saida = {"geradoEm": _agora(), "fonte": "Riot API, solo queue do servidor BR (br1)",
             "rotas": ROTAS, "regras": {"minPartidasParaRotaPrincipal": MIN_PARTIDAS_ROTA,
                                        "minMinutosPartida": MIN_MINUTOS,
                                        "minPartidasTemporada": MIN_PARTIDAS_TEMPORADA}}

    # 1) Rota principal por elo: Ferro a Diamante da coleta de elos, Mestre+ desta.
    principais = defaultdict(list)
    ce = sqlite3.connect(DB_ELOS)
    tier_de = dict(ce.execute("SELECT puuid, tier FROM amostra WHERE tier NOT IN ('MASTER','GRANDMASTER','CHALLENGER')"))
    cont = defaultdict(Counter)
    for match_id, data in ce.execute("SELECT match_id, data FROM partidas"):
        info = unpack(data)["info"]
        if info["gameDuration"] < MIN_MINUTOS * 60:
            continue
        for p in info["participants"]:
            if p["puuid"] in tier_de and p["teamPosition"] in ROTAS:
                cont[p["puuid"]][p["teamPosition"]] += 1
    for puuid, c in cont.items():
        rp = _rota_principal(c)
        if rp:
            principais[tier_de[puuid]].append(rp[0])

    con = conectar()
    jog = {r[0]: r[1:] for r in con.execute("SELECT puuid, tier, lp, vitorias, derrotas FROM jogadores")}
    amostrados = {r[0] for r in con.execute("SELECT puuid FROM jogadores WHERE amostrado = 1")}
    cont = defaultdict(Counter)
    linhas = []  # todas as participações do topo, para o peso de cada rota
    for match_id, p in _participacoes(con):
        if p["puuid"] in amostrados:
            cont[p["puuid"]][p["teamPosition"]] += 1
        linhas.append((match_id, p))
    topo = {}
    for puuid, c in cont.items():
        rp = _rota_principal(c)
        if rp:
            topo[puuid] = rp
            principais[jog[puuid][0]].append(rp[0])
    saida["rotaPrincipalPorElo"] = {t: _distribuicao(principais[t]) for t in ORDEM if principais[t]}
    saida["rotaPrincipalMestreMais"] = _distribuicao([r for t in APEX for r in principais[t]])
    saida["rotaPrincipalFerroADiamante"] = _distribuicao([r for t in ORDEM[:7] for r in principais[t]])

    # 2) O topo do Desafiante: rota principal dos primeiros por LP.
    desafiante = sorted(((jog[p][1], p, r) for p, (r, _) in topo.items() if jog[p][0] == "CHALLENGER"), reverse=True)
    saida["topoDesafiante"] = {f"top{n}": _distribuicao([r for _, _, r in desafiante[:n]]) for n in (10, 50, 100)}
    saida["topoDesafiante"]["lista"] = [{"posicao": i + 1, "lp": lp, "rota": r} for i, (lp, _, r) in enumerate(desafiante[:50])]

    # 3) Mestre+ por rota principal: taxa de vitória, partidas e PL na temporada (quem chega lá, como chega).
    por_rota = defaultdict(list)
    for p, (r, fiel) in topo.items():
        tier, lp, v, d = jog[p]
        por_rota[r].append((v / (v + d), v + d, lp if tier != "MASTER" else None, fiel))
    def mediana(xs):
        xs = sorted(x for x in xs if x is not None)
        return round(xs[len(xs) // 2], 4) if xs else None
    saida["mestreMaisPorRota"] = {r: {"jogadores": len(v), "vitoriaMediana": mediana([x[0] for x in v]),
                                      "partidasMediana": mediana([x[1] for x in v]),
                                      "fidelidadeMediana": mediana([x[3] for x in v])} for r, v in por_rota.items()}

    # 4) Peso de cada rota: vitória de quem sai da fase de rotas na frente (indicador da Riot aos 14 min), no topo.
    peso = defaultdict(lambda: [[0, 0], [0, 0]])
    campeoes = defaultdict(Counter)
    for _, p in linhas:
        c = p.get("challenges", {})
        a = c.get("laningPhaseGoldExpAdvantage")
        if a is not None:
            peso[p["teamPosition"]][int(a)][0] += int(p["win"])
            peso[p["teamPosition"]][int(a)][1] += 1
        campeoes[p["teamPosition"]][p["championName"]] += 1
    saida["pesoDaRotaMestreMais"] = {r: {"vitoriaGanhandoRota": round(peso[r][1][0] / peso[r][1][1], 4),
                                         "vitoriaSemGanhar": round(peso[r][0][0] / peso[r][0][1], 4),
                                         "casosGanhando": peso[r][1][1]} for r in ROTAS if peso[r][1][1]}
    saida["campeoesMestreMais"] = {r: {"distintos": len(c), "top10Parcela": round(sum(n for _, n in c.most_common(10)) / sum(c.values()), 4),
                                       "top5": [k for k, _ in c.most_common(5)]} for r, c in campeoes.items()}
    saida["amostra"] = {"partidasTopo": con.execute("SELECT COUNT(*) FROM partidas").fetchone()[0],
                        "jogadoresComRota": {t: len(principais[t]) for t in ORDEM}}

    destino = gravar_export("rotas.json", saida, indent=2)
    print(f"gravado {destino}")
    for t, v in saida["rotaPrincipalPorElo"].items():
        print(f"{t:12} n={v['jogadores']:4} " + " ".join(f"{r[:3]} {v['parcela'][r] * 100:4.1f}" for r in ROTAS))
    for k in ("top10", "top50", "top100"):
        v = saida["topoDesafiante"][k]
        print(f"desafiante {k:6} n={v['jogadores']:3} " + " ".join(f"{r[:3]} {(v['parcela'][r] or 0) * 100:4.1f}" for r in ROTAS))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="python -m lolflex.rotas")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("coletar")
    p.add_argument("--mestre", type=int, default=300)
    p.add_argument("--partidas", type=int, default=15)
    p.add_argument("--dias", type=int, default=45)
    sub.add_parser("analisar")
    a = ap.parse_args()
    if a.cmd == "coletar":
        coletar(a.mestre, a.partidas, a.dias)
    else:
        analisar()
