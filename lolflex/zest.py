"""Zest (Kim Dong-min): o CBLOL perdeu o melhor top da sua história? Vira reports/zest.md e gráficos em reports/zest/.

Fonte: Oracle's Elixir (data/oe/<ano>.csv). O Zest é filtrado pelo playerid, porque houve outro "Zest" em 2016-2018.
A liga brasileira é o CBLOL de 2016 a 2024 e de 2026; em 2025 é a LTA Sul, que teve também times latinos.
Rode no WSL: wsl.sh -m lolflex.zest
"""
import sys

import numpy as np
import pandas as pd

from .config import REPORTS_DIR
from .worlds import DESTAQUE, CINZA, TINTA, INICIO_MAIN, OE_DIR, ANOS

ZEST = "oe:player:786b5bbf7bbfb7b79379e8589a865c1"
LIGA_BR = {a: ("LTA S" if a == 2025 else "CBLOL") for a in ANOS}
MIN_TEMPORADA = 20   # jogos na liga no ano, para entrar na comparação de tops
# "Melhor" fixado antes de ver os resultados: média dos desvios contra os tops da mesma liga e temporada.
COMPOSTO = ["gd15", "xpd15", "csd15", "kda", "dpm", "damageshare"]
OUTRAS = ["goldshare", "cspm", "kp", "mortes", "dtpm", "torres_pm", "vspm"]
ROTULO = {"gd15": "ouro de vantagem aos 15", "xpd15": "XP de vantagem aos 15", "csd15": "CS de vantagem aos 15",
          "kda": "KDA", "dpm": "dano por minuto", "damageshare": "parcela do dano", "goldshare": "parcela do ouro",
          "cspm": "CS por minuto", "kp": "participação em abates", "mortes": "mortes por jogo",
          "dtpm": "dano recebido por minuto", "torres_pm": "dano em torres por minuto", "vspm": "visão por minuto",
          "composto": "nota composta"}
SAIDA = REPORTS_DIR / "zest"
COLS = ["gameid", "league", "year", "split", "playoffs", "date", "side", "position", "playername", "playerid",
        "teamname", "champion", "gamelength", "result", "kills", "deaths", "assists", "teamkills", "dpm",
        "damageshare", "damagetakenperminute", "earnedgoldshare", "cspm", "vspm", "golddiffat15", "xpdiffat15",
        "csdiffat15", "damagetotowers", "datacompleteness"]


def carregar() -> pd.DataFrame:
    partes = []
    for ano in ANOS:
        d = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False, usecols=COLS)
        d["ano"] = ano
        partes.append(d)
    d = pd.concat(partes, ignore_index=True)
    d = d.rename(columns={"kills": "abates", "deaths": "mortes", "assists": "assist", "damagetakenperminute": "dtpm",
                          "earnedgoldshare": "goldshare", "golddiffat15": "gd15", "xpdiffat15": "xpd15",
                          "csdiffat15": "csd15"})
    d["minutos"] = d["gamelength"] / 60
    d["torres_pm"] = d["damagetotowers"] / d["minutos"]
    return d


def campanhas(d: pd.DataFrame, chave, pid: str = ZEST) -> pd.DataFrame:
    g = d.groupby(chave, sort=False)
    out = g[["gd15", "xpd15", "csd15", "dpm", "damageshare", "goldshare", "cspm", "mortes", "dtpm", "torres_pm",
             "vspm"]].mean()
    s = g[["abates", "mortes", "assist", "teamkills", "result"]].sum()
    out["kda"] = (s["abates"] + s["assist"]) / s["mortes"].clip(lower=1)
    out["kp"] = (s["abates"] + s["assist"]) / s["teamkills"].replace(0, np.nan)
    out["jogos"] = g.size()
    out["vitorias"] = s["result"]
    out["zest"] = g["playerid"].agg(lambda x: (x == pid).any())  # "zest" = o jogador estudado
    return out.reset_index()


