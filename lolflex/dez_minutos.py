"""Os 10 primeiros minutos: solo queue Mestre+ do Brasil contra o competitivo brasileiro.

Solo: timelines de data/lol.sqlite, só a fila 420, partidas com elo médio conhecido de Mestre ou acima (elo da coleta, não da
hora do jogo; 3+ jogadores conhecidos por time). Pro: Oracle's Elixir (data/oe/2026.csv), só o CBLOL nos
mesmos patches; o CBLOL do ano inteiro e o Circuito Desafiante entram à parte. Ligas de fora não entram: a fila é a do Brasil.
As duas fontes usam o mesmo quadro da timeline (minuto 10 e 15): ouro total, XP e CS (tropas + selva).

A hora de abates, objetivos e barricadas e o ouro e CS por minuto do CBLOL vêm do gol.gg. A visão é da partida inteira. Posição,
voltas à base e visão até os 10 minutos não existem para o CBLOL: não são comparadas.

    wsl.sh -m lolflex.dez_minutos extrair          # data/dez_minutos_*.parquet, da solo, em paralelo, sem API
    wsl.sh -m lolflex.dez_minutos coletar          # gol.gg: timelines do CBLOL 2026 Split 2 e playoffs, com pausa e cache
    wsl.sh -m lolflex.dez_minutos coletar_minutos  # gol.gg: ouro e CS por minuto das mesmas partidas
    wsl.sh -m lolflex.dez_minutos analisar         # LOLFLEX_EXPORT/dez_minutos.json
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
from multiprocessing import Pool
from urllib.parse import quote

import numpy as np
import pandas as pd

from .config import DATA_DIR, DB_PATH
from .db import unpack

JOGADORES = DATA_DIR / "dez_minutos_jogadores.parquet"
OBJETIVOS = DATA_DIR / "dez_minutos_objetivos.parquet"
MINUTOS = DATA_DIR / "dez_minutos_minutos.parquet"
POSICOES = DATA_DIR / "dez_minutos_posicoes.parquet"
MORTES = DATA_DIR / "dez_minutos_mortes.parquet"
PATCHES = [f"16.{n}" for n in range(13, 21)]
ROTAS = {"TOP": "top", "JUNGLE": "jng", "MIDDLE": "mid", "BOTTOM": "bot", "UTILITY": "sup"}
ORDEM = list(ROTAS.values())
GOLGG_TORNEIOS = ["CBLOL 2026 Split 2", "CBLOL 2026 Split 2 Playoffs"]
GOLGG_IDS = DATA_DIR / "golgg" / "cblol2026_split2_ids.json"
MONSTROS = {"DRAGON": "dragao", "HORDE": "vastilarvas", "RIFTHERALD": "arauto"}
COVIL = {"dragao": (9866, 4414), "vastilarvas": (5007, 10471)}  # centro dos dois covis, em unidades do mapa
ANTES, DEPOIS = 1.0, 0.5  # janela da briga em volta do objetivo, em minutos
MESTRE = 2800  # escala de lolflex.dragao._elo


def _lote(ids):
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    jog, mor, obj, pos, minu = [], [], [], [], []
    for mid in ids:
        info = unpack(con.execute("select data from matches where match_id=?", (mid,)).fetchone()[0])["info"]
        patch = ".".join(info["gameVersion"].split(".")[:2])
        ps = info["participants"]
        if patch not in PATCHES or len({(p["teamId"], p["teamPosition"]) for p in ps if p["teamPosition"] in ROTAS}) != 10:
            continue
        linha = con.execute("select data from timelines where match_id=?", (mid,)).fetchone()
        quadros = unpack(linha[0])["info"]["frames"] if linha else []
        if len(quadros) < 12:  # o último quadro é o fim do jogo: o do minuto 10 precisa ser um quadro cheio
            continue
        rota = {p["participantId"]: ROTAS[p["teamPosition"]] for p in ps}
        inicio = len(obj)
        lado = {p["participantId"]: p["teamId"] for p in ps}
        cont = {(i, m): [0, 0, 0] for i in rota for m in (10, 15)}
        for q in quadros:
            for e in q["events"]:
                if e["type"] == "ELITE_MONSTER_KILL" and e["monsterType"] in MONSTROS:
                    obj.append((mid, e["timestamp"] / 60_000, MONSTROS[e["monsterType"]], e.get("killerTeamId")))
                elif e["type"] == "BUILDING_KILL" and e.get("buildingType") == "TOWER_BUILDING":
                    obj.append((mid, e["timestamp"] / 60_000, "torre", 300 - e["teamId"]))
                elif e["type"] == "TURRET_PLATE_DESTROYED":  # teamId é o dono da torre; no gol.gg o lado já é o de quem derrubou
                    obj.append((mid, e["timestamp"] / 60_000, "barricada_" + e["laneType"][:3].lower(), 300 - e["teamId"]))
                if e["type"] != "CHAMPION_KILL" or e["timestamp"] > 1_200_000:
                    continue
                ass = e.get("assistingParticipantIds") or []
                for m in (10, 15):
                    if e["timestamp"] <= m * 60_000:
                        for i, k in [(e.get("killerId"), 0), (e["victimId"], 1), *((a, 2) for a in ass)]:
                            if (i, m) in cont:
                                cont[i, m][k] += 1
                mor.append((mid, e["timestamp"] / 60_000, rota[e["victimId"]], rota.get(e.get("killerId"), "nenhum"),
                            len(ass), "jng" in [rota.get(a) for a in ass],
                            e["position"]["x"], e["position"]["y"], 300 - lado[e["victimId"]]))
        for p in ps:
            fs = [q["participantFrames"][str(p["participantId"])] for q in quadros[:19]]
            for k, v in (("ouro", [f["totalGold"] for f in fs]), ("cs", [f["minionsKilled"] + f["jungleMinionsKilled"] for f in fs])):
                minu.append((mid, k, p["teamId"], rota[p["participantId"]], v))
        primeiros = {}
        for x in obj[inicio:]:
            primeiros.setdefault(x[2], x)
        for nome, covil in COVIL.items():
            if nome in primeiros:
                _, t, _, quem = primeiros[nome]
                q = quadros[min(round(t), len(quadros) - 1)]  # posição só existe de minuto em minuto: o quadro mais perto, a até 30 s
                perto = [lado[i] for i in rota if np.hypot(q["participantFrames"][str(i)]["position"]["x"] - covil[0],
                                                           q["participantFrames"][str(i)]["position"]["y"] - covil[1]) <= 3500]
                pos.append((mid, nome, perto.count(quem), perto.count(300 - quem) if quem else None))
        for p in ps:
            i = p["participantId"]
            r = {"gameid": mid, "patch": patch, "duracao": info["gameDuration"] / 60, "time": p["teamId"], "rota": rota[i],
                 "campeao": p["championName"], "venceu": int(p["win"]), "sentinelas": p["wardsPlaced"],
                 "destruidas": p["wardsKilled"], "controle": p["visionWardsBoughtInGame"], "placar_visao": p["visionScore"]}
            for m in (10, 15):
                if len(quadros) >= m + 2:
                    f = quadros[m]["participantFrames"][str(i)]
                    r |= {f"ouro{m}": f["totalGold"], f"xp{m}": f["xp"], f"cs{m}": f["minionsKilled"] + f["jungleMinionsKilled"],
                          f"abates{m}": cont[i, m][0], f"mortes{m}": cont[i, m][1], f"assist{m}": cont[i, m][2]}
            jog.append(r)
    return jog, mor, obj, pos, minu


def extrair() -> None:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    ids = [r[0] for r in con.execute("select match_id from matches where queue_id=420 order by match_id")]
    lotes = [ids[i:i + 100] for i in range(0, len(ids), 100)]
    jog, mor, obj, pos, minu = [], [], [], [], []
    with Pool(max(1, (os.cpu_count() or 4) - 2)) as pool:
        for a, b, o, c, e in pool.imap_unordered(_lote, lotes):
            jog += a
            mor += b
            obj += o
            pos += c
            minu += e
    pd.DataFrame(jog).sort_values(["gameid", "time", "rota"]).to_parquet(JOGADORES, index=False)
    pd.DataFrame(mor, columns=["gameid", "minuto", "vitima", "matador", "assist", "selva_assist", "x", "y", "time"]).sort_values(
        ["gameid", "minuto"]).to_parquet(MORTES, index=False)
    pd.DataFrame(obj, columns=["gameid", "minuto", "objetivo", "time"]).sort_values(["gameid", "minuto"]).to_parquet(OBJETIVOS, index=False)
    pd.DataFrame(pos, columns=["gameid", "objetivo", "perto_quem_pega", "perto_quem_perde"]).sort_values(["gameid", "objetivo"]).to_parquet(POSICOES, index=False)
    pd.DataFrame(minu, columns=["gameid", "medida", "time", "rota", "serie"]).sort_values(["gameid", "medida", "time", "rota"]).to_parquet(MINUTOS, index=False)
    print(len(ids), "partidas lidas;", len(jog) // 10, "aproveitadas")


def coletar_golgg() -> None:
    """Timelines do CBLOL 2026 Split 2 e playoffs no gol.gg (hora de abates e objetivos), uma página por jogo, em cache."""
    from . import golgg
    ids: set[int] = set()
    for torneio in GOLGG_TORNEIOS:
        t = golgg._html(f"/tournament/tournament-matchlist/{quote(torneio)}/")
        for serie in sorted({int(x) for x in re.findall(r"game/stats/(\d+)/page-", t)}):
            pagina = golgg._html(f"/game/stats/{serie}/page-summary/")
            ids |= {int(x) for x in re.findall(r"game/stats/(\d+)/page-game", pagina)} or {serie}
    GOLGG_IDS.write_text(json.dumps(sorted(ids)), encoding="utf8")
    for gid in sorted(ids):
        arq = golgg.CACHE_DIR / f"tl_{gid}.json"
        if not arq.exists():
            d = golgg._timeline(gid)
            if d["events"]:
                arq.write_text(json.dumps({"golgg_id": gid, **d}, ensure_ascii=False), encoding="utf8")
    print(len(ids), "jogos;", sum((golgg.CACHE_DIR / f"tl_{i}.json").exists() for i in ids), "com timeline")


def coletar_minutos() -> None:
    """Ouro e CS de cada jogador, minuto a minuto, dos gráficos do gol.gg (a mesma página da timeline)."""
    import time

    from . import golgg
    rotas = {"TOP": "top", "JGL": "jng", "MID": "mid", "BOT": "bot", "SPT": "sup", "SUP": "sup"}
    feitos = 0
    ids = json.loads(GOLGG_IDS.read_text(encoding="utf8"))
    for gid in ids:
        arq = golgg.CACHE_DIR / f"min_{gid}.json"
        if not arq.exists():
            for tentativa in range(3):  # como golgg._html, que não serve aqui porque descarta os <script>
                time.sleep(golgg.PAUSE)
                try:
                    resp = golgg._session.get(f"{golgg.BASE}/game/stats/{gid}/page-timeline/", timeout=60)
                    resp.raise_for_status()
                    break
                except golgg.requests.RequestException:
                    time.sleep(15 * (tentativa + 1))
            else:
                raise SystemExit(f"gol.gg não respondeu no jogo {gid}; {feitos} prontos. Rode de novo para continuar.")
            d = {}
            for nome, var in (("ouro", "golddatas"), ("cs", "csdatas")):
                bloco = re.search(rf"var {var}\s*=(.*?)\]\s*\}}\s*;", resp.text, re.S)
                series = re.findall(r"label:\s*'(\w+)'\s*,\s*data:\s*\[([^\]]*)\]", bloco.group(1)) if bloco else []
                d[nome] = [[rotas.get(r, r), [int(float(v)) for v in xs.split(",") if v.strip()]] for r, xs in series]
            if len(d["ouro"]) != 10 or len(d["cs"]) != 10:
                print("formato inesperado:", gid, len(d["ouro"]), len(d["cs"]))
                continue
            arq.write_text(json.dumps({"golgg_id": gid, **d}), encoding="utf8")
        feitos += 1
    print(feitos, "de", len(ids), "com ouro e CS por minuto")


def carregar_solo() -> pd.DataFrame:
    from .dragao import elo_dos_times
    d = pd.read_parquet(JOGADORES).merge(elo_dos_times()[["match_id", "elo_medio"]], left_on="gameid", right_on="match_id", how="left")
    return d[d["elo_medio"] >= MESTRE].drop(columns="match_id")


def carregar_pro(liga: str = "CBLOL", todos_patches: bool = False) -> pd.DataFrame:
    base = {"gameid": "gameid", "patch": "patch", "league": "liga", "split": "split", "gamelength": "duracao", "side": "time", "position": "rota",
            "champion": "campeao", "result": "venceu", "wardsplaced": "sentinelas", "wardskilled": "destruidas", "controlwardsbought": "controle",
            "visionscore": "placar_visao"}
    por_min = {"goldat": "ouro", "xpat": "xp", "csat": "cs", "killsat": "abates", "deathsat": "mortes", "assistsat": "assist"}
    nomes = base | {f"{a}{m}": f"{b}{m}" for a, b in por_min.items() for m in (10, 15)}
    d = pd.read_csv(DATA_DIR / "oe" / "2026.csv", usecols=list(nomes), dtype={"patch": str}).rename(columns=nomes)
    d = d[(todos_patches | d["patch"].isin(PATCHES)) & d["liga"].eq(liga) & d["rota"].isin(ORDEM)].dropna(subset=["ouro10"])
    if liga == "CBLOL":  # sem split: seletiva de set/out com times da segunda divisão e de fora do país
        d = d[d["split"].notna()]
    d["duracao"] /= 60
    d["time"] = d["time"].map({"Blue": 100, "Red": 200})
    return d[d.groupby("gameid")["rota"].transform("size") == 10]


def _media(s) -> dict:
    s = pd.Series(s).dropna()
    if len(s) < 2:
        return {"media": None, "margem95": None, "n": len(s)}
    return {"media": round(float(s.mean()), 3), "margem95": round(float(1.96 * s.std() / np.sqrt(len(s))), 3), "n": len(s)}


def _taxa(s) -> dict:
    return _media(pd.Series(s).astype(float))


def _diferencas(d: pd.DataFrame) -> pd.DataFrame:
    """Cada jogador com a vantagem sobre o adversário de rota."""
    cols = [f"{k}{m}" for k in ("ouro", "xp", "cs") for m in (10, 15)]
    o = d[["gameid", "time", "rota", *cols]].assign(time=300 - d["time"])
    r = d.merge(o, on=["gameid", "time", "rota"], suffixes=("", "_adv"))
    for c in cols:
        r[f"d_{c}"] = r[c] - r[f"{c}_adv"]
    return r


def _logit(x, y) -> float:
    """Inclinação da regressão logística de uma variável, sem constante (dados simétricos por lado)."""
    b = 0.0
    for _ in range(30):
        p = 1 / (1 + np.exp(-b * x))
        b += np.sum(x * (y - p)) / np.sum(x * x * p * (1 - p))
    return float(b)


def _logit_multi(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    b = np.zeros(X.shape[1])
    for _ in range(25):
        p = 1 / (1 + np.exp(-X @ b))
        b += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X, X.T @ (y - p))
    return b


def _amostras(d: pd.DataFrame, n: int = 200):
    """Reamostragem por partida (bootstrap): os índices das linhas de cada amostra."""
    rng = np.random.default_rng(42)
    linhas = list(d.reset_index(drop=True).groupby("gameid").indices.values())
    for _ in range(n):
        yield np.concatenate([linhas[i] for i in rng.integers(0, len(linhas), len(linhas))])


def _com_margem(valores, amostras) -> list:
    m = 1.96 * np.std(amostras, axis=0)
    return [{"valor": round(float(v), 3), "margem95": round(float(e), 3)} for v, e in zip(valores, m)]


def peso_na_vitoria(d: pd.DataFrame) -> dict:
    """Chance (log) de vitória por 10 de CS, por abate e por morte a mais que o adversário de rota, juntos no mesmo modelo.

    É associação: o time que já está ganhando também farma mais e morre menos."""
    o = d[["gameid", "time", "rota", "cs10", "abates10", "mortes10"]].assign(time=300 - d["time"])
    r = d.merge(o, on=["gameid", "time", "rota"], suffixes=("", "_adv"))
    saida = {}
    for rt in ("top", "jng", "mid", "bot"):
        g = r[(r["rota"] == rt) & (r["time"] == 100)].dropna(subset=["abates10", "mortes10"])
        X = np.column_stack([(g["cs10"] - g["cs10_adv"]) / 10, g["abates10"] - g["abates10_adv"], g["mortes10"] - g["mortes10_adv"], np.ones(len(g))]).astype(float)
        y = g["venceu"].to_numpy(float)
        am = [_logit_multi(X[i], y[i])[:3] for i in _amostras(g)]
        saida[rt] = dict(zip(("cs_10", "abate", "morte"), _com_margem(_logit_multi(X, y)[:3], am)))
    return saida


def cs_explicado(solo: pd.DataFrame, pro: pd.DataFrame) -> dict:
    """A distância de CS aos 10 que sobra se a solo tivesse a mesma distribuição de mortes do pro (padronização direta)."""
    saida = {}
    for rt in ("top", "jng", "mid", "bot"):
        a, b = solo[solo["rota"] == rt], pro[pro["rota"] == rt]
        peso = b["mortes10"].clip(upper=3).value_counts(normalize=True)
        cs, mo, csb = a["cs10"].to_numpy(float), a["mortes10"].clip(upper=3).to_numpy(), b["cs10"].to_numpy(float)

        def conta(i, j):
            total = csb[j].mean() - cs[i].mean()
            sobra = csb[j].mean() - sum(cs[i][mo[i] == k].mean() * w for k, w in peso.items())
            return total, sobra, 1 - sobra / total
        am = [conta(i, j) for i, j in zip(_amostras(a), _amostras(b))]
        saida[rt] = dict(zip(("distancia", "sobra_com_mortes_do_pro", "parte_das_mortes"),
                             _com_margem(conta(np.arange(len(a)), np.arange(len(b))), am)))
    return saida


def valor_do_ouro(solo: pd.DataFrame, pro: pd.DataFrame) -> dict:
    """Quanto mil de ouro à frente aos 10 pesa na vitória em cada mundo, e a diferença entre os dois."""
    am, val = [], []
    for d in (solo, pro):
        r = _diferencas(d)
        t = r.groupby(["gameid", "time"]).agg(dif=("d_ouro10", "sum"), venceu=("venceu", "first")).reset_index()
        t = t[t["time"] == 100]
        x, y = t["dif"].to_numpy() / 1000, t["venceu"].to_numpy(float)
        X = np.column_stack([x, np.ones(len(x))])
        val.append(_logit_multi(X, y)[0])
        am.append([_logit_multi(X[i], y[i])[0] for i in _amostras(t, 500)])
    am = np.array(am)
    return dict(zip(("solo", "pro", "pro_menos_solo"), _com_margem([*val, val[1] - val[0]], np.column_stack([am[0], am[1], am[1] - am[0]]))))


def resumo(d: pd.DataFrame) -> dict:
    r = _diferencas(d)
    jogo = d.groupby("gameid")
    s = {"partidas": int(jogo.ngroups), "duracao": _media(jogo["duracao"].first())}
    for m in (10, 15):
        t = r.groupby(["gameid", "time"]).agg(ouro=(f"ouro{m}", lambda x: x.sum(min_count=5)), dif=(f"d_ouro{m}", lambda x: x.sum(min_count=5)),
                                              venceu=("venceu", "first")).dropna().reset_index()
        ab = jogo[f"abates{m}"].sum(min_count=10).dropna()
        frente = t[t["dif"] > 0]
        s[f"min{m}"] = {
            "abates_partida": _media(ab), "abates_mediana": float(ab.median()),
            "ate_2_abates": _taxa(ab <= 2), "dez_ou_mais_abates": _taxa(ab >= 10),
            "ouro_time": _media(t["ouro"]), "vantagem_absoluta": _media(frente["dif"]), "vantagem_mediana": float(frente["dif"].median()),
            "quem_esta_na_frente_vence": _taxa(frente["venceu"]),
            "logit_por_mil": round(_logit(t["dif"].to_numpy() / 1000, t["venceu"].to_numpy()), 3),
            "vitoria_por_vantagem": {f"{a}-{b}": _taxa(frente.loc[frente["dif"].between(a, b, inclusive="left"), "venceu"])
                                     for a, b in [(0, 500), (500, 1000), (1000, 2000), (2000, 3000), (3000, 5000)]},
            "rotas": {rt: {k: _media(g[f"{k}{m}"]) for k in ("cs", "ouro", "xp", "abates", "mortes", "assist")}
                      | {"dif_cs_absoluta": _media(g[f"d_cs{m}"].abs()), "dif_ouro_absoluta": _media(g[f"d_ouro{m}"].abs()),
                         "sem_morrer": _taxa(g.loc[g[f"mortes{m}"].notna(), f"mortes{m}"] == 0),
                         "logit_ouro_por_mil": round(_logit(*(g[[f"d_ouro{m}", "venceu"]].dropna().to_numpy(float) / [1000, 1]).T), 3)}
                      for rt, g in r.groupby("rota")},
        }
    # o CS que falta é das mortes? compara só quem não matou, não morreu e não deu assistência até os 10
    limpo = d[(d["abates10"] == 0) & (d["mortes10"] == 0) & (d["assist10"] == 0)]
    s["sem_lutas_cs10"] = {rt: _media(g["cs10"]) for rt, g in limpo.groupby("rota")}
    s["cs10_por_mortes"] = {rt: {str(k): _media(g.loc[g["mortes10"].clip(upper=3) == k, "cs10"]) for k in range(4)} for rt, g in d.groupby("rota")}
    s["vitoria_por_mortes10"] = {rt: {str(k): _taxa(g.loc[g["mortes10"].clip(upper=3) == k, "venceu"]) for k in range(4)} for rt, g in d.groupby("rota")}
    return s


def _nome(v) -> str:
    return re.sub(r"[^a-z0-9]", "", str(v).lower())


def carregar_golgg() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Jogos, mortes e objetivos do CBLOL (Split 2 e playoffs) pelo gol.gg."""
    from . import golgg
    o = pd.read_csv(DATA_DIR / "oe" / "2026.csv", usecols=["league", "split", "position", "playername"])
    o = o[o["league"].eq("CBLOL") & o["split"].eq("Split 2") & o["position"].isin(ORDEM)]
    papel = o.groupby(o["playername"].map(_nome))["position"].agg(lambda x: x.mode()[0]).to_dict()
    jogos, mor, obj = [], [], []
    for gid in json.loads(GOLGG_IDS.read_text(encoding="utf8")):
        arq = golgg.CACHE_DIR / f"tl_{gid}.json"
        if not arq.exists():
            continue
        d = json.loads(arq.read_text(encoding="utf8"))
        jogos.append({"gameid": gid, "duracao": d["length"] / 60, "patch": d["patch"], "azul_venceu": int(d["teams"][0]["result"] == "WIN")})
        for e in d["events"]:
            lado = {"blue": 100, "red": 200}.get(e["side"])
            a = e["action"] or ""
            if a == "kill":
                mor.append((gid, e["t"] / 60, lado, papel.get(_nome(e["target"]))))
            else:
                nome = "dragao" if a.endswith("-dragon") or a == "drake" else {"voidgrubs": "vastilarvas", "herald": "arauto", "tower": "torre", "": f"barricada_{e['target'].lower()}" if e["target"] in ("TOP", "MID", "BOT") else None}.get(a)
                if nome:
                    obj.append((gid, e["t"] / 60, nome, lado))
    return pd.DataFrame(jogos), pd.DataFrame(mor, columns=["gameid", "minuto", "time", "vitima"]), pd.DataFrame(obj, columns=["gameid", "minuto", "objetivo", "time"])


