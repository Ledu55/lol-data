"""A Riot estraga os campeões com os reworks?

Combina duas fontes:
1. Competitivo (Oracle's Elixir 2016–2026, local em data/oe/): presença (pick + ban), escolha, banimento e vitória
   antes e depois dos grandes reworks (VGUs e midscopes) desde 2016.
2. Solo queue BR (Riot API, banco retomável em data/reworks.sqlite): Shyvana (VGU 16.6, mar/2026) e Naafiri
   (midscope 15.6, mar/2025) — os dois grandes reworks dentro da janela ativa de ~2 anos da Match-V5.

  python -m lolflex.reworks coletar [--jogadores=40] [--partidas=200] [--alvo=ambos]
  python -m lolflex.reworks analisar     # grava EXPORT_DIR/reworks.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import random
import sqlite3
from collections import Counter, defaultdict

import pandas as pd
from tqdm import tqdm

from . import config
from .config import DATA_DIR, DB_PATH
from .db import pack, unpack
from .procedencia import gravar_export
from .riot import RiotClient

DB = DATA_DIR / "reworks.sqlite"
OE_DIR = DATA_DIR / "oe"
FILA_ID = config.QUEUE_IDS[config.SOLO]
MIN_MINUTOS = 15
SEMENTE = 42

# Grandes reworks (VGUs e midscopes marcantes) cobertos pelo Oracle's Elixir (2016–2026).
# (campeao_oe, patch_rework, ano, tipo)
REWORKS_PRO: list[tuple[str, str, int, str]] = [
    ("Warwick", "7.02", 2017, "VGU"),
    ("Galio", "7.06", 2017, "VGU"),
    ("Urgot", "7.15", 2017, "VGU"),
    ("Evelynn", "7.20", 2017, "VGU"),
    ("Swain", "8.03", 2018, "VGU"),
    ("Irelia", "8.07", 2018, "VGU"),
    ("Aatrox", "8.13", 2018, "VGU"),
    ("Akali", "8.15", 2018, "VGU"),
    ("Nunu & Willump", "8.17", 2018, "VGU"),
    ("Kayle", "9.05", 2019, "VGU"),
    ("Mordekaiser", "9.12", 2019, "VGU"),
    ("Pantheon", "9.16", 2019, "VGU"),
    ("Fiddlesticks", "10.07", 2020, "VGU"),
    ("Volibear", "10.11", 2020, "VGU"),
    ("Dr. Mundo", "11.12", 2021, "VGU"),
    ("Udyr", "12.16", 2022, "VGU"),
    ("Aurelion Sol", "13.03", 2023, "CGU"),
    ("Neeko", "13.09", 2023, "Midscope"),
    ("Skarner", "14.07", 2024, "VGU"),
    ("Viktor", "14.24", 2024, "VGU"),
    ("Naafiri", "15.06", 2025, "Midscope"),
    ("Shyvana", "16.06", 2026, "VGU"),
]

# Reworks dentro da janela ativa da Match-V5 (dez/2026).
REWORKS_SOLO = {
    "Shyvana": {
        "patch": "16.6",
        "data_iso": "2026-03-18",
        "tipo": "VGU",
        "rota": "JUNGLE",
        "janela_inicio": "2026-02-01",
        "janela_fim": "2026-06-15",
    },
    "Naafiri": {
        "patch": "15.6",
        "data_iso": "2025-03-19",
        "tipo": "Midscope",
        "rota": "JUNGLE",
        "janela_inicio": "2025-02-01",
        "janela_fim": "2025-06-15",
    },
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS listas (
    alvo TEXT,
    puuid TEXT,
    match_id TEXT,
    PRIMARY KEY (alvo, puuid, match_id)
);
CREATE TABLE IF NOT EXISTS lista_feita (
    alvo TEXT,
    puuid TEXT,
    coletado TEXT,
    PRIMARY KEY (alvo, puuid)
);
CREATE TABLE IF NOT EXISTS partidas (
    match_id TEXT PRIMARY KEY,
    alvo TEXT,
    patch TEXT,
    game_creation INT,
    data BLOB
);
CREATE TABLE IF NOT EXISTS partida_vazia (
    match_id TEXT PRIMARY KEY
);
"""


