"""Estudo 2: a carreira do micaO em números.

Perguntas: como mudou o estilo dele, se ele crescia nos playoffs dos títulos, como foi a queda e se é verdade que ele
"sempre morre aos 20 minutos". Também separa jogos candidatos a imagens do documentário.

Fontes (veja reports/micao.md, seção Fontes):
- Leaguepedia (lolflex/leaguepedia.py): a espinha, com todas as partidas desde 2014, playoffs incluídos;
  dano só a partir de 2020.
- Oracle's Elixir (data/oe/*.csv): todos os atiradores do CBLOL, para comparar com a liga; diferenças aos 10/15 min.
- gol.gg (lolflex/golgg.py): dano dos playoffs de 2017 a 2019 e o minuto de cada morte.

Comparar sempre com uma referência: os outros atiradores do mesmo split (meta e patch), o atirador adversário na
mesma partida (ritmo do jogo) e o próprio micaO em outra fase (mesmo time e meta).
"""
import glob
import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import DATA_DIR, REPORTS_DIR

NAME = "micaO"
# Números do vídeo, preenchidos pelas seções e gravados em EXPORT_DIR/micao_data.json sem arredondar.
OUT: dict = {}
CORE = ("Yang (Felipe Zhao)", "Revolta", "tockers", "Jockster")  # o quinteto da INTZ campeã, sem ele
SUPPORTS = ("Jockster", "RedBert", "Telas", "Cavalo", "Momochi")
SEED = 7
N_PERM = 20000
# Escopo do vídeo, definido pelo usuário: só as ligas oficiais brasileiras em que ele jogou, CBLOL e CBLOL Academy.
# Ficam de fora os internacionais, o Circuito Desafiante (2025–2026) e o IDL Kings Lendas.
MAIN = ("CBLOL/", "CBLOL Academy/")
# Títulos pela lista da Mais Esports (out/2026); a seção 2 confere cada um pelo resultado da última série.
TITLES = ("CBLOL/2015 Season/Split 1", "CBLOL/2016 Season/Split 1", "CBLOL/2016 Season/Split 2",
          "CBLOL/2020 Season/Split 2")
ERAS = [  # (nome, fim exclusivo)
    ("1. INTZ campeã (2014–2017)", "2018-01-01"),
    ("2. Vivo Keyd (2018–2019)", "2019-06-01"),
    ("3. Volta à INTZ (2019–2022)", "2023-01-01"),
    ("4. Queda (2023–2024)", "2100-01-01"),
]
OBJECTIVES = ("nashor", "elder-dragon", "dragon", "inhib")


# ---------------------------------------------------------------- carga

def _era(d: pd.Series) -> pd.Series:
    out = pd.Series(ERAS[-1][0], index=d.index)
    for name, end in reversed(ERAS):
        out[d < pd.Timestamp(end)] = name
    return out


def load_lp() -> pd.DataFrame:
    """Uma linha por jogo do micaO no Leaguepedia, com o atirador adversário ao lado."""
    p = pd.read_parquet(DATA_DIR / "lp_micao_players.parquet")
    g = pd.read_parquet(DATA_DIR / "lp_micao_games.parquet")
    p = p.merge(g[["GameId", "MatchId", "N_GameInMatch", "playoffs", "Gamelength_Number", "date"]], on="GameId")
    bots = p[p.Role == "Bot"]
    me = bots[bots.is_target].copy()
    opp = bots[~bots.is_target].set_index("GameId")
    for c in ("Link", "Team", "Champion", "Gold", "Kills", "Deaths", "Assists", "DamageToChampions",
              "damageshare", "goldshare"):
        me["opp_" + c] = me.GameId.map(opp[c])
    me["win"] = me.PlayerWin.eq("Yes")
    me["minutes"] = me.Gamelength_Number
    me["kda"] = (me.Kills + me.Assists) / me.Deaths.clip(lower=1)
    me["gold_vs_opp_pm"] = (me.Gold - me.opp_Gold) / me.minutes
    me["deaths_vs_opp"] = me.Deaths - me.opp_Deaths
    me["era"] = _era(me.date)
    me["main"] = me.OverviewPage.str.startswith(MAIN)
    me["split"] = me.OverviewPage.str.replace(r" (Playoffs|Promotion|Qualifier)$", "", regex=True)
    return me.sort_values("date").reset_index(drop=True)


def load_oe() -> pd.DataFrame:
    """Linhas de atirador e de time do CBLOL, Academy e Desafiante no Oracle's Elixir."""
    cols = ["gameid", "league", "year", "split", "playoffs", "date", "side", "position", "playername", "teamname",
            "champion", "gamelength", "result", "kills", "deaths", "assists", "damageshare", "dpm",
            "earnedgoldshare", "csdiffat10", "golddiffat10", "csdiffat15", "golddiffat15",
            "deathsat10", "deathsat15", "deathsat20", "deathsat25"]
    frames = []
    for f in sorted(glob.glob(str(DATA_DIR / "oe" / "*.csv"))):
        d = pd.read_csv(f, usecols=lambda c: c in cols, low_memory=False)
        frames.append(d[d.league.isin(["CBLOL", "CBLOLA"]) & d.position.isin(["bot", "team"])])
    o = pd.concat(frames, ignore_index=True)
    o["date"] = pd.to_datetime(o.date)
    o["is_target"] = o.playername.astype(str).str.lower() == NAME.lower()
    o["lsplit"] = o.league + " " + o.year.astype(str) + " " + o.split.astype(str)
    return o


def load_golgg() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame] | None:
    paths = [DATA_DIR / f"golgg_micao_{k}.parquet" for k in ("games", "players", "events")]
    if not all(p.exists() for p in paths):
        return None
    m, p, e = (pd.read_parquet(x) for x in paths)
    # Em alguns jogos o gol.gg troca a posição dele com a do suporte: devolve "bot" a ele e a posição dele ao colega.
    wrong = p[p.is_target & (p.role != "bot")]
    for _, r in wrong.iterrows():
        mate = (p.golgg_id == r.golgg_id) & (p.side == r.side) & (p.role == "bot") & ~p.is_target
        p.loc[mate, "role"] = r.role
        p.loc[r.name, "role"] = "bot"
    # Algumas partidas vêm sem a tabela completa (sem nomes nem posições): ficam de fora.
    ok = p.groupby("golgg_id").is_target.sum().pipe(lambda s: s[s == 1].index)
    ok = ok[ok.isin(p[p.role == "bot"].groupby("golgg_id").size().pipe(lambda s: s[s == 2].index))]
    ok = ok[ok.isin(m[m.tournament.str.startswith("CBLOL")].golgg_id)]  # CBLOL e Academy (veja MAIN)
    return m[m.golgg_id.isin(ok)], p[p.golgg_id.isin(ok)], e[e.golgg_id.isin(ok)]


