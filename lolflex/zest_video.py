"""Números do vídeo "O melhor top que o CBLOL já viu foi embora": vira EXPORT_DIR/zest_data.json.

Junta as análises de reports/zest.md, zest_nota_rota.md, nota_pro2026.md, feisty.md e worlds2026.md, mais o que o
roteiro pediu: campeões do Zest, jogos-destaque para cortes do VOD oficial do CBLOL, torneio de promoção, Ackerman e os
substitutos noticiados (FIESTA, Howling). Rode no WSL: wsl.sh -m lolflex.zest_video
"""
import numpy as np
import pandas as pd

from .feisty import FEISTY
from .nota_pro import carregar as carregar_ano, notas
from .procedencia import gravar_export
from .worlds import INICIO_MAIN
from .zest import (LIGA_BR, ZEST, campanhas, carreira, com_z, carregar, mundial_br, mundial_tops_br, reamostragem,
                   series_los, sistema, tops_br)
from .zest_rota import _agrega, _encolhe, historico

ACKERMAN = None  # achado pelo nome em 2026
FIESTA = "oe:player:5ee64eb3feb02e60832a2265db54f71"
HOWLING = "oe:player:4f6302984cea43e6384d488973fe1d2"


def _r(x, n=3):
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), n)
    if isinstance(x, (np.integer,)):
        return int(x)
    return x


def _linhas(df: pd.DataFrame, cols) -> list[dict]:
    return [{c: _r(v) for c, v in zip(cols, linha)} for linha in df[cols].itertuples(index=False)]


def _posto(df, col, alvo_mask, asc=False) -> int:
    v = df.loc[alvo_mask, col].iat[0]
    return int(((df[col] < v) if asc else (df[col] > v)).sum() + 1)


def historia_composta(d, pos, pid) -> dict:
    b = tops_br(d, pos, pid)
    alvo = b["zest"] & (b["ano"] == 2026)
    r = reamostragem(d, b, pos=pos, pid=pid)
    cortes = {}
    for corte in (20, 40, 60):
        o = b[b["jogos"] >= corte]
        a = o["zest"] & (o["ano"] == 2026)
        lider = o.sort_values("composto", ascending=False).iloc[0]
        cortes[str(corte)] = {"posto": _posto(o, "composto", a), "de": len(o),
                              "lider": f"{lider['playername']} {lider['ano']}", "lider_jogos": int(lider["jogos"])}
    metricas = {}
    eu = b[alvo].iloc[0]
    for m in ["gd15", "xpd15", "csd15", "kda", "dpm", "damageshare", "goldshare", "cspm", "kp", "mortes", "dtpm",
              "torres_pm", "vspm"]:
        s = -1 if m == "mortes" else 1
        metricas[m] = {"valor": _r(eu[m]), "z": _r(eu["z_" + m]), "outros_2026": _r(b[(b["ano"] == 2026) & ~b["zest"]][m].mean()),
                       "posto_relativo": int((s * b["z_" + m] > s * eu["z_" + m]).sum() + 1),
                       "posto_bruto": int((s * b[m] > s * eu[m]).sum() + 1)}
    pontos = b.assign(alvo=alvo)[["ano", "playername", "teamname", "jogos", "composto", "dpm", "cspm", "alvo"]]
    return {"n": len(b), "composto": _r(eu["composto"]), "jogos": int(eu["jogos"]), "vitorias": int(eu["vitorias"]),
            "cortes": cortes, "reamostragem": {"primeiro": _r((r == 1).mean()), "p5": int(np.quantile(r, .05)),
                                               "p95": int(np.quantile(r, .95))},
            "metricas": metricas, "pontos": _linhas(pontos, list(pontos.columns)),
            "top10": _linhas(b.sort_values("composto", ascending=False).head(10),
                             ["ano", "playername", "teamname", "jogos", "vitorias", "composto"])}


