"""O dano baixo do Duduhh em 2026 é dele ou do time? Hipótese: a LØS jogava pelo top (Zest) e pelo mid (Feisty).

Quatro medidas, todas na primeira divisão brasileira (CBLOL e LTA Sul 2025), jogos do Oracle's Elixir:
A. A divisão do dano na LØS 2026 contra a média da liga, por rota.
B. Na história (2016-2026), temporadas de atirador com 15+ jogos: quanto a parcela de dano do atirador cai quando top e
   mid do time ficam com mais dano. Onde o Duduhh fica em relação ao esperado.
C. Campeões: a parcela de dano esperada para os campeões que ele jogou (média dos outros atiradores de 2026 com o mesmo
   campeão) contra a que ele teve.
D. Eficiência (parcela de dano ÷ parcela de ouro) e a nota sem as métricas de parcela (% dano, % ouro, part. abates).

Uso: python -m lolflex.duduhh → reports/duduhh.md
"""
import glob

import numpy as np
import pandas as pd

from .config import DATA_DIR, REPORTS_DIR
from .geracao import INDIVIDUAIS, PROMOCAO
from .potencial import carregar, temporadas_t1

T1 = ("CBLOL", "LTA S")
ALVO = "duduhh"
TIME = "LØS"


def _jogos() -> pd.DataFrame:
    cols = ["gameid", "league", "year", "teamname", "position", "playername", "champion", "damageshare",
            "earnedgoldshare"]
    partes = []
    for f in sorted(glob.glob(str(DATA_DIR / "oe" / "*.csv"))):
        d = pd.read_csv(f, low_memory=False, usecols=lambda c: c in cols)
        partes.append(d[d.league.isin(T1) & (d.position != "team")])
    d = pd.concat(partes, ignore_index=True)
    return d[~pd.Series(list(zip(d.league, d.year)), index=d.index).isin(PROMOCAO)]