def _agora() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _ts(iso_date: str) -> int:
    return int(dt.datetime.fromisoformat(iso_date).replace(tzinfo=dt.timezone.utc).timestamp())


def _patch_mm(game_version: str) -> str:
    parts = (game_version or "").split(".")
    return f"{parts[0]}.{parts[1]}" if len(parts) >= 2 else (game_version or "")


def _patch_tuple(p: str) -> tuple[int, int]:
    parts = str(p).split(".")
    try:
        return (int(parts[0]), int(parts[1]))
    except (ValueError, IndexError):
        return (0, 0)


def conectar() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    return con


def _match_ids_range(cli: RiotClient, puuid: str, start_ts: int, end_ts: int, max_ids: int = 100) -> list[str]:
    params = {"queue": FILA_ID, "type": "ranked", "start": 0, "count": min(max_ids, 100), "startTime": start_ts, "endTime": end_ts}
    return cli._get(cli.region, f"/lol/match/v5/matches/by-puuid/{puuid}/ids", params) or []


def _puuids_base(n_jogadores: int) -> list[str]:
    """Mistura PUUIDs do apex em lol.sqlite de forma reprodutível."""
    if not DB_PATH.exists():
        raise SystemExit(f"Banco base {DB_PATH} não encontrado.")
    con = sqlite3.connect(DB_PATH)
    todos = [r[0] for r in con.execute("SELECT puuid FROM apex")]
    con.close()
    rng = random.Random(SEMENTE)
    rng.shuffle(todos)
    return todos[:n_jogadores]


def coletar(jogadores: int, partidas: int, alvo: str) -> None:
    cli = RiotClient(config.api_key(), config.PLATFORM, config.REGION, config.RATE_SPEC)
    con = conectar()
    alvos = list(REWORKS_SOLO.keys()) if alvo == "ambos" else [alvo]
    puuids = _puuids_base(jogadores)

    for champ in alvos:
        cfg = REWORKS_SOLO[champ]
        st = _ts(cfg["janela_inicio"])
        et = _ts(cfg["janela_fim"])
        feitos = {r[0] for r in con.execute("SELECT puuid FROM lista_feita WHERE alvo = ?", (champ,))}
        pendentes = [p for p in puuids if p not in feitos]
        for p in tqdm(pendentes, desc=f"listas {champ}"):
            ids = _match_ids_range(cli, p, st, et, max_ids=100)
            con.executemany("INSERT OR IGNORE INTO listas VALUES (?,?,?)", [(champ, p, m) for m in ids])
            con.execute("INSERT OR REPLACE INTO lista_feita VALUES (?,?,?)", (champ, p, _agora()))
            con.commit()

        vistos = {r[0] for r in con.execute("SELECT match_id FROM partidas UNION SELECT match_id FROM partida_vazia")}
        pedidas = Counter(r[0] for r in con.execute("SELECT match_id FROM listas WHERE alvo = ?", (champ,)))
        # Intercala partidas mais frequentes com amostra distribuída no tempo (match_id numérico cresce no tempo)
        candidatas = [m for m, _ in pedidas.most_common() if m not in vistos]
        # Garante espalhamento temporal pegando fatiado por ordem de match_id
        if len(candidatas) > partidas:
            candidatas_ord = sorted(candidatas)
            step = len(candidatas_ord) / partidas
            selecionadas = [candidatas_ord[int(i * step)] for i in range(partidas)]
        else:
            selecionadas = candidatas

        for match_id in tqdm(selecionadas, desc=f"partidas {champ}"):
            m = cli.match(match_id)
            if m and m.get("info", {}).get("queueId") == FILA_ID:
                info = m["info"]
                con.execute(
                    "INSERT OR REPLACE INTO partidas VALUES (?,?,?,?,?)",
                    (match_id, champ, _patch_mm(info.get("gameVersion", "")), info.get("gameCreation", 0), pack(m)),
                )
            else:
                con.execute("INSERT OR REPLACE INTO partida_vazia VALUES (?)", (match_id,))
            con.commit()

    totais = dict(con.execute("SELECT alvo, COUNT(*) FROM partidas GROUP BY alvo"))
    print("Partidas coletadas em reworks.sqlite:", totais)
    con.close()