def nota_rota(p26, pos, pid) -> dict:
    prior = p26["nota_rota"].mean()
    cb = p26[(p26["league"] == "CBLOL") & (p26["position"] == pos)]
    a = _agrega(cb, ["playerid", "playername", "teamname"], prior)
    a = a[a["jogos"] >= 20].sort_values("nota_rota", ascending=False).reset_index(drop=True)
    posto = int(a.index[a["playerid"] == pid][0] + 1)
    v = cb[cb["playerid"] == pid]["nota_rota"].dropna().values
    rng = np.random.default_rng(2026)
    boot = np.array([_encolhe(rng.choice(v, len(v)), prior) for _ in range(5000)])
    outros = a[a["playerid"] != pid]["nota_rota"].max()
    h = historico(pos, pid)
    hist = {}
    for corte in (20, 40, 60):
        o = h[h["jogos"] >= corte].sort_values("nota_rota", ascending=False).reset_index(drop=True)
        hist[str(corte)] = {"posto": int(o.index[o["zest"] & (o["ano"] == 2026)][0] + 1), "de": len(o),
                            "lider": f"{o.iloc[0]['playername']} {o.iloc[0]['ano']}", "lider_nota": _r(o.iloc[0]["nota_rota"])}
    return {"nota": _r(a.loc[posto - 1, "nota_rota"]), "posto": posto, "de": len(a),
            "tabela": _linhas(a, ["playername", "teamname", "jogos", "nota_rota"]),
            "primeiro_na_reamostragem": _r((boot > outros).mean()),
            "intervalo": [_r(np.quantile(boot, .025)), _r(np.quantile(boot, .975))], "historia": hist}


