"""Feisty, meio da LØS em 2026: as mesmas réguas do Zest (lolflex/zest.py e zest_rota.py), em versão curta.

A régua principal é a nota composta, que não usa vitória: desvios contra os meios da mesma liga e ano em ouro, XP e CS
de vantagem aos 15, KDA, dano por minuto e parcela do dano. A nota de rota entra como apoio (os pesos dela vêm de prever
vitória). Vira reports/feisty.md e reports/feisty/. Rode no WSL: wsl.sh -m lolflex.feisty
"""
import numpy as np
import pandas as pd

from .config import REPORTS_DIR
from .nota_pro import _c, carregar as carregar_ano, notas
from .zest import (COMPOSTO, MIN_TEMPORADA, OUTRAS, ROTULO, ZEST, _grafico, _v, carregar, carreira, mundial_tops_br,
                   reamostragem, tops_br)
from .zest_rota import _agrega, historico

FEISTY = "oe:player:d1ae0e2f9f3ac1e0e0cdcb86504ca77"
SAIDA = REPORTS_DIR / "feisty"


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    d = carregar()
    b = tops_br(d, "mid", FEISTY)
    eu = b[b["zest"] & (b["ano"] == 2026)].iloc[0]
    r = reamostragem(d, b, pos="mid", pid=FEISTY)
    car = carreira(d, "mid", FEISTY)
    mt = mundial_tops_br(d, "mid", FEISTY)
    _grafico(b, "composto", f"Meios do CBLOL ({MIN_TEMPORADA}+ jogos no ano), nota composta contra os meios do mesmo ano",
             SAIDA / "1_cblol_composto.png", rotulo="Feisty 2026")
    ordem = b.sort_values("composto", ascending=False).reset_index(drop=True)
    pz = int(ordem.index[ordem["zest"] & (ordem["ano"] == 2026)][0] + 1)
    zest = tops_br(d, "top", ZEST)
    zc = zest[zest["zest"] & (zest["ano"] == 2026)].iloc[0]

    md = ["# Feisty: a outra perda da LØS", "",
          "Gerado por `python -m lolflex.feisty` (no WSL: `wsl.sh -m lolflex.feisty`). Mesmas réguas do Zest "
          "(`reports/zest.md`, `reports/zest_nota_rota.md`), com os meios. Régua principal: a nota composta, que não usa "
          "vitória (" + ", ".join(ROTULO[m] for m in COMPOSTO) + ", contra os meios da mesma liga e ano).", "",
          "## Na história do CBLOL", "",
          f"Meios da liga brasileira com {MIN_TEMPORADA}+ jogos no ano, 2016–2026: Feisty 2026 é o **{pz}º de {len(ordem)}** "
          f"na nota composta ({_c(eu['composto'])}). Para comparar: o Zest 2026 tem {_c(zc['composto'])} entre os tops.", "",
          f"Sorteando os jogos dele com reposição: 1º em {(r == 1).mean():.0%}; entre {np.quantile(r, .05):.0f}º e "
          f"{np.quantile(r, .95):.0f}º em 90%.", ""]
    for corte in (40, 60):
        o = ordem[ordem["jogos"] >= corte].reset_index(drop=True)
        p = int(o.index[o["zest"] & (o["ano"] == 2026)][0] + 1)
        md.append(f"- {corte}+ jogos: {p}º de {len(o)}" + (f"; 1º é {o.iloc[0]['playername']} {o.iloc[0]['ano']}." if p > 1 else "."))
    md += ["", "![nota composta](feisty/1_cblol_composto.png)", "",
           "| # | Meio | Ano | Time | Jogos | Nota |", "|--:|---|--:|---|--:|--:|"]
    for i, x in ordem.head(8).iterrows():
        nome = f"**{x['playername']}**" if x["zest"] else x["playername"]
        md.append(f"| {i + 1} | {nome} | {x['ano']} | {x['teamname']} | {int(x['jogos'])} | {_c(x['composto'])} |")
    md += ["", "Métrica a métrica (posto entre as temporadas, contra a própria temporada e em número bruto):", "",
           "| Métrica | Feisty 2026 | Desvios | Posto relativo | Posto bruto |", "|---|--:|--:|--:|--:|"]
    for m in COMPOSTO + OUTRAS:
        s = -1 if m == "mortes" else 1
        pzm = int((s * b["z_" + m] > s * eu["z_" + m]).sum() + 1)
        pb = int((s * b[m] > s * eu[m]).sum() + 1)
        md.append(f"| {ROTULO[m]} | {_v(eu[m], m)} | {_c(eu['z_' + m])} | {pzm}º | {pb}º |")
    md += ["", f"Posto de {len(b)}. Em mortes, 1º é quem morre menos.", "",
           "## Ele mesmo, de 2022 a 2026", "", "Cada temporada contra os meios da mesma liga e ano (10+ jogos, 5+ meios na "
           "comparação). O CBLOL aqui compara com os meios de 10+ jogos; na história acima, com os de 20+: por isso a nota muda.", "",
           "| Ano | Liga | Time | Jogos | Posto na nota | Nota | Ouro aos 15 | KDA | Dano/min |", "|--:|---|---|--:|--:|--:|--:|--:|--:|"]
    for _, x in car[(car["jogos"] >= 10) & (car["n_tops"] >= 5)].iterrows():
        md.append(f"| {x['ano']} | {x['league']} | {x['teamname']} | {int(x['jogos'])} | {int(x['posto_comp'])}º de {int(x['n_tops'])} | "
                  f"{_c(x['composto'])} | {_v(x['gd15'], 'gd15')} | {_c(x['kda'])} | {_v(x['dpm'], 'dpm')} |")
    md += ["", "## Mundial", "", "Meios de times brasileiros no Main Event, contra os meios do mesmo Main Event (3+ jogos):", "",
           "| Ano | Meio | Time | Jogos | Nota |", "|--:|---|---|--:|--:|"]
    for _, x in mt.iterrows():
        md.append(f"| {x['ano']} | {x['playername']} | {x['teamname']} | {int(x['jogos'])} | {_c(x['composto'])} |")
    w = d[(d["league"] == "WLDs") & (d["position"] == "mid") & (d["date"] >= "2026-10-23")]
    from .zest import campanhas, com_z
    cw = com_z(campanhas(w, ["ano", "playerid", "playername", "teamname"], FEISTY), "ano")
    cw = cw[cw["jogos"] >= 8].sort_values("composto", ascending=False).reset_index(drop=True)
    pw = int(cw.index[cw["zest"]][0] + 1)
    md += ["", f"Entre os meios do Main Event 2026 com 8+ jogos: {pw}º de {len(cw)} na nota composta "
           f"(1º {cw.iloc[0]['playername']}, {cw.iloc[0]['teamname']})." if pw > 1 else
           f"Entre os meios do Main Event 2026 com 8+ jogos: 1º de {len(cw)}.", ""]

    # nota de rota
    p, _ = notas(carregar_ano(2026), so_rota=True)
    prior = p["nota_rota"].mean()
    mids = _agrega(p[(p["league"] == "CBLOL") & (p["position"] == "mid")], ["playerid", "playername", "teamname"], prior)
    mids = mids[mids["jogos"] >= 20].sort_values("nota_rota", ascending=False).reset_index(drop=True)
    pr = int(mids.index[mids["playerid"] == FEISTY][0] + 1)
    h = historico("mid", FEISTY)
    oh = h.sort_values("nota_rota", ascending=False).reset_index(drop=True)
    ph = int(oh.index[oh["zest"] & (oh["ano"] == 2026)][0] + 1)
    md += ["## Nota de rota (apoio)", "",
           f"- CBLOL 2026, meios com 20+ jogos: {pr}º de {len(mids)} ({_c(mids.loc[pr - 1, 'nota_rota'])}); "
           + ("2º " if pr == 1 else "1º ") + f"{mids.iloc[1 if pr == 1 else 0]['playername']} ({_c(mids.iloc[1 if pr == 1 else 0]['nota_rota'])}).",
           f"- História do CBLOL, meios com 20+ jogos (nota treinada ano a ano): {ph}º de {len(oh)}; 1º "
           f"{oh.iloc[0]['playername']} {oh.iloc[0]['ano']} ({_c(oh.iloc[0]['nota_rota'])}).", ""]
    for corte in (40, 60):
        o = oh[oh["jogos"] >= corte].reset_index(drop=True)
        q = int(o.index[o["zest"] & (o["ano"] == 2026)][0] + 1)
        md.append(f"- Com {corte}+ jogos: {q}º de {len(o)}" + (f"; 1º é {o.iloc[0]['playername']} {o.iloc[0]['ano']}." if q > 1 else "."))
    md += ["", "## Fatos de fora dos dados (conferir antes de gravar)", "",
           "- Feisty é coreano. Contrato com a LØS até 16/11/2026. Acordo verbal com a GIANTX (LEC 2027) noticiado pela "
           "Sheep Esports; FIESTA (ex-Vitality) seria o substituto. Ackerman (suporte) teria ido para a Team Liquid.", "",
           "Fontes: [Sheep Esports, Feisty](https://www.sheepesports.com/en/articles/sources-feisty-reaches-verbal-agreement-with-giantx/en), "
           "[Sheep Esports, FIESTA](https://www.sheepesports.com/en/articles/sources-fiesta-set-to-join-los-for-cblol-2027-season/en), "
           "[Strafe](https://www.strafe.com/br/news/read/fiesta-teria-acordo-verbal-com-a-los-para-o-cblol-2027/), "
           "[Sheep Esports, CBLOL 2027](https://www.sheepesports.com/en/lol/transfers/cblol).", ""]
    (REPORTS_DIR / "feisty.md").write_text("\n".join(md), encoding="utf8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