def janela_30s(jogos: pd.DataFrame, mor: pd.DataFrame, obj: pd.DataFrame) -> dict:
    """Houve abate de 30 s antes a 30 s depois do objetivo? O controle são janelas de 1 min da mesma partida, centradas 2 min
    antes e 2 min depois. Com posição (só a solo), também se o abate foi a até 2.500 unidades do covil."""
    grupos = {g: x for g, x in mor.groupby("gameid")}
    o = obj[obj["gameid"].isin(jogos["gameid"])].sort_values("minuto").groupby(["gameid", "objetivo"])["minuto"]
    larvas3 = o.nth(2).to_frame().join(obj[["gameid", "objetivo"]]) if len(obj) else None
    momentos = {"primeira_larva": o.first().xs("vastilarvas", level="objetivo"),
                "terceira_larva": larvas3[larvas3["objetivo"] == "vastilarvas"].set_index("gameid")["minuto"],
                "primeiro_dragao": o.first().xs("dragao", level="objetivo")}
    saida = {}
    for nome, mom in momentos.items():
        covil = COVIL["dragao" if "dragao" in nome else "vastilarvas"]
        linhas = []
        for g, t in mom.items():
            m = grupos[g]["minuto"].to_numpy() if g in grupos else np.array([])
            em = lambda c: int(((m >= c - 0.5) & (m <= c + 0.5)).sum())
            antes, depois = int(((m >= t - 0.5) & (m < t)).sum()), int(((m >= t) & (m <= t + 0.5)).sum())
            no = -1
            if "x" in mor and g in grupos:
                x = grupos[g]
                no = int((x["minuto"].between(t - 0.5, t + 0.5) & (np.hypot(x["x"] - covil[0], x["y"] - covil[1]) <= 2500)).sum())
            linhas.append((em(t), em(t - 2), em(t + 2), antes, depois, no))
        a = np.array(linhas)
        ctrl = ((a[:, 1] > 0).astype(float) + (a[:, 2] > 0)) / 2
        d = {"n": len(a), "com_abate": _taxa(a[:, 0] > 0), "controle_com_abate": _media(ctrl), "diferenca": _media((a[:, 0] > 0) - ctrl),
             "controle_2min_antes": _taxa(a[:, 1] > 0), "controle_2min_depois": _taxa(a[:, 2] > 0),
             "so_nos_30s_antes": _taxa(a[:, 3] > 0), "so_nos_30s_depois": _taxa(a[:, 4] > 0),
             "abates": _media(a[:, 0]), "controle_abates": _media((a[:, 1] + a[:, 2]) / 2), "tres_ou_mais": _taxa(a[:, 0] >= 3)}
        if "x" in mor:
            d["com_abate_no_covil"] = _taxa(a[:, 5] > 0)
        saida[nome] = d
    return saida


