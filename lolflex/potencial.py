"""A geração recente tem potencial para formar times melhores que as anteriores?

O percentil dentro do ano (lolflex/geracao.py) só compara cada um com os contemporâneos. Aqui, três réguas que atravessam
as gerações:

1. Idade: a temporada de cada um no CBLOL contra todas as temporadas de jogadores da mesma idade desde 2016. Quem é
   elite cedo costuma ter teto mais alto.
2. Parecidos: jogadores do passado que tiveram uma temporada parecida na mesma idade, e onde chegaram depois.
3. Régua absoluta: nos torneios internacionais, a vantagem de ouro, CS e XP aos 15 minutos contra o rival direto de
   outra região, por ano e rota, dos jogadores de times brasileiros.

Fontes: Oracle's Elixir; idade pelo Leaguepedia (Players). Uso: python -m lolflex.potencial → reports/potencial.md
"""
import glob

import numpy as np
import pandas as pd

from .config import DATA_DIR, REPORTS_DIR
from .geracao import EXTRAS, METRICAS, INDIVIDUAIS, PROMOCAO, identidades, _idade, jogadores_com_extras, nota_por_rota

NOMES = ["duduhh", "zynts", "namiru", "xyno", "fuuu", "qats", "sarolu"]
T1 = ("CBLOL", "LTA S")
INTER = ("WLDs", "MSI", "FST", "EWC", "MSS")
MIN_JOGOS = 25  # 15 deixava entrar temporadas curtas: em 2017 os times jogaram 21 partidas, em 2026, 69
COLS = ["gameid", "league", "year", "date", "playername", "teamname", "position", "result", "kills", "deaths",
        "assists", "teamkills", "damageshare", "dpm", "earnedgoldshare", "cspm", "golddiffat15", "csdiffat15",
        "xpdiffat15", "vspm", "participantid"] + EXTRAS
ROTAS = {"top": "top", "jng": "caçador", "mid": "meio", "bot": "atirador", "sup": "suporte"}


def carregar() -> pd.DataFrame:
    partes = []
    for f in sorted(glob.glob(str(DATA_DIR / "oe" / "*.csv"))):
        d = pd.read_csv(f, low_memory=False, usecols=lambda c: c in COLS)
        partes.append(jogadores_com_extras(d[d.league.isin(T1 + INTER)]))
    d = pd.concat(partes, ignore_index=True)
    d = d[~pd.Series(list(zip(d.league, d.year)), index=d.index).isin(PROMOCAO)]
    # Só os nicks da liga brasileira: a idade dos estrangeiros dos internacionais não entra em nada.
    pagina, nasc = identidades(sorted(d[d.league.isin(T1)].playername.dropna().unique()))
    from .estreantes import _chave
    d["chave"] = [pagina.get(_chave(n), _chave(n)) for n in d.playername.fillna("")]
    d["idade"] = [_idade(nasc.get(c), y) for c, y in zip(d.chave, d.year)]
    d["kda"] = (d.kills + d.assists) / d.deaths.clip(lower=1)
    d["kp"] = (d.kills + d.assists) / d.teamkills.where(d.teamkills > 0)
    return d


def temporadas_t1(d: pd.DataFrame) -> pd.DataFrame:
    t = d[d.league.isin(T1)]
    cols = [c for c, _ in METRICAS.values()]
    m = t.groupby(["year", "position", "chave"]).agg(
        jogos=("gameid", "nunique"), time=("teamname", lambda s: s.mode().iat[0]), idade=("idade", "first"),
        **{c: (c, "mean") for c in cols}).reset_index()
    m = m[m.jogos >= MIN_JOGOS].copy()
    g = m.groupby(["year", "position"])
    for nome, (c, maior) in METRICAS.items():
        m[nome] = g[c].rank(pct=True, ascending=maior).mul(100)
    m["nota"] = nota_por_rota(m)
    m["rank_rota"] = g.nota.rank(ascending=False).astype(int)
    m["n_rota"] = g.nota.transform("size")
    return m


