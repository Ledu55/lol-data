"""O Chovy amarela no Mundial? Diferença aos 15 do Chovy contra o mid rival na LCK, nos playoffs, no MSI e no Mundial.

Vira reports/chovy.md e EXPORT_DIR/chovy_mundial_data.json. Fonte: Oracle's Elixir (data/oe/<ano>.csv), 2018 a 2026.
Mundial é só o Main Event (corte por data de `lolflex.worlds.INICIO_MAIN`). Jogos `partial` ficam de fora.
A régua é golddiffat15 da linha do mid (ouro contra o mid rival aos 15); farm e XP vão junto, como apoio.
Rode com: python -m lolflex.chovy
"""
import json

import pandas as pd

from .config import DATA_DIR, REPORTS_DIR
from .worlds import INICIO_MAIN

OE_DIR = DATA_DIR / "oe"
ANOS = range(2018, 2027)
JOGADOR = "chovy"
MIN_JOGOS_LIGA = 20


# Fatos de carreira que o Oracle's Elixir não fecha, conferidos em 21/12/2026.
FATOS = {
    "titulos_lck": {"n": 6, "quais": ["2022 Summer", "2023 Spring", "2023 Summer", "2024 Spring", "2025", "2026"],
                    "fonte": "gol.gg player-history 1629; sheepesports.com/articles/lol-gen-g-are-the-2025-lck-champions; "
                             "sheepesports.com/articles/gen-g-are-the-2026-lck-champions"},
    "msi": {"anos": [2024, 2025], "fonte": "invenglobal.com/articles/18832 (2024, 3-1 na BLG); OE 2025 (final contra a T1)"},
    "mundial": {"disputados": 8, "titulos": 0, "semifinais": [2022, 2024, 2025], "final": 2026,
                "final_2026": "BLG 3-1 Gen.G", "fonte": "en.wikipedia.org/wiki/2026_League_of_Legends_World_Championship_final"},
    "zeka_campeao_2022": {"fonte": "DRX campeã do Mundial 2022, eliminou a Gen.G na semifinal (OE 2022)"},
}
GOLGG_JOGO5_2023 = 53604  # Gen.G x BLG, quartas do Mundial 2023, jogo 5