NASCE = {"primeira_larva": 8.0, "primeiro_dragao": 5.0}


def morte_que_abre(jogos: pd.DataFrame, mor: pd.DataFrame, obj: pd.DataFrame) -> dict:
    """A morte facilita o objetivo? Só conta se quem morreu ainda está fora quando ele sai (janelas de 20 e 30 s, perto do tempo de
    renascer nessa altura) e se quem matou é quem pega.

    `com_gente_a_mais`: quem pegou tinha mais abates que o outro time nos últimos N s; `controle`: o mesmo saldo, do mesmo time,
    em janelas do mesmo tamanho que terminam 60 e 90 s antes. `abate_vira_objetivo`: dos abates com o objetivo vivo, em quantos o
    time que matou o pega em até N s; `abate_e_o_outro_pega` é o mesmo para o time de quem morreu."""
    grupos = {g: (x["minuto"].to_numpy(), x["time"].to_numpy()) for g, x in mor.groupby("gameid")}
    nada = (np.array([]), np.array([]))
    o = obj[obj["gameid"].isin(jogos["gameid"]) & obj["time"].isin([100, 200])].sort_values("minuto").groupby(["gameid", "objetivo"]).first()
    saida = {}
    for nome, chave in (("primeira_larva", "vastilarvas"), ("primeiro_dragao", "dragao")):
        x = o.xs(chave, level="objetivo")
        saida[nome] = {}
        for seg in (20, 30):
            w = seg / 60
            obs, ctrl, vira, outro, partida = [], [], [], [], []
            for g, t, lado in zip(x.index, x["minuto"], x["time"]):
                m, l = grupos.get(g, nada)
                saldo = lambda fim: int(np.sum(np.where(l == lado, 1, -1) * ((m >= fim - w) & (m < fim))))
                obs.append(saldo(t) > 0)
                ctrl.append(((saldo(t - 1) > 0) + (saldo(t - 1.5) > 0)) / 2)
                vivo = (m >= NASCE[nome]) & (m < t)
                pega = vivo & (t - m <= w)
                vira += list((pega & (l == lado))[vivo])
                outro += list((pega & (l != lado))[vivo])
                partida += [g] * int(vivo.sum())
            obs, ctrl = np.array(obs, float), np.array(ctrl)
            saida[nome][f"{seg}s"] = {"com_gente_a_mais": _taxa(obs), "controle": _media(ctrl), "diferenca": _media(obs - ctrl),
                                      "abate_vira_objetivo": _taxa(vira), "abate_e_o_outro_pega": _taxa(outro), "partidas_com_abate": len(set(partida))}
    return saida


