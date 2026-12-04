"""A geração recente do CBLOL: quem subiu e ficou, quem subiu e saiu.

Compara um grupo de jogadores com os colegas da mesma rota, no mesmo torneio e ano (Oracle's Elixir), em percentil.
O terreno comum é a base (CBLOL Academy e Circuito Desafiante), onde todos têm amostra; no CBLOL, alguns jogaram
poucas partidas. Percentil 100 = melhor da rota naquele torneio (para mortes, menos é melhor).

Uso: python -m lolflex geracao  →  reports/geracao_cblol.md
"""
import glob

import pandas as pd

from .config import DATA_DIR, REPORTS_DIR

# Situação informada pelo usuário em 2026-12-04 (vaga no CBLOL para 2027).
GRUPO = {"duduhh": "ficou", "zynts": "ficou", "namiru": "ficou", "xyno": "ficou", "fuuu": "ficou",
         "qats": "saiu", "sarolu": "saiu"}
LIGAS = ("CBLOL", "CBLOLA", "CD", "LTA S")
MIN_JOGOS = 8
METRICAS = {  # nome: (coluna, maior é melhor)
    "vitórias": ("result", True), "KDA": ("kda", True), "abates/jogo": ("kills", True),
    "mortes/jogo": ("deaths", False), "part. abates": ("kp", True), "% dano": ("damageshare", True),
    "dano/min": ("dpm", True), "% ouro": ("earnedgoldshare", True), "CS/min": ("cspm", True),
    "ouro@15": ("golddiffat15", True), "CS@15": ("csdiffat15", True), "XP@15": ("xpdiffat15", True),
    "visão/min": ("vspm", True),
}
COLS = ["gameid", "league", "year", "split", "playoffs", "date", "playername", "teamname", "position", "champion",
        "result", "kills", "deaths", "assists", "teamkills", "damageshare", "dpm", "earnedgoldshare", "cspm",
        "golddiffat15", "csdiffat15", "xpdiffat15", "vspm"]


def carregar() -> pd.DataFrame:
    partes = []
    for f in sorted(glob.glob(str(DATA_DIR / "oe" / "*.csv"))):
        d = pd.read_csv(f, low_memory=False, usecols=lambda c: c in COLS)
        partes.append(d[d.league.isin(LIGAS) & (d.position != "team")])
    d = pd.concat(partes, ignore_index=True)
    d["chave"] = d.playername.str.lower()
    d["kda"] = (d.kills + d.assists) / d.deaths.clip(lower=1)
    d["kp"] = (d.kills + d.assists) / d.teamkills.where(d.teamkills > 0)
    return d


def percentis(d: pd.DataFrame) -> pd.DataFrame:
    """Média por jogador em cada liga/ano/rota e percentil dentro do grupo (só quem tem MIN_JOGOS)."""
    cols = [c for c, _ in METRICAS.values()]
    m = d.groupby(["league", "year", "position", "chave"]).agg(
        jogos=("gameid", "nunique"), time=("teamname", lambda s: s.mode().iat[0]), **{c: (c, "mean") for c in cols})
    m = m[m.jogos >= MIN_JOGOS].reset_index()
    for nome, (c, maior) in METRICAS.items():
        m[nome] = m.groupby(["league", "year", "position"])[c].rank(pct=True, ascending=maior).mul(100).round()
    m["pares"] = m.groupby(["league", "year", "position"]).chave.transform("size")
    return m


def run() -> str:
    d = carregar()
    m = percentis(d)
    g = m[m.chave.isin(GRUPO)].copy()
    g["situação"] = g.chave.map(GRUPO)
    g["média"] = g[list(METRICAS)].mean(axis=1).round()
    ordem = {"CBLOLA": 0, "CD": 1, "LTA S": 2, "CBLOL": 3}
    g = g.sort_values(["situação", "chave", "year"], key=lambda s: s.map(ordem) if s.name == "x" else s)

    show = ["chave", "situação", "league", "year", "position", "time", "jogos", "pares", "média", *METRICAS]
    base = g[g.league.isin(["CBLOLA", "CD"])]
    resumo = base.groupby("situação")[["média", *METRICAS]].mean().round().T
    champ = (d[d.chave.isin(GRUPO)].groupby("chave").agg(
        jogos=("gameid", "nunique"), campeões=("champion", "nunique"),
        top3=("champion", lambda s: ", ".join(s.value_counts().head(3).index))))
    texto = "\n".join([
        "# A geração recente do CBLOL: quem ficou e quem saiu", "",
        "Gerado por `python -m lolflex geracao` (Oracle's Elixir). Percentil contra os jogadores da mesma rota no mesmo "
        f"torneio e ano, com pelo menos {MIN_JOGOS} partidas (*pares* = quantos). 100 = melhor; em mortes, menos é melhor. "
        "*média* = média dos percentis. Situação (vaga para 2027) informada pelo usuário em 2026-12-04.", "",
        "## Na base (CBLOL Academy e Circuito Desafiante), média por situação", "", resumo.to_markdown(), "",
        "## Por jogador e torneio", "", g[show].to_markdown(index=False), "",
        "## Campeões (todas as ligas acima)", "", champ.to_markdown(), ""])
    (REPORTS_DIR / "geracao_cblol.md").write_text(texto, encoding="utf8")
    return texto
