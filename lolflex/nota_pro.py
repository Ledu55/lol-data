"""A nota do vídeo "Quem carregou?" (lolflex/score.py) aplicada às partidas profissionais de 2026, com foco no Zest.

Mesmo método do score.py: por rota, regressão logística que prevê a vitória pelas métricas do jogador; nota da partida
= 10 x P(vitória) fora da amostra (GroupKFold por partida); nota do jogador = média com 10 partidas "fantasmas" na média.
O modelo é retreinado nos jogos profissionais: os pesos da solo queue não servem, porque o Oracle's Elixir não tem solo
kills, maior vantagem de CS ou de nível, nem dano a objetivos (usa dano a torres). Vira reports/nota_pro2026.md.
Rode no WSL: wsl.sh -m lolflex.nota_pro
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import REPORTS_DIR
from .worlds import INICIO_MAIN, OE_DIR
from .zest import ZEST

SHRINK_K = 10
COMPLETA = ["kda", "deaths_pm", "gold_pm", "cs_pm", "dmg_pm", "vision_pm", "obj_dmg_pm", "kp", "dmg_share",
            "dmg_taken_share", "gold_pm_diff", "cs_pm_diff", "dmg_pm_diff", "vision_pm_diff", "cs10", "plates"]
ROTA = ["cs10", "vision_adv", "plates", "gold_diff10", "xp_diff10", "cs_diff10", "gold_diff15", "xp_diff15", "cs_diff15"]
MIN_TEMPORADA = 40
MIN_MUNDIAL = 8
NOMES = {"top": "top", "jng": "caçador", "mid": "meio", "bot": "atirador", "sup": "suporte"}


def carregar(ano: int = 2026) -> pd.DataFrame:
    d = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False)
    p = d[d["position"] != "team"].copy()
    m = p["gamelength"] / 60
    p["kda"] = (p["kills"] + p["assists"]) / p["deaths"].clip(lower=1)
    p["deaths_pm"] = p["deaths"] / m
    p["gold_pm"] = p["earned gpm"]
    p["cs_pm"] = p["cspm"]
    p["dmg_pm"] = p["dpm"]
    p["vision_pm"] = p["vspm"]
    p["obj_dmg_pm"] = p["damagetotowers"] / m
    p["kp"] = (p["kills"] + p["assists"]) / p["teamkills"].replace(0, np.nan)
    p["dmg_share"] = p["damageshare"]
    p["dmg_taken_share"] = p["damagetakenperminute"] / p.groupby(["gameid", "side"])["damagetakenperminute"].transform("sum")
    p["cs10"] = p["csat10"]
    p["plates"] = p["turretplates"]
    for a, b in [("gold_pm", "gold_pm_diff"), ("cs_pm", "cs_pm_diff"), ("dmg_pm", "dmg_pm_diff"), ("vision_pm", "vision_pm_diff")]:
        rival = p[["gameid", "position", "side", a]].copy()
        rival["side"] = rival["side"].map({"Blue": "Red", "Red": "Blue"})
        p = p.merge(rival.rename(columns={a: "_r"}), on=["gameid", "position", "side"], how="left")
        p[b] = p[a] - p["_r"]
        p = p.drop(columns="_r")
    p["vision_adv"] = p["vision_pm_diff"]
    p = p.rename(columns={"golddiffat10": "gold_diff10", "xpdiffat10": "xp_diff10", "csdiffat10": "cs_diff10",
                          "golddiffat15": "gold_diff15", "xpdiffat15": "xp_diff15", "csdiffat15": "cs_diff15"})
    p["win"] = p["result"]
    p["mundial"] = (p["league"] == "WLDs") & (p["date"] >= INICIO_MAIN[ano])
    return p


def _ajuste(d: pd.DataFrame, cols: list[str]):
    cols = [c for c in cols if d[c].notna().mean() > 0.8]
    X = d[cols].astype(float).fillna(d[cols].median())
    y = d["win"].to_numpy()
    oof = np.zeros(len(d))
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups=d["gameid"]):
        mod = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=2000)).fit(X.iloc[tr], y[tr])
        oof[te] = mod.predict_proba(X.iloc[te])[:, 1]
    final = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=2000)).fit(X, y)
    pesos = pd.Series(final[-1].coef_[0], index=cols).sort_values(key=abs, ascending=False)
    return oof, roc_auc_score(y, oof), pesos, cols


def notas(p: pd.DataFrame, so_rota: bool = False):
    p = p.copy()
    p["nota"] = np.nan
    p["nota_rota"] = np.nan
    info = {}
    for pos, d in p.groupby("position"):
        if so_rota:
            auc = w = cols = None
        else:
            oof, auc, w, cols = _ajuste(d, COMPLETA)
            p.loc[d.index, "nota"] = 10 * oof
        dl = d[d["gold_diff15"].notna()]
        oof_l, auc_l, w_l, cols_l = _ajuste(dl, ROTA)
        p.loc[dl.index, "nota_rota"] = 10 * oof_l
        info[pos] = {"auc": auc, "auc_rota": auc_l, "pesos": w, "pesos_rota": w_l, "cols": cols, "cols_rota": cols_l}
    return p, info


def agrega(p: pd.DataFrame, chave) -> pd.DataFrame:
    out = []
    for col in ("nota", "nota_rota"):
        prior = p[col].mean()
        g = p.dropna(subset=[col]).groupby(chave)[col].agg(["mean", "count"])
        g[col] = (g["count"] * g["mean"] + SHRINK_K * prior) / (g["count"] + SHRINK_K)
        out.append(g[[col]].assign(**{f"{col}_bruta": g["mean"]}))
    v = p.groupby(chave).agg(jogos=("win", "size"), vitorias=("win", "sum"),
                             nota_vit=("nota", lambda s: s[p.loc[s.index, "win"] == 1].mean()),
                             nota_der=("nota", lambda s: s[p.loc[s.index, "win"] == 0].mean()))
    return pd.concat(out + [v], axis=1).reset_index()


def _linha(r, destaque=False):
    nome = f"**{r['playername']}**" if destaque else r["playername"]
    return (f"| {nome} | {r['teamname']} | {r['liga']} | {int(r['jogos'])} | {r['vitorias'] / r['jogos']:.0%} | "
            f"{_c(r['nota'])} | {_c(r['nota_rota'])} |")


def _c(v) -> str:
    return f"{v:.2f}".replace(".", ",")


def main() -> None:
    p, info = notas(carregar())
    # liga e time principais de cada jogador no ano
    princ = (p.groupby(["playerid", "league", "teamname"]).size().rename("n").reset_index()
             .sort_values("n").drop_duplicates("playerid", keep="last").rename(columns={"league": "liga"}))
    tempo = agrega(p, ["playerid", "playername", "position"]).merge(princ[["playerid", "liga", "teamname"]], on="playerid")
    tempo = tempo[tempo["jogos"] >= MIN_TEMPORADA]
    mund = agrega(p[p["mundial"]], ["playerid", "playername", "position", "teamname"]).assign(liga="Mundial")
    mund = mund[mund["jogos"] >= MIN_MUNDIAL]
    cb = agrega(p[p["league"] == "CBLOL"], ["playerid", "playername", "position", "teamname"]).assign(liga="CBLOL")
    cb = cb[cb["jogos"] >= MIN_TEMPORADA]

    z = p[p["playerid"] == ZEST]
    eu_t = tempo[tempo["playerid"] == ZEST].iloc[0]
    eu_m = mund[mund["playerid"] == ZEST].iloc[0]
    eu_c = cb[cb["playerid"] == ZEST].iloc[0]

    def posto(tab, col, eu, mesma_rota=True):
        t = tab[tab["position"] == eu["position"]] if mesma_rota else tab
        return int((t[col] > eu[col]).sum() + 1), len(t)

    tops_m = mund[mund["position"] == "top"]
    vit_top = p[(p["position"] == "top") & (p["win"] == 1)]
    der_top = p[(p["position"] == "top") & (p["win"] == 0)]

    md = ["# A nota do \"Quem carregou?\" nas partidas profissionais de 2026", "",
          "Gerado por `python -m lolflex.nota_pro` (no WSL: `wsl.sh -m lolflex.nota_pro`). Fonte: Oracle's Elixir 2026, "
          f"{p['gameid'].nunique()} jogos de {p['league'].nunique()} competições.", "",
          "## Método", "",
          "O mesmo do vídeo (`lolflex/score.py`): por rota, regressão logística que prevê a vitória pelas métricas do jogador; "
          "nota da partida = 10 × chance de vitória, calculada fora da amostra; nota do jogador = média com 10 partidas "
          "\"fantasmas\" na média geral. Duas notas: a **completa** e a **de rota** (só o começo de jogo contra o rival direto).", "",
          "Diferenças forçadas pelos dados: o modelo é retreinado nos jogos profissionais (os pesos da solo queue não se "
          "aplicam), sem solo kills, maior vantagem de CS e de nível; \"dano a objetivos\" vira dano a torres. Ninguém pode "
          "comparar estes números com as notas do vídeo.", "",
          "| Rota | Acerto da completa (AUC) | Acerto da de rota (AUC) | Pesos maiores da completa |", "|---|--:|--:|---|"]
    for pos in ["top", "jng", "mid", "bot", "sup"]:
        i = info[pos]
        md.append(f"| {NOMES[pos]} | {i['auc']:.2f} | {i['auc_rota']:.2f} | "
                  + ", ".join(f"{k} {v:+.2f}" for k, v in i["pesos"].head(4).items()) + " |")
    md += ["", "Como no vídeo, a nota completa lê o placar: acerta o vencedor quase sempre. A de rota depende menos do resultado.", "",
           "**Lobby.** A nota compara cada um com quem estava no mesmo jogo. Nota de CBLOL e nota de LCK não estão na mesma "
           "régua: o mesmo jogador vale mais contra adversários mais fracos. O Mundial é o único lobby comum.", "",
           "## Zest", "",
           "| Recorte | Jogos | Vitórias | Nota completa | Posto entre os tops | Nota de rota | Posto entre os tops |",
           "|---|--:|--:|--:|--:|--:|--:|"]
    for rot, tab, eu in (("Temporada inteira (todas as ligas)", tempo, eu_t), ("CBLOL", cb, eu_c), ("Mundial (Main Event)", mund, eu_m)):
        a, n = posto(tab, "nota", eu)
        b, _ = posto(tab, "nota_rota", eu)
        md.append(f"| {rot} | {int(eu['jogos'])} | {eu['vitorias'] / eu['jogos']:.0%} | {_c(eu['nota'])} | {a}º de {n} | "
                  f"{_c(eu['nota_rota'])} | {b}º de {n} |")
    a, n = posto(tempo, "nota", eu_t, mesma_rota=False)
    md += ["", f"Entre todos os {n} jogadores de qualquer rota com {MIN_TEMPORADA}+ jogos em 2026, a nota completa do Zest é a {a}ª.", "",
           "**Separando do placar.** A nota completa segue a vitória; por isso vale olhar vitórias e derrotas em separado:", "",
           f"- Nas vitórias, nota média {_c(z.loc[z['win'] == 1, 'nota'].mean())}; a dos tops em vitórias é {_c(vit_top['nota'].mean())}.",
           f"- Nas derrotas, {_c(z.loc[z['win'] == 0, 'nota'].mean())}; a dos tops em derrotas é {_c(der_top['nota'].mean())}.", ""]

    md += ["## Mundial: o único lobby comum", "",
           f"Tops do Main Event com {MIN_MUNDIAL}+ jogos, nota completa (ordem) e de rota:", "",
           "| Top | Time | | Jogos | Vitórias | Nota | Nota de rota |", "|---|---|---|--:|--:|--:|--:|"]
    for _, r in tops_m.sort_values("nota", ascending=False).iterrows():
        md.append(_linha(r, r["playerid"] == ZEST))
    md += ["", "Ordem pela nota de rota:", ""]
    md.append(", ".join(f"{i + 1}. {r['playername']} ({_c(r['nota_rota'])})"
                        for i, (_, r) in enumerate(tops_m.sort_values("nota_rota", ascending=False).iterrows())))
    a, n = posto(mund, "nota", eu_m, mesma_rota=False)
    b, _ = posto(mund, "nota_rota", eu_m, mesma_rota=False)
    md += ["", f"Entre os {n} jogadores do Main Event com {MIN_MUNDIAL}+ jogos, de qualquer rota: {a}º na nota completa e "
           f"{b}º na de rota.", "",
           "## Temporada: os tops com mais nota em 2026", "",
           f"Tops com {MIN_TEMPORADA}+ jogos em todas as ligas. Lembrete: cada nota é contra o próprio lobby.", "",
           "| Top | Time | Liga | Jogos | Vitórias | Nota | Nota de rota |", "|---|---|---|--:|--:|--:|--:|"]
    tt = tempo[tempo["position"] == "top"].sort_values("nota", ascending=False)
    for _, r in tt.head(12).iterrows():
        md.append(_linha(r, r["playerid"] == ZEST))
    md += ["", "Ligas principais, melhor top de cada uma pela nota completa:", "",
           "| Top | Time | Liga | Jogos | Vitórias | Nota | Nota de rota |", "|---|---|---|--:|--:|--:|--:|"]
    for liga in ["LCK", "LPL", "LEC", "LCS", "CBLOL", "LCP"]:
        t = tt[tt["liga"] == liga]
        if len(t):
            md.append(_linha(t.iloc[0], t.iloc[0]["playerid"] == ZEST))
    md += ["", "## CBLOL 2026", "", f"Todos com {MIN_TEMPORADA}+ jogos no CBLOL, as 10 maiores notas completas:", "",
           "| Jogador | Time | | Jogos | Vitórias | Nota | Nota de rota |", "|---|---|---|--:|--:|--:|--:|"]
    for _, r in cb.sort_values("nota", ascending=False).head(10).iterrows():
        md.append(_linha(pd.Series({**r.to_dict(), "playername": f"{r['playername']} ({NOMES[r['position']]})"}),
                         r["playerid"] == ZEST))
    a, n = posto(cb, "nota", eu_c, mesma_rota=False)
    md += ["", f"Zest: {a}º de {n} no CBLOL entre todas as rotas.", ""]
    (REPORTS_DIR / "nota_pro2026.md").write_text("\n".join(md), encoding="utf8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