def troca(jogos: pd.DataFrame, mor: pd.DataFrame, obj: pd.DataFrame, pos: pd.DataFrame | None = None) -> dict:
    """Quem perde o objetivo leva algo em troca (barricada, torre ou outro objetivo), de 30 s antes a 90 s depois?

    Controle: o mesmo time em janelas do mesmo tamanho, 2 min antes e 2 min depois. `quem_pega` é o outro time na mesma janela.
    `morre`: alguém de quem perdeu o objetivo morreu de 30 s antes a 30 s depois."""
    obj = obj[obj["gameid"].isin(jogos["gameid"]) & obj["time"].isin([100, 200])]
    og = {g: (x["minuto"].to_numpy(), x["time"].to_numpy(), x["objetivo"].to_numpy()) for g, x in obj.groupby("gameid")}
    mg = {g: (x["minuto"].to_numpy(), x["time"].to_numpy()) for g, x in mor.groupby("gameid")}
    nada = (np.array([]), np.array([]))
    prim = obj.sort_values("minuto").groupby(["gameid", "objetivo"]).first()
    saida = {}
    for nome, chave in (("primeira_larva", "vastilarvas"), ("primeiro_dragao", "dragao")):
        linhas = []
        for g, t, quem in prim.xs(chave, level="objetivo").itertuples():
            m, l, o = og[g]
            def pegou(lado, c, so=None):
                v = (l == lado) & (m >= c - 0.5) & (m <= c + 1.5) & (((o != chave)) if so is None else np.isin(o, so))
                return int(v.sum())
            mm, ml = mg.get(g, nada)
            perde = 300 - quem
            morre = int(((ml == quem) & (mm >= t - 0.5) & (mm <= t + 0.5)).sum())
            linhas.append((g, pegou(perde, t), pegou(perde, t - 2), pegou(perde, t + 2), pegou(quem, t), morre,
                           pegou(perde, t, ["torre", "dragao", "vastilarvas", "arauto"]) if chave != "dragao" else pegou(perde, t, ["torre", "vastilarvas", "arauto"])))
        d = pd.DataFrame(linhas, columns=["gameid", "tr", "antes", "depois", "outro", "morre", "grande"])
        ctrl = ((d["antes"] > 0).astype(float) + (d["depois"] > 0)) / 2
        t_, m_ = d["tr"] > 0, d["morre"] > 0
        s = {"n": len(d), "troca": _taxa(t_), "controle": _media(ctrl), "troca_menos_controle": _media(t_ - ctrl), "quem_pega_tambem_leva_algo": _taxa(d["outro"] > 0),
             "quem_perde_menos_quem_pega": _media(t_.astype(float) - (d["outro"] > 0)), "itens_quem_perde": _media(d["tr"]), "itens_controle": _media((d["antes"] + d["depois"]) / 2),
             "itens_quem_pega": _media(d["outro"]), "troca_por_torre_ou_objetivo": _taxa(d["grande"] > 0), "quem_perde_morre": _taxa(m_),
             "entrega_e_troca_sem_morrer": _taxa(t_ & ~m_), "entrega_sem_troca_sem_morrer": _taxa(~t_ & ~m_), "troca_mas_morre": _taxa(t_ & m_), "perde_tudo": _taxa(~t_ & m_)}
        if pos is not None:
            x = d.merge(pos[pos["objetivo"] == chave], on="gameid")
            s["jogadores_perto"] = {"quem_pega": _media(x["perto_quem_pega"]), "quem_perde": _media(x["perto_quem_perde"]), "quem_perde_com_0_ou_1_perto": _taxa(x["perto_quem_perde"] <= 1),
                                    "morre_por_jogadores_perto": {str(k): _taxa(x.loc[x["perto_quem_perde"].clip(upper=4) == k, "morre"] > 0) for k in range(5)}}
        saida[nome] = s
    return saida