# ---------------------------------------------------------------- utilidades

def _fmt(x, nd=2, pct=False, sign=False):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if pct:
        return f"{x * 100:.0f}%"
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    return s.replace(".", ",")


def _table(df: pd.DataFrame) -> str:
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    rows = ["| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False)]
    return "\n".join([head, sep, *rows])


def _kda(d: pd.DataFrame) -> float:
    return (d.Kills.sum() + d.Assists.sum()) / max(d.Deaths.sum(), 1)


def perm_test(df: pd.DataFrame, value: str, flag: str, strata: str, n: int = N_PERM) -> tuple[float, float]:
    """Diferença média (flag True − False) dentro de cada estrato, ponderada pelos jogos com flag, e o p bilateral
    de uma permutação que embaralha o rótulo só dentro do estrato (mesmo time, meta e patch)."""
    d = df[[value, flag, strata]].dropna()
    groups = [(g[value].to_numpy(float), g[flag].to_numpy(bool)) for _, g in d.groupby(strata)
              if g[flag].any() and (~g[flag]).any()]
    if not groups:
        return np.nan, np.nan

    def stat(gs):
        num = den = 0.0
        for v, f in gs:
            k = f.sum()
            num += k * (v[f].mean() - v[~f].mean())
            den += k
        return num / den

    obs = stat(groups)
    rng = np.random.default_rng(SEED)
    hits = 0
    for _ in range(n):
        if abs(stat([(v, rng.permutation(f)) for v, f in groups])) >= abs(obs) - 1e-12:
            hits += 1
    return obs, (hits + 1) / (n + 1)


def league_percentile(o: pd.DataFrame, metric: str, min_games: int = 6, higher_better: bool = True) -> pd.DataFrame:
    """Percentil da média do micaO entre os atiradores do mesmo split e liga (só temporada regular)."""
    b = o[(o.position == "bot") & (o.playoffs == 0)].copy()
    agg = b.groupby(["lsplit", "playername"]).agg(v=(metric, "mean"), n=(metric, "size")).reset_index()
    agg = agg[agg.n >= min_games]
    out = []
    for ls, g in agg.groupby("lsplit"):
        me = g[g.playername.str.lower() == NAME.lower()]
        if me.empty:
            continue
        v = me.v.iloc[0]
        # 1 = o melhor do split, 0 = o pior; empates dividem a posição.
        pct = ((g.v < v).sum() + 0.5 * ((g.v == v).sum() - 1)) / (len(g) - 1)
        out.append({"lsplit": ls, "micao": v, "mediana_liga": g.v.median(),
                    "percentil": pct if higher_better else 1 - pct, "atiradores": len(g)})
    return pd.DataFrame(out)


# ---------------------------------------------------------------- seções

def sec_fontes(lp, o, gg) -> str:
    mo = o[o.is_target & (o.position == "bot")]
    lines = ["## Fontes e cobertura", "",
             f"- **Leaguepedia:** {len(lp)} partidas ({lp.date.min():%Y} a {lp.date.max():%Y}), {int(lp.playoffs.sum())} de "
             f"playoffs. Dano em {int(lp.DamageToChampions.notna().sum())} delas (só a partir de 2020); ouro em "
             f"{int(lp.Gold.notna().sum())}.",
             f"- **Oracle's Elixir:** {len(mo)} partidas dele ({int((mo.playoffs == 1).sum())} de playoffs), com dano e "
             f"diferenças aos 10/15 min, e todos os atiradores das mesmas ligas para comparar. Não tem playoffs do CBLOL de "
             f"2016 a 2019 nem nada antes de 2016."]
    if gg:
        m, p, e = gg
        dmg = p[p.is_target & p.damage.notna()].merge(m, on="golgg_id")
        deaths = e[(e.action == "kill") & (e.target.str.lower() == NAME.lower())]
        lines.append(f"- **gol.gg:** {len(m)} partidas (CBLOL a partir de 2017 e Academy), {len(dmg)} com dano, "
                     f"{len(deaths)} mortes dele com o minuto exato.")
    lines += ["", "**Escopo:** só CBLOL e CBLOL Academy, as ligas oficiais brasileiras em que ele jogou. Ficam de fora os "
              "torneios internacionais, o Circuito Desafiante (2025–2026) e o IDL Kings Lendas.", ""]
    return "\n".join(lines)


def sec_eras(lp, o) -> str:
    d = lp[lp.main]
    rows = []
    for era, g in d.groupby("era"):
        rows.append({"Era": era, "Jogos": len(g), "Vitórias": _fmt(g.win.mean(), pct=True),
                     "KDA": _fmt(_kda(g), 1), "Mortes/jogo": _fmt(g.Deaths.mean()),
                     "Part. abates": _fmt(g.kp.mean(), pct=True), "Fatia ouro": _fmt(g.goldshare.mean(), pct=True),
                     "Fatia mortes": _fmt(g.deathshare.mean(), pct=True),
                     "Ouro vs atirador rival/min": _fmt(g.gold_vs_opp_pm.mean(), 0, sign=True)})
    out = ["## 1. O estilo ao longo do tempo", "",
           "Leaguepedia, CBLOL e CBLOL Academy, temporada regular e playoffs.", "",
           _table(pd.DataFrame(rows)), ""]

    # Comparação com a liga (Oracle's Elixir, temporada regular).
    ob = o[o.position == "bot"].copy()
    ob["eff"] = ob.damageshare / ob.earnedgoldshare
    ob["deaths_pm"] = ob.deaths / (ob.gamelength / 60)
    specs = [("damageshare", "Fatia do dano", True, True), ("dpm", "Dano/min", True, False),
             ("eff", "Dano por ouro (fatia dano ÷ fatia ouro)", True, False),
             ("golddiffat15", "Ouro vs rival aos 15", True, False), ("csdiffat15", "CS vs rival aos 15", True, False),
             ("deaths_pm", "Mortes/min", False, False)]
    tabs = []
    for metric, label, hb, pct in specs:
        t = league_percentile(ob, metric, higher_better=hb)
        t["metric"] = label
        t["pct"] = pct
        tabs.append(t)
    lt = pd.concat(tabs)
    piv = lt.pivot_table(index="lsplit", columns="metric", values="percentil", aggfunc="first")
    piv = piv.reindex(sorted(piv.index, key=lambda s: (s.split()[1], s)))
    piv = piv[[s[1] for s in specs]]
    show = piv.map(lambda x: _fmt(x, pct=True)).reset_index().rename(columns={"lsplit": "Split (temporada regular)"})
    out += ["### Comparado com os atiradores da mesma liga e split",
            "",
            "Percentil entre os atiradores com 6+ jogos no split (Oracle's Elixir, temporada regular). 100% = o melhor "
            "da liga; em mortes, 100% = o que menos morre. O Academy compara com os atiradores do Academy.", "",
            _table(show), ""]

    # Médias absolutas por era (OE, regular), para a narração ter os números e não só percentis.
    mo = ob[ob.is_target].copy()
    mo["era"] = _era(mo.date)
    ab = mo.groupby("era").agg(jogos=("gameid", "size"), dano=("damageshare", "mean"), dpm=("dpm", "mean"),
                               ouro=("earnedgoldshare", "mean"), gd15=("golddiffat15", "mean"),
                               csd15=("csdiffat15", "mean")).reset_index()
    ab = pd.DataFrame({"Era": ab.era, "Jogos (OE)": ab.jogos, "Fatia dano": ab.dano.map(lambda x: _fmt(x, pct=True)),
                       "Dano/min": ab.dpm.map(lambda x: _fmt(x, 0)), "Fatia ouro": ab.ouro.map(lambda x: _fmt(x, pct=True)),
                       "Ouro vs rival aos 15": ab.gd15.map(lambda x: _fmt(x, 0, sign=True)),
                       "CS vs rival aos 15": ab.csd15.map(lambda x: _fmt(x, 1, sign=True))})
    out += ["Médias dele por era (Oracle's Elixir, 2016 em diante, temporada regular e os playoffs que a fonte tem):", "",
            _table(ab), ""]

    # Campeões por era e quanto eram do meta.
    picks = ob[ob.league == "CBLOL"].groupby(["year", "champion"]).size()
    share = picks / picks.groupby(level=0).transform("sum")
    out += ["### Campeões por era", "",
            "Os cinco mais jogados em cada era. Entre parênteses, a fatia daquele campeão entre todas as escolhas de "
            "atirador do CBLOL no mesmo ano (Oracle's Elixir, 2016+): alta = campeão do meta; baixa = escolha própria.", ""]
    for era, g in d.groupby("era"):
        top = g.groupby("Champion").agg(n=("win", "size"), w=("win", "mean")).sort_values("n", ascending=False)
        parts = []
        for champ, r in top.head(5).iterrows():
            yrs = g[g.Champion == champ].date.dt.year
            sh = [share.get((y, champ)) for y in yrs.unique() if (y, champ) in share.index]
            meta = f", meta {_fmt(np.mean(sh), pct=True)}" if sh else ""
            parts.append(f"{champ} {int(r.n)} jogos ({_fmt(r.w, pct=True)} vit.{meta})")
        out.append(f"- **{era}** ({g.Champion.nunique()} campeões): " + "; ".join(parts))
    out.append("")
    return "\n".join(out)


def _tournament_end(pages: list[str]) -> dict[str, pd.Timestamp]:
    """Data do último jogo de cada torneio no Leaguepedia, para saber se a última série dele foi a final."""
    from .leaguepedia import _get
    where = "OverviewPage IN (" + ",".join(f"'{p}'" for p in pages) + ")"
    rows = _get({"tables": "ScoreboardGames", "fields": "OverviewPage,MAX(DateTime_UTC)=last",
                 "where": where, "group_by": "OverviewPage"})
    return {r["OverviewPage"]: pd.Timestamp(r["last"]) for r in rows}


def _series_won(lp_all: pd.DataFrame, page: str) -> bool | None:
    """Ganhou a última série daquele playoff (a final, se o time chegou lá)?"""
    d = lp_all[lp_all.OverviewPage == page]
    if d.empty:
        return None
    last = d[d.date.dt.date == d.date.max().date()]
    last = last[last.MatchId == last.sort_values("date").MatchId.iloc[-1]]
    return last.win.sum() > (~last.win).sum()


def sec_playoffs(lp, o, gg) -> str:
    d = lp[lp.OverviewPage.str.startswith("CBLOL/") & ~lp.OverviewPage.str.contains("Promotion|Regional")].copy()
    out = ["## 2. Os playoffs e os quatro títulos", ""]
    rows = []
    ends = _tournament_end(sorted(d[d.playoffs].OverviewPage.unique()))
    for split, g in d.groupby("split"):
        reg, po = g[~g.playoffs], g[g.playoffs]
        if po.empty or reg.empty:  # a Pós-Temporada de 2015 (seletiva regional) não tem temporada regular
            continue
        won = _series_won(lp, split + " Playoffs")
        last_date = po.date.max()
        final = po[po.date.dt.date == last_date.date()]
        rows.append({"Split": split.replace("CBLOL/", "").replace(" Season", ""),
                     "Título": "**sim**" if split in TITLES else "não",
                     "Venceu a última série": "sim" if won else "não",
                     "Chegou à final": "sim" if (end := ends.get(split + " Playoffs")) is not None
                                       and (end - last_date).days <= 1 else "não",
                     "Jogos (reg/po)": f"{len(reg)}/{len(po)}",
                     "Mortes/jogo": f"{_fmt(reg.Deaths.mean())} → {_fmt(po.Deaths.mean())}",
                     "KDA": f"{_fmt(_kda(reg), 1)} → {_fmt(_kda(po), 1)}",
                     "Part. abates": f"{_fmt(reg.kp.mean(), pct=True)} → {_fmt(po.kp.mean(), pct=True)}",
                     "Fatia ouro": f"{_fmt(reg.goldshare.mean(), pct=True)} → {_fmt(po.goldshare.mean(), pct=True)}",
                     "Ouro vs rival/min": f"{_fmt(reg.gold_vs_opp_pm.mean(), 0, sign=True)} → "
                                          f"{_fmt(po.gold_vs_opp_pm.mean(), 0, sign=True)}",
                     "Última série": f"{final.opp_Team.iloc[0]} ({int(final.win.sum())}–{int((~final.win).sum())})"})
        OUT.setdefault("playoffs", []).append({
            "split": split, "titulo": split in TITLES, "venceu_ultima_serie": bool(won),
            "chegou_final": bool(end is not None and (end - last_date).days <= 1), "ultima_serie_adversario": final.opp_Team.iloc[0],
            "ultima_serie_placar": [int(final.win.sum()), int((~final.win).sum())],
            "ultima_serie_atirador_rival": final.opp_Link.iloc[0],
            **{f"{k}_{c}": v for k, x in (("reg", reg), ("po", po)) for c, v in (
                ("jogos", len(x)), ("mortes", x.Deaths.mean()), ("kda", _kda(x)), ("kp", x.kp.mean()),
                ("fatia_ouro", x.goldshare.mean()), ("ouro_rival_min", x.gold_vs_opp_pm.mean()))}})
    out += ["Cada célula: temporada regular → playoffs do mesmo split (Leaguepedia). Os títulos vêm da lista da Mais "
            "Esports; a coluna \"Venceu a última série\" confere pelo próprio dado.", "",
            _table(pd.DataFrame(rows)), ""]

    # Teste: a diferença playoffs − regular é maior do que o acaso dentro de cada split?
    tests = [("Deaths", "Mortes por jogo"), ("kp", "Participação em abates"), ("deathshare", "Fatia das mortes do time"),
             ("goldshare", "Fatia do ouro"), ("gold_vs_opp_pm", "Ouro vs atirador rival por minuto"),
             ("deaths_vs_opp", "Mortes a mais que o atirador rival")]
    trows = []
    for subset, label in ((d, "todos"), (d[d.split.isin(TITLES)], "só os 4 títulos"),
                          (d[~d.split.isin(TITLES)], "playoffs sem título")):
        for col, name in tests:
            diff, pval = perm_test(subset, col, "playoffs", "split")
            OUT.setdefault("testes_playoffs", {}).setdefault(label, {})[col] = {"diff": diff, "p": pval}
            pct = col in ("kp", "deathshare", "goldshare")
            trows.append({"Recorte": label, "Medida": name,
                          "Playoffs − regular": (_fmt(diff * 100, 1, sign=True) + " p.p." if pct
                                                 else _fmt(diff, 2, sign=True)) if not np.isnan(diff) else "–",
                          "p": _fmt(pval, 3)})
    out += ["### O crescimento é maior que o acaso?", "",
            "Diferença playoffs − temporada regular dentro de cada split (mesmo time e meta), ponderada pelos jogos de "
            f"playoffs. O p vem de {N_PERM:_} permutações dos rótulos dentro do split: p pequeno (< 0,05) quer dizer "
            "que embaralhar os jogos raramente produz uma diferença desse tamanho.".replace("_", "."), "",
            _table(pd.DataFrame(trows)), ""]

    # Controle pelo resultado: quem ganha morre menos, e nos playoffs ele ganhou mais.
    crow = []
    for res, g in ((True, d[d.win]), (False, d[~d.win])):
        for col, name in tests[:2] + tests[4:5]:
            diff, pval = perm_test(g, col, "playoffs", "split")
            OUT.setdefault("controle_resultado", {}).setdefault("vitorias" if res else "derrotas", {})[col] = {
                "diff": diff, "p": pval}
            pct = col == "kp"
            crow.append({"Jogos": "vitórias" if res else "derrotas", "Medida": name,
                         "Playoffs − regular": (_fmt(diff * 100, 1, sign=True) + " p.p." if pct
                                                else _fmt(diff, 2, sign=True)) if not np.isnan(diff) else "–",
                         "p": _fmt(pval, 3)})
    out += ["### Controlando pelo resultado", "",
            "Mesma conta separando vitórias de derrotas, para o efeito não ser só \"nos playoffs o time ganhou mais\".",
            "", _table(pd.DataFrame(crow)), ""]

    # Dano nos playoffs: OE (2020+) e gol.gg (2017–2019).
    if gg:
        m, p, e = gg
        gp = p[p.role == "bot"].merge(m[["golgg_id", "tournament", "playoffs", "length"]], on="golgg_id")
        team_dmg = p.groupby(["golgg_id", "side"]).damage.transform("sum")
        p = p.assign(dshare=p.damage / team_dmg)
        gp = p[p.role == "bot"].merge(m[["golgg_id", "tournament", "playoffs", "length"]], on="golgg_id")
        me = gp[gp.is_target]
        opp = gp[~gp.is_target].set_index("golgg_id")
        me = me.assign(opp_dshare=me.golgg_id.map(opp.dshare), dpm=me.damage / (me.length / 60))
        cb = me[me.tournament.str.startswith("CBLOL") & ~me.tournament.str.contains("Academy|Promotion|Rift")].copy()
        cb["split"] = cb.tournament.str.replace(" Playoffs", "")
        agg = cb.groupby(["split", "playoffs"]).agg(n=("dshare", "size"), ds=("dshare", "mean"),
                                                    ods=("opp_dshare", "mean"), dpm=("dpm", "mean")).reset_index()
        rows = []
        for split, g in agg.groupby("split"):
            if not g.playoffs.any():
                continue
            r = g.set_index("playoffs")
            OUT.setdefault("dano_playoffs", {}).setdefault("splits", []).append({
                "split": split, "reg_jogos": r.n.get(False, 0), "po_jogos": r.n.get(True, 0),
                "reg_fatia_dano": r.ds.get(False), "po_fatia_dano": r.ds.get(True),
                "reg_dpm": r.dpm.get(False), "po_dpm": r.dpm.get(True)})
            rows.append({"Split (gol.gg)": split, "Jogos (reg/po)": f"{r.n.get(False, 0)}/{r.n.get(True, 0)}",
                         "Fatia dano": f"{_fmt(r.ds.get(False), pct=True)} → {_fmt(r.ds.get(True), pct=True)}",
                         "Fatia dano do rival": f"{_fmt(r.ods.get(False), pct=True)} → {_fmt(r.ods.get(True), pct=True)}",
                         "Dano/min": f"{_fmt(r.dpm.get(False), 0)} → {_fmt(r.dpm.get(True), 0)}"})
        if rows:
            diff, pval = perm_test(cb, "dshare", "playoffs", "split")
            OUT["dano_playoffs"].update(diff=diff, p=pval)
            out += ["### Dano nos playoffs (gol.gg, 2017 em diante)", "",
                    "O Leaguepedia não tem dano antes de 2020 e o Oracle's Elixir não tem esses playoffs. Nos de 2015 e "
                    "2016 o dano não existe em nenhuma das três fontes.", "",
                    _table(pd.DataFrame(rows)), "",
                    f"Fatia do dano, playoffs − regular dentro do split: {_fmt(diff * 100, 1, sign=True)} p.p. (p = {_fmt(pval, 3)}).", ""]
    return "\n".join(out)


def sec_queda(lp, o) -> str:
    ob = o[(o.position == "bot") & o.is_target].copy()
    ob["deaths_pm"] = ob.deaths / (ob.gamelength / 60)
    by = ob.groupby("lsplit").agg(jogos=("gameid", "size"), vit=("result", "mean"), dano=("damageshare", "mean"),
                                  gd15=("golddiffat15", "mean"), csd15=("csdiffat15", "mean"),
                                  mortes=("deaths", "mean"), d=("date", "min")).sort_values("d").reset_index()
    t = pd.DataFrame({"Split": by.lsplit, "Jogos": by.jogos, "Vitórias": by.vit.map(lambda x: _fmt(x, pct=True)),
                      "Fatia dano": by.dano.map(lambda x: _fmt(x, pct=True)),
                      "Ouro vs rival aos 15": by.gd15.map(lambda x: _fmt(x, 0, sign=True)),
                      "CS vs rival aos 15": by.csd15.map(lambda x: _fmt(x, 1, sign=True)),
                      "Mortes/jogo": by.mortes.map(lambda x: _fmt(x, 1))})
    return "\n".join([
        "## 3. A queda", "",
        "Todos os splits dele no Oracle's Elixir, em ordem. A diferença aos 15 minutos contra o atirador rival é o sinal "
        "mais individual: depende pouco do time. Os percentis contra a própria liga estão na seção 1.", "",
        _table(t), ""])


def _myth_by_era(m: pd.DataFrame, kk: pd.DataFrame, long_games: pd.Series, rng) -> pd.DataFrame:
    """Mortes por jogo dele e do atirador rival em cada janela, por era, com o p do teste pareado de sinais."""
    era = pd.Series(_era(pd.to_datetime(m.date)).to_numpy(), index=m.golgg_id)
    rows = []
    for name, _ in ERAS:
        games = pd.Index(long_games[long_games.map(era) == name])
        if len(games) < 10:
            continue
        for lo, hi in ((15, 20), (20, 25), (0, 99)):
            y = kk[kk.golgg_id.isin(games) & (kk.t >= lo * 60) & (kk.t < hi * 60)]
            mine = y[y.is_target].groupby("golgg_id").size().reindex(games, fill_value=0)
            theirs = y[~y.is_target].groupby("golgg_id").size().reindex(games, fill_value=0)
            diff = (mine - theirs).to_numpy(float)
            signs = rng.choice([-1, 1], size=(N_PERM, len(diff)))
            pval = (np.sum(np.abs((signs * diff).mean(1)) >= abs(diff.mean()) - 1e-12) + 1) / (N_PERM + 1)
            OUT.setdefault("mito_por_era", []).append({
                "era": name, "jogos": len(games), "janela": [lo, None if hi == 99 else hi], "micao": mine.mean(),
                "rival": theirs.mean(), "diff": diff.mean(), "p": pval})
            rows.append({"Era": name, "Jogos": len(games), "Janela": "jogo todo" if hi == 99 else f"{lo}–{hi} min",
                         NAME: _fmt(mine.mean()), "Atirador rival": _fmt(theirs.mean()),
                         "Diferença": _fmt(diff.mean(), sign=True), "p": _fmt(pval, 3)})
    return pd.DataFrame(rows)


def sec_20min(o, gg) -> str:
    ob = o[(o.position == "bot") & (o.league == "CBLOL") & (o.gamelength >= 25 * 60)].copy()
    ob["0–10"] = ob.deathsat10
    ob["10–15"] = ob.deathsat15 - ob.deathsat10
    ob["15–20"] = ob.deathsat20 - ob.deathsat15
    ob["20–25"] = ob.deathsat25 - ob.deathsat20
    win_cols = ["0–10", "10–15", "15–20", "20–25"]
    ob["era"] = _era(ob.date)
    others_eras = ob[ob.era.isin(ob[ob.is_target].era.unique())]
    rows = []
    for (era, res), g in others_eras.groupby(["era", "result"]):
        me, ot = g[g.is_target], g[~g.is_target]
        if len(me) < 5:
            continue
        for who, x in ((NAME, me), ("outros atiradores", ot)):
            rows.append({"Era": era, "Resultado": "vitória" if res else "derrota", "Quem": who, "Jogos": len(x),
                         **{c: _fmt(x[c].mean()) for c in win_cols}})
    out = ["## 4. \"Sempre morre aos 20 minutos\"", "",
           "### Mortes por jogo em janelas de 5 minutos (Oracle's Elixir)", "",
           "CBLOL, jogos com 25 minutos ou mais (para todos terem passado pelos 20), separados por era e resultado. "
           "Comparação: todos os outros atiradores do CBLOL nas mesmas eras.", "",
           _table(pd.DataFrame(rows)), ""]
    me = ob[ob.is_target]
    ot = ob[~ob.is_target & ob.era.isin(me.era.unique())]
    me_share = me["15–20"].sum() / me[win_cols].sum().sum()
    ot_share = ot["15–20"].sum() / ot[win_cols].sum().sum()
    OUT["fatia_mortes_15_20"] = {"micao": me_share, "outros": ot_share, "jogos_micao": len(me)}
    out += [f"Das mortes dele até os 25 minutos, {_fmt(me_share, pct=True)} acontecem entre 15 e 20; nos outros "
            f"atiradores, {_fmt(ot_share, pct=True)}.", ""]

    if gg:
        m, p, e = gg
        names = p[["golgg_id", "player", "side", "role", "is_target"]].rename(columns={"side": "vside"})
        k = e[e.action == "kill"].drop(columns="side").merge(names, left_on=["golgg_id", "target"],
                                                              right_on=["golgg_id", "player"])
        k = k[k.role == "bot"].copy()
        k["min"] = k.t // 60
        long_games = m[m.length >= 25 * 60].golgg_id
        kk = k[k.golgg_id.isin(long_games)]
        n_games = len(long_games)
        bins = list(range(0, 46, 5))
        hist = []
        for who, x in ((NAME, kk[kk.is_target]), ("atirador rival, mesmos jogos", kk[~kk.is_target])):
            c = pd.cut(x.t / 60, bins, right=False).value_counts().sort_index()
            hist.append({"Quem": who, **{f"{int(b.left)}–{int(b.right)}": _fmt(v / n_games) for b, v in c.items()}})
        # Morte seguida de objetivo do adversário em até 90 s.
        obj = e[e.action.fillna("").str.contains("|".join(OBJECTIVES))][["golgg_id", "t", "side", "action"]]
        kd = k.merge(obj.rename(columns={"t": "t_obj"}), on="golgg_id")
        enemy = kd.side != kd.vside
        follow = kd[enemy & (kd.t_obj > kd.t) & (kd.t_obj <= kd.t + 90)]
        k["punida"] = k.set_index(["golgg_id", "t", "target"]).index.isin(
            follow.set_index(["golgg_id", "t", "target"]).index)
        prow = []
        rng = np.random.default_rng(SEED)
        for lo, hi, lab in ((0, 17, "antes dos 17"), (17, 24, "17–24 min"), (24, 99, "depois dos 24")):
            y = k[(k["min"] >= lo) & (k["min"] < hi)]
            a, b = y[y.is_target].punida.to_numpy(), y[~y.is_target].punida.to_numpy()
            obs = a.mean() - b.mean()
            pool = np.concatenate([a, b])
            sims = [(lambda s: s[:len(a)].mean() - s[len(a):].mean())(rng.permutation(pool)) for _ in range(5000)]
            pval = (np.sum(np.abs(sims) >= abs(obs) - 1e-12) + 1) / 5001
            OUT.setdefault("mortes_custaram_objetivo", []).append({
                "de": lo, "ate": hi, "mortes_micao": len(a), "mortes_rival": len(b), "micao": a.mean(),
                "rival": b.mean(), "p": pval})
            prow.append({"Momento da morte": lab, f"Mortes de {NAME}": len(a), "Mortes do rival": len(b),
                         f"Custaram objetivo ({NAME})": _fmt(a.mean(), pct=True),
                         "Custaram objetivo (rival)": _fmt(b.mean(), pct=True), "p": _fmt(pval, 3)})

        # Teste pareado por jogo: mortes dele − mortes do atirador rival em cada janela.
        games = pd.Index(long_games)
        trow = []
        for lo, hi in ((15, 20), (20, 25), (17, 24), (25, 30), (30, 35)):
            y = kk[(kk.t >= lo * 60) & (kk.t < hi * 60)]
            mine = y[y.is_target].groupby("golgg_id").size().reindex(games, fill_value=0)
            theirs = y[~y.is_target].groupby("golgg_id").size().reindex(games, fill_value=0)
            diff = (mine - theirs).to_numpy(float)
            signs = rng.choice([-1, 1], size=(N_PERM, len(diff)))
            pval = (np.sum(np.abs((signs * diff).mean(1)) >= abs(diff.mean()) - 1e-12) + 1) / (N_PERM + 1)
            OUT.setdefault("mito_carreira", []).append({"janela": [lo, hi], "micao": mine.mean(),
                                                        "rival": theirs.mean(), "diff": diff.mean(), "p": pval,
                                                        "jogos": len(games)})
            trow.append({"Janela": f"{lo}–{hi} min", NAME: _fmt(mine.mean()), "Atirador rival": _fmt(theirs.mean()),
                         "Diferença por jogo": _fmt(diff.mean(), sign=True), "p": _fmt(pval, 3)})
        years = pd.to_datetime(m.date).dt.year
        out += [f"### Minuto a minuto (gol.gg, {years.min()} a {years.max()}; o CBLOL a partir de 2017)", "",
                f"Mortes por jogo em cada faixa de 5 minutos, em {n_games} partidas de 25 minutos ou mais. A comparação "
                "é o atirador adversário nas mesmas partidas, que joga o mesmo ritmo de jogo.", "",
                _table(pd.DataFrame(hist)), "",
                "Teste pareado: em cada partida, mortes dele menos mortes do atirador rival na janela; o p vem de "
                f"{N_PERM:_} trocas aleatórias de sinal (se não houvesse diferença, trocar quem é quem não mudaria "
                "nada).".replace("_", "."), "", _table(pd.DataFrame(trow)), "",
                "### Por fase da carreira", "",
                "A média da carreira pode esconder uma fase. Mesmo teste pareado, separado por era (partidas de 25 "
                "minutos ou mais).", "", _table(_myth_by_era(m, kk, long_games, rng)), "",
                "### A morte custou caro?", "",
                "Fração das mortes seguidas, em até 90 segundos, de Barão, dragão, Ancião ou inibidor do time "
                "adversário. É aqui que o mito pode ser verdadeiro de outro jeito: não morrer mais, mas morrer na hora "
                "errada.", "", _table(pd.DataFrame(prow)), ""]
    return "\n".join(out)


@dataclass
class Corte:
    categoria: str
    motivo: str
    row: pd.Series


def sec_cortes(lp, o, gg) -> tuple[str, str]:
    d = lp[lp.main].copy()
    picks = o[(o.position == "bot") & (o.league == "CBLOL")].groupby("champion").size()
    my_picks = lp.Champion.value_counts()
    cortes: list[Corte] = []

    w = d[d.win].copy()
    w["carry"] = (w.Kills / w.Kills.groupby(w.GameId).transform("sum")).fillna(0)
    w["carry"] = (w.Kills + w.Assists) / w.Deaths.clip(lower=1) + 10 * w.goldshare.fillna(0.23) \
        + 20 * w.damageshare.fillna(0.27)
    for _, r in w.sort_values("carry", ascending=False).head(6).iterrows():
        cortes.append(Corte("Jogo que ele carregou",
                            f"{int(r.Kills)}/{int(r.Deaths)}/{int(r.Assists)}, fatia do ouro {_fmt(r.goldshare, pct=True)}"
                            + (f", fatia do dano {_fmt(r.damageshare, pct=True)}" if pd.notna(r.damageshare) else ""), r))

    rare = d[d.Champion.map(my_picks) <= 2]
    rare = rare.assign(liga=rare.Champion.map(picks).fillna(0))
    for _, r in rare.sort_values("liga").head(8).iterrows():
        cortes.append(Corte("Pick diferente",
                            f"{r.Champion}: {int(my_picks[r.Champion])} jogo(s) na carreira; {int(r.liga)} escolhas de "
                            f"atirador no CBLOL inteiro desde 2016 ({'vitória' if r.win else 'derrota'}, "
                            f"{int(r.Kills)}/{int(r.Deaths)}/{int(r.Assists)})", r))

    for page in TITLES:
        po = d[d.OverviewPage == page + " Playoffs"]
        if po.empty:
            continue
        final = po[po.MatchId == po.sort_values("date").MatchId.iloc[-1]]
        r = final.sort_values("N_GameInMatch").iloc[-1]
        cortes.append(Corte("Jogo do título", f"último jogo da final, {int(r.Kills)}/{int(r.Deaths)}/{int(r.Assists)} "
                                              f"de {r.Champion}", r))

    big = d[d.opp_Link.str.lower().isin(["brtt", "titan"]) & d.playoffs]
    for _, r in big.sort_values("date").iterrows():
        cortes.append(Corte("Contra os grandes", f"duelo com {r.opp_Link} ({r.opp_Champion}) nos playoffs, "
                                                 f"{'vitória' if r.win else 'derrota'}, {int(r.Kills)}/{int(r.Deaths)}/"
                                                 f"{int(r.Assists)}", r))

    low = lp[(lp.date >= "2023-01-01") & lp.main & ~lp.win].sort_values("gold_vs_opp_pm").head(4)
    for _, r in low.iterrows():
        cortes.append(Corte("O ponto mais baixo", f"{_fmt(r.gold_vs_opp_pm, 0, sign=True)} de ouro/min contra "
                                                  f"{r.opp_Link} ({r.opp_Champion}), {int(r.Kills)}/{int(r.Deaths)}/"
                                                  f"{int(r.Assists)}", r))

    myth_rows = []
    if gg:
        m, p, e = gg
        names = p[["golgg_id", "player", "side", "is_target"]]
        k = e[(e.action == "kill") & (e.target.str.lower() == NAME.lower())]
        obj = e[e.action.fillna("").str.contains("|".join(OBJECTIVES))]
        side = names[names.is_target].set_index("golgg_id").side
        for _, x in k[(k.t >= 17 * 60) & (k.t < 24 * 60)].iterrows():
            o2 = obj[(obj.golgg_id == x.golgg_id) & (obj.side != side.get(x.golgg_id)) & (obj.t > x.t)
                     & (obj.t <= x.t + 90)]
            if o2.empty:
                continue
            g = m[m.golgg_id == x.golgg_id].iloc[0]
            lost = (g.blue_win and side.get(x.golgg_id) == "red") or (not g.blue_win and side.get(x.golgg_id) == "blue")
            if lost:
                myth_rows.append((g, x, o2.iloc[0]))
    lines = ["# Cortes candidatos: micaO", "",
             "Gerado por `python -m lolflex micao` no repositório lol-data. Os números só apontam candidatos: assista "
             "antes de escolher. Minutos são do relógio do jogo.", ""]
    cats = {}
    for c in cortes:
        cats.setdefault(c.categoria, []).append(c)
    for cat, cs in cats.items():
        lines += [f"## {cat}", "", "| Data | Torneio | Confronto | Jogo da série | Campeão | Por quê | Duração |",
                  "|---|---|---|---|---|---|---|"]
        for c in cs:
            r = c.row
            lines.append(f"| {r.date:%Y-%m-%d} | {r.OverviewPage} | {r.Team} x {r.opp_Team} | {r.N_GameInMatch} | "
                         f"{r.Champion} | {c.motivo} | {int(r.minutes)}:{int(round(r.minutes % 1 * 60)):02d} |")
        lines.append("")
    if myth_rows:
        lines += ["## O mito dos 20 minutos", "",
                  "Derrotas em que ele morreu entre 17 e 24 minutos e o adversário pegou um objetivo grande em até "
                  "90 segundos (gol.gg).", "",
                  "| Data | Torneio | Confronto | Morte | Quem matou | Objetivo do rival |", "|---|---|---|---|---|---|"]
        for g, x, ob in myth_rows:
            lines.append(f"| {g.date} | {g.tournament} | {g.match} | {x.t // 60}:{x.t % 60:02d} | {x.actor} | "
                         f"{ob.action} aos {ob.t // 60}:{ob.t % 60:02d} |")
        lines.append("")
    summary = (f"## 5. Cortes para o vídeo\n\n{len(cortes) + len(myth_rows)} candidatos em "
               f"{len(cats) + bool(myth_rows)} categorias, em `data/micao_cortes.md` (copiado para "
               "`producoes/micao/pesquisa/cortes.md` no repositório de conteúdo).\n")
    return summary, "\n".join(lines)


def _lineups(min_games: int = 40) -> list[dict]:
    """Formações de cinco do CBLOL com min_games+ jogos juntos (Oracle's Elixir: 2016+, sem playoffs de 2016–2019)."""
    frames = []
    for f in sorted(glob.glob(str(DATA_DIR / "oe" / "*.csv"))):
        d = pd.read_csv(f, usecols=["gameid", "league", "year", "teamname", "playername", "position", "result"],
                        low_memory=False)
        frames.append(d[(d.league == "CBLOL") & (d.position != "team")])
    o = pd.concat(frames)
    lu = o.groupby(["gameid", "teamname"]).agg(lineup=("playername", lambda s: tuple(sorted(map(str, s)))),
                                               win=("result", "first"), year=("year", "first")).reset_index()
    lu = lu[lu.lineup.map(len) == 5]
    agg = lu.groupby("lineup").agg(jogos=("win", "size"), vitorias=("win", "mean"), de=("year", "min"),
                                   ate=("year", "max"), times=("teamname", lambda s: sorted(set(s)))).reset_index()
    agg = agg[agg.jogos >= min_games].sort_values("vitorias", ascending=False)
    return [{"jogadores": list(r.lineup), "jogos": int(r.jogos), "vitorias": float(r.vitorias), "de": int(r.de),
             "ate": int(r.ate), "times": r.times, "micao": NAME in r.lineup} for r in agg.itertuples()]


def export_numbers(lp: pd.DataFrame, o: pd.DataFrame) -> None:
    """Completa OUT com carreira, eras, parceiros e fases finais, e grava micao_data.json para o vídeo."""
    from .procedencia import gravar_export
    from .video_export import _limpo

    OUT["carreira"] = {"jogos": len(lp), "vitorias": lp.win.mean(), "de": int(lp.date.dt.year.min()),
                       "ate": int(lp.date.dt.year.max()), "jogos_playoffs": int(lp.playoffs.sum()),
                       "titulos": len(TITLES)}
    ob = o[(o.position == "bot") & o.is_target].copy()
    ob["era"] = _era(ob.date)
    eras = []
    for era, g in lp.groupby("era"):
        x = ob[ob.era == era]
        top = g.Champion.value_counts().head(4)
        eras.append({"era": era, "jogos": len(g), "vitorias": g.win.mean(), "kda": _kda(g), "mortes": g.Deaths.mean(),
                     "kp": g.kp.mean(), "fatia_ouro": g.goldshare.mean(), "ouro_rival_min": g.gold_vs_opp_pm.mean(),
                     "times": sorted(g.Team.unique()), "campeoes": [[c, int(n)] for c, n in top.items()],
                     "campeoes_vitorias": [[c, int(n), float(g[g.Champion == c].win.mean())]
                                           for c, n in g.Champion.value_counts().head(6).items()],
                     "n_campeoes": int(g.Champion.nunique()), "oe_jogos": len(x),
                     "fatia_dano": x.damageshare.mean(), "ouro_rival_15": x.golddiffat15.mean(),
                     "cs_rival_15": x.csdiffat15.mean()})
    OUT["eras"] = eras

    # Lane aos 15 contra a liga: os percentis por split (temporada regular).
    lt = league_percentile(o[o.position == "bot"], "golddiffat15")
    OUT["lane_percentil_ouro15"] = lt.to_dict("records")
    splits = ob.groupby("lsplit").agg(jogos=("gameid", "size"), vitorias=("result", "mean"),
                                      ouro_rival_15=("golddiffat15", "mean"), cs_rival_15=("csdiffat15", "mean"),
                                      mortes=("deaths", "mean"), fatia_dano=("damageshare", "mean"),
                                      inicio=("date", "min")).sort_values("inicio").reset_index()
    splits["inicio"] = splits.inicio.dt.strftime("%Y-%m-%d")
    OUT["splits"] = splits.to_dict("records")

    # Com quem ele jogava: o quinteto da INTZ campeã e os suportes.
    p = pd.read_parquet(DATA_DIR / "lp_micao_players.parquet")
    mates = p[~p.is_target][["GameId", "Team", "Link", "Role"]].merge(lp[["GameId", "Team"]], on=["GameId", "Team"])
    core = mates[mates.Link.isin(CORE)].groupby("GameId").Link.nunique()
    with_core = lp.GameId.map(core).fillna(0) == len(CORE)
    OUT["nucleo"] = {"membros": list(CORE), **{f"{k}_{c}": v for k, x in (("com", lp[with_core]), ("sem", lp[~with_core]))
                                               for c, v in (("jogos", len(x)), ("vitorias", x.win.mean()),
                                                            ("mortes", x.Deaths.mean()))}}
    sup = mates[mates.Role == "Support"][["GameId", "Link"]].rename(columns={"Link": "suporte"}).merge(lp, on="GameId")
    OUT["suportes"] = [{"suporte": s, "jogos": len(g), "vitorias": g.win.mean(), "mortes": g.Deaths.mean(),
                        "ouro_rival_min": g.gold_vs_opp_pm.mean(), "de": int(g.date.dt.year.min()),
                        "ate": int(g.date.dt.year.max())}
                       for s, g in sup.groupby("suporte") if s in SUPPORTS]

    # Fase final: Keyd 2023, Academy 2023, Liberty 2024.
    fases = []
    for page in ("CBLOL/2023 Season/Split 1", "CBLOL Academy/2023 Season/Split 1", "CBLOL/2024 Season/Split 1",
                 "CBLOL/2024 Season/Split 2", "CBLOL Academy/2024 Season/Split 2"):
        g = lp[lp.split == page]
        fases.append({"split": page, "times": sorted(g.Team.unique()), "jogos": len(g), "vitorias": g.win.mean(),
                      "jogos_playoffs": int(g.playoffs.sum()), "mortes": g.Deaths.mean(),
                      "mortes_rival": g.opp_Deaths.mean(), "ouro_rival_min": g.gold_vs_opp_pm.mean()})
    OUT["fase_final"] = fases
    liberty = lp[lp.Team.eq("Liberty")]
    OUT["liberty"] = {"jogos": len(liberty), "vitorias": liberty.win.mean(), "mortes": liberty.Deaths.mean(),
                      "mortes_rival": liberty.opp_Deaths.mean()}

    # Cada série de playoffs, jogo a jogo, para contar as campanhas.
    series = []
    po = lp[lp.playoffs | lp.OverviewPage.str.contains("Promotion")].sort_values("date")
    for mid, g in po.groupby("MatchId", sort=False):
        g = g.sort_values("N_GameInMatch")
        series.append({"match_id": mid, "torneio": g.OverviewPage.iloc[0], "data": f"{g.date.iloc[0]:%Y-%m-%d}",
                       "final": "Finals" in str(mid), "promocao": "Promotion" in str(mid), "time": g.Team.iloc[0], "adversario": g.opp_Team.iloc[0],
                       "atirador_rival": g.opp_Link.iloc[0], "placar": [int(g.win.sum()), int((~g.win).sum())],
                       "jogos": [{"campeao": r.Champion, "k": int(r.Kills), "d": int(r.Deaths), "a": int(r.Assists),
                                  "vitoria": bool(r.win), "minutos": r.minutes} for r in g.itertuples()]})
    OUT["series"] = series

    # Os primeiros jogos (2014) e os picks que ele quase nunca usou.
    first = lp[lp.date < "2015-01-01"]
    OUT["inicio"] = [{"torneio": pg, "time": g.Team.iloc[0], "jogos": len(g), "vitorias": int(g.win.sum()),
                      "data": f"{g.date.min():%Y-%m-%d}"} for pg, g in first.groupby("OverviewPage", sort=False)]
    counts = lp.Champion.value_counts()
    rare = lp[lp.Champion.map(counts) <= 2]
    OUT["picks_raros"] = [{"campeao": r.Champion, "data": f"{r.date:%Y-%m-%d}", "torneio": r.OverviewPage,
                           "adversario": r.opp_Team, "playoffs": bool(r.playoffs), "vitoria": bool(r.win),
                           "k": int(r.Kills), "d": int(r.Deaths), "a": int(r.Assists), "minutos": r.minutes,
                           "na_carreira": int(counts[r.Champion])} for r in rare.sort_values("date").itertuples()]
    OUT["campeoes_total"] = int(lp.Champion.nunique())

    # Quem se destacou no time em cada campanha de título (playoffs), e o micaO entre eles.
    pl = p.merge(lp[["GameId", "Team"]], on=["GameId", "Team"])  # p já traz o OverviewPage de cada partida
    camp = {}
    for page in TITLES:
        t = pl[pl.OverviewPage == page + " Playoffs"]
        total = int(t.Kills.sum())
        camp[page] = {"abates_time": total, "jogos": int(t.GameId.nunique()), "jogadores": [
            {"jogador": j, "k": int(g.Kills.sum()), "d": int(g.Deaths.sum()), "a": int(g.Assists.sum()),
             "kda": (g.Kills.sum() + g.Assists.sum()) / max(g.Deaths.sum(), 1), "fatia_abates": g.Kills.sum() / total}
            for j, g in t.groupby("Link")]}
    OUT["destaques_titulos"] = camp

    # Formações de cinco no CBLOL (Oracle's Elixir, 2016+): quantos jogos juntos e quanto venceram.
    OUT["formacoes"] = _lineups()

    # Os jogos mais longos da história do CBLOL (Leaguepedia).
    from .leaguepedia import _get
    rows = _get({"tables": "ScoreboardGames", "fields": "OverviewPage,DateTime_UTC,Team1,Team2,WinTeam,Gamelength_Number",
                 "where": "OverviewPage LIKE 'CBLOL/%'", "order_by": "Gamelength_Number DESC", "limit": 10})
    OUT["jogos_mais_longos"] = [{"torneio": r["OverviewPage"], "data": r["DateTime_UTC"][:10], "times": [r["Team1"], r["Team2"]],
                                 "vencedor": r["WinTeam"], "minutos": float(r["Gamelength_Number"]),
                                 "micao": bool({r["Team1"], r["Team2"]} & set(lp[lp.date.dt.strftime("%Y-%m-%d") ==
                                                                              r["DateTime_UTC"][:10]].Team))}
                                for r in rows]

    janela = f"{OUT['carreira']['de']}-{OUT['carreira']['ate']}"
    gravar_export("micao_data.json", _limpo(OUT), extra={"janela": janela}, indent=1, sort_keys=True)


def run() -> str:
    OUT.clear()
    lp, o, gg = load_lp(), load_oe(), load_golgg()
    lp = lp[lp.main].reset_index(drop=True)
    cortes_resumo, cortes_md = sec_cortes(lp, o, gg)
    text = "\n".join([
        "# Estudo 2: a carreira do micaO em números", "",
        "Gerado por `python -m lolflex micao`. Cada tabela diz a fonte e o recorte; amostras de playoffs são pequenas "
        "(6 a 13 jogos), por isso os testes da seção 2 comparam com o acaso em vez de confiar nas médias.", "",
        sec_fontes(lp, o, gg), sec_eras(lp, o), sec_playoffs(lp, o, gg), sec_queda(lp, o), sec_20min(o, gg),
        cortes_resumo])
    (REPORTS_DIR / "micao.md").write_text(text, encoding="utf8")
    (DATA_DIR / "micao_cortes.md").write_text(cortes_md, encoding="utf8")
    export_numbers(lp, o)
    return text