def sec_idade(m: pd.DataFrame) -> str:
    c = m.dropna(subset=["idade"])
    linhas = []
    for nome in NOMES:
        for _, r in c[c.chave == nome].iterrows():
            mesma = c[c.idade == r.idade]
            ate = c[c.idade <= r.idade]
            linhas.append({"jogador": nome, "ano": r.year, "idade": int(r.idade), "time": r.time, "jogos": r.jogos,
                           "nota": round(r.nota), "posição na rota": f"{r.rank_rota}º de {r.n_rota}",
                           "percentil entre mesma idade": round((mesma.nota < r.nota).mean() * 100),
                           "temporadas com essa idade": len(mesma),
                           "percentil entre até essa idade": round((ate.nota < r.nota).mean() * 100)})
    tab = pd.DataFrame(linhas)
    jovens = c[c.idade <= 20].sort_values("nota", ascending=False).head(15)
    jovens = jovens.assign(nota=jovens.nota.round(), idade=jovens.idade.astype(int),
                           posição=[f"{a}º de {b}" for a, b in zip(jovens.rank_rota, jovens.n_rota)])
    curva = c.groupby(c.idade.clip(17, 27).astype(int)).agg(temporadas=("nota", "size"),
                                                              nota_média=("nota", "mean"),
                                                              p90=("nota", lambda s: s.quantile(.9))).round()
    sem = sorted(set(NOMES) - set(c.chave))
    return "\n".join([
        "## 1. Comparados à mesma idade", "",
        f"Temporadas de CBLOL (e LTA Sul 2025) com {MIN_JOGOS}+ jogos, 2016-2026, com data de nascimento: {len(c)} de "
        f"{len(m)}. Nota = média dos percentis na rota e no ano (métricas de geracao.NOTA_POR_ROTA). Idade = a que o jogador completa no ano.", "",
        "**A curva da idade** (todas as temporadas):", "", curva.to_markdown(), "",
        "**Os casos escolhidos:**", "", tab.to_markdown(index=False), "",
        (f"Sem temporada de {MIN_JOGOS}+ jogos na primeira divisão: {', '.join(sem)}." if sem else ""), "",
        "**As 15 melhores temporadas de jogadores com até 20 anos:**", "",
        jovens[["chave", "year", "idade", "position", "time", "jogos", "nota", "posição"]].to_markdown(index=False), ""])


def sec_parecidos(m: pd.DataFrame) -> str:
    """Para cada caso, os do passado com temporada na mesma rota, idade ±1 e nota ±8 até 2023, e a carreira deles."""
    c = m.dropna(subset=["idade"])
    carreira = c.groupby("chave").agg(pico=("nota", "max"), temporadas=("nota", "size"), ultimo=("year", "max"),
                                      melhor_rank=("rank_rota", "min"))
    out = []
    for nome in NOMES:
        r = c[c.chave == nome].sort_values("year")
        if r.empty:
            continue
        r = r.iloc[-1]
        par = c[(c.position == r.position) & (c.idade.between(r.idade - 1, r.idade + 1)) &
                (c.nota.between(r.nota - 8, r.nota + 8)) & (c.year <= 2023) & (c.chave != nome)]
        par = par.drop_duplicates("chave").join(carreira, on="chave")
        if par.empty:
            out.append(f"**{nome}** ({int(r.idade)} anos, nota {r.nota:.0f}): nenhum parecido até 2023.")
            continue
        out.append(f"**{nome}** ({r.year}, {int(r.idade)} anos, {r.position}, nota {r.nota:.0f}): {len(par)} parecidos; "
                   f"pico mediano {par.pico.median():.0f}, {int((par.melhor_rank == 1).sum())} chegaram a 1º da rota "
                   f"num ano, {int((par.temporadas >= 4).sum())} fizeram 4+ temporadas.")
        p = par.sort_values("pico", ascending=False)[["chave", "year", "idade", "time", "nota", "pico", "melhor_rank",
                                                       "temporadas", "ultimo"]]
        out += ["", p.round().astype({"idade": int}).to_markdown(index=False), ""]
    return "\n".join(["## 2. Os parecidos do passado", "",
                      "Mesma rota, idade ±1 e nota ±8 na última temporada do caso, em temporadas até 2023 (para haver "
                      "carreira depois). *pico* = melhor nota na carreira; *melhor_rank* = melhor posição na rota num ano.",
                      "", *out, ""])


