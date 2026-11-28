"""A nota de rota do Zest, a fundo: vira reports/zest_nota_rota.md e gráficos em reports/zest/.

A nota de rota é a do vídeo "Quem carregou?" (lolflex/nota_pro.py): só o começo de jogo contra o rival direto
(CS aos 10; ouro, XP e CS de vantagem aos 10 e aos 15; vantagem de visão). Depende menos do resultado do time.
Rode no WSL: wsl.sh -m lolflex.zest_rota
"""
import numpy as np
import pandas as pd

from .config import REPORTS_DIR
from .nota_pro import ROTA, SHRINK_K, _c, carregar, notas
from .worlds import ANOS, CINZA, DESTAQUE, TINTA
from .zest import LIGA_BR, ZEST

SAIDA = REPORTS_DIR / "zest"
NOMES = {"top": "top", "jng": "caçador", "mid": "meio", "bot": "atirador", "sup": "suporte"}
ROTULOS = {"cs10": "CS aos 10", "vision_adv": "vantagem de visão por minuto", "gold_diff10": "ouro de vantagem aos 10",
           "xp_diff10": "XP de vantagem aos 10", "cs_diff10": "CS de vantagem aos 10",
           "gold_diff15": "ouro de vantagem aos 15", "xp_diff15": "XP de vantagem aos 15", "cs_diff15": "CS de vantagem aos 15"}


def _agrega(p: pd.DataFrame, chave, prior: float) -> pd.DataFrame:
    g = p.dropna(subset=["nota_rota"]).groupby(chave)
    out = g.agg(jogos=("nota_rota", "size"), media=("nota_rota", "mean"), vitorias=("win", "sum")).reset_index()
    out["nota_rota"] = (out["jogos"] * out["media"] + SHRINK_K * prior) / (out["jogos"] + SHRINK_K)
    return out


def _encolhe(v: np.ndarray, prior: float) -> float:
    return (len(v) * v.mean() + SHRINK_K * prior) / (len(v) + SHRINK_K)


def historico(pos: str = "top", pid: str = ZEST) -> pd.DataFrame:
    """Nota de rota treinada ano a ano em todos os jogos profissionais do ano; tops da liga brasileira, 20+ jogos."""
    partes = []
    for ano in ANOS:
        p, _ = notas(carregar(ano), so_rota=True)
        prior = p["nota_rota"].mean()
        t = p[(p["position"] == pos) & (p["league"] == LIGA_BR[ano])]
        a = _agrega(t, ["playerid", "playername"], prior)
        time = t.groupby("playerid")["teamname"].agg(lambda s: s.value_counts().index[0])
        a["teamname"] = a["playerid"].map(time)
        a["ano"] = ano
        partes.append(a[a["jogos"] >= 20])
        print(ano, "ok", flush=True)
    h = pd.concat(partes, ignore_index=True)
    h["zest"] = h["playerid"] == pid
    return h