def com_z(c: pd.DataFrame, grupo, metricas=COMPOSTO + OUTRAS) -> pd.DataFrame:
    """Desvios de cada um contra os outros do mesmo grupo (sem ele na média e no desvio)."""
    c = c.copy()
    for m in metricas:
        def loo(s):
            x = s.values.astype(float)
            n = np.isfinite(x).sum()
            soma, soma2 = np.nansum(x), np.nansum(x * x)
            med = (soma - x) / (n - 1)
            var = ((soma2 - x * x) - (n - 1) * med * med) / (n - 2)
            return pd.Series((x - med) / np.sqrt(np.where(var > 0, var, np.nan)), index=s.index)
        c["z_" + m] = c.groupby(grupo)[m].transform(loo)
    c["composto"] = c[["z_" + m for m in COMPOSTO]].mean(axis=1)
    return c


def tops_br(d: pd.DataFrame, pos: str = "top", pid: str = ZEST) -> pd.DataFrame:
    br = d[(d["position"] == pos) & (d["league"] == d["ano"].map(LIGA_BR))]
    # Jogador que trocou de time no ano: junta as linhas pelo playerid; o time fica o de mais jogos.
    principal = (br.groupby(["ano", "playerid", "teamname"]).size().rename("n").reset_index()
                 .sort_values("n").drop_duplicates(["ano", "playerid"], keep="last").drop(columns="n"))
    c = campanhas(br.drop(columns="teamname").merge(principal, on=["ano", "playerid"]),
                  ["ano", "playerid", "playername", "teamname"], pid)
    c = c[c["jogos"] >= MIN_TEMPORADA]
    return com_z(c, "ano")


def reamostragem(d: pd.DataFrame, base: pd.DataFrame, n=2000, pos: str = "top", pid: str = ZEST) -> np.ndarray:
    """Posição do Zest 2026 entre todas as campanhas, sorteando os jogos dele com reposição."""
    rng = np.random.default_rng(2026)
    br = d[(d["position"] == pos) & (d["league"] == d["ano"].map(LIGA_BR))]
    eu = br[(br["playerid"] == pid) & (br["ano"] == 2026)]
    pares26 = base[(base["ano"] == 2026) & ~base["zest"]]
    outros = base[~((base["ano"] == 2026) & base["zest"])]
    postos = []
    for _ in range(n):
        a = eu.sample(len(eu), replace=True, random_state=int(rng.integers(1 << 31)))
        c = campanhas(a, ["ano", "playerid", "playername", "teamname"], pid)
        z = []
        for m in COMPOSTO:
            v = pares26[m]
            z.append((c[m].iat[0] - v.mean()) / v.std())
        comp = np.mean(z)
        postos.append(int((outros["composto"] > comp).sum() + 1))
    return np.array(postos)


def carreira(d: pd.DataFrame, pos: str = "top", pid: str = ZEST) -> pd.DataFrame:
    """Cada liga e ano do Zest, comparado com os tops da mesma liga e ano (mínimo de 10 jogos)."""
    ligas = d.loc[(d["playerid"] == pid) & (d["position"] == pos), ["ano", "league"]].drop_duplicates()
    t = d[(d["position"] == pos)].merge(ligas, on=["ano", "league"])
    c = campanhas(t, ["ano", "league", "playerid", "playername", "teamname"], pid)
    c = c[(c["jogos"] >= 10) | (c["zest"])]
    c = com_z(c, ["ano", "league"])
    c["n_tops"] = c.groupby(["ano", "league"])["playerid"].transform("size")
    c["posto_comp"] = c.groupby(["ano", "league"])["composto"].rank(ascending=False)
    c["posto_ouro"] = c.groupby(["ano", "league"])["goldshare"].rank(ascending=False)
    return c[c["zest"]].sort_values(["ano", "league"])