def sec_internacional(d: pd.DataFrame) -> str:
    br_times = d[d.league.isin(T1)].groupby("year").teamname.agg(set).to_dict()
    i = d[d.league.isin(INTER)].copy()
    i["br"] = [t in br_times.get(y, set()) for t, y in zip(i.teamname, i.year)]
    # Só jogos contra time de outra região (o rival direto não é brasileiro).
    jogo_br = i.groupby("gameid").br.transform("sum")
    i = i[i.br & (jogo_br == 5)]
    cols = ["golddiffat15", "csdiffat15", "xpdiffat15", "result"]
    ano = i.groupby("year").agg(jogos=("gameid", "nunique"), **{c: (c, "mean") for c in cols}).round(2)
    rota = i.groupby(["year", "position"]).golddiffat15.mean().unstack().round().reindex(columns=list(ROTAS))
    jog = i[i.chave.isin(NOMES)].groupby(["chave", "year", "league"]).agg(
        jogos=("gameid", "nunique"), **{c: (c, "mean") for c in cols}).round(2)
    melhores = i.groupby(["chave", "year", "position"]).agg(jogos=("gameid", "nunique"),
                                                             ouro15=("golddiffat15", "mean"), time=("teamname", "first"))
    melhores = melhores[melhores.jogos >= 5].sort_values("ouro15", ascending=False).head(15).round()
    return "\n".join([
        "## 3. A régua absoluta: torneios internacionais", "",
        "Jogadores de times da primeira divisão brasileira no Mundial (com Play-in), MSI, First Stand e EWC, só contra "
        "times de outras regiões. Diferenças aos 15 minutos contra o rival direto; *result* = taxa de vitória.", "",
        "**Por ano:**", "", ano.to_markdown(), "",
        "**Ouro aos 15 por rota e ano:**", "", rota.to_markdown(), "",
        "**Os casos escolhidos:**", "", jog.to_markdown() if len(jog) else "nenhum jogo internacional.", "",
        "**Os 15 melhores brasileiros no ouro aos 15 (5+ jogos num ano):**", "", melhores.to_markdown(), ""])


def sec_time_futuro(m: pd.DataFrame) -> str:
    """Por rota, os melhores com até 21 anos em 2026: no CBLOL (percentil entre a mesma idade) e na base (CD 2026)."""
    from . import geracao
    c = m.dropna(subset=["idade"])
    t1 = c[(c.year == 2026) & (c.idade <= 21)].copy()
    t1["pct_idade"] = [round((c[c.idade == i].nota < n).mean() * 100) for i, n in zip(t1.idade, t1.nota)]
    gb = geracao.carregar()
    mb = geracao.temporadas(gb)
    nasc = gb.attrs["nascimento"]
    base = mb[(mb.nivel == "base") & (mb.year == 2026)].copy()
    base["idade"] = [_idade(nasc.get(k), 2026) for k in base.chave]
    base = base[(base.idade <= 21) & ~base.chave.isin(t1.chave)]
    out = ["## 4. O time do futuro", "",
           "Por rota, quem tem até 21 anos em 2026. **CBLOL**: temporada de 2026 com "
           f"{MIN_JOGOS}+ jogos; *pct idade* = percentil entre todas as temporadas de CBLOL com a mesma idade desde 2016. "
           "**Base**: Circuito Desafiante 2026 (8+ jogos), nota = percentil entre os da base no ano; quem não "
           "tem data de nascimento no Leaguepedia fica de fora.", ""]
    for pos, nome in ROTAS.items():
        a = t1[t1.position == pos].sort_values("nota", ascending=False)
        b = base[base.position == pos].sort_values("nota", ascending=False).head(3)
        linhas = [f"- {r.chave} ({int(r.idade)}, {r.time}): CBLOL nota {r.nota:.0f}, {r.rank_rota}º de {r.n_rota}, "
                  f"pct idade {r.pct_idade}" for r in a.itertuples()]
        linhas += [f"- {r.chave} ({int(r.idade)}, {r.time}): base nota {r.nota:.0f}, {r.jogos} jogos" for r in b.itertuples()]
        out += [f"**{nome}**", "", *(linhas or ["- ninguém"]), ""]
    return "\n".join(out)


def times_jovens(m: pd.DataFrame, idade_max: int = 21) -> pd.DataFrame:
    """Por ano, o melhor de até idade_max anos em cada rota no CBLOL (15+ jogos), com o percentil entre a mesma idade.

    Quem não tem data de nascimento no Leaguepedia não entra: a rota fica vazia se só ele a preencheria."""
    c = m.dropna(subset=["idade"])
    j = c[c.idade <= idade_max].copy()
    j["pct_idade"] = [round((c[c.idade == i].nota < n).mean() * 100) for i, n in zip(j.idade, j.nota)]
    j = j.sort_values("nota", ascending=False).drop_duplicates(["year", "position"])
    return j[["year", "position", "chave", "idade", "time", "jogos", "nota", "rank_rota", "n_rota", "pct_idade"]]