# --- Análise Oracle's Elixir (2016–2026) ---------------------------------------------------------------------------

def _norm_oe_patch(p) -> str | None:
    if pd.isna(p):
        return None
    s = str(p).strip()
    parts = s.split(".")
    if len(parts) < 2:
        return None
    try:
        return f"{int(parts[0])}.{int(parts[1]):02d}"
    except ValueError:
        return None


def analisar_pro() -> dict:
    cols = ["gameid", "patch", "position", "champion", "ban1", "ban2", "ban3", "ban4", "ban5", "result"]
    frames = []
    for ano in range(2016, 2027):
        arq = OE_DIR / f"{ano}.csv"
        if not arq.exists():
            continue
        df = pd.read_csv(arq, usecols=cols, dtype={"patch": str}, low_memory=False)
        df["patch_n"] = df["patch"].map(_norm_oe_patch)
        df = df[df["patch_n"].notna()]
        frames.append(df)

    all_df = pd.concat(frames, ignore_index=True)
    teams = all_df[all_df["position"] == "team"]
    players = all_df[all_df["position"] != "team"]

    jogos_por_patch = teams.groupby("patch_n")["gameid"].nunique().to_dict()
    patches_ord = sorted([p for p, n in jogos_por_patch.items() if n >= 30], key=_patch_tuple)
    idx_patch = {p: i for i, p in enumerate(patches_ord)}

    # Pré-agrega picks, vitórias e bans por (champion, patch_n)
    pick_stats = players.groupby(["champion", "patch_n"]).agg(
        picks=("gameid", "nunique"),
        wins=("result", "sum"),
    )
    ban_frames = []
    for bcol in ["ban1", "ban2", "ban3", "ban4", "ban5"]:
        sub = teams[["gameid", "patch_n", bcol]].dropna(subset=[bcol]).rename(columns={bcol: "champion"})
        ban_frames.append(sub)
    all_bans = pd.concat(ban_frames, ignore_index=True)
    ban_stats = all_bans.groupby(["champion", "patch_n"])["gameid"].nunique()

    def janela_metricas(champ: str, patch_list: list[str]) -> dict:
        jogos = sum(jogos_por_patch.get(p, 0) for p in patch_list)
        picks = 0
        wins = 0
        bans = 0
        for p in patch_list:
            if (champ, p) in pick_stats.index:
                row = pick_stats.loc[(champ, p)]
                picks += int(row["picks"])
                wins += int(row["wins"])
            if (champ, p) in ban_stats.index:
                bans += int(ban_stats.loc[(champ, p)])
        pres = round((picks + bans) / jogos * 100, 1) if jogos else 0.0
        pick_pct = round(picks / jogos * 100, 1) if jogos else 0.0
        ban_pct = round(bans / jogos * 100, 1) if jogos else 0.0
        wr = round(wins / picks * 100, 1) if picks else None
        return {"jogos": jogos, "picks": picks, "bans": bans, "presenca": pres, "escolha": pick_pct, "ban": ban_pct, "vitoria": wr}

    resultados = []
    for champ, patch_rw, ano, tipo in REWORKS_PRO:
        # Encontra o índice do patch do rework (ou o primeiro patch >= patch_rw se o exato teve <30 jogos)
        pos = idx_patch.get(patch_rw)
        if pos is None:
            maiores = [i for i, p in enumerate(patches_ord) if _patch_tuple(p) >= _patch_tuple(patch_rw)]
            if not maiores:
                continue
            pos = maiores[0]

        antes_patches = patches_ord[max(0, pos - 5) : pos]
        # No pro o rework normalmente entra habilitado em pos+1 (ou no próprio pos se for início de split, como Viktor 15.01)
        depois_curto_patches = patches_ord[pos + 1 : pos + 6] if patch_rw != "14.24" else patches_ord[pos : pos + 5]
        depois_longo_patches = patches_ord[pos + 6 : pos + 16] if patch_rw != "14.24" else patches_ord[pos + 5 : pos + 15]

        m_antes = janela_metricas(champ, antes_patches)
        m_curto = janela_metricas(champ, depois_curto_patches)
        m_longo = janela_metricas(champ, depois_longo_patches) if depois_longo_patches else None

        delta_curto = round(m_curto["presenca"] - m_antes["presenca"], 1)
        delta_longo = round(m_longo["presenca"] - m_antes["presenca"], 1) if m_longo else None

        resultados.append({
            "campeao": champ,
            "patch": patch_rw,
            "ano": ano,
            "tipo": tipo,
            "antes": m_antes,
            "depois_curto": m_curto,
            "depois_longo": m_longo,
            "delta_presenca_curto": delta_curto,
            "delta_presenca_longo": delta_longo,
        })

    subiram_curto = sum(1 for r in resultados if r["delta_presenca_curto"] > 2.0)
    cairam_curto = sum(1 for r in resultados if r["delta_presenca_curto"] < -2.0)
    sumiram_curto = sum(1 for r in resultados if r["depois_curto"]["presenca"] < 2.0)
    com_longo = [r for r in resultados if r["depois_longo"] is not None]
    subiram_longo = sum(1 for r in com_longo if r["delta_presenca_longo"] > 2.0)
    sumiram_longo = sum(1 for r in com_longo if r["depois_longo"]["presenca"] < 2.0)

    return {
        "fonte": "Oracle's Elixir 2016-2026",
        "total_reworks": len(resultados),
        "resumo": {
            "media_presenca_antes": round(sum(r["antes"]["presenca"] for r in resultados) / len(resultados), 1),
            "media_presenca_curto": round(sum(r["depois_curto"]["presenca"] for r in resultados) / len(resultados), 1),
            "media_presenca_longo": round(sum(r["depois_longo"]["presenca"] for r in com_longo) / len(com_longo), 1) if com_longo else None,
            "subiram_curto": subiram_curto,
            "cairam_curto": cairam_curto,
            "sumiram_curto": sumiram_curto,
            "subiram_longo": subiram_longo,
            "sumiram_longo": sumiram_longo,
            "total_com_longo": len(com_longo),
        },
        "reworks": resultados,
    }