def sistema(d: pd.DataFrame) -> dict:
    """Quanto do ouro do Zest é do time: divisão do ouro por rota na LØS contra a liga, e dependência do top para vencer."""
    br26 = d[(d["ano"] == 2026) & (d["league"] == "CBLOL") & (d["position"] != "team")]
    div = br26.groupby(["teamname", "position"])["goldshare"].mean().unstack()
    liga = div.drop(index="LØS").mean()
    # Dependência: chance de vencer pelo ouro de vantagem do top aos 15, time a time (logística simples, em mil de ouro).
    import statsmodels.api as sm

    tops = br26[br26["position"] == "top"].dropna(subset=["gd15"])
    coefs = {}
    for time, g in tops.groupby("teamname"):
        if len(g) < 30 or g["result"].nunique() < 2:
            continue
        fit = sm.Logit(g["result"], sm.add_constant(g["gd15"] / 1000)).fit(disp=0)
        coefs[time] = fit.params.iloc[1]
    z = tops[tops["playerid"] == ZEST]
    return {"divisao": div, "liga": liga, "coefs": pd.Series(coefs).sort_values(),
            "vence_na_frente": z.loc[z["gd15"] > 0, "result"].mean(), "n_frente": int((z["gd15"] > 0).sum()),
            "vence_atras": z.loc[z["gd15"] < 0, "result"].mean(), "n_atras": int((z["gd15"] < 0).sum()),
            "liga_frente": tops.loc[(tops["gd15"] > 0) & (tops["playerid"] != ZEST), "result"].mean(),
            "liga_atras": tops.loc[(tops["gd15"] < 0) & (tops["playerid"] != ZEST), "result"].mean()}


def mundial_br(d: pd.DataFrame) -> pd.DataFrame:
    """Times brasileiros no Mundial: jogos e vitórias por fase (Play-in e Main Event); o top de cada um."""
    linhas = []
    for ano in ANOS:
        br = set(d.loc[(d["ano"] == ano) & (d["league"] == LIGA_BR[ano]), "teamname"])
        w = d[(d["ano"] == ano) & (d["league"] == "WLDs") & (d["teamname"].isin(br)) & (d["position"] == "top")]
        for time, g in w.groupby("teamname"):
            main = g[g["date"] >= INICIO_MAIN[ano]]
            linhas.append({"ano": ano, "time": time, "top": ", ".join(g["playername"].unique()),
                           "playin": (f"{int(g.loc[g['date'] < INICIO_MAIN[ano], 'result'].sum())}"
                                      f"/{int((g['date'] < INICIO_MAIN[ano]).sum())}"
                                      if (g["date"] < INICIO_MAIN[ano]).any() else "—"),
                           "main_jogos": len(main), "main_vitorias": int(main["result"].sum())})
    return pd.DataFrame(linhas)


def mundial_tops_br(d: pd.DataFrame, pos: str = "top", pid: str = ZEST) -> pd.DataFrame:
    """Tops de times brasileiros no Main Event, em desvios contra os tops do Main Event do mesmo ano."""
    w = d[(d["league"] == "WLDs") & (d["position"] == pos)]
    w = w[w["date"] >= w["ano"].map(INICIO_MAIN)]
    c = campanhas(w, ["ano", "playerid", "playername", "teamname"], pid)
    c = com_z(c[c["jogos"] >= 3], "ano")
    br = {(a, t) for a in ANOS for t in d.loc[(d["ano"] == a) & (d["league"] == LIGA_BR[a]), "teamname"].unique()}
    c["br"] = [(a, t) in br for a, t in zip(c["ano"], c["teamname"])]
    return c[c["br"]].sort_values("composto", ascending=False)


def _grafico(base: pd.DataFrame, y: str, titulo: str, arquivo, pct=False, rotulo="Zest 2026"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    rng = np.random.default_rng(1)
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    x = base["ano"] + rng.uniform(-.25, .25, len(base))
    eh = (base["zest"] & (base["ano"] == 2026)).values
    ax.scatter(x[~eh], base.loc[~eh, y], s=26, color=CINZA, edgecolor="white", linewidth=.6, zorder=2)
    ax.scatter(x[eh], base.loc[eh, y], s=90, color=DESTAQUE, edgecolor="white", linewidth=1.5, zorder=3)
    ax.annotate(rotulo, (x[eh].iloc[0], base.loc[eh, y].iat[0]), xytext=(-12, 0), textcoords="offset points",
                ha="right", va="center", color=TINTA, fontsize=10, fontweight="bold")
    i = base.loc[~eh, y].idxmax()
    if base.loc[i, y] > base.loc[eh, y].iat[0]:
        ax.annotate(f"{base.loc[i, 'playername']} {base.loc[i, 'ano']} ({int(base.loc[i, 'jogos'])} jogos)", (x[i], base.loc[i, y]),
                    xytext=(10, 0), textcoords="offset points", ha="left", va="center", color="#666666", fontsize=9)
    ax.set_title(titulo, loc="left", color=TINTA, fontsize=12)
    ax.set_ylabel(ROTULO.get(y, y), color=TINTA)
    ax.set_xticks(list(ANOS))
    if pct:
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors="#555555")
    ax.grid(axis="y", color="#EEEEEE", zorder=0)
    fig.tight_layout()
    fig.savefig(arquivo)
    plt.close(fig)