def sec_geracoes(m: pd.DataFrame) -> str:
    """O time de até 21 anos de cada ano, para comparar a geração de 2026 com as passadas."""
    j = times_jovens(m)
    j.round().to_csv(DATA_DIR / "potencial_times_jovens.csv", index=False)
    rotas = list(ROTAS)
    cel = j.assign(txt=[f"{r.chave} {r.nota:.0f}" for r in j.itertuples()]).pivot(index="year", columns="position",
                                                                                      values="txt")
    cel = cel.reindex(columns=rotas).fillna("-")
    nota = j.pivot(index="year", columns="position", values="nota").reindex(columns=rotas)
    cel["rotas"] = nota.notna().sum(axis=1)
    cel["média (5 rotas, vazia = 0)"] = nota.fillna(0).mean(axis=1).round()
    cel["acima de 70"] = (nota >= 70).sum(axis=1)
    return "\n".join([
        "## 6. O time de até 21 anos de cada ano", "",
        "Por ano e rota, o jogador de até 21 anos com a maior nota no CBLOL (15+ jogos, com data de nascimento). "
        "A nota é relativa ao ano: mostra o quanto o jovem se destacou entre os contemporâneos, não a força absoluta. "
        "*média*: das 5 rotas, contando 0 na rota sem jovem; *acima de 70*: rotas com nota 70+.", "",
        cel.to_markdown(), ""])


def sec_forca_liga(d: pd.DataFrame, m: pd.DataFrame) -> str:
    """A força da liga por ano: resultado internacional e quantos estrangeiros jogaram, e de onde."""
    from .estreantes import _lista, _lotes, _todas
    paginas = sorted(set(m.chave))
    pais = {}
    for lote in _lotes(paginas):
        for r in _todas("Players", "OverviewPage,Country", _lista("OverviewPage", lote), "OverviewPage"):
            from .estreantes import _chave
            pais[_chave(r["OverviewPage"])] = r.get("Country") or ""
    mm = m.assign(pais=m.chave.map(pais).fillna(""))
    est = mm[(mm.pais != "") & (mm.pais != "Brazil")]
    imp = mm.groupby("year").agg(titulares=("chave", "size"),
                                 estrangeiros=("pais", lambda s: int(((s != "") & (s != "Brazil")).sum())),
                                 coreanos=("pais", lambda s: int((s == "South Korea").sum())),
                                 sem_pais=("pais", lambda s: int((s == "").sum())))
    imp["nota dos estrangeiros"] = est.groupby("year").nota.mean().round()

    br_times = d[d.league.isin(T1)].groupby("year").teamname.agg(set).to_dict()
    i = d[d.league.isin(INTER)].copy()
    i["br"] = [t in br_times.get(y, set()) for t, y in zip(i.teamname, i.year)]
    i = i[i.br & (i.groupby("gameid").br.transform("sum") == 5)]
    inter = i.groupby("year").agg(jogos_internacionais=("gameid", "nunique"), vitorias=("result", "mean"),
                                  ouro15=("golddiffat15", "mean"))
    inter["vitorias"] = (inter.vitorias * 100).round()
    inter["ouro15"] = inter.ouro15.round()
    inter["ouro15 (2 anos)"] = inter.ouro15.rolling(2, min_periods=1).mean().round()
    tab = imp.join(inter, how="left")
    jovens = m[m.idade <= 20].sort_values("nota", ascending=False).head(15)
    jt = jovens.merge(tab[["ouro15 (2 anos)"]], left_on="year", right_index=True)
    return "\n".join([
        "## 5. A força da liga em cada ano", "",
        "A nota é relativa ao ano: ser 2º numa liga fraca vale menos. Duas pistas da força da liga: o resultado dos "
        "times brasileiros contra outras regiões (vitórias em %, ouro aos 15 contra o rival direto) e quantos "
        f"titulares ({MIN_JOGOS}+ jogos) eram estrangeiros, com a nota média deles. País pelo Leaguepedia.", "",
        tab.to_markdown(), "",
        "**As 15 melhores temporadas de até 20 anos, com a força internacional do ano** (ouro aos 15, média de 2 anos):",
        "", jt[["chave", "year", "idade", "position", "nota", "ouro15 (2 anos)"]].round().to_markdown(index=False), ""])


def run() -> str:
    d = carregar()
    m = temporadas_t1(d)
    texto = "\n".join(["# A geração recente tem potencial para times melhores?", "",
                       "Gerado por `python -m lolflex.potencial`. Ver o docstring do módulo para as réguas.", "",
                       sec_idade(m), sec_parecidos(m), sec_internacional(d), sec_time_futuro(m),
                       sec_forca_liga(d, m), sec_geracoes(m)])
    (REPORTS_DIR / "potencial.md").write_text(texto, encoding="utf8")
    return texto


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(run())