def minutos_golgg() -> pd.DataFrame:
    """As séries do gol.gg no formato de MINUTOS. Os 5 primeiros são o lado azul."""
    from . import golgg
    linhas = []
    for gid in json.loads(GOLGG_IDS.read_text(encoding="utf8")):
        arq = golgg.CACHE_DIR / f"min_{gid}.json"
        if arq.exists():
            d = json.loads(arq.read_text(encoding="utf8"))
            linhas += [(gid, k, 100 if i < 5 else 200, rota, v[:19]) for k in ("ouro", "cs") for i, (rota, v) in enumerate(d[k])]
    return pd.DataFrame(linhas, columns=["gameid", "medida", "time", "rota", "serie"])


def lado_oposto(mor: pd.DataFrame, obj: pd.DataFrame, minu: pd.DataFrame) -> dict:
    """Enquanto um time faz o objetivo, o outro ganha ouro, CS ou barricada do outro lado do mapa?

    Ouro e CS só existem de minuto em minuto: a janela são 3 minutos cheios, do último quadro a pelo menos 30 s do objetivo até 3
    depois. Tudo é o ganho de quem PERDE o objetivo menos o de quem pega, contra os 3 minutos anteriores e os 3 seguintes da mesma
    partida. Rota oposta: top no dragão, atirador nas larvas. Barricada: de 30 s antes a 90 s depois, contra 2 min antes e depois."""
    series = {(g, k, t, r): np.asarray(v, float) for g, k, t, r, v in minu.itertuples(index=False)}
    jogos = set(minu["gameid"])
    obj = obj[obj["gameid"].isin(jogos) & obj["time"].isin([100, 200])]
    og = {g: (x["minuto"].to_numpy(), x["time"].to_numpy(), x["objetivo"].to_numpy()) for g, x in obj.groupby("gameid")}
    mg = {g: x["minuto"].to_numpy() for g, x in mor.groupby("gameid")}
    prim = obj.sort_values("minuto").groupby(["gameid", "objetivo"]).first()
    saida = {}
    for nome, chave, oposta, perto in (("primeira_larva", "vastilarvas", "bot", "top"), ("primeiro_dragao", "dragao", "top", "bot")):
        L = []
        for g, t, quem in prim.xs(chave, level="objetivo").itertuples():
            a, perde = int(np.floor(t - 0.5)), 300 - quem
            if a < 4 or len(series[g, "ouro", quem, "top"]) < a + 7:
                continue
            ganho = lambda k, lado, rotas, i: sum(series[g, k, lado, r][i + 3] - series[g, k, lado, r][i] for r in rotas)
            dif = lambda k, rotas, i: ganho(k, perde, rotas, i) - ganho(k, quem, rotas, i)
            ef = lambda f: f(a) - (f(a - 3) + f(a + 3)) / 2
            m, l, o = og[g]
            bar = lambda lado, rota, c: int(((l == lado) & (o == f"barricada_{rota}") & (m >= c - 0.5) & (m <= c + 1.5)).sum())
            mm = mg.get(g, np.array([]))
            L.append({"sem_abate": not ((mm >= a) & (mm <= a + 3)).any(),
                      "ouro_time": dif("ouro", ORDEM, a), "ouro_time_efeito": ef(lambda i: dif("ouro", ORDEM, i)),
                      "ouro_rota_oposta": dif("ouro", [oposta], a), "ouro_rota_oposta_efeito": ef(lambda i: dif("ouro", [oposta], i)),
                      "cs_rotas": dif("cs", ["top", "mid", "bot"], a), "cs_rotas_efeito": ef(lambda i: dif("cs", ["top", "mid", "bot"], i)),
                      "cs_rota_oposta_efeito": ef(lambda i: dif("cs", [oposta], i)), "cs_rota_do_objetivo_efeito": ef(lambda i: dif("cs", [perto], i)),
                      "cs_de_quem_pega_efeito": ef(lambda i: ganho("cs", quem, ["top", "mid", "bot"], i)), "cs_de_quem_perde_efeito": ef(lambda i: ganho("cs", perde, ["top", "mid", "bot"], i)),
                      "bar_oposta": bar(perde, oposta, t) > 0, "bar_oposta_controle": ((bar(perde, oposta, t - 2) > 0) + (bar(perde, oposta, t + 2) > 0)) / 2,
                      "bar_oposta_de_quem_pega": bar(quem, oposta, t) > 0, "bar_lado_do_objetivo_de_quem_pega": bar(quem, perto, t) > 0})
        d = pd.DataFrame(L)
        d["bar_oposta_efeito"] = d["bar_oposta"].astype(float) - d["bar_oposta_controle"]
        medir = lambda x: {c: _media(x[c].astype(float)) for c in x.columns if c != "sem_abate"}
        saida[nome] = {"todas": medir(d), "sem_abate_na_janela": medir(d[d["sem_abate"]])}
    return saida