def explorar() -> None:
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 200)
    d = carregar()
    print("completude BR tops:", d[(d["position"] == "top") & (d["league"] == d["ano"].map(LIGA_BR))]
          .groupby("ano")["datacompleteness"].value_counts().unstack().fillna(0).astype(int).to_dict("index"))
    print("gd15 ausente por ano (BR tops):", d[(d["position"] == "top") & (d["league"] == d["ano"].map(LIGA_BR))]
          .groupby("ano")["gd15"].apply(lambda s: round(s.isna().mean(), 2)).to_dict())
    b = tops_br(d)
    print(f"\nTOPS BR, {len(b)} campanhas (≥{MIN_TEMPORADA} jogos). Composto:")
    print(b.sort_values("composto", ascending=False).head(15)[["ano", "playername", "teamname", "jogos", "vitorias", "composto"]
          + ["z_" + m for m in COMPOSTO]].round(2).to_string())
    eu = b[b["zest"] & (b["ano"] == 2026)].iloc[0]
    print("\nZest 2026 por métrica: posto na história (em z da temporada) e em número bruto")
    for m in COMPOSTO + OUTRAS:
        pz = int((b["z_" + m] > eu["z_" + m]).sum() + 1)
        pb = int((b[m] > eu[m]).sum() + 1)
        print(f"  {m:12s} valor {eu[m]:9.3f}  z {eu['z_' + m]:+.2f}  posto z {pz:3d}  posto bruto {pb:3d} de {len(b)}")
    r = reamostragem(d, b)
    print(f"\nreamostragem do composto: 1º em {(r == 1).mean():.0%}; posto mediano {np.median(r):.0f}; 90% entre {np.quantile(r, .05):.0f} e {np.quantile(r, .95):.0f}")
    print("\nCARREIRA (contra tops da mesma liga e ano):")
    print(carreira(d)[["ano", "league", "teamname", "jogos", "vitorias", "n_tops", "posto_comp", "composto", "posto_ouro",
                       "goldshare", "cspm", "gd15", "kda", "dpm"]].round(3).to_string())
    s = sistema(d)
    print("\nSISTEMA: divisão do ouro, LØS x média dos outros times do CBLOL 2026")
    print(pd.DataFrame({"LØS": s["divisao"].loc["LØS"], "liga": s["liga"]}).round(3).T.to_string())
    print("ouro do top por time:", s["divisao"]["top"].sort_values(ascending=False).round(3).to_dict())
    print("dependência do top (logística por time):", s["coefs"].round(2).to_dict())
    print(f"Zest vence {s['vence_na_frente']:.0%} na frente aos 15 (n={s['n_frente']}) e {s['vence_atras']:.0%} atrás (n={s['n_atras']}); "
          f"outros tops: {s['liga_frente']:.0%} e {s['liga_atras']:.0%}")
    print("\nMUNDIAL, times BR:")
    print(mundial_br(d).to_string())
    print("\nMUNDIAL, tops BR no Main Event (z contra os tops do ano):")
    print(mundial_tops_br(d)[["ano", "playername", "teamname", "jogos", "vitorias", "composto", "z_goldshare", "z_cspm"]].round(2).to_string())


