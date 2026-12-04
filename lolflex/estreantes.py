"""Estreantes de um ano do CBLOL pelos scoreboards do Leaguepedia (Cargo API).

Estreante é quem jogou alguma partida da liga no ano e nenhuma partida de primeira divisão brasileira antes
(CBLOL até 2024, LTA South e LTA em 2025). O histórico anterior em outras ligas (academia, Circuito Desafiante,
ligas estrangeiras) aparece no relatório para separar quem é novato de verdade de quem só é novo no Brasil.

Os scoreboards guardam o nick da época (o Curse de 2026 jogou 2025 como "DOOM"), por isso o histórico é buscado por
todos os apelidos da tabela PlayerRedirects. A Cargo compara sem caixa nem acento: "BAO" e "Bao" são o mesmo Link.

Uso: python -m lolflex estreantes [--ano 2026]  →  reports/estreantes_cblol_<ano>.md
"""
import unicodedata
from datetime import date

import pandas as pd

from .config import DATA_DIR, REPORTS_DIR
from .leaguepedia import PAGE, _get

# Prefixos do OverviewPage que contam como primeira divisão brasileira.
TIER1 = ("CBLOL/", "LTA South/", "LTA/")
LOTE = 30


def _todas(table: str, fields: str, where: str, order: str, group: str | None = None) -> list[dict]:
    rows, offset = [], 0
    while True:
        params = {"tables": table, "fields": fields, "where": where, "order_by": order, "offset": offset}
        if group:
            params["group_by"] = group
        page = _get(params)
        rows += page
        if len(page) < PAGE:
            return rows
        offset += PAGE


def _lista(campo: str, nomes) -> str:
    return f"{campo} IN (" + ",".join("'" + n.replace("'", "''") + "'" for n in nomes) + ")"


def _lotes(nomes: list[str]):
    for i in range(0, len(nomes), LOTE):
        yield nomes[i:i + LOTE]


def _chave(nome: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", nome) if not unicodedata.combining(c)).casefold()


def coletar(ano: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Partidas do ano por jogador, histórico anterior (por qualquer apelido) e ficha de cada jogador."""
    atual = pd.DataFrame(_todas(
        "ScoreboardPlayers", "Link,Team,Role,OverviewPage,COUNT(*)=jogos,MIN(DateTime_UTC)=primeiro",
        f"OverviewPage LIKE 'CBLOL/{ano} Season/%'", "Link,Team,Role,OverviewPage", "Link,Team,Role,OverviewPage"))
    links = sorted(atual.Link.unique())

    # Link do scoreboard → página do jogador → todos os apelidos.
    pagina = {}
    for lote in _lotes(links):
        for r in _todas("PlayerRedirects", "AllName,OverviewPage", _lista("AllName", lote), "AllName"):
            pagina[_chave(r["AllName"])] = r["OverviewPage"]
    atual["pagina"] = [pagina.get(_chave(l), l) for l in atual.Link]
    paginas = sorted(atual.pagina.unique())
    apelido = {}
    for lote in _lotes(paginas):
        for r in _todas("PlayerRedirects", "AllName,OverviewPage", _lista("OverviewPage", lote), "AllName"):
            apelido.setdefault(_chave(r["AllName"]), r["OverviewPage"])
    for p in paginas:
        apelido.setdefault(_chave(p), p)

    hist = []
    for lote in _lotes(sorted(apelido)):
        hist += _todas("ScoreboardPlayers", "Link,Team,OverviewPage,COUNT(*)=jogos,MIN(DateTime_UTC)=primeiro",
                       f"{_lista('Link', lote)} AND DateTime_UTC < '{ano}-01-01'", "Link,Team,OverviewPage",
                       "Link,Team,OverviewPage")
    hist = pd.DataFrame(hist, columns=["Link", "Team", "OverviewPage", "jogos", "primeiro"])
    hist["pagina"] = hist.Link.map(lambda l: apelido.get(_chave(l)))

    ficha = []
    for lote in _lotes(paginas):
        ficha += _todas("Players", "OverviewPage,Country,Birthdate", _lista("OverviewPage", lote), "OverviewPage")
    ficha = pd.DataFrame(ficha, columns=["OverviewPage", "Country", "Birthdate"]).rename(
        columns={"OverviewPage": "pagina"})

    for df in (atual, hist):
        df["jogos"] = pd.to_numeric(df.jogos)
    atual.to_csv(DATA_DIR / f"lp_cblol_{ano}_jogadores.csv", index=False)
    hist.to_csv(DATA_DIR / f"lp_cblol_{ano}_historico.csv", index=False)
    ficha.to_csv(DATA_DIR / f"lp_cblol_{ano}_fichas.csv", index=False)
    return atual, hist, ficha


def _idade(nasc: str, ano: int) -> str:
    try:
        d = date.fromisoformat(nasc[:10])
    except (TypeError, ValueError):
        return ""
    return str(ano - d.year - ((7, 1) < (d.month, d.day)))  # idade no meio do ano


def run(ano: int = 2026) -> str:
    atual, hist, ficha = coletar(ano)
    hist["tier1"] = hist.OverviewPage.str.startswith(TIER1)
    veteranos = set(hist[hist.tier1].pagina)
    ficha = ficha.drop_duplicates("pagina").set_index("pagina")

    linhas = []
    for pag, d in atual.groupby("pagina"):
        d = d.sort_values("primeiro")
        h = hist[hist.pagina == pag].sort_values("primeiro")
        antes = h.groupby(h.OverviewPage.str.split("/").str[0]).jogos.sum().sort_values(ascending=False)
        nicks = {l for l in h.Link if _chave(l) != _chave(pag.split(" (")[0]) and _chave(l) != _chave(pag)}
        f = ficha.loc[pag] if pag in ficha.index else {}
        linhas.append({
            "jogador": pag.split(" (")[0] + (f" (ex-{'/'.join(sorted(nicks))})" if nicks else ""),
            "país": f.get("Country", "") or "",
            "idade": _idade(f.get("Birthdate", ""), ano),
            "times": " → ".join(dict.fromkeys(d.Team)),
            "rota": "/".join(dict.fromkeys(d.Role)),
            "estreia": d.OverviewPage.iloc[0].split("/", 2)[-1],
            "jogos": int(d.jogos.sum()),
            "estreante": pag not in veteranos,
            "antes": ", ".join(f"{t} {n}" for t, n in antes.head(5).items()) or "nada",
        })
    t = pd.DataFrame(linhas).sort_values(["estreante", "estreia", "times"], ascending=[False, True, True])
    novos = t[t.estreante].drop(columns="estreante")
    texto = "\n".join([
        f"# Estreantes do CBLOL {ano}", "",
        f"Gerado por `python -m lolflex estreantes --ano {ano}` (Leaguepedia: ScoreboardPlayers, PlayerRedirects, "
        f"Players). Estreante: jogou no CBLOL {ano} e nenhuma partida de primeira divisão brasileira antes "
        f"({', '.join(TIER1)}), por nenhum apelido. *antes*: as 5 competições com mais partidas antes do ano. "
        "Idade no meio do ano.", "",
        f"{len(t)} jogadores no CBLOL {ano}; {len(novos)} estreantes.", "",
        "## Estreantes", "", novos.to_markdown(index=False), "",
        "## Veteranos (para conferência)", "", t[~t.estreante].drop(columns="estreante").to_markdown(index=False), ""])
    (REPORTS_DIR / f"estreantes_cblol_{ano}.md").write_text(texto, encoding="utf8")
    return texto