LANES = ["top", "mid", "bot"]


def _matriz(minu: pd.DataFrame, medida: str) -> dict:
    """(time, rota) -> tabela partida x minuto (0 a 18); depois do fim do jogo, vazio."""
    d = minu[minu["medida"] == medida]
    return {k: pd.DataFrame([np.r_[np.asarray(v, float)[:19], np.full(max(0, 19 - len(v)), np.nan)] for v in g["serie"]], index=g["gameid"])
            for k, g in d.groupby(["time", "rota"])}


def _primeira_morte(mor: pd.DataFrame, time: int, rota: str) -> pd.Series:
    """Minuto da primeira morte do jogador (`time` em `mor` é o de quem matou)."""
    return mor[(mor["time"] == 300 - time) & (mor["vitima"] == rota)].groupby("gameid")["minuto"].min()


def curva_cs(mor: pd.DataFrame, minu: pd.DataFrame) -> dict:
    """CS médio a cada minuto, por rota: de todos e só de quem ainda não morreu até ali."""
    cs, saida = _matriz(minu, "cs"), {}
    for rota in LANES:
        t = pd.concat([cs[lado, rota].assign(pm=_primeira_morte(mor, lado, rota).reindex(cs[lado, rota].index)) for lado in (100, 200)])
        pm = t.pop("pm").fillna(99)
        saida[rota] = {"todos": [_media(t[i]) for i in range(1, 16)], "sem_morrer_ate_ali": [_media(t.loc[pm > i, i]) for i in range(1, 16)]}
    return saida


def custo_da_morte(mor: pd.DataFrame, minu: pd.DataFrame) -> dict:
    """CS e ouro que o jogador deixa de ganhar nos 3 minutos do quadro anterior à morte em diante, contra a média de quem, na mesma rota,
    no mesmo minuto e na mesma fila, não morreu nesses 3 minutos. Mortes dos minutos 3 a 12."""
    saida = {}
    tab = {k: _matriz(minu, k) for k in ("cs", "ouro")}
    for rota in LANES:
        perdas = {"cs": [], "ouro": []}
        ganho_base = {"cs": [], "ouro": []}
        for lado in (100, 200):
            m = mor[(mor["time"] == 300 - lado) & (mor["vitima"] == rota) & mor["minuto"].between(3, 13, inclusive="left")]
            morreu = {(g, int(x)) for g, x in zip(m["gameid"], m["minuto"])}
            for k in perdas:
                t = tab[k][lado, rota]
                pos = {g: i for i, g in enumerate(t.index)}
                v = t.to_numpy()
                marca = np.zeros((len(v), 19), bool)
                for g, a in morreu:
                    if g in pos:
                        marca[pos[g], a] = True
                for a in range(3, 13):
                    gan = v[:, a + 3] - v[:, a]
                    livre = ~marca[:, a:a + 3].any(axis=1) & ~np.isnan(gan)
                    media = gan[livre].mean()
                    x = gan[marca[:, a] & ~np.isnan(gan)]
                    perdas[k] += list(media - x)
                    ganho_base[k] += [media] * len(x)
        saida[rota] = {f"{k}_perdido": _media(perdas[k]) for k in perdas} | {f"{k}_normal": round(float(np.mean(ganho_base[k])), 2) for k in perdas}
    return saida


APELIDOS = {"monkeyking": "wukong", "nunu": "nunuwillump", "renata": "renataglasc"}


def mesmo_campeao(solo: pd.DataFrame, pro: pd.DataFrame, minimo: int = 30) -> dict:
    """A distância de CS aos 10 com os mesmos campeões: a solo reponderada para os campeões do CBLOL, e também para campeão x mortes."""
    saida = {}
    norm = lambda c: c.map(_nome).replace(APELIDOS)
    for rota in LANES:
        a, b = solo[solo["rota"] == rota].assign(c=lambda d: norm(d["campeao"])), pro[pro["rota"] == rota].assign(c=lambda d: norm(d["campeao"]))
        cont = a["c"].value_counts()
        b2 = b[b["c"].isin(cont[cont >= minimo].index)]
        ma, mb = a["mortes10"].clip(upper=2).astype(int), b2["mortes10"].clip(upper=2).astype(int)
        por_c, por_cm = a.groupby("c")["cs10"].mean(), a.groupby(["c", ma])["cs10"].mean()
        dc = b2["cs10"] - b2["c"].map(por_c)
        dcm = b2["cs10"].to_numpy() - np.array([por_cm.get((c, m), np.nan) for c, m in zip(b2["c"], mb)])
        top = b2["c"].value_counts().head(8).index
        saida[rota] = {"distancia_bruta": round(float(b["cs10"].mean() - a["cs10"].mean()), 2), "cobertura": round(len(b2) / len(b), 3), "distancia_mesmo_campeao": _media(dc),
                       "distancia_mesmo_campeao_e_mortes": _media(dcm),
                       "campeoes": {c: {"cblol": _media(b2.loc[b2["c"] == c, "cs10"]), "solo": _media(a.loc[a["c"] == c, "cs10"])} for c in top}}
    return saida