def main() -> None:
    d = carregar()
    p26, info = notas(carregar_ano(2026))
    prior_l = p26["nota_rota"].mean()
    out = {}

    # ---- trajetória
    car = carreira(d)
    out["carreira"] = _linhas(car[car["jogos"] >= 10], ["ano", "league", "teamname", "jogos", "vitorias", "n_tops",
                                                       "posto_comp", "posto_ouro", "goldshare", "cspm", "gd15", "dpm"])

    # ---- volume e história (nota composta)
    out["zest"] = historia_composta(d, "top", ZEST)
    out["feisty"] = historia_composta(d, "mid", FEISTY)
    fc = carreira(d, "mid", FEISTY)
    out["feisty"]["carreira"] = _linhas(fc[(fc["jogos"] >= 10) & (fc["n_tops"] >= 5)],
                                        ["ano", "league", "teamname", "jogos", "posto_comp", "n_tops", "composto", "gd15"])

    # ---- sistema
    s = sistema(d)
    out["sistema"] = {"divisao_los": {k: _r(v) for k, v in s["divisao"].loc["LØS"].items()},
                      "divisao_liga": {k: _r(v) for k, v in s["liga"].items()},
                      "dependencia": {k: _r(v) for k, v in s["coefs"].items()},
                      "vence_na_frente": _r(s["vence_na_frente"]), "n_frente": s["n_frente"],
                      "vence_atras": _r(s["vence_atras"]), "n_atras": s["n_atras"],
                      "liga_frente": _r(s["liga_frente"]), "liga_atras": _r(s["liga_atras"])}

    # ---- nota de rota
    out["rota"] = nota_rota(p26, "top", ZEST)
    out["feisty"]["rota"] = nota_rota(p26, "mid", FEISTY)
    z = p26[p26["playerid"] == ZEST]
    rival = p26[["gameid", "position", "side", "playername", "teamname", "gold_diff15"]].copy()
    rival["side"] = rival["side"].map({"Blue": "Red", "Red": "Blue"})
    zz = z.merge(rival.rename(columns={"playername": "rival", "teamname": "time_rival", "gold_diff15": "_g"}),
                 on=["gameid", "position", "side"])
    h2h = zz.groupby(["rival", "time_rival"]).agg(jogos=("win", "size"), vitorias=("win", "sum"),
                                                  ouro15=("gold_diff15", "mean"),
                                                  na_frente=("gold_diff15", lambda x: (x > 0).mean())).reset_index()
    out["rota"]["confrontos"] = _linhas(h2h[h2h["jogos"] >= 4].sort_values("jogos", ascending=False),
                                        ["rival", "time_rival", "jogos", "vitorias", "ouro15", "na_frente"])
    tops_cb = p26[(p26["league"] == "CBLOL") & (p26["position"] == "top")]
    m = tops_cb.groupby("playerid").filter(lambda g: len(g) >= 20).groupby("playerid")[
        ["gold_diff10", "xp_diff10", "cs_diff10", "gold_diff15", "xp_diff15", "cs_diff15", "cs10"]].mean()
    out["rota"]["componentes"] = {c: {"zest": _r(m.loc[ZEST, c]), "outros": _r(m.drop(ZEST)[c].mean()),
                                      "posto": int((m[c] > m.loc[ZEST, c]).sum() + 1), "de": len(m)} for c in m.columns}
    out["rota"]["auc_por_rota"] = {k: _r(v["auc_rota"]) for k, v in info.items()}

    # ---- nota de site (completa)
    tops_t = p26[p26["position"] == "top"]
    out["nota_site"] = {
        "auc_por_rota": {k: _r(v["auc"]) for k, v in info.items()},
        "pesos_top": {k: _r(v) for k, v in info["top"]["pesos"].items()},
        "zest_vitorias": _r(z.loc[z["win"] == 1, "nota"].mean()), "tops_vitorias": _r(tops_t.loc[tops_t["win"] == 1, "nota"].mean()),
        "zest_derrotas": _r(z.loc[z["win"] == 0, "nota"].mean()), "tops_derrotas": _r(tops_t.loc[tops_t["win"] == 0, "nota"].mean()),
    }
    prior_n = p26["nota"].mean()
    for nome, base in (("cblol", tops_cb), ("mundial", tops_t[tops_t["mundial"]])):
        a = base.groupby(["playerid", "playername", "teamname"]).agg(jogos=("nota", "size"), media=("nota", "mean"),
                                                                    vit=("win", "mean")).reset_index()
        a["nota"] = (a["jogos"] * a["media"] + 10 * prior_n) / (a["jogos"] + 10)
        a = a[a["jogos"] >= (40 if nome == "cblol" else 8)].sort_values("nota", ascending=False)
        out["nota_site"][nome] = _linhas(a, ["playername", "teamname", "jogos", "vit", "nota"])

    # ---- mundial
    mb = mundial_br(d)
    out["mundial"] = {"times_br": _linhas(mb, ["ano", "time", "top", "playin", "main_jogos", "main_vitorias"]),
                      "tops_br": _linhas(mundial_tops_br(d), ["ano", "playername", "teamname", "jogos", "composto"])}
    w = d[(d["league"] == "WLDs") & (d["position"] == "top")]
    w = w[w["date"] >= w["ano"].map(INICIO_MAIN)]
    cw = campanhas(w, ["ano", "playerid", "playername", "teamname"])
    cw = cw[cw["jogos"] >= 8]
    out["mundial"]["cspm_tops_hist"] = _linhas(cw.sort_values("cspm", ascending=False).head(5),
                                              ["ano", "playername", "teamname", "jogos", "cspm"])
    zw = z[z["mundial"]]
    lw = _agrega(tops_t[tops_t["mundial"]], ["playerid", "playername"], prior_l)
    lw = lw[lw["jogos"] >= 5]
    out["mundial"]["zest"] = {"jogos": len(zw), "vitorias": int(zw["win"].sum()), "ouro15": _r(zw["gold_diff15"].mean()),
                              "nota_rota": _r(lw.loc[lw["playerid"] == ZEST, "nota_rota"].iat[0]),
                              "posto_rota": _posto(lw, "nota_rota", lw["playerid"] == ZEST), "de_rota": len(lw),
                              "ouro15_cblol": _r(z[z["league"] == "CBLOL"]["gold_diff15"].mean())}
    etapas = {}
    for nome, g in (("EWC", z[z["league"] == "EWC"]), ("Mundial", zw), ("CBLOL", z[z["league"] == "CBLOL"])):
        etapas[nome] = {"jogos": len(g), "ouro15": _r(g["gold_diff15"].mean()),
                        "nota_rota": _r(_encolhe(g["nota_rota"].dropna().values, prior_l))}
    out["mundial"]["etapas"] = etapas

    # ---- campeões
    ano = p26[p26["position"] == "top"]
    camp = z.groupby("champion").agg(jogos=("win", "size"), vitorias=("win", "sum"), ouro15=("gold_diff15", "mean"),
                                     dpm=("dmg_pm", "mean")).reset_index()
    outros = ano[ano["playerid"] != ZEST].groupby("champion").agg(n=("win", "size"), ouro15_outros=("gold_diff15", "mean"),
                                                                  dpm_outros=("dmg_pm", "mean")).reset_index()
    camp = camp.merge(outros, on="champion", how="left").sort_values("jogos", ascending=False)
    out["campeoes"] = _linhas(camp, ["champion", "jogos", "vitorias", "ouro15", "dpm", "n", "ouro15_outros", "dpm_outros"])
    out["campeoes_total"] = int(z["champion"].nunique())

    # ---- senhor Ranged: campeões à distância no CBLOL 2026 (classificação nossa; Gnar, misto, fica de fora)
    distancia = {"Jayce", "Kennen", "Vayne", "Varus", "Aurora", "Twisted Fate", "Tristana", "Quinn", "Teemo", "Kayle",
                 "Smolder", "Ezreal", "Corki", "Akshan", "Heimerdinger", "Cassiopeia", "Ryze", "Vladimir", "Lucian"}
    tc = tops_cb.assign(dist=tops_cb["champion"].isin(distancia))
    porj = tc.groupby(["playerid", "playername", "teamname"]).agg(jogos=("dist", "size"), dist=("dist", "mean")).reset_index()
    porj = porj[porj["jogos"] >= 20].sort_values("dist", ascending=False).reset_index(drop=True)
    zc = tc[tc["playerid"] == ZEST]
    lado = lambda g: {"jogos": len(g), "vitorias": int(g["win"].sum()), "ouro15": _r(g["gold_diff15"].mean()),
                      "dpm": _r(g["dmg_pm"].mean())}
    out["distancia"] = {
        "campeoes": sorted(distancia), "liga_media": _r(tc.loc[tc["playerid"] != ZEST, "dist"].mean()),
        "zest": _r(zc["dist"].mean()), "posto": int(porj.index[porj["playerid"] == ZEST][0] + 1), "de": len(porj),
        "segundo": _linhas(porj[porj["playerid"] != ZEST].head(1), ["playername", "teamname", "jogos", "dist"])[0],
        "longe": lado(zc[zc["dist"]]), "perto": lado(zc[~zc["dist"]]),
        "campeoes_zest": _linhas(zc.groupby("champion").agg(jogos=("win", "size"), vitorias=("win", "sum"))
                                 .reset_index().assign(longe=lambda x: x["champion"].isin(distancia))
                                 .sort_values("jogos", ascending=False), ["champion", "jogos", "vitorias", "longe"]),
    }

    # ---- desconto da liga: ouro aos 15 dos tops brasileiros em casa e fora (Mundial, MSI, Copa do Mundo de Esports)
    t = d[d["position"] == "top"]
    casa = t[t["league"] == t["ano"].map(LIGA_BR)].groupby(["ano", "playerid", "playername"]).agg(
        jogos_casa=("gd15", "size"), casa=("gd15", "mean"))
    fora = t[t["league"].isin(["WLDs", "MSI", "EWC"])].groupby(["ano", "playerid", "playername"]).agg(
        jogos_fora=("gd15", "size"), fora=("gd15", "mean"))
    lf = casa.join(fora, how="inner").query("jogos_casa >= 20 and jogos_fora >= 5").dropna().reset_index()
    lf["queda"] = lf["casa"] - lf["fora"]
    alvo = (lf["playerid"] == ZEST) & (lf["ano"] == 2026)
    eu = lf[alvo].iloc[0]
    l10 = lf[lf["jogos_fora"] >= 10].sort_values("fora", ascending=False).reset_index(drop=True)
    out["liga"] = {
        "n": len(lf), "mediana_fora": _r(lf.loc[~alvo, "fora"].median()), "mediana_queda": _r(lf.loc[~alvo, "queda"].median()),
        "mediana_casa": _r(lf.loc[~alvo, "casa"].median()),
        "positivos_fora": int((lf.loc[~alvo, "fora"] > 0).sum()),
        "zest": {"casa": _r(eu["casa"]), "fora": _r(eu["fora"]), "queda": _r(eu["queda"]), "jogos_fora": int(eu["jogos_fora"])},
        "posto_fora": int((lf["fora"] > eu["fora"]).sum() + 1),
        "posto_fora_10": int(l10.index[(l10["playerid"] == ZEST) & (l10["ano"] == 2026)][0] + 1), "de_10": len(l10),
        "tabela": _linhas(lf.sort_values("fora", ascending=False), ["ano", "playername", "jogos_casa", "casa", "jogos_fora", "fora", "queda"]),
        "tabela_10": _linhas(l10, ["ano", "playername", "jogos_fora", "fora"]),
    }

    # ---- jogos-destaque (só CBLOL: VOD oficial)
    def destaques(pid):
        g = p26[(p26["playerid"] == pid) & (p26["league"] == "CBLOL")].copy()
        adv = p26[["gameid", "side", "teamname"]].drop_duplicates(["gameid", "side"]).copy()
        adv["side"] = adv["side"].map({"Blue": "Red", "Red": "Blue"})
        g = g.merge(adv.rename(columns={"teamname": "adversario"}), on=["gameid", "side"])
        g["dia"] = g["date"].str[:10]
        cols = ["dia", "split", "adversario", "game", "champion", "win", "gold_diff15", "dmg_pm", "kills", "deaths",
                "assists", "url", "gameid"]
        return {"maior_ouro15": _linhas(g.nlargest(5, "gold_diff15"), cols),
                "maior_dano": _linhas(g.nlargest(5, "dmg_pm"), cols)}
    out["destaques"] = {"zest": destaques(ZEST), "feisty": destaques(FEISTY)}

    # ---- promoção (séries de 28/09 a 12/10)
    t = d[(d["ano"] == 2026) & (d["league"] == "CBLOL") & (d["position"] == "top") & (d["split"].isna())]
    los = t[t["teamname"] == "LØS"]
    adv = t[["gameid", "teamname"]].rename(columns={"teamname": "adversario"})
    los = los.merge(adv, on="gameid")
    los = los[los["adversario"] != "LØS"].sort_values("date")
    los["serie"] = ((los["adversario"] != los["adversario"].shift()) |
                    (pd.to_datetime(los["date"]).diff() > pd.Timedelta(hours=12))).cumsum()
    out["promocao"] = [{"dia": g["date"].iat[0][:10], "adversario": g["adversario"].iat[0],
                        "placar": f"{int(g['result'].sum())}-{int(len(g) - g['result'].sum())}"} for _, g in los.groupby("serie")]
    out["mata_mata"] = _linhas(series_los(d), ["split", "dia", "adversario", "vitorias", "jogos"])

    # ---- Ackerman
    sup = p26[(p26["league"] == "CBLOL") & (p26["playername"] == "Ackerman")]
    ack = sup["playerid"].iat[0]
    hs = historia_composta(d, "sup", ack)
    out["ackerman"] = {k: hs[k] for k in ("n", "composto", "jogos", "cortes", "reamostragem", "metricas")}
    out["ackerman"]["rota"] = {k: v for k, v in nota_rota(p26, "sup", ack).items() if k != "tabela"}

    # ---- radares: jogador × média dos pares da mesma rota no CBLOL 2026 (20+ jogos), em desvios
    def radar(pid, pos):
        # Suporte não farma: os eixos de CS viram visão (por minuto no jogo inteiro e contra o suporte rival; não há visão
        # aos 10 e aos 15 minutos nos dados). Pedido do usuário, 30/11/2026.
        sup = pos == "sup"
        VOLUME = ["gd15", "xpd15", "vspm" if sup else "csd15", "kda", "dpm", "damageshare"]
        ROTA_EIXOS = (["gold_diff10", "xp_diff10", "vision_pm", "gold_diff15", "xp_diff15", "vision_adv"] if sup else
                      ["gold_diff10", "xp_diff10", "cs_diff10", "gold_diff15", "xp_diff15", "cs_diff15"])
        b = tops_br(d, pos, pid)
        b26 = b[b["ano"] == 2026]
        eu = b26[b26["zest"]].iloc[0]
        outros = b26[~b26["zest"]]
        # min e max entre o jogador e os pares: o radar usa a escala real de cada eixo, do pior ao melhor da liga.
        vol = [{"eixo": m, "valor": _r(eu[m]), "media": _r(outros[m].mean()), "z": _r(eu["z_" + m]),
                "min": _r(b26[m].min()), "max": _r(b26[m].max())} for m in VOLUME]
        cb = p26[(p26["league"] == "CBLOL") & (p26["position"] == pos)]
        porj = cb.groupby("playerid").filter(lambda g: len(g) >= 20).groupby("playerid")[ROTA_EIXOS].mean()
        rota = []
        for m in ROTA_EIXOS:
            o = porj.drop(pid)[m]
            rota.append({"eixo": m, "valor": _r(porj.loc[pid, m]), "media": _r(o.mean()), "z": _r((porj.loc[pid, m] - o.mean()) / o.std()),
                         "min": _r(porj[m].min()), "max": _r(porj[m].max())})
        return {"volume": vol, "rota": rota, "pares_volume": len(outros), "pares_rota": len(porj) - 1}
    out["radar"] = {"zest": radar(ZEST, "top"), "feisty": radar(FEISTY, "mid"), "ackerman": radar(ack, "sup")}

    # ---- quem chega (noticiado)
    def contra_liga(pid, pos, ano_, liga):
        dd = d[(d["ano"] == ano_) & (d["league"] == liga) & (d["position"] == pos)]
        c = com_z(campanhas(dd, ["ano", "playerid", "playername", "teamname"], pid).query("jogos >= 10"), "ano")
        c = c.sort_values("composto", ascending=False).reset_index(drop=True)
        i = c.index[c["zest"]][0]
        return {"liga": liga, "ano": ano_, "time": c.loc[i, "teamname"], "jogos": int(c.loc[i, "jogos"]),
                "posto": int(i + 1), "de": len(c), "composto": _r(c.loc[i, "composto"]), "gd15": _r(c.loc[i, "gd15"])}
    out["chegam"] = {"FIESTA": [contra_liga(FIESTA, "mid", 2026, "LEC"), contra_liga(FIESTA, "mid", 2026, "LCKC"),
                                contra_liga(FIESTA, "mid", 2025, "TCL")],
                     "Howling": [contra_liga(HOWLING, "top", 2025, "LFL"), contra_liga(HOWLING, "top", 2024, "LFL")]}

    gravar_export("zest_data.json", out, extra={"janela": "Oracle's Elixir 2016-2026, baixado em 27/11/2026"},
                  indent=1, allow_nan=False)
    print("zest_data.json")


if __name__ == "__main__":
    main()