def run() -> str:
    d = carregar()  # com a chave do jogador
    d = d[d.league.isin(T1)]
    champ = _jogos()[["gameid", "playername", "champion"]]
    d = d.merge(champ, on=["gameid", "playername"], how="left")
    out = ["# O dano do Duduhh em 2026: dele ou do time?", "",
           "Gerado por `python -m lolflex.duduhh`. Ver o docstring do módulo.", ""]

    # A. Divisão do dano por rota.
    a = d[d.year == 2026]
    liga = a.groupby("position").damageshare.mean()
    los = a[a.teamname == TIME].groupby("position").damageshare.mean()
    tab = pd.DataFrame({"LØS": los, "liga": liga}).reindex(["top", "jng", "mid", "bot", "sup"]).mul(100).round(1)
    tab["diferença"] = (tab["LØS"] - tab["liga"]).round(1)
    out += ["## A. Divisão do dano em 2026 (% do dano do time)", "", tab.to_markdown(), ""]

    # B. Histórico: atirador contra top+mid do mesmo time, por temporada.
    piv = d.pivot_table(index=["gameid", "teamname"], columns="position", values="damageshare", aggfunc="first")
    piv["topmid"] = piv["top"] + piv["mid"]
    bots = d[d.position == "bot"][["gameid", "teamname", "year", "chave", "damageshare", "earnedgoldshare"]]
    bots = bots.join(piv["topmid"], on=["gameid", "teamname"])
    s = bots.groupby(["year", "chave"]).agg(jogos=("gameid", "nunique"), dano=("damageshare", "mean"),
                                            ouro=("earnedgoldshare", "mean"), topmid=("topmid", "mean")).reset_index()
    s = s[s.jogos >= 15].dropna()
    coef = np.polyfit(s.topmid, s.dano, 1)
    s["esperado"] = np.polyval(coef, s.topmid)
    s["residuo"] = s.dano - s.esperado
    rho = s[["topmid", "dano"]].corr(method="spearman").iat[0, 1]
    s["quartil topmid"] = pd.qcut(s.topmid, 4, labels=["Q1 (menos)", "Q2", "Q3", "Q4 (mais)"])
    q = s.groupby("quartil topmid", observed=True).agg(temporadas=("dano", "size"),
                                                       topmid=("topmid", "mean"), dano_atirador=("dano", "mean"))
    q = (q.assign(topmid=q.topmid * 100, dano_atirador=q.dano_atirador * 100)).round(1)
    du = s[(s.chave == ALVO) & (s.year == 2026)].iloc[0]
    pct_topmid = (s.topmid < du.topmid).mean() * 100
    pct_res = (s.residuo < du.residuo).mean() * 100
    a26 = s[s.year == 2026].sort_values("residuo", ascending=False)
    out += ["## B. Quando top e mid puxam o dano, o atirador fica com menos?", "",
            f"{len(s)} temporadas de atirador (15+ jogos), 2016-2026. *topmid* = parcela de dano do top + mid do mesmo "
            f"time, nos mesmos jogos. Spearman topmid × dano do atirador: {rho:.2f}. Reta: a cada 1 p.p. a mais de "
            f"top+mid, o atirador perde {abs(coef[0]):.2f} p.p.", "",
            q.to_markdown(), "",
            f"**Duduhh 2026:** top+mid da LØS com {du.topmid * 100:.1f}% do dano (mais que {pct_topmid:.0f}% das "
            f"temporadas da história); ele ficou com {du.dano * 100:.1f}%, contra {du.esperado * 100:.1f}% esperados "
            f"pela reta. Resíduo {du.residuo * 100:+.1f} p.p., acima de {pct_res:.0f}% das temporadas.", "",
            "**Atiradores de 2026, pelo resíduo** (dano real − esperado pelo top+mid, em p.p.):", "",
            a26.assign(dano=a26.dano * 100, esperado=a26.esperado * 100, residuo=a26.residuo * 100,
                       topmid=a26.topmid * 100)[["chave", "jogos", "topmid", "dano", "esperado", "residuo"]]
            .round(1).to_markdown(index=False), ""]

    # C. Campeões.
    b26 = d[(d.year == 2026) & (d.position == "bot")]
    outros = b26[b26.chave != ALVO].groupby("champion").damageshare.agg(["mean", "size"])
    meus = b26[b26.chave == ALVO]
    cont = meus.groupby("champion").agg(jogos=("gameid", "size"), dano=("damageshare", "mean"))
    cont = cont.join(outros.rename(columns={"mean": "outros", "size": "jogos_outros"}))
    cont = cont.sort_values("jogos", ascending=False)
    comp = meus.join(outros["mean"].rename("esp"), on="champion").dropna(subset=["esp"])
    out += ["## C. Os campeões que ele jogou", "",
            f"Parcela de dano esperada = média dos outros atiradores de 2026 com o mesmo campeão. Nos {len(comp)} jogos "
            f"com campeão que outros também jogaram: esperado {comp.esp.mean() * 100:.1f}%, real "
            f"{comp.damageshare.mean() * 100:.1f}%.", "",
            cont.assign(dano=cont.dano * 100, outros=cont.outros * 100).round(1).to_markdown(), ""]

    # D. Eficiência e nota sem parcelas.
    m = temporadas_t1(d)
    m26 = m[(m.year == 2026) & (m.position == "bot")].copy()
    m26["eficiencia"] = m26.damageshare / m26.earnedgoldshare
    sem = [x for x in INDIVIDUAIS if x not in ("% dano", "% ouro", "part. abates")]
    m26["nota_sem_parcelas"] = m26[sem].mean(axis=1)
    m26 = m26.sort_values("nota_sem_parcelas", ascending=False)
    out += ["## D. Eficiência e nota sem as métricas de parcela", "",
            "*eficiência* = % do dano ÷ % do ouro (1,0 = devolve em dano o que recebe em ouro). *nota sem parcelas* = "
            f"média dos percentis sem % dano, % ouro e participação em abates ({', '.join(sem)}).", "",
            m26[["chave", "time", "jogos", "nota", "nota_sem_parcelas", "eficiencia"]].round(2).to_markdown(index=False),
            ""]
    texto = "\n".join(out)
    (REPORTS_DIR / "duduhh.md").write_text(texto, encoding="utf8")
    return texto


if __name__ == "__main__":
    print(run())
