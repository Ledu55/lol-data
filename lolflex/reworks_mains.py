"""Os mains largam o campeão depois do rework? (Shyvana, 16.6, mar/2026; Naafiri, 15.6, mar/2025)

1. mestria: uma chamada por jogador já conhecido traz os pontos e a última partida dele com TODOS os campeões. O mesmo recorte
   nos campeões sem rework é o controle: todo main larga o campeão às vezes, com ou sem rework.
2. historico: ranqueadas solo dos mains da etapa 1, antes e depois do rework, para medir vitória e quanto ainda jogam com ele.

Critério inicial (26/12/2026): main tem 100 mil pontos ou mais no campeão (na etapa 1 mudou depois; ver PONTOS_RESUMO). Na etapa 2, só conta quem
jogou 5 ou mais ranqueadas com ele na janela de antes. Limites: a maestria soma todas as filas e os pontos feitos depois do
rework; quem parou de jogar LoL não está entre os jogadores conhecidos, e isso vale igual para o controle.
"Não voltou depois do rework" engana: a maioria já tinha parado meses antes. Use quem ainda jogava depois dele.

A etapa 2 NÃO deu resultado (26/12/2026): a API só devolve cerca de 1.000 partidas por jogador, e as de antes do rework já tinham
saído da lista de quem joga muito. Nenhum dos 83 mains cumpriu o critério. Só repetir logo depois de um rework.

  python -m lolflex.reworks_mains mestria [--jogadores=6000]     # retoma de onde parou
  python -m lolflex.reworks_mains historico [--mains=40]
  python -m lolflex.reworks_mains resumo                         # só imprime, sem API
"""
from __future__ import annotations

import argparse
import json
import random
import sqlite3
import statistics
import time

from . import config
from .config import DATA_DIR
from .db import pack, unpack
from .reworks import FILA_ID, MIN_MINUTOS, REWORKS_SOLO, SEMENTE, _agora, _ts
from .riot import RiotClient