# --- Análise Solo Queue (reworks.sqlite) ---------------------------------------------------------------------------

def analisar_solo() -> dict:
    if not DB.exists():
        return {"disponivel": False, "motivo": "reworks.sqlite ainda não coletado"}
    con = conectar()
    saida = {"disponivel": True, "campeoes": {}}

    for champ, cfg in REWORKS_SOLO.items():
        rw_ts = _ts(cfg["data_iso"]) * 1000
        rw_patch = cfg["patch"]
        rows = con.execute(
            "SELECT match_id, patch, game_creation, data FROM partidas WHERE alvo = ? ORDER BY game_creation",
            (champ,),
        ).fetchall()
        if not rows:
            continue

        # Por patch: total de jogos, picks do campeão, vitórias do campeão
        jogos_patch = Counter()
        champ_patch = defaultdict(lambda: [0, 0])  # [n, wins]
        # Histórico por jogador (puuid) para o campeão e para controle
        hist_champ = defaultdict(list)  # puuid -> [(ts, patch, win)]
        hist_outros = defaultdict(list)  # (puuid, c) -> [(ts, patch, win)]

        for match_id, patch, gc, blob in rows:
            info = unpack(blob)["info"]
            if info.get("gameDuration", 0) < MIN_MINUTOS * 60:
                continue
            jogos_patch[patch] += 1
            for part in info.get("participants", []):
                c = part.get("championName")
                p = part.get("puuid")
                w = int(bool(part.get("win")))
                if c == champ:
                    champ_patch[patch][0] += 1
                    champ_patch[patch][1] += w
                    hist_champ[p].append((gc, patch, w))
                else:
                    hist_outros[(p, c)].append((gc, patch, w))

        por_patch = []
        for p in sorted(jogos_patch.keys(), key=_patch_tuple):
            n_j = jogos_patch[p]
            n_c, w_c = champ_patch[p]
            por_patch.append({
                "patch": p,
                "jogos_amostra": n_j,
                "picks": n_c,
                "escolha_pct": round(n_c / n_j * 100, 2) if n_j else 0.0,
                "vitoria_pct": round(w_c / n_c * 100, 1) if n_c else None,
            })

        # Antes vs semana/patch de lançamento vs pós
        antes = [x for x in por_patch if _patch_tuple(x["patch"]) < _patch_tuple(rw_patch)]
        lanc = [x for x in por_patch if x["patch"] == rw_patch]
        depois = [x for x in por_patch if _patch_tuple(x["patch"]) > _patch_tuple(rw_patch)]

        def _agg(lista):
            nj = sum(x["jogos_amostra"] for x in lista)
            np = sum(x["picks"] for x in lista)
            nw = sum(round(x["picks"] * (x["vitoria_pct"] or 0) / 100) for x in lista)
            return {
                "jogos_amostra": nj,
                "picks": np,
                "escolha_pct": round(np / nj * 100, 2) if nj else 0.0,
                "vitoria_pct": round(nw / np * 100, 1) if np else None,
            }

        # Curva de aprendizado pós-rework (ordem da partida de cada jogador após rw_ts)
        faixas = {"1": [0, 0], "2_a_5": [0, 0], "6_mais": [0, 0]}
        mains_antes = set()
        mains_voltaram = set()
        estreantes_pos = 0
        mains_pos = 0
        wr_estreantes = [0, 0]
        wr_mains_pos = [0, 0]

        for p, jogos in hist_champ.items():
            jogos.sort(key=lambda x: x[0])
            pre = [g for g in jogos if g[0] < rw_ts]
            pos = [g for g in jogos if g[0] >= rw_ts]
            era_main = len(pre) >= 3
            if era_main:
                mains_antes.add(p)
                if pos:
                    mains_voltaram.add(p)
            for idx, (ts, patch, w) in enumerate(pos, start=1):
                if era_main:
                    mains_pos += 1
                    wr_mains_pos[0] += 1
                    wr_mains_pos[1] += w
                else:
                    estreantes_pos += 1
                    wr_estreantes[0] += 1
                    wr_estreantes[1] += w
                key = "1" if idx == 1 else ("2_a_5" if idx <= 5 else "6_mais")
                faixas[key][0] += 1
                faixas[key][1] += w

        saida["campeoes"][champ] = {
            "patch_rework": rw_patch,
            "data_rework": cfg["data_iso"],
            "total_partidas_amostra": sum(jogos_patch.values()),
            "antes": _agg(antes),
            "lancamento": _agg(lanc),
            "depois": _agg(depois),
            "por_patch": por_patch,
            "publico_pos": {
                "mains_antes_detectados": len(mains_antes),
                "mains_que_testaram": len(mains_voltaram),
                "partidas_estreantes": estreantes_pos,
                "partidas_mains": mains_pos,
                "fatia_estreantes_pct": round(estreantes_pos / (estreantes_pos + mains_pos) * 100, 1) if (estreantes_pos + mains_pos) else None,
                "vitoria_estreantes_pct": round(wr_estreantes[1] / wr_estreantes[0] * 100, 1) if wr_estreantes[0] else None,
                "vitoria_mains_pos_pct": round(wr_mains_pos[1] / wr_mains_pos[0] * 100, 1) if wr_mains_pos[0] else None,
            },
            "curva_pos": {
                k: {"n": v[0], "vitoria_pct": round(v[1] / v[0] * 100, 1) if v[0] else None}
                for k, v in faixas.items()
            },
        }

    con.close()
    return saida


def analisar() -> None:
    dados = {
        "pro": analisar_pro(),
        "solo": analisar_solo(),
    }
    arq = gravar_export("reworks.json", dados, indent=2)
    print(f"Exportado: {arq}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Coleta e análise de reworks (Pro + Solo Queue).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("coletar")
    c.add_argument("--jogadores", type=int, default=40)
    c.add_argument("--partidas", type=int, default=200)
    c.add_argument("--alvo", choices=["Shyvana", "Naafiri", "ambos"], default="ambos")
    sub.add_parser("analisar")
    args = ap.parse_args()
    if args.cmd == "coletar":
        coletar(args.jogadores, args.partidas, args.alvo)
    else:
        analisar()


if __name__ == "__main__":
    main()