def _grafico_hist(h: pd.DataFrame, arquivo):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rng = np.random.default_rng(1)
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    x = h["ano"] + rng.uniform(-.25, .25, len(h))
    eh = (h["zest"] & (h["ano"] == 2026)).values
    ax.scatter(x[~eh], h.loc[~eh, "nota_rota"], s=26, color=CINZA, edgecolor="white", linewidth=.6, zorder=2)
    ax.scatter(x[eh], h.loc[eh, "nota_rota"], s=90, color=DESTAQUE, edgecolor="white", linewidth=1.5, zorder=3)
    ax.annotate("Zest 2026", (x[eh].iloc[0], h.loc[eh, "nota_rota"].iat[0]), xytext=(-12, 0), textcoords="offset points",
                ha="right", va="center", color=TINTA, fontsize=10, fontweight="bold")
    i = h.loc[~eh, "nota_rota"].idxmax()
    if h.loc[i, "nota_rota"] > h.loc[eh, "nota_rota"].iat[0]:
        ax.annotate(f"{h.loc[i, 'playername']} {h.loc[i, 'ano']}", (x[i], h.loc[i, "nota_rota"]), xytext=(10, 0),
                    textcoords="offset points", ha="left", va="center", color="#666666", fontsize=9)
    ax.axhline(5, color="#DDDDDD", linewidth=1, zorder=1)
    ax.set_title("Nota de rota dos tops do CBLOL (20+ jogos no ano), 2016–2026", loc="left", color=TINTA, fontsize=12)
    ax.set_ylabel("nota de rota (0 a 10)", color=TINTA)
    ax.set_xticks(list(ANOS))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors="#555555")
    ax.grid(axis="y", color="#EEEEEE", zorder=0)
    fig.tight_layout()
    fig.savefig(arquivo)
    plt.close(fig)


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)
    p, _ = notas(carregar(2026), so_rota=True)
    prior = p["nota_rota"].mean()
    cb = p[p["league"] == "CBLOL"]
    z = p[p["playerid"] == ZEST]
    zc = cb[cb["playerid"] == ZEST]

    md = ["# A nota de rota do Zest", "",
          "Gerado por `python -m lolflex.zest_rota` (no WSL: `wsl.sh -m lolflex.zest_rota`). A nota de rota é a do vídeo "
          "\"Quem carregou?\", retreinada nos jogos profissionais (`lolflex/nota_pro.py`): "
          + ", ".join(ROTULOS[c] for c in ROTA if c in ROTULOS) + ". Plates por jogador não existem no Oracle's Elixir. "
          f"Nota do jogador = média com {SHRINK_K} jogos \"fantasmas\" na média geral ({_c(prior)}).", ""]

    # 1. robustez no CBLOL 2026
    md += ["## 1. Top 1 do CBLOL 2026: quão firme?", ""]
    tops = cb[cb["position"] == "top"]
    for corte in (10, 20, 40):
        a = _agrega(tops, ["playerid", "playername", "teamname"], prior)
        a = a[a["jogos"] >= corte].sort_values("nota_rota", ascending=False).reset_index(drop=True)
        pz = int(a.index[a["playerid"] == ZEST][0] + 1)
        seg = a.iloc[1] if pz == 1 else a.iloc[0]
        md.append(f"- {corte}+ jogos: Zest {pz}º de {len(a)} ({_c(a.loc[pz - 1, 'nota_rota'])}); "
                  f"{'2º' if pz == 1 else '1º'} {seg['playername']} ({seg['teamname']}, {_c(seg['nota_rota'])}, {int(seg['jogos'])} jogos).")
    a20 = _agrega(tops, ["playerid", "playername", "teamname"], prior)
    a20 = a20[a20["jogos"] >= 20]
    outros = a20[a20["playerid"] != ZEST]["nota_rota"].values
    v = zc["nota_rota"].dropna().values
    boot = np.array([_encolhe(rng.choice(v, len(v)), prior) for _ in range(5000)])
    md += ["", f"Reamostrando os {len(v)} jogos dele 5000 vezes (rivais fixos, 20+ jogos): 1º em "
           f"{(boot > outros.max()).mean():.0%} das vezes; intervalo de 95% da nota: {_c(np.quantile(boot, .025))} a "
           f"{_c(np.quantile(boot, .975))}.", ""]
    md += ["| Top | Time | Jogos | Vitórias | Nota de rota |", "|---|---|--:|--:|--:|"]
    for _, r in a20.sort_values("nota_rota", ascending=False).iterrows():
        nome = f"**{r['playername']}**" if r["playerid"] == ZEST else r["playername"]
        md.append(f"| {nome} | {r['teamname']} | {int(r['jogos'])} | {r['vitorias'] / r['jogos']:.0%} | {_c(r['nota_rota'])} |")

    # 2. todas as rotas
    todos = _agrega(cb, ["playerid", "playername", "position", "teamname"], prior)
    todos = todos[todos["jogos"] >= 40].sort_values("nota_rota", ascending=False).reset_index(drop=True)
    pz = int(todos.index[todos["playerid"] == ZEST][0] + 1)
    md += ["", "## 2. Contra todas as rotas do CBLOL", "",
           f"Com 40+ jogos: Zest {pz}º de {len(todos)}. A nota de rota é calibrada por rota (cada uma tem seu modelo), "
           "então a comparação entre rotas é de quanto cada um ganha a própria rota.", "",
           "| # | Jogador | Rota | Time | Jogos | Nota de rota |", "|--:|---|---|---|--:|--:|"]
    for i, r in todos.head(8).iterrows():
        nome = f"**{r['playername']}**" if r["playerid"] == ZEST else r["playername"]
        md.append(f"| {i + 1} | {nome} | {NOMES[r['position']]} | {r['teamname']} | {int(r['jogos'])} | {_c(r['nota_rota'])} |")

    # 3. do que é feita
    md += ["", "## 3. Do que a nota dele é feita", "",
           "Média por jogo no CBLOL 2026, contra a média dos outros tops do CBLOL (desvios entre os tops com 20+ jogos):", "",
           "| Métrica | Zest | Outros tops | Posto entre os tops |", "|---|--:|--:|--:|"]
    for c in [c for c in ROTA if c in ROTULOS]:
        m = tops.groupby("playerid").filter(lambda g: len(g) >= 20).groupby("playerid")[c].mean()
        pz = int((m > m[ZEST]).sum() + 1)
        md.append(f"| {ROTULOS[c]} | {_c(m[ZEST])} | {_c(m.drop(ZEST).mean())} | {pz}º de {len(m)} |")

    # 4. confronto direto
    rival = p[["gameid", "position", "side", "playername", "teamname", "nota_rota", "gold_diff15"]].copy()
    rival["side"] = rival["side"].map({"Blue": "Red", "Red": "Blue"})
    zz = z.merge(rival.rename(columns={"playername": "rival", "teamname": "time_rival", "nota_rota": "nota_rival",
                                       "gold_diff15": "_g"}), on=["gameid", "position", "side"])
    h2h = zz.groupby(["rival", "time_rival"]).agg(jogos=("win", "size"), vitorias=("win", "sum"),
                                                  nota=("nota_rota", "mean"), ouro15=("gold_diff15", "mean"),
                                                  na_frente=("gold_diff15", lambda s: (s > 0).mean())).reset_index()
    h2h = h2h[h2h["jogos"] >= 4].sort_values("jogos", ascending=False)
    md += ["", "## 4. Contra cada top (4+ jogos, todas as competições de 2026)", "",
           "| Rival | Time | Jogos | Vitórias da LØS | Nota de rota do Zest | Ouro aos 15 | Jogos na frente aos 15 |",
           "|---|---|--:|--:|--:|--:|--:|"]
    for _, r in h2h.iterrows():
        md.append(f"| {r['rival']} | {r['time_rival']} | {int(r['jogos'])} | {int(r['vitorias'])} | {_c(r['nota'])} | "
                  f"{r['ouro15']:+.0f} | {r['na_frente']:.0%} |")

    # 5. por competição
    zcomp = z.copy()
    zcomp["etapa"] = np.where(zcomp["league"] == "CBLOL", "CBLOL " + zcomp["split"].fillna("").replace("", "etapa sem nome (set.–out.)"),
                              np.where(zcomp["mundial"], "Mundial", zcomp["league"]))
    ord_ = zcomp.groupby("etapa")["date"].min().sort_values().index
    md += ["", "## 5. Ao longo do ano", "", "| Etapa | Jogos | Vitórias | Nota de rota | Ouro aos 15 | Posto entre os tops da etapa |",
           "|---|--:|--:|--:|--:|--:|"]
    for e in ord_:
        g = zcomp[zcomp["etapa"] == e]
        if e == "Mundial":
            base = p[p["mundial"] & (p["position"] == "top")]
        elif e.startswith("CBLOL"):
            base = cb[(cb["position"] == "top") & (cb["split"].fillna("").replace("", "etapa sem nome (set.–out.)") == e[6:])]
        else:
            base = p[(p["league"] == e) & (p["position"] == "top")]
        a = _agrega(base, ["playerid"], prior)
        a = a[a["jogos"] >= min(5, len(g))]
        pz = int((a["nota_rota"] > a.loc[a["playerid"] == ZEST, "nota_rota"].iat[0]).sum() + 1)
        md.append(f"| {e} | {len(g)} | {int(g['win'].sum())} | {_c(_encolhe(g['nota_rota'].dropna().values, prior))} | "
                  f"{g['gold_diff15'].mean():+.0f} | {pz}º de {len(a)} |")

    # 6. história
    h = historico()
    _grafico_hist(h, SAIDA / "6_nota_rota_historia.png")
    o = h.sort_values("nota_rota", ascending=False).reset_index(drop=True)
    pz = int(o.index[o["zest"] & (o["ano"] == 2026)][0] + 1)
    md += ["", "## 6. Na história do CBLOL", "",
           "Nota de rota treinada ano a ano em todos os jogos profissionais daquele ano (a régua acompanha o jogo de cada "
           f"época). Tops da liga brasileira com 20+ jogos no ano: Zest 2026 é o **{pz}º de {len(o)}**.", "",
           "![nota de rota na história](zest/6_nota_rota_historia.png)", "",
           "| # | Top | Ano | Time | Jogos | Vitórias | Nota de rota |", "|--:|---|--:|---|--:|--:|--:|"]
    for i, r in o.head(10).iterrows():
        nome = f"**{r['playername']}**" if r["zest"] else r["playername"]
        md.append(f"| {i + 1} | {nome} | {r['ano']} | {r['teamname']} | {int(r['jogos'])} | {r['vitorias'] / r['jogos']:.0%} | {_c(r['nota_rota'])} |")
    for corte in (40, 60):
        oo = o[o["jogos"] >= corte].reset_index(drop=True)
        pz = int(oo.index[oo["zest"] & (oo["ano"] == 2026)][0] + 1)
        md.append(f"\nCom {corte}+ jogos: Zest {pz}º de {len(oo)}" + (f"; 1º é {oo.iloc[0]['playername']} {oo.iloc[0]['ano']}." if pz > 1 else "."))
    (REPORTS_DIR / "zest_nota_rota.md").write_text("\n".join(md), encoding="utf8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