def series_los(d: pd.DataFrame) -> pd.DataFrame:
    """Séries de mata-mata da LØS no CBLOL 2026: adversário, data e placar."""
    t = d[(d["ano"] == 2026) & (d["league"] == "CBLOL") & (d["position"] == "team") & (d["playoffs"] == 1)]
    adv = t[["gameid", "teamname"]].rename(columns={"teamname": "adversario"})
    los = t[t["teamname"] == "LØS"].merge(adv, on="gameid")
    los = los[los["adversario"] != "LØS"].sort_values("date")
    # Série = jogos seguidos contra o mesmo adversário com menos de 12 h entre um e outro (há séries que viram o dia em UTC).
    hora = pd.to_datetime(los["date"])
    nova = (los["adversario"] != los["adversario"].shift()) | (hora.diff() > pd.Timedelta(hours=12))
    los["serie"] = nova.cumsum()
    los["dia"] = los["date"].str[:10]
    return (los.groupby("serie").agg(split=("split", "first"), dia=("dia", "first"), adversario=("adversario", "first"),
                                     vitorias=("result", "sum"), jogos=("result", "size")).reset_index(drop=True))


def _carreira_grafico(c: pd.DataFrame, arquivo):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    c = c[c["jogos"] >= 10].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=150)
    x = np.arange(len(c))
    ax.plot(x, c["posto_ouro"], color=CINZA, linewidth=2, zorder=1)
    ax.scatter(x, c["posto_ouro"], s=70, color=DESTAQUE, edgecolor="white", linewidth=1.5, zorder=2)
    for i, r in c.iterrows():
        ax.annotate(f"{int(r['posto_ouro'])}º de {int(r['n_tops'])}", (i, r["posto_ouro"]), xytext=(0, 10),
                    textcoords="offset points", ha="center", color=TINTA, fontsize=9)
    ax.set_xticks(x, [f"{r['league']}\n{r['ano']}\n{r['teamname'][:14]}" for _, r in c.iterrows()], fontsize=8)
    ax.invert_yaxis()
    ax.set_ylim(c["posto_ouro"].max() + 1.5, 0)
    ax.set_ylabel("posto na parcela do ouro, entre os tops da liga", color=TINTA)
    ax.set_title("Zest: em quase todo time, o top com mais ouro da liga", loc="left", color=TINTA, fontsize=12)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors="#555555")
    fig.tight_layout()
    fig.savefig(arquivo)
    plt.close(fig)


def _mundial_grafico(m: pd.DataFrame, arquivo):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    g = m.groupby("ano")["main_vitorias"].max().reindex(list(ANOS), fill_value=0)
    fig, ax = plt.subplots(figsize=(9, 4), dpi=150)
    cores = [DESTAQUE if a == 2026 else CINZA for a in g.index]
    ax.bar(g.index, g.values, color=cores, width=.6, zorder=2)
    for a, v in g.items():
        ax.annotate(str(v), (a, v), xytext=(0, 3), textcoords="offset points", ha="center", color=TINTA, fontsize=9)
    ax.set_xticks(list(ANOS))
    ax.set_ylabel("vitórias no Main Event", color=TINTA)
    ax.set_title("Melhor time brasileiro no Main Event do Mundial, por ano", loc="left", color=TINTA, fontsize=12)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors="#555555")
    ax.grid(axis="y", color="#EEEEEE", zorder=0)
    fig.tight_layout()
    fig.savefig(arquivo)
    plt.close(fig)


def _v(v, m):
    if m in ("goldshare", "damageshare", "kp"):
        return f"{v:.1%}".replace(".", ",")
    if m in ("gd15", "xpd15", "dpm", "dtpm", "torres_pm"):
        return f"{v:+.0f}" if m in ("gd15", "xpd15") else f"{v:.0f}"
    return f"{v:.2f}".replace(".", ",")