def morte_de_quem_perde(jogos: pd.DataFrame, mor: pd.DataFrame, obj: pd.DataFrame) -> dict:
    """Quem perde o objetivo morre mais nesse momento (±30 s) do que no seu ritmo normal (mesmo time, janelas 2 min antes e depois)?"""
    mg = {g: (x["minuto"].to_numpy(), x["time"].to_numpy()) for g, x in mor.groupby("gameid")}
    nada = (np.array([]), np.array([]))
    prim = obj[obj["gameid"].isin(jogos["gameid"]) & obj["time"].isin([100, 200])].sort_values("minuto").groupby(["gameid", "objetivo"]).first()
    saida = {}
    for nome, chave in (("primeira_larva", "vastilarvas"), ("primeiro_dragao", "dragao")):
        L = []
        for g, t, quem in prim.xs(chave, level="objetivo").itertuples():
            m, l = mg.get(g, nada)
            morre = lambda matador, c: float(((l == matador) & (np.abs(m - c) <= 0.5)).any())
            L.append((morre(quem, t), (morre(quem, t - 2) + morre(quem, t + 2)) / 2, morre(300 - quem, t)))
        a = np.array(L)
        saida[nome] = {"quem_perde_morre": _media(a[:, 0]), "ritmo_normal": _media(a[:, 1]), "diferenca": _media(a[:, 0] - a[:, 1]), "quem_pega_morre": _media(a[:, 2])}
    return saida


def visao(d: pd.DataFrame) -> dict:
    """Visão da partida INTEIRA, por minuto de jogo: o Oracle's Elixir não traz o recorte até os 10. `de_25_a_35_min` refaz a conta só com
    partidas de duração parecida, porque a visão por minuto cresce ao longo do jogo."""
    cols = ["sentinelas", "destruidas", "controle", "placar_visao"]

    def medir(x: pd.DataFrame) -> dict:
        x = x.dropna(subset=cols)
        pm = x[cols].div(x["duracao"], axis=0).assign(gameid=x["gameid"], time=x["time"], rota=x["rota"], venceu=x["venceu"])
        t = pm.groupby(["gameid", "time"]).agg({c: "sum" for c in cols} | {"venceu": "first"})
        tot = x.groupby(["gameid", "time"])[cols].sum()
        return {"partidas": int(x["gameid"].nunique()), "duracao": round(float(x.groupby("gameid")["duracao"].first().mean()), 2),
                "time_por_min": {c: _media(t[c]) for c in cols}, "time_total": {c: _media(tot[c]) for c in cols},
                "destruidas_por_colocada_do_outro": round(float(tot["destruidas"].sum() / tot["sentinelas"].sum()), 3),
                "rotas_por_min": {rt: {c: _media(g[c]) for c in cols} for rt, g in pm.groupby("rota")},
                "parte_do_suporte": {c: round(float(x.loc[x["rota"] == "sup", c].sum() / x[c].sum()), 3) for c in cols}}
    return {"todas": medir(d), "de_25_a_35_min": medir(d[d["duracao"].between(25, 35)])}


def objetivos(jogos: pd.DataFrame, mor: pd.DataFrame, obj: pd.DataFrame) -> dict:
    """Quando sai o primeiro de cada objetivo, quem pega e quanta morte há em volta.

    `mortes_janela`: abates de 1 min antes a 30 s depois. `ritmo_vizinho`: abates por minuto na mesma partida, de 3 a 1,5 min
    antes e de 1,5 a 3 min depois; `vezes_o_ritmo` diz se a briga se concentra no objetivo ou se é só o ritmo do jogo. Comparar
    com o mesmo minuto de outras partidas não serve: o objetivo sai quase sempre na mesma hora, e a base já teria a briga dele."""
    n = len(jogos)
    venceu = jogos.set_index("gameid")["azul_venceu"]
    mortes = {g: np.sort(x.to_numpy()) for g, x in mor.groupby("gameid")["minuto"]}
    vazio = np.array([])
    saida = {"partidas": n}
    for nome in ("vastilarvas", "dragao", "arauto", "torre"):
        o = obj[obj["objetivo"].eq(nome) & obj["gameid"].isin(jogos["gameid"])].sort_values("minuto").groupby("gameid").first()
        ate = lambda m: _taxa([1] * int((o["minuto"] <= m).sum()) + [0] * int(n - (o["minuto"] <= m).sum()))
        def conta(a, b):
            return np.array([np.searchsorted(mortes.get(g, vazio), t + b) - np.searchsorted(mortes.get(g, vazio), t + a) for g, t in o["minuto"].items()])
        k = conta(-ANTES, DEPOIS)
        viz = (conta(-3, -1.5) + conta(1.5, 3)) / 3
        larga = conta(-1.5, 1.5) / 3
        lado = o[o["time"].isin([100, 200])]
        ganhou = np.where(lado["time"] == 100, venceu.reindex(lado.index), 1 - venceu.reindex(lado.index))
        rng = np.random.default_rng(7)
        idx = [rng.integers(0, len(k), len(k)) for _ in range(500)]
        am = [k[i].mean() / (ANTES + DEPOIS) / viz[i].mean() for i in idx]
        am2 = [larga[i].mean() / viz[i].mean() for i in idx]
        saida[nome] = {"minuto_mediano": round(float(o["minuto"].median()), 2), "ate_10": ate(10), "ate_15": ate(15), "lado_azul": _taxa(lado["time"] == 100),
                       "quem_pega_vence": _taxa(ganhou), "mortes_janela": _media(k), "sem_abate": _taxa(k == 0), "luta_3_ou_mais": _taxa(k >= 3),
                       "ritmo_vizinho_por_min": round(float(viz.mean()), 3), "ritmo_janela_por_min": round(float(k.mean() / (ANTES + DEPOIS)), 3),
                       "vezes_o_ritmo": _com_margem([k.mean() / (ANTES + DEPOIS) / viz.mean()], np.array(am)[:, None])[0],
                       "vezes_o_ritmo_janela_de_3_min": _com_margem([larga.mean() / viz.mean()], np.array(am2)[:, None])[0]}
    # que parte dos abates até os 15 cai em volta do primeiro dragão ou das primeiras larvas
    prim = obj[obj["objetivo"].isin(["dragao", "vastilarvas"])].sort_values("minuto").groupby(["gameid", "objetivo"])["minuto"].first().unstack()
    m = mor[mor["minuto"] <= 15].merge(prim, left_on="gameid", right_index=True, how="left")
    perto = {c: (m["minuto"] - m[c]).between(-ANTES, DEPOIS) for c in ("dragao", "vastilarvas")}
    saida["parte_dos_abates_ate_15"] = {c: round(float(v.mean()), 3) for c, v in perto.items()} | {"algum": round(float((perto["dragao"] | perto["vastilarvas"]).mean()), 3)}
    saida["abates_por_minuto"] = [round(float(((mor["minuto"] >= i) & (mor["minuto"] < i + 1)).sum() / n), 3) for i in range(18)]
    saida["janela_30s"] = janela_30s(jogos, mor, obj)
    saida["morte_que_abre"] = morte_que_abre(jogos, mor, obj)
    # as larvas nascem aos 8:00: abates do minuto 8 contra a média dos minutos 7 e 9, com intervalo por reamostragem de partidas
    h = np.array([np.histogram(mortes.get(g, vazio), bins=[7, 8, 9, 10 - 1e-9])[0] for g in jogos["gameid"]])
    razao = lambda x: x[:, 1].sum() / (x[:, [0, 2]].sum() / 2)
    rng = np.random.default_rng(1)
    faixa = np.percentile([razao(h[rng.integers(0, n, n)]) for _ in range(1000)], [2.5, 97.5])
    saida["pico_no_minuto_8"] = {"vezes_os_vizinhos": round(float(razao(h)), 2), "ic95": [round(float(v), 2) for v in faixa],
                                 "com_abate": dict(zip(("min7", "min8", "min9"), (_taxa(h[:, i] > 0) for i in range(3))))}
    if "x" in mor:  # só a solo tem posição: abates dentro ou na entrada do covil
        for c, (x, y) in COVIL.items():
            no = m[perto[c] & (np.hypot(m["x"] - x, m["y"] - y) <= 2500)]
            tem = prim[c].notna().sum()
            saida[c]["abates_no_covil"] = round(len(no) / tem, 3)
            saida[c]["com_abate_no_covil"] = round(no["gameid"].nunique() / tem, 3)
    return saida