DB = DATA_DIR / "reworks_mains.sqlite"
PONTOS_MAIN = 100_000  # etapa 2
# Etapa 1: o corte caiu de 100 mil para 50 mil DEPOIS de ver os dados, porque com 100 mil quase não sobrava gente nos reworks
# antigos. A Shyvana perde mais que o normal nos dois cortes; o Skarner, com 100 mil, tem 1 caso.
PONTOS_RESUMO = 50_000
# Data do patch e tamanho da mudança, na classificação do usuário (26/12/2026).
REWORKS_MAINS = {
    "Udyr": ("2022-08-17", "menor"),
    "AurelionSol": ("2023-02-08", "drastica"),
    "Neeko": ("2023-05-03", "menor"),
    "Skarner": ("2024-04-03", "drastica"),
    "Viktor": ("2024-12-11", "menor"),
    "Naafiri": ("2025-03-19", "drastica"),
    "Shyvana": ("2026-03-18", "drastica"),
}
DIA = 86400
DIAS_JANELA = 90
PARTIDAS_POR_JANELA = 30
MIN_JOGOS_ANTES = 5
MIN_MAINS_CONTROLE = 30
FONTES = {"lol.sqlite": "ranks", "elos.sqlite": "jogadores", "rotas.sqlite": "jogadores"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS mestria_feita (puuid TEXT PRIMARY KEY, coletado TEXT);
CREATE TABLE IF NOT EXISTS mestria (puuid TEXT, campeao INT, pontos INT, ultima INT, PRIMARY KEY (puuid, campeao));
CREATE TABLE IF NOT EXISTS janela_feita (alvo TEXT, puuid TEXT, janela TEXT, total INT, PRIMARY KEY (alvo, puuid, janela));
CREATE TABLE IF NOT EXISTS listas (alvo TEXT, puuid TEXT, janela TEXT, match_id TEXT, PRIMARY KEY (alvo, puuid, janela, match_id));
CREATE TABLE IF NOT EXISTS partidas (match_id TEXT PRIMARY KEY, data BLOB);
"""


def conectar(arquivo=None) -> sqlite3.Connection:
    con = sqlite3.connect(arquivo or DB)
    con.executescript(SCHEMA)
    return con


def nomes_campeoes() -> dict[int, str]:
    arq = max((DATA_DIR / "ddragon").glob("championFull_*.json"), key=lambda p: [int(x) for x in p.stem.split("_")[1].split(".")])
    return {int(c["key"]): c["id"] for c in json.loads(arq.read_text(encoding="utf-8"))["data"].values()}


def jogadores_conhecidos() -> list[str]:
    todos: set[str] = set()
    for arq, tabela in FONTES.items():
        if (DATA_DIR / arq).exists():
            con = sqlite3.connect(f"file:{DATA_DIR / arq}?mode=ro", uri=True)
            todos |= {r[0] for r in con.execute(f"SELECT DISTINCT puuid FROM {tabela}")}
            con.close()
    lista = sorted(todos)
    random.Random(SEMENTE).shuffle(lista)
    return lista


def coletar_mestria(cli, con, puuids: list[str]) -> None:
    feitos = {r[0] for r in con.execute("SELECT puuid FROM mestria_feita")}
    pendentes = [p for p in puuids if p not in feitos]
    for i, p in enumerate(pendentes, 1):
        linhas = cli._get(cli.platform, f"/lol/champion-mastery/v4/champion-masteries/by-puuid/{p}") or []
        con.executemany(
            "INSERT OR REPLACE INTO mestria VALUES (?,?,?,?)",
            [(p, m["championId"], m["championPoints"], m["lastPlayTime"] // 1000) for m in linhas],
        )
        con.execute("INSERT OR REPLACE INTO mestria_feita VALUES (?,?)", (p, _agora()))
        con.commit()
        if i % 250 == 0:
            print(f"maestria: {i}/{len(pendentes)}", flush=True)


def mains(con, campeao_id: int, limite: int | None = None) -> list[str]:
    q = "SELECT puuid FROM mestria WHERE campeao = ? AND pontos >= ? ORDER BY puuid"
    lista = [r[0] for r in con.execute(q, (campeao_id, PONTOS_MAIN))]
    random.Random(SEMENTE).shuffle(lista)
    return lista[:limite]


def ativos_na_janela(con, campeao_id: int, desde: int, limite: int) -> list[str]:
    """Mains cuja última partida com o campeão é de `desde` para cá: quem parou antes não tem como cumprir MIN_JOGOS_ANTES."""
    ok = {r[0] for r in con.execute("SELECT puuid FROM mestria WHERE campeao = ? AND ultima >= ?", (campeao_id, desde))}
    return [p for p in mains(con, campeao_id) if p in ok][:limite]


def listar(cli, con, alvo: str, p: str, janela: str, ini: int, fim: int) -> None:
    if con.execute("SELECT 1 FROM janela_feita WHERE alvo=? AND puuid=? AND janela=?", (alvo, p, janela)).fetchone():
        return
    params = {"queue": FILA_ID, "type": "ranked", "start": 0, "count": 100, "startTime": ini, "endTime": fim}
    lista = cli._get(cli.region, f"/lol/match/v5/matches/by-puuid/{p}/ids", params) or []
    # Espalha a amostra pela janela, em vez de pegar só as partidas mais recentes.
    passo = max(1, len(lista) / PARTIDAS_POR_JANELA)
    escolhidas = [lista[int(k * passo)] for k in range(min(len(lista), PARTIDAS_POR_JANELA))]
    con.executemany("INSERT OR IGNORE INTO listas VALUES (?,?,?,?)", [(alvo, p, janela, m) for m in escolhidas])
    con.execute("INSERT INTO janela_feita VALUES (?,?,?,?)", (alvo, p, janela, len(lista)))
    con.commit()


def baixar_partidas(cli, con, alvo: str, p: str, janela: str) -> None:
    q = "SELECT match_id FROM listas WHERE alvo=? AND puuid=? AND janela=? AND match_id NOT IN (SELECT match_id FROM partidas)"
    for (m,) in con.execute(q, (alvo, p, janela)).fetchall():
        dados = cli.match(m)
        con.execute("INSERT OR REPLACE INTO partidas VALUES (?,?)", (m, pack(dados) if dados else None))
        con.commit()


def coletar_historico(cli, con, ids: dict[str, int], n_mains: int) -> None:
    """A janela de depois só é baixada de quem passou no critério da janela de antes."""
    for alvo, cfg in REWORKS_SOLO.items():
        rw = _ts(cfg["data_iso"])
        lista = ativos_na_janela(con, ids[alvo], rw - DIAS_JANELA * DIA, n_mains)
        for i, p in enumerate(lista, 1):
            listar(cli, con, alvo, p, "antes", rw - DIAS_JANELA * DIA, rw)
            baixar_partidas(cli, con, alvo, p, "antes")
            valido = len(jogos_por_jogador(con, alvo, p).get(p, {}).get(("antes", "campeao"), [])) >= MIN_JOGOS_ANTES
            if valido:
                listar(cli, con, alvo, p, "depois", rw, rw + DIAS_JANELA * DIA)
                baixar_partidas(cli, con, alvo, p, "depois")
            print(f"{alvo}: {i}/{len(lista)} {'ok' if valido else 'fora do critério'}", flush=True)


def jogos_por_jogador(con, alvo: str, puuid: str | None = None) -> dict[str, dict]:
    """puuid -> (janela, campeao|outros) -> vitórias (0/1), sem remakes."""
    q = "SELECT l.puuid, l.janela, p.data FROM listas l JOIN partidas p USING (match_id) WHERE l.alvo = ? AND p.data IS NOT NULL"
    args = [alvo]
    if puuid:
        q += " AND l.puuid = ?"
        args.append(puuid)
    jogos: dict[str, dict] = {}
    for p, janela, blob in con.execute(q, args):
        info = unpack(blob)["info"]
        if info.get("gameDuration", 0) < MIN_MINUTOS * 60:
            continue
        eu = next((x for x in info["participants"] if x["puuid"] == p), None)
        if eu:
            chave = (janela, "campeao" if eu["championName"] == alvo else "outros")
            jogos.setdefault(p, {}).setdefault(chave, []).append(int(eu["win"]))
    return jogos


def resumo_mestria(con, nomes: dict[int, str], pontos: int = PONTOS_RESUMO) -> dict:
    """De quem ainda jogou com o campeão depois do rework, quantos pararam em 90 dias, contra os campeões sem rework."""
    por_campeao: dict[str, list[int]] = {}
    for c, ultima in con.execute("SELECT campeao, ultima FROM mestria WHERE pontos >= ?", (pontos,)):
        if c in nomes:
            por_campeao.setdefault(nomes[c], []).append(ultima)

    def pararam(ultimas: list[int], rw: int) -> tuple[int, int]:
        jogavam = [u for u in ultimas if u >= rw]
        return sum(u < rw + 90 * DIA for u in jogavam), len(jogavam)

    saida = {}
    for alvo, (data_iso, mudanca) in REWORKS_MAINS.items():
        rw = _ts(data_iso)
        n, total = pararam(por_campeao.get(alvo, []), rw)
        if not total:
            continue
        pct = 100 * n / total
        controle = [
            100 * x / t for c, us in por_campeao.items() if c not in REWORKS_MAINS for x, t in [pararam(us, rw)] if t >= MIN_MAINS_CONTROLE
        ]
        saida[alvo] = {
            "data": data_iso,
            "mudanca": mudanca,
            "jogaram_depois": total,
            "pararam_em_90_dias": n,
            "pararam_pct": round(pct, 1),
            "normal_pct": round(statistics.median(controle), 1),
            "campeoes_no_controle": len(controle),
            "perderam_mais": sum(x > pct for x in controle),
        }
    return saida


def resumo_historico(con) -> dict:
    """Os mesmos mains antes e depois: quanto jogam com o campeão e quanto vencem, com ele e com os outros."""
    saida = {}
    for alvo in REWORKS_SOLO:
        jogos = jogos_por_jogador(con, alvo)
        validos = [j for j in jogos.values() if len(j.get(("antes", "campeao"), [])) >= MIN_JOGOS_ANTES]
        bloco = {"mains_validos": len(validos), "largaram": sum(not j.get(("depois", "campeao")) for j in validos)}
        for janela in ("antes", "depois"):
            for tipo in ("campeao", "outros"):
                v = [w for j in validos for w in j.get((janela, tipo), [])]
                bloco[f"{janela}_{tipo}"] = {"jogos": len(v), "vitoria": round(100 * sum(v) / len(v), 1) if v else None}
        saida[alvo] = bloco
    return saida


def main() -> None:
    ap = argparse.ArgumentParser(description="Mains antes e depois do rework.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("mestria").add_argument("--jogadores", type=int, default=6000)
    sub.add_parser("historico").add_argument("--mains", type=int, default=40)
    sub.add_parser("resumo")
    args = ap.parse_args()
    con = conectar()
    nomes = nomes_campeoes()
    if args.cmd != "resumo":
        cli = RiotClient(config.api_key(), config.PLATFORM, config.REGION, config.RATE_SPEC)
        if args.cmd == "mestria":
            coletar_mestria(cli, con, jogadores_conhecidos()[: args.jogadores])
        else:
            coletar_historico(cli, con, {n: c for c, n in nomes.items()}, args.mains)
    print(json.dumps({"mestria": resumo_mestria(con, nomes), "historico": resumo_historico(con)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