def relatorio() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    d = carregar()
    b = tops_br(d)
    eu = b[b["zest"] & (b["ano"] == 2026)].iloc[0]
    r = reamostragem(d, b)
    car = carreira(d)
    s = sistema(d)
    mb = mundial_br(d)
    mt = mundial_tops_br(d)
    sl = series_los(d)
    c10 = car[(car["jogos"] >= 10) & (car["ano"] >= 2023)]

    _grafico(b, "composto", f"Tops do CBLOL ({MIN_TEMPORADA}+ jogos no ano), nota composta contra os tops do mesmo ano",
             SAIDA / "1_cblol_composto.png")
    _grafico(b, "dpm", "Tops do CBLOL, dano por minuto", SAIDA / "2_cblol_dpm.png")
    _grafico(b, "cspm", "Tops do CBLOL, CS por minuto", SAIDA / "3_cblol_cspm.png")
    _carreira_grafico(car, SAIDA / "4_carreira_ouro.png")
    _mundial_grafico(mb, SAIDA / "5_mundial_br.png")

    ordem = b.sort_values("composto", ascending=False).reset_index(drop=True)
    md = ["# Zest: o CBLOL perdeu o melhor top da sua história?", "",
          "Gerado por `python -m lolflex.zest relatorio` (no WSL: `wsl.sh -m lolflex.zest relatorio`). Fonte: Oracle's Elixir, "
          "com o Zest filtrado pelo `playerid` (houve outro \"Zest\" em 2016-2018). Liga brasileira: CBLOL de 2016 a 2024 e "
          "em 2026; LTA Sul em 2025, que teve também times latinos. CBLOL 2026 inclui Copa, splits e mata-mata.", "",
          "## Resumo", "",
          f"- Entre {len(b)} temporadas de tops na liga brasileira desde 2016 ({MIN_TEMPORADA}+ jogos), o Zest 2026 tem a "
          f"**{list(ordem.index[ordem['zest'] & (ordem['ano'] == 2026)])[0] + 1}ª maior nota composta**. À frente, só "
          f"{ordem.iloc[0]['playername']} {ordem.iloc[0]['ano']} ({ordem.iloc[0]['teamname']}), com {int(ordem.iloc[0]['jogos'])} jogos; o "
          f"Zest fez a dele em {int(eu['jogos'])}.",
          f"- Sorteando os jogos dele com reposição, fica em 1º em {(r == 1).mean():.0%} das vezes e entre "
          f"{np.quantile(r, .05):.0f}º e {np.quantile(r, .95):.0f}º em 90%.",
          "- Em número bruto, sem comparar com a temporada, tem o maior dano por minuto, o maior CS por minuto e o maior dano "
          "em torres de um top na história da liga.",
          f"- O ouro alto é dele, não só da LØS: desde 2023 foi o top com a maior parcela do ouro da liga em "
          f"{int((c10['posto_ouro'] == 1).sum())} de {len(c10)} competições com 10+ jogos, em 5 times diferentes, e nunca "
          f"ficou abaixo de {int(c10['posto_ouro'].max())}º.",
          f"- A LØS dava ao top {100 * (s['divisao'].loc['LØS', 'top'] - s['liga']['top']):.1f} pontos percentuais de ouro a "
          "mais que a média dos outros times, tirando do caçador e do meio. E dependia do top para vencer um pouco mais que a "
          "maioria (2ª de 8, colada em Leviatan e Vivo Keyd), mas vencia mais que os outros times com o top na frente e "
          "também com ele atrás.".replace(".", ",", 1),
          "- No Mundial, as 5 vitórias da LØS no Main Event são o recorde de um time brasileiro desde 2016 (o máximo anterior "
          "era 2). O Zest foi o top brasileiro com a melhor nota no Main Event (ver ressalva de amostra).", "",
          "## 1. Contra os tops do CBLOL", "",
          f"Nota composta = média dos desvios contra os outros tops do mesmo ano em {', '.join(ROTULO[m] for m in COMPOSTO)}. "
          "Fixada antes de ver os resultados.", "",
          "![nota composta](zest/1_cblol_composto.png)", "",
          "| # | Top | Ano | Time | Jogos | Vitórias | Nota |", "|--:|---|--:|---|--:|--:|--:|"]
    for i, x in ordem.head(10).iterrows():
        nome = f"**{x['playername']}**" if x["zest"] else x["playername"]
        md.append(f"| {i + 1} | {nome} | {x['ano']} | {x['teamname']} | {int(x['jogos'])} | {int(x['vitorias'])} | "
                  f"{x['composto']:.2f} |".replace(".", ","))
    md += ["", "Sensibilidade ao corte de jogos:", ""]
    for corte in (20, 40, 60):
        o = ordem[ordem["jogos"] >= corte].reset_index(drop=True)
        p = int(o.index[o["zest"] & (o["ano"] == 2026)][0] + 1)
        md.append(f"- {corte}+ jogos: Zest {p}º de {len(o)}" + (f"; 1º é {o.iloc[0]['playername']} {o.iloc[0]['ano']}." if p > 1 else "."))
    md += ["", "Métrica a métrica (posto entre as temporadas, contra a própria temporada e em número bruto):", "",
           "| Métrica | Zest 2026 | Desvios | Posto relativo | Posto bruto |", "|---|--:|--:|--:|--:|"]
    for m in COMPOSTO + OUTRAS:
        sinal = -1 if m == "mortes" else 1
        pz = int((sinal * b["z_" + m] > sinal * eu["z_" + m]).sum() + 1)
        pb = int((sinal * b[m] > sinal * eu[m]).sum() + 1)
        md.append(f"| {ROTULO[m]} | {_v(eu[m], m)} | {eu['z_' + m]:+.2f} | {pz}º | {pb}º |".replace(".", ","))
    md += ["", f"Posto de {len(b)}. Em mortes, 1º é quem morre menos.", "",
           "![dano por minuto](zest/2_cblol_dpm.png)", "", "![CS por minuto](zest/3_cblol_cspm.png)", "",
           "O ponto fraco: KDA e participação em abates ficam no meio da tabela. É um top de rota e de dano, não de luta em grupo.",
           "", "## 2. Ele mesmo, de 2022 a 2026", "",
           "Cada temporada contra os tops da mesma liga no mesmo ano (10+ jogos). Ligas de níveis diferentes: o posto mostra "
           "domínio dentro da liga, não força absoluta.", "", "![carreira](zest/4_carreira_ouro.png)", "",
           "| Ano | Liga | Time | Jogos | Vitórias | Posto na nota | Posto no ouro | Ouro | CS/min | Ouro aos 15 |",
           "|--:|---|---|--:|--:|--:|--:|--:|--:|--:|"]
    for _, x in car.iterrows():
        md.append(f"| {x['ano']} | {x['league']} | {x['teamname']} | {int(x['jogos'])} | {int(x['vitorias'])} | "
                  f"{int(x['posto_comp'])}º de {int(x['n_tops'])} | {int(x['posto_ouro'])}º | {_v(x['goldshare'], 'goldshare')} | "
                  f"{_v(x['cspm'], 'cspm')} | {_v(x['gd15'], 'gd15')} |")
    md += ["", "KeSPA Cup 2021 e LCK 2022 (2 jogos como reserva da Gen.G) são amostras mínimas.", "",
           "## 3. Jogador ou sistema?", "",
           "Divisão do ouro no CBLOL 2026, LØS contra a média dos outros times:", "",
           "| | top | caçador | meio | atirador | suporte |", "|---|--:|--:|--:|--:|--:|"]
    for nome, linha in (("LØS", s["divisao"].loc["LØS"]), ("média da liga", s["liga"])):
        md.append(f"| {nome} | " + " | ".join(_v(linha[p], "goldshare") for p in ["top", "jng", "mid", "bot", "sup"]) + " |")
    co = s["coefs"]
    md += ["", f"- Ouro do top por time: LØS {_v(s['divisao'].loc['LØS', 'top'], 'goldshare')}, LOUD "
           f"{_v(s['divisao'].loc['LOUD', 'top'], 'goldshare')}; o resto entre "
           f"{_v(s['divisao']['top'].drop(['LØS', 'LOUD']).min(), 'goldshare')} e {_v(s['divisao']['top'].drop(['LØS', 'LOUD']).max(), 'goldshare')}.",
           f"- Dependência do top: quanto a chance de vencer sobe a cada mil de ouro de vantagem do top aos 15 (logística por "
           f"time, 30+ jogos). LØS {co['LØS']:.2f}, {len(co) - list(co.index).index('LØS')}ª maior de {len(co)}; vai de "
           f"{co.iloc[0]:.2f} ({co.index[0]}) a {co.iloc[-1]:.2f} ({co.index[-1]}). Com cerca de 90 jogos por time, diferenças "
           "como 0,61 e 0,63 não se distinguem: só a paiN se destaca.".replace("0.", "0,").replace("1.", "1,"),
           f"- A LØS venceu {s['vence_na_frente']:.0%} dos jogos com o Zest na frente aos 15 ({s['n_frente']}) e "
           f"{s['vence_atras']:.0%} com ele atrás ({s['n_atras']}). Nos outros times: {s['liga_frente']:.0%} e {s['liga_atras']:.0%}. "
           "A LØS vencia mais nos dois casos: era um time forte, não um time de um homem só.",
           "- Leitura: o volume de ouro é um traço dele (repete em 5 times).A LØS escolheu alimentar esse traço, "
           "e o top dela devolvia em dano o ouro que recebia (o maior dano por minuto de um top na história da liga). O resultado do top "
           "pesava na LØS um pouco mais que na média, mas a LØS também vencia quase metade dos jogos com ele atrás aos 15.",
           "", "## 4. No Mundial", "", "![Mundial](zest/5_mundial_br.png)", "",
           "| Ano | Time | Top | Play-in (vitórias/jogos) | Main Event |", "|--:|---|---|--:|--:|"]
    for _, x in mb.iterrows():
        me = f"{x['main_vitorias']}/{x['main_jogos']}" if x["main_jogos"] else "—"
        md.append(f"| {x['ano']} | {x['time']} | {x['top']} | {x['playin']} | {me} |")
    md += ["", "Tops brasileiros no Main Event, contra os tops do mesmo Main Event (3+ jogos):", "",
           "| Ano | Top | Time | Jogos | Nota | Ouro (desvios) | CS/min (desvios) |", "|--:|---|---|--:|--:|--:|--:|"]
    for _, x in mt.iterrows():
        md.append(f"| {x['ano']} | {x['playername']} | {x['teamname']} | {int(x['jogos'])} | {x['composto']:+.2f} | "
                  f"{x['z_goldshare']:+.2f} | {x['z_cspm']:+.2f} |".replace(".", ","))
    md += ["", "Ressalvas: só 4 tops brasileiros têm 3+ jogos de Main Event; o Mundial de 2026 está em `reports/worlds2026.md` "
           "(Zest passa no teste de acaso, mas tem 10 jogos e fica em 3º contra os times das quartas). Antes de 2016 não há "
           "dados aqui.", "",
           "## 5. LØS no mata-mata do CBLOL 2026", "",
           "| Fase | Dia | Adversário | Placar |", "|---|---|---|--:|"]
    for _, x in sl.iterrows():
        md.append(f"| {x['split']} | {x['dia']} | {x['adversario']} | {int(x['vitorias'])}-{int(x['jogos'] - x['vitorias'])} |")
    md += ["", "## Fatos de fora dos dados (conferir antes de gravar)", "",
           "- Zest é Kim Dong-min, coreano. Contrato com a LØS até 16/11/2026; liberado para negociar em 7/11.",
           "- Acordo com a NAVI para a LEC 2027 noticiado pela Sheep Esports em 13/11, contrato de um ano; FlyQuest também "
           "interessada. Até a busca de 27/11, fontes divergem se é oficial.",
           "- Howling apontado como substituto na LØS, sem anúncio.",
           "",
           "Fontes: [Sheep Esports](https://www.sheepesports.com/en/articles/sources-zest-set-to-join-natus-vincere-for-lec-2027/en), "
           "[Strafe](https://www.strafe.com/news/read/cblol-2026-champion-zest-reportedly-agrees-to-join-navi-for-lec-2027/), "
           "[Mais Esports](https://maisesports.com.br/cblol-2026-los-ja-tem-sul-coreano-na-mira-para-substituir-zest-diz-site), "
           "[Leaguepedia](https://lol.fandom.com/wiki/Zest_(Kim_Dong-min)), "
           "[Quenty](https://quenty.com.br/resumo/14-novembro-2026/zest-deixou-a-los-para-jogar-na-navi-na-lec-2027-o-que-se-sabe-sobre-o-rumor).",
           ""]
    (REPORTS_DIR / "zest.md").write_text("\n".join(md), encoding="utf8")
    print("reports/zest.md")


if __name__ == "__main__":
    {"explorar": explorar, "relatorio": relatorio}[sys.argv[1] if len(sys.argv) > 1 else "explorar"]()