def analisar() -> None:
    from .procedencia import gravar_export
    solo, pro, ano = carregar_solo(), carregar_pro(), carregar_pro(todos_patches=True)
    grupos = {"solo": solo, "cblol": pro, "cblol_ano": ano, "desafiante": carregar_pro("CD", True),
              "solo_topo_500pdl": solo[solo["elo_medio"] >= MESTRE + 500]}
    saida = {k: resumo(v) for k, v in grupos.items()}
    for k, d in (("solo", solo), ("cblol_ano", ano)):
        saida[k]["peso_na_vitoria"] = peso_na_vitoria(d)
    saida["cs_explicado_por_mortes"] = cs_explicado(solo, pro)
    saida["cs_explicado_por_mortes_ano"] = cs_explicado(solo, ano)
    saida["valor_do_ouro_aos_10"] = valor_do_ouro(solo, ano)
    todos = pd.read_parquet(JOGADORES)
    fora = todos[~todos["gameid"].isin(solo["gameid"])]
    saida["solo_fora_do_filtro_de_elo"] = {"partidas": int(fora["gameid"].nunique()), "abates10": _media(fora.groupby("gameid")["abates10"].sum()),
                                           "cs10": {rt: _media(g["cs10"]) for rt, g in fora.groupby("rota")}}
    # o mesmo contraste patch a patch: a mistura de patches é diferente nas duas fontes
    saida["por_patch"] = {p: {k: {"partidas": int(g["gameid"].nunique()), "abates10": round(float(g["abates10"].sum() / g["gameid"].nunique()), 2),
                                  "cs10_rotas": round(float(g.loc[g["rota"].isin(["top", "mid", "bot"]), "cs10"].mean()), 2)}
                              for k, d in (("solo", solo), ("cblol", pro)) if len(g := d[d["patch"] == p])} for p in PATCHES}
    m = pd.read_parquet(MORTES)
    m = m[m["gameid"].isin(solo["gameid"]) & (m["minuto"] <= 10)]
    n = solo["gameid"].nunique()
    saida["solo_mortes_ate_10"] = {
        "n": len(m), "por_minuto": {str(i): round(float(((m["minuto"] >= i) & (m["minuto"] < i + 1)).sum() / n), 3) for i in range(10)},
        "sozinho_1x1": _taxa(m["assist"].eq(0) & m["matador"].ne("nenhum")),
        "com_o_cacador": _taxa(m["matador"].eq("jng") | m["selva_assist"]), "vitima": m["vitima"].value_counts(normalize=True).round(3).to_dict()}
    mo, ob = pd.read_parquet(MORTES), pd.read_parquet(OBJETIVOS)
    js = solo[solo["time"] == 100].groupby("gameid").agg(duracao=("duracao", "first"), azul_venceu=("venceu", "first")).reset_index()
    jc, mc, oc = carregar_golgg()
    ativo = solo["gameid"]
    saida["objetivos"] = {"solo": objetivos(js, mo[mo["gameid"].isin(ativo)], ob[ob["gameid"].isin(ativo)]), "cblol": objetivos(jc, mc, oc)}
    saida["objetivos"]["conferencia"] = {"abates_ate_10_golgg": round(float((mc["minuto"] <= 10).sum() / len(jc)), 3),
                                         "abates_ate_10_oracle": saida["cblol"]["min10"]["abates_partida"]["media"]}
    saida["objetivos"]["solo"]["troca"] = troca(js, mo[mo["gameid"].isin(ativo)], ob[ob["gameid"].isin(ativo)], pd.read_parquet(POSICOES))
    saida["objetivos"]["cblol"]["troca"] = troca(jc, mc, oc)
    ms, mg = pd.read_parquet(MINUTOS), minutos_golgg()
    saida["objetivos"]["solo"]["lado_oposto"] = lado_oposto(mo, ob, ms[ms["gameid"].isin(ativo)])
    saida["objetivos"]["cblol"]["lado_oposto"] = lado_oposto(mc, oc, mg)
    sm, so, sn = mo[mo["gameid"].isin(ativo)], ob[ob["gameid"].isin(ativo)], ms[ms["gameid"].isin(ativo)]
    for k, (jj, mm, oo, nn) in {"solo": (js, sm, so, sn), "cblol": (jc, mc, oc, mg)}.items():
        saida["objetivos"][k]["morte_de_quem_perde"] = morte_de_quem_perde(jj, mm, oo)
        saida[k]["curva_cs"] = curva_cs(mm, nn)
        saida[k]["custo_da_morte"] = custo_da_morte(mm, nn)
    saida["visao"] = {"solo": visao(solo), "cblol": visao(pro)}
    saida["mesmo_campeao"] = mesmo_campeao(solo, pro)
    for k, d in (("solo", ms[ms["gameid"].isin(ativo)]), ("cblol", mg)):  # confere com o Oracle's Elixir e com a timeline no minuto 10
        d = d[d["serie"].map(len) > 10]
        d = d.assign(v=d["serie"].map(lambda v: v[10]))
        saida["objetivos"]["conferencia"][f"minuto_10_{k}"] = {m: {rt: round(float(v), 1) for rt, v in g.groupby("rota")["v"].mean().items()} for m, g in d.groupby("medida")}
    print(gravar_export("dez_minutos.json", saida, extra={"patches": "16.13 a 16.20", "liga": "CBLOL"}, indent=1))


if __name__ == "__main__":
    {"extrair": extrair, "coletar": coletar_golgg, "coletar_minutos": coletar_minutos, "analisar": analisar}[sys.argv[1]]()