def _jogo_decisivo() -> dict | None:
    caminho = DATA_DIR / "golgg" / f"{GOLGG_JOGO5_2023}.json"
    if not caminho.exists():
        return None
    d = json.loads(caminho.read_text(encoding="utf8"))
    ev = d["events"]
    luta = [e for e in ev if 22 * 60 <= e["t"] <= 23 * 60 + 45 and e["action"] == "kill"]
    blg = "blue"
    return {"golgg_id": GOLGG_JOGO5_2023, "duracao_s": d["length"],
            "luta_22_23": {"mortos_gen": sum(e["side"] == blg for e in luta), "mortos_blg": sum(e["side"] != blg for e in luta),
                           "chovy_morreu": any(e["target"] == "Chovy" for e in luta)},
            "baroes_blg_min": [e["t"] // 60 for e in ev if e["action"] == "nashor" and e["side"] == blg]}


def _carregar() -> pd.DataFrame:
    partes = []
    for ano in ANOS:
        df = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False)
        df = df[df["league"].isin(["LCK", "WLDs", "MSI"]) & (df["datacompleteness"] == "complete")].copy()
        df = df[(df["league"] != "WLDs") | (df["date"] >= INICIO_MAIN[ano])]
        df["ano"] = ano
        partes.append(df)
    df = pd.concat(partes, ignore_index=True)
    df["recorte"] = df["league"].map({"WLDs": "mundial", "MSI": "msi"}).fillna(
        df["playoffs"].map({0: "regular", 1: "playoffs"}))
    return df


def _mids(df: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por mid e jogo, com o time, o adversário, o mid rival e o que o time fez no jogo."""
    times = df[df["position"] == "team"][["gameid", "teamname", "firstbaron", "dragons", "opp_dragons",
                                          "towers", "opp_towers", "gamelength"]]
    abates15 = (df[df["position"] != "team"].groupby(["gameid", "teamname"])["killsat15"].sum()
                .rename("time_abates15").reset_index())
    m = df[df["position"] == "mid"].drop(columns=["firstbaron", "dragons", "opp_dragons", "towers", "opp_towers", "gamelength"])
    m["jogador"] = m["playername"].astype(str)
    m = m.merge(times, on=["gameid", "teamname"], how="left")
    m = m.merge(abates15, on=["gameid", "teamname"], how="left")
    rival = m[["gameid", "teamname", "jogador"]].rename(columns={"teamname": "adversario", "jogador": "rival"})
    m = m.merge(rival, on="gameid")
    m = m[m["adversario"] != m["teamname"]]
    m["kp15"] = (m["killsat15"] + m["assistsat15"]) / m["time_abates15"].where(m["time_abates15"] > 0)
    m["rota_ganha"] = m["golddiffat15"] > 0
    m["kp"] = (m["kills"] + m["assists"]) / m["teamkills"].where(m["teamkills"] > 0)
    tarde = m["teamkills"] - m["time_abates15"]
    m["kp_pos15"] = (m["kills"] + m["assists"] - m["killsat15"] - m["assistsat15"]) / tarde.where(tarde > 0)
    m["mortes_pos15"] = m["deaths"] - m["deathsat15"]
    m["cresce_15_25"] = m["golddiffat25"] - m["golddiffat15"]
    m["vitoria"] = m["result"] == 1
    return m


def _resumo(g: pd.DataFrame) -> dict:
    return {
        "jogos": int(len(g)),
        "gd15": round(float(g["golddiffat15"].mean()), 0),
        "gd15_mediana": round(float(g["golddiffat15"].median()), 0),
        "csd15": round(float(g["csdiffat15"].mean()), 1),
        "xpd15": round(float(g["xpdiffat15"].mean()), 0),
        "rota_ganha_pct": round(100 * float(g["rota_ganha"].mean()), 1),
        "rota_perdida": int((~g["rota_ganha"]).sum()),
        "vitorias_pct": round(100 * float(g["vitoria"].mean()), 1),
        "cspm": round(float(g["cspm"].mean()), 2),
        "mortes": round(float(g["deaths"].mean()), 2),
        "kp15": round(100 * float(g["kp15"].mean()), 1),
    }


def _casos(g: pd.DataFrame) -> dict:
    ganha, perdida = g[g["rota_ganha"]], g[~g["rota_ganha"]]
    der = ganha[~ganha["vitoria"]]
    return {
        "rota_ganha": int(len(ganha)),
        "vitoria_com_rota_ganha_pct": round(100 * float(ganha["vitoria"].mean()), 1) if len(ganha) else None,
        "rota_ganha_derrota": int(len(der)),
        "rota_ganha_derrota_pct_do_total": round(100 * len(der) / len(g), 1) if len(g) else None,
        "rota_perdida": int(len(perdida)),
        "rota_perdida_vitoria": int(perdida["vitoria"].sum()),
        "derrotas_rota_ganha_barao_rival_pct": round(100 * float((der["firstbaron"] == 0).mean()), 1) if len(der) else None,
        "derrotas_rota_ganha_dragoes": [round(float(der["dragons"].mean()), 1), round(float(der["opp_dragons"].mean()), 1)]
        if len(der) else None,
    }


DEPOIS = {"kp": 100, "kp_pos15": 100, "damageshare": 100, "dpm": 1, "earnedgoldshare": 100, "mortes_pos15": 1,
          "cresce_15_25": 1, "vspm": 1}


def _depois(g: pd.DataFrame) -> dict:
    """O que ele faz depois da rota: participação, dano, ouro, mortes depois dos 15 e se a vantagem cresce até os 25."""
    out = {k: round(f * float(g[k].mean()), 1) for k, f in DEPOIS.items()}
    out["jogos"] = int(len(g))
    out["jogos_com_25"] = int(g["golddiffat25"].notna().sum())
    ganha = g[g["rota_ganha"]]
    out["cresce_15_25_com_rota_ganha"] = round(float(ganha["cresce_15_25"].mean()), 0)
    out["damageshare_com_rota_ganha"] = round(100 * float(ganha["damageshare"].mean()), 1)
    return out


def _series(c: pd.DataFrame) -> list[dict]:
    """Séries do Chovy no Mundial, na ordem; cada uma começa no jogo 1 contra um adversário."""
    c = c.sort_values(["date", "game"])
    series, atual = [], None
    for _, r in c.iterrows():
        if atual is None or r["game"] == 1 or r["adversario"] != atual["adversario"] or r["ano"] != atual["ano"]:
            atual = {"ano": int(r["ano"]), "adversario": r["adversario"], "jogos": []}
            series.append(atual)
        atual["jogos"].append({"data": str(r["date"])[:10], "jogo": int(r["game"]), "rival": r["rival"],
                               "gd15": float(r["golddiffat15"]), "vitoria": bool(r["vitoria"]),
                               "minutos": round(float(r["gamelength"]) / 60, 1), "campeao": r["champion"],
                               "campeao_rival": None, "gameid": r["gameid"]})
    for s in series:
        s["placar"] = [sum(j["vitoria"] for j in s["jogos"]), sum(not j["vitoria"] for j in s["jogos"])]
        s["gd15"] = round(sum(j["gd15"] for j in s["jogos"]) / len(s["jogos"]), 0)
    return series


def analisar() -> dict:
    df = _carregar()
    m = _mids(df)
    m = m.dropna(subset=["golddiffat15"])
    chovy = m[m["jogador"].str.lower() == JOGADOR]
    lck = m[m["teamname"].isin(df[df["league"] == "LCK"]["teamname"].unique())]
    out: dict = {"fonte": "Oracle's Elixir 2018-2026; Mundial = Main Event; sem jogos partial",
                 "corte_mid_forte_gd15": 200}

    out["fatos"] = FATOS
    out["jogo_decisivo_2023"] = _jogo_decisivo()
    out["chovy"] = {r: _resumo(chovy[chovy["recorte"] == r]) for r in ["regular", "playoffs", "msi", "mundial"]}
    out["chovy_por_ano"] = {f"{a}_{r}": _resumo(g) for (a, r), g in chovy.groupby(["ano", "recorte"])}
    out["times"] = {int(a): sorted(g["teamname"].unique()) for a, g in chovy.groupby("ano")}

    # Ranking na temporada regular da LCK: todos os mids do período, e por ano.
    reg = m[(m["recorte"] == "regular")]
    tab = reg.groupby("jogador").agg(jogos=("golddiffat15", "size"), gd15=("golddiffat15", "mean"),
                                     rota_ganha=("rota_ganha", "mean"))
    tab = tab[tab["jogos"] >= 100].sort_values("gd15", ascending=False)
    out["ranking_regular_carreira"] = [{"jogador": j, "jogos": int(r.jogos), "gd15": round(r.gd15, 0),
                                        "rota_ganha_pct": round(100 * r.rota_ganha, 1)} for j, r in tab.head(10).iterrows()]
    tab2 = tab.sort_values("rota_ganha", ascending=False)
    out["posicao_rota_ganha_carreira"] = int(list(tab2.index.str.lower()).index(JOGADOR) + 1)
    out["posicao_gd15_carreira"] = int(list(tab.index.str.lower()).index(JOGADOR) + 1)
    out["mids_com_100_jogos"] = int(len(tab))
    por_ano = {}
    for a, g in reg.groupby("ano"):
        t = g.groupby("jogador").agg(jogos=("golddiffat15", "size"), gd15=("golddiffat15", "mean"))
        t = t[t["jogos"] >= MIN_JOGOS_LIGA].sort_values("gd15", ascending=False)
        nomes = list(t.index.str.lower())
        por_ano[int(a)] = {"posicao": nomes.index(JOGADOR) + 1 if JOGADOR in nomes else None, "mids": len(t),
                           "primeiro": t.index[0], "gd15_primeiro": round(float(t.iloc[0]["gd15"]), 0),
                           "segundo": t.index[1], "gd15_segundo": round(float(t.iloc[1]["gd15"]), 0)}
    out["ranking_regular_por_ano"] = por_ano
    out["media_mids_lck_regular"] = {"cspm": round(float(reg["cspm"].mean()), 2),
                                     "mortes": round(float(reg["deaths"].mean()), 2)}

    # Pareado: o mesmo mid da LCK, mesmo ano, da temporada regular para os playoffs e para o Mundial.
    def pares(destino: str) -> pd.DataFrame:
        a = lck[lck["recorte"] == "regular"].groupby(["jogador", "ano"])["golddiffat15"].agg(["mean", "size"])
        b = lck[lck["recorte"] == destino].groupby(["jogador", "ano"])["golddiffat15"].agg(["mean", "size"])
        a.columns = [f"{c}_liga" for c in a.columns]
        b.columns = [f"{c}_dest" for c in b.columns]
        j = a.join(b, how="inner")
        j = j[(j["size_liga"] >= MIN_JOGOS_LIGA) & (j["size_dest"] >= 3)]
        j["queda"] = j["mean_dest"] - j["mean_liga"]
        return j.reset_index()

    for destino in ["playoffs", "mundial"]:
        p = pares(destino)
        eh = p["jogador"].str.lower() == JOGADOR
        outros = p[~eh]
        pond = (outros["queda"] * outros["size_dest"]).sum() / outros["size_dest"].sum()
        out[f"pareado_{destino}"] = {
            "pares_outros": int(len(outros)),
            "queda_media_outros": round(float(outros["queda"].mean()), 0),
            "queda_ponderada_outros": round(float(pond), 0),
            "queda_mediana_outros": round(float(outros["queda"].median()), 0),
            "chovy_por_ano": {int(r.ano): {"liga": round(r.mean_liga, 0), "destino": round(r.mean_dest, 0),
                                           "queda": round(r.queda, 0), "jogos": int(r.size_dest)}
                              for r in p[eh].itertuples()},
            "chovy_queda_media_anos": round(float(p[eh]["queda"].mean()), 0),
            "fortes_casos": [{"jogador": r.jogador, "ano": int(r.ano), "liga": round(r.mean_liga, 0), "destino": round(r.mean_dest, 0),
                              "queda": round(r.queda, 0), "jogos": int(r.size_dest)} for r in outros[outros["mean_liga"] >= 200].itertuples()],
            "fortes_liga_200": {"pares": int((outros["mean_liga"] >= 200).sum()),
                                "queda_media": round(float(outros[outros["mean_liga"] >= 200]["queda"].mean()), 0),
                                "nomes": sorted(f"{r.jogador} {r.ano}" for r in outros[outros["mean_liga"] >= 200].itertuples())},
            "percentil_chovy": round(100 * float((p["queda"] < p[eh]["queda"].mean()).mean()), 0),
        }

    # Quatro casos, com a base dos outros mids da LCK no mesmo recorte.
    out["casos"] = {r: _casos(chovy[chovy["recorte"] == r]) for r in ["regular", "playoffs", "mundial"]}
    outros_lck = lck[lck["jogador"].str.lower() != JOGADOR]
    out["casos_outros_mids_lck"] = {r: _casos(outros_lck[outros_lck["recorte"] == r]) for r in ["regular", "mundial"]}
    out["outros_mids_lck"] = {r: _resumo(outros_lck[outros_lck["recorte"] == r]) for r in ["regular", "playoffs", "mundial"]}

    # Elite: mid de um time que chegou à semifinal do Mundial daquele ano (o mesmo critério na LCK e no Mundial).
    mund = m[m["recorte"] == "mundial"]
    semis = {}
    for a, g in mund.groupby("ano"):
        jogos = g.groupby("gameid").agg(data=("date", "max"), times=("teamname", lambda t: tuple(sorted(set(t)))))
        ult = jogos.groupby("times")["data"].max().sort_values()
        semis[int(a)] = sorted({t for par in ult.index[-3:] for t in par})
    elite = {(int(a), r) for a, g in mund.groupby("ano") for r in g[g["teamname"].isin(semis[int(a)])]["jogador"]}
    chovy = chovy.assign(rival_elite=[(int(a), r) in elite for a, r in zip(chovy["ano"], chovy["rival"])])
    out["elite_times_semis"] = semis
    out["elite"] = {f"{rec}_{'elite' if e else 'resto'}": _resumo(g)
                    for (rec, e), g in chovy[chovy["recorte"].isin(["regular", "playoffs", "mundial"])]
                    .groupby(["recorte", "rival_elite"])}

    # Séries do Mundial, rivais nas eliminações e a pior série.
    cm = chovy[chovy["recorte"] == "mundial"]
    series = _series(cm)
    out["series_mundial"] = series
    elim = [max((s for s in series if s["ano"] == a), key=lambda s: s["jogos"][-1]["data"]) for a in sorted({s["ano"] for s in series})]
    out["eliminacoes"] = [{"ano": s["ano"], "adversario": s["adversario"], "rival": s["jogos"][0]["rival"],
                           "placar": s["placar"], "gd15": s["gd15"]} for s in elim]
    mata = [s for s in series if len(s["jogos"]) > 1]
    rivais = pd.Series([j["rival"] for s in mata for j in s["jogos"]]).value_counts()
    out["rivais_md5_mundial"] = rivais.to_dict()
    pior = min(mata, key=lambda s: s["gd15"])
    sem = cm[~cm["gameid"].isin([j["gameid"] for j in pior["jogos"]])]
    out["sem_pior_serie"] = {"serie": {k: pior[k] for k in ["ano", "adversario", "placar", "gd15"]},
                             "gd15": round(float(sem["golddiffat15"].mean()), 0), "jogos": int(len(sem))}
    contra = {}
    for r, g in chovy[chovy["recorte"].isin(["regular", "playoffs", "msi", "mundial"])].groupby("rival"):
        if len(g) >= 15:
            contra[r] = {"jogos": int(len(g)), "gd15": round(float(g["golddiffat15"].mean()), 0),
                         "vitorias_pct": round(100 * float(g["vitoria"].mean()), 1),
                         "mundial": _resumo(g[g["recorte"] == "mundial"]) if (g["recorte"] == "mundial").any() else None}
    out["contra_rivais_frequentes"] = contra

    # Depois da rota: Chovy, outros mids da LCK, e a variação pareada da liga para o Mundial.
    rec = ["regular", "playoffs", "msi", "mundial"]
    out["depois_chovy"] = {r: _depois(chovy[chovy["recorte"] == r]) for r in rec}
    out["depois_outros_lck"] = {r: _depois(outros_lck[outros_lck["recorte"] == r]) for r in ["regular", "playoffs", "mundial"]}
    out["depois_chovy_mundial_elite"] = {("elite" if e else "resto"): _depois(g)
                                         for e, g in chovy[chovy["recorte"] == "mundial"].groupby("rival_elite")}
    ag = lck[lck["recorte"].isin(["regular", "mundial"])].groupby(["jogador", "ano", "recorte"])
    med = ag[list(DEPOIS) + ["golddiffat15"]].mean()
    n = ag.size().unstack("recorte")
    w = med.unstack("recorte")
    w = w[(n["regular"] >= MIN_JOGOS_LIGA) & (n["mundial"] >= 3)]
    var = pd.DataFrame({k: w[(k, "mundial")] - w[(k, "regular")] for k in DEPOIS})
    var["liga_gd15"] = w[("golddiffat15", "regular")]
    var = var.reset_index()
    eh = var["jogador"].str.lower() == JOGADOR
    def _media(x):
        return {k: round(DEPOIS[k] * float(x[k].mean()), 1) for k in DEPOIS} | {"casos": int(len(x))}
    out["depois_pareado"] = {"chovy": _media(var[eh]), "outros": _media(var[~eh]),
                             "fortes_liga_200": _media(var[~eh & (var["liga_gd15"] >= 200)]),
                             "chovy_por_ano": {int(r.ano): {k: round(DEPOIS[k] * getattr(r, k), 1) for k in DEPOIS}
                                               for r in var[eh].itertuples()}}

    # Pool: campeões de conforto = jogados 3+ vezes na temporada regular da LCK do mesmo ano.
    pool = {}
    for a, g in chovy.groupby("ano"):
        liga = g[g["recorte"] == "regular"]["champion"].value_counts()
        conforto = set(liga[liga >= 3].index)
        for r in ["playoffs", "mundial"]:
            x = g[g["recorte"] == r]
            if len(x):
                pool.setdefault(r, []).append(x.assign(conforto=x["champion"].isin(conforto)))
        pool.setdefault("regular", []).append(g[g["recorte"] == "regular"].assign(conforto=g["champion"].isin(conforto)))
    out["pool"] = {}
    for r, partes in pool.items():
        x = pd.concat(partes)
        out["pool"][r] = {"jogos": int(len(x)), "conforto_pct": round(100 * float(x["conforto"].mean()), 1),
                          "campeoes_por_jogo": round(x.groupby("ano")["champion"].nunique().sum() / len(x), 2),
                          "conforto": _resumo(x[x["conforto"]]) if x["conforto"].any() else None,
                          "fora": _resumo(x[~x["conforto"]]) if (~x["conforto"]).any() else None}
    out["pool_mundial_campeoes"] = chovy[chovy["recorte"] == "mundial"]["champion"].value_counts().head(12).to_dict()
    out["pool_liga_campeoes"] = chovy[chovy["recorte"] == "regular"]["champion"].value_counts().head(12).to_dict()

    # Comparativos com todos os mids da LCK no Mundial (um por jogador, 2019-2026), para os gráficos com a média.
    mund_lck = lck[lck["recorte"] == "mundial"]
    por_mid = mund_lck.groupby("jogador").agg(jogos=("golddiffat15", "size"), gd15=("golddiffat15", "mean"),
                                             rota_ganha=("rota_ganha", "mean"))
    por_mid = por_mid[por_mid["jogos"] >= 15].sort_values("gd15", ascending=False)
    out["mundial_por_mid_lck"] = {"min_jogos": 15, "media_todos": round(float(mund_lck["golddiffat15"].mean()), 0),
                                  "mids": [{"jogador": j, "jogos": int(r.jogos), "gd15": round(r.gd15, 0),
                                            "rota_ganha_pct": round(100 * r.rota_ganha, 1)} for j, r in por_mid.iterrows()]}
    rg = mund_lck[mund_lck["rota_ganha"]].groupby("jogador").agg(jogos=("vitoria", "size"), vitorias=("vitoria", "mean"))
    rg = rg[rg["jogos"] >= 10].sort_values("vitorias", ascending=False)
    out["mundial_rota_ganha_por_mid_lck"] = {"min_jogos": 10,
                                             "media_todos": round(100 * float(mund_lck[mund_lck["rota_ganha"]]["vitoria"].mean()), 1),
                                             "mids": [{"jogador": j, "jogos": int(r.jogos), "vitorias_pct": round(100 * r.vitorias, 1)}
                                                      for j, r in rg.iterrows()]}

    # Pool campeão a campeão: no Mundial e na temporada regular, os de conforto (3+ jogos na liga no ano) e os outros.
    detalhe = {}
    for r in ["regular", "mundial"]:
        x = pd.concat(pool[r])
        detalhe[r] = {"conforto": x[x["conforto"]]["champion"].value_counts().to_dict(),
                      "fora": x[~x["conforto"]]["champion"].value_counts().to_dict()}
    out["pool_detalhe"] = detalhe

    # Farm × lutas: a tese de que o Chovy farma em vez de lutar. Mids da LCK com 100+ jogos de temporada regular.
    fx = reg.groupby("jogador").agg(jogos=("cspm", "size"), cspm=("cspm", "mean"), kp=("kp", "mean"), kp_pos15=("kp_pos15", "mean"),
                                    dano=("damageshare", "mean"), ouro=("earnedgoldshare", "mean"))
    fx = fx[fx["jogos"] >= 100]
    def _pos(col: str) -> int:
        return int(list(fx.sort_values(col, ascending=False).index.str.lower()).index(JOGADOR) + 1)
    out["farm_x_lutas"] = {
        "mids": [{"jogador": j, "jogos": int(r.jogos), "cspm": round(r.cspm, 2), "kp": round(100 * r.kp, 1),
                  "kp_pos15": round(100 * r.kp_pos15, 1), "dano": round(100 * r.dano, 1), "ouro": round(100 * r.ouro, 1)}
                 for j, r in fx.sort_values("cspm", ascending=False).iterrows()],
        "n": int(len(fx)),
        "posicao_chovy": {c: _pos(c) for c in ["cspm", "kp", "kp_pos15", "dano", "ouro"]},
        "media": {"cspm": round(float(fx["cspm"].mean()), 2), "kp": round(100 * float(fx["kp"].mean()), 1),
                  "kp_pos15": round(100 * float(fx["kp_pos15"].mean()), 1)},
    }

    # Peso da série: quanto da rota ganha vira derrota, do jogo que vale menos ao que vale mais. Eliminação = a última série
    # de cada time da LCK no Mundial do ano (o campeão fica de fora).
    def _eliminacao(g: pd.DataFrame) -> pd.Series:
        flag = pd.Series(False, index=g.index)
        for (ano, time), x in g.groupby(["ano", "teamname"]):
            x = x.sort_values(["date", "game"])
            adv = x["adversario"].iloc[-1]
            fim = x.index[-1]
            bloco = []
            for i in reversed(x.index):
                if x.at[i, "adversario"] != adv:
                    break
                bloco.append(i)
                if x.at[i, "game"] == 1:
                    break
            if not bool(x.at[fim, "vitoria"]):
                flag.loc[bloco] = True
        return flag
    mund_todos = lck[lck["recorte"] == "mundial"].copy()
    mund_todos["elim"] = _eliminacao(mund_todos)
    def _taxa(g: pd.DataFrame) -> dict:
        ganha = g[g["rota_ganha"]]
        return {"rota_ganha": int(len(ganha)), "derrotas": int((~ganha["vitoria"]).sum()),
                "pct": round(100 * float((~ganha["vitoria"]).mean()), 1) if len(ganha) else None}
    etapas = [("Temporada regular", lambda d: d[d["recorte"] == "regular"]),
              ("Playoffs da LCK", lambda d: d[d["recorte"] == "playoffs"]),
              ("MSI", lambda d: d[d["recorte"] == "msi"]),
              ("Mundial, fora da eliminação", lambda d: d.loc[d.index.intersection(mund_todos.index[~mund_todos["elim"]])]),
              ("Série que eliminou", lambda d: d.loc[d.index.intersection(mund_todos.index[mund_todos["elim"]])])]
    out["peso_da_serie"] = [{"etapa": nome, "nivel": k + 1, "chovy": _taxa(f(chovy)), "outros_mids_lck": _taxa(f(outros_lck))}
                            for k, (nome, f) in enumerate(etapas)]

    # Finais da LCK: o time do Chovy na última série de playoffs de cada split.
    po = df[(df["league"] == "LCK") & (df["playoffs"] == 1) & (df["position"] == "team")]
    finais = []
    for (a, sp), g in po.groupby(["ano", "split"]):
        ult = g[g["date"].str[:10] >= g["date"].max()[:10]]
        ids = g.sort_values("date")["gameid"].unique()
        fim = g[g["gameid"].isin(ids[-5:])]
        par = fim.groupby("gameid")["teamname"].apply(lambda t: tuple(sorted(t))).iloc[-1]
        fim = fim[fim.groupby("gameid")["teamname"].transform(lambda t: tuple(sorted(t)) == par)]
        vence = fim[fim["result"] == 1]["teamname"].value_counts()
        finais.append({"ano": int(a), "split": sp, "final": list(par), "campeao": vence.index[0],
                       "chovy": bool(set(par) & set(chovy[chovy["ano"] == a]["teamname"]))})
    out["finais_lck"] = finais

    # MSI: as séries finais, para os títulos.
    msi = chovy[chovy["recorte"] == "msi"].sort_values("date")
    out["msi_ultima_serie"] = {int(a): {"adversario": g.iloc[-1]["adversario"], "data": str(g.iloc[-1]["date"])[:10],
                                        "ultimo_jogo_vitoria": bool(g.iloc[-1]["vitoria"])} for a, g in msi.groupby("ano")}
    return out


def _relatorio(d: dict) -> str:
    c = d["chovy"]
    linhas = ["# O Chovy amarela no Mundial?", "", f"Fonte: {d['fonte']}.", "", "## Diferença de ouro aos 15 contra o mid rival", "",
              "| Recorte | Jogos | GD@15 | Rota ganha | Vitórias | KP até 15 |", "|---|---:|---:|---:|---:|---:|"]
    for r, v in c.items():
        linhas.append(f"| {r} | {v['jogos']} | {v['gd15']:+.0f} | {v['rota_ganha_pct']}% | {v['vitorias_pct']}% | {v['kp15']}% |")
    linhas += ["", "Outros mids da LCK:", ""]
    for r, v in d["outros_mids_lck"].items():
        linhas.append(f"- {r}: {v['jogos']} jogos, GD@15 {v['gd15']:+.0f}, rota ganha {v['rota_ganha_pct']}%")
    for k in ["pareado_playoffs", "pareado_mundial"]:
        p = d[k]
        linhas += ["", f"## {k}", "", f"Outros ({p['pares_outros']} pares): queda média {p['queda_media_outros']:+.0f}, "
                   f"ponderada {p['queda_ponderada_outros']:+.0f}, mediana {p['queda_mediana_outros']:+.0f}. "
                   f"Chovy, média dos anos: {p['chovy_queda_media_anos']:+.0f}.", ""]
        linhas += [f"- {a}: liga {v['liga']:+.0f}, destino {v['destino']:+.0f} ({v['jogos']} jogos), queda {v['queda']:+.0f}"
                   for a, v in p["chovy_por_ano"].items()]
    linhas += ["", "## Quatro casos", "", "```", json.dumps({"chovy": d["casos"], "outros": d["casos_outros_mids_lck"]},
                                                           indent=1, ensure_ascii=False), "```",
               "", "## Elite (mid de semifinalista do Mundial do ano)", "", "```",
               json.dumps(d["elite"], indent=1, ensure_ascii=False), "```",
               "", "## Eliminações", ""]
    linhas += [f"- {e['ano']}: {e['adversario']} ({e['rival']}), {e['placar'][0]}-{e['placar'][1]}, GD@15 {e['gd15']:+.0f}"
               for e in d["eliminacoes"]]
    linhas += ["", f"Sem a pior série ({d['sem_pior_serie']['serie']}): GD@15 {d['sem_pior_serie']['gd15']:+.0f}", ""]
    return "\n".join(linhas)


def _limpo(v):
    if isinstance(v, dict):
        return {str(k): _limpo(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_limpo(x) for x in v]
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and v != v:
        return None
    return v


def main() -> None:
    from .procedencia import gravar_export

    d = _limpo(analisar())
    (REPORTS_DIR / "chovy.md").write_text(_relatorio(d), encoding="utf8")
    gravar_export("chovy_mundial_data.json", d, extra={"janela": "Oracle's Elixir 2018-2026"}, indent=1, allow_nan=False)
    print(_relatorio(d))


if __name__ == "__main__":
    main()


def grafico_peso_da_serie() -> None:
    """Só para conferência (não entra no vídeo): rota ganha que vira derrota, por peso da série. reports/chovy_peso_da_serie.png."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from .config import EXPORT_DIR
    d = json.loads((EXPORT_DIR / "chovy_mundial_data.json").read_text(encoding="utf8"))["peso_da_serie"]
    x = [e["nivel"] for e in d]
    fig, ax = plt.subplots(figsize=(11, 6), dpi=130)
    for chave, nome, cor in [("chovy", "Chovy", "#f5a623"), ("outros_mids_lck", "Outros mids da LCK", "#8fb3c9")]:
        y = [e[chave]["pct"] for e in d]
        ax.plot(x, y, "-o", color=cor, lw=2.5, ms=8, label=nome)
        for xi, yi, e in zip(x, y, d):
            ax.annotate(f"{yi:.0f}%\n({e[chave]['derrotas']}/{e[chave]['rota_ganha']})", (xi, yi), textcoords="offset points",
                        xytext=(0, 10 if chave == "chovy" else -30), ha="center", fontsize=9, color=cor)
    ax.set_xticks(x, [e["etapa"] for e in d], fontsize=9)
    ax.set_ylabel("% dos jogos de rota ganha (ouro aos 15 > 0) que viraram derrota")
    ax.set_title("Quanto mais a série vale, mais a rota ganha vira derrota? (2018-2026, Oracle's Elixir)")
    ax.set_ylim(0, 75)
    ax.grid(alpha=.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(REPORTS_DIR / "chovy_peso_da_serie.png")
    print(REPORTS_DIR / "chovy_peso_da_serie.png")
