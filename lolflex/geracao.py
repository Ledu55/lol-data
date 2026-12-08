"""A geração recente do CBLOL: quem subiu da base, quem se firmou e o que previa isso.

Fonte: Oracle's Elixir. Base = CBLOL Academy (CBLOLA, 2021-2024) e Circuito Desafiante (CD, 2025-2026). Primeira divisão =
CBLOL e, em 2025, LTA Sul e LTA. Os rótulos "CBLOL 2027" e "LTA S 2026" do OE são torneios de promoção, não a liga.

Cada temporada (jogador, liga, ano, rota) com MIN_JOGOS partidas recebe percentis contra os colegas da mesma rota no mesmo
torneio e ano (100 = melhor; em mortes, menos é melhor). A nota individual é a média dos percentis sem vitória.

Perguntas:
1. A nota na base prevê quem ganha chance na primeira divisão?
2. Entre quem estreou, o que prevê quem se firma (joga a primeira divisão também no ano seguinte): a nota da base, a
   nota do primeiro ano ou quantos jogos recebeu?
3. A geração recente (base em 2024-2026) é diferente das anteriores?
4. Os casos escolhidos pelo usuário (GRUPO) dentro disso.

O OE identifica o jogador pelo nick. Para juntar quem trocou de nick (DOOM → Curse), cada nick é levado à página do
jogador no Leaguepedia (PlayerRedirects), que também dá a data de nascimento (Players). Um nick que aponta para mais de
uma página fica como está.

Uso: python -m lolflex geracao  →  reports/geracao_cblol.md
"""
import glob

import numpy as np
import pandas as pd

from .config import DATA_DIR, REPORTS_DIR
from .estreantes import _chave, _lista, _lotes, _todas

# Situação informada pelo usuário em 2026-12-04 (vaga no CBLOL para 2027).
GRUPO = {"duduhh": "ficou", "zynts": "ficou", "namiru": "ficou", "xyno": "ficou", "fuuu": "ficou",
         "qats": "saiu", "sarolu": "saiu"}
BASE = ("CBLOLA", "CD")
T1 = ("CBLOL", "LTA S", "LTA")
PROMOCAO = {("CBLOL", 2027), ("LTA S", 2026)}
MIN_JOGOS = 8
ULTIMO_ANO = 2026
# Times brasileiros na primeira divisão de cada ano (2025: os 6 brasileiros da LTA Sul; 2026: CBLOL com 8).
TIMES = {2021: 10, 2022: 10, 2023: 10, 2024: 10, 2025: 6, 2026: 8}
METRICAS = {  # nome: (coluna, maior é melhor)
    "vitórias": ("result", True), "KDA": ("kda", True), "mortes/jogo": ("deaths", False),
    "part. abates": ("kp", True), "% dano": ("damageshare", True), "dano/min": ("dpm", True),
    "% ouro": ("earnedgoldshare", True), "CS/min": ("cspm", True), "ouro@15": ("golddiffat15", True),
    "CS@15": ("csdiffat15", True), "XP@15": ("xpdiffat15", True), "visão/min": ("vspm", True),
    "ouro@10": ("golddiffat10", True), "XP@10": ("xpdiffat10", True), "CS@10": ("csdiffat10", True),
    "A+A−M@15": ("kad15", True), "part. abates@15": ("kp15", True), "dano/ouro": ("dpg", True),
}
INDIVIDUAIS = [m for m in METRICAS if m != "vitórias"]

# A nota (2026-12-06, com o usuário): começo de jogo contra o rival direto, que depende menos do time, mais a parcela do dano
# para mostrar as lutas. Vantagens de ouro, XP e CS aos 10 e aos 15; abates + assistências − mortes aos 15 menos os do rival;
# parcela do dano; dano por ouro. O suporte não farma (o item manda o farm pro atirador), então fica sem CS e sem dano por
# ouro; jungle e suporte ganham participação em abates aos 15 e visão, que são o trabalho deles no mapa.
_COMUM = ["ouro@10", "ouro@15", "XP@10", "XP@15", "A+A−M@15", "% dano"]
_FARM = ["CS@10", "CS@15", "dano/ouro"]
_MAPA = ["part. abates@15", "visão/min"]
NOTA_POR_ROTA = {"top": _COMUM + _FARM, "mid": _COMUM + _FARM, "bot": _COMUM + _FARM,
                 "jng": _COMUM + _FARM + _MAPA, "sup": _COMUM + _MAPA}


def metricas_da_nota(rota: str) -> list[str]:
    return NOTA_POR_ROTA[rota]


def nota_por_rota(m: pd.DataFrame) -> pd.Series:
    """Média dos percentis das métricas da rota (NOTA_POR_ROTA)."""
    nota = pd.Series(np.nan, index=m.index)
    for rota, metricas in NOTA_POR_ROTA.items():
        linhas = m.position == rota
        nota[linhas] = m.loc[linhas, metricas].mean(axis=1)
    return nota


EXTRAS = ["golddiffat10", "xpdiffat10", "csdiffat10", "killsat15", "assistsat15", "deathsat15", "opp_killsat15",
          "opp_assistsat15", "opp_deathsat15"]


def jogadores_com_extras(d: pd.DataFrame) -> pd.DataFrame:
    """Das linhas de um CSV do OE (jogadores e times), os jogadores com as colunas novas da nota: A+A−M aos 15 contra o
    rival, participação em abates aos 15 (abates do time aos 15 vêm da linha do time) e dano por ouro."""
    times = d[d.position == "team"][["gameid", "teamname", "killsat15"]].rename(columns={"killsat15": "time_k15"})
    j = d[d.position != "team"].merge(times, on=["gameid", "teamname"], how="left")
    j["kad15"] = (j.killsat15 + j.assistsat15 - j.deathsat15) - (j.opp_killsat15 + j.opp_assistsat15 - j.opp_deathsat15)
    j["kp15"] = (j.killsat15 + j.assistsat15) / j.time_k15.where(j.time_k15 > 0)
    j["dpg"] = j.damageshare / j.earnedgoldshare.where(j.earnedgoldshare > 0)
    return j


COLS = ["gameid", "league", "year", "date", "playername", "teamname", "position", "champion", "result", "kills",
        "deaths", "assists", "teamkills", "damageshare", "dpm", "earnedgoldshare", "cspm", "golddiffat15",
        "csdiffat15", "xpdiffat15", "vspm"] + EXTRAS


def carregar() -> pd.DataFrame:
    partes = []
    for f in sorted(glob.glob(str(DATA_DIR / "oe" / "*.csv"))):
        d = pd.read_csv(f, low_memory=False, usecols=lambda c: c in COLS)
        partes.append(jogadores_com_extras(d[d.league.isin(BASE + T1)]))
    d = pd.concat(partes, ignore_index=True)
    d = d[~pd.Series(list(zip(d.league, d.year)), index=d.index).isin(PROMOCAO)]
    d["nivel"] = np.where(d.league.isin(BASE), "base", "t1")
    pagina, nasc = identidades(sorted(d.playername.dropna().unique()))
    d["chave"] = [pagina.get(_chave(n), _chave(n)) for n in d.playername.fillna("")]
    d.attrs["nascimento"] = nasc
    d["kda"] = (d.kills + d.assists) / d.deaths.clip(lower=1)
    d["kp"] = (d.kills + d.assists) / d.teamkills.where(d.teamkills > 0)
    return d


def identidades(nomes: list[str]) -> tuple[dict, dict]:
    """Nick (sem caixa nem acento) → chave da página do jogador no Leaguepedia, e chave → data de nascimento."""
    paginas = {}
    for lote in _lotes(nomes):
        for r in _todas("PlayerRedirects", "AllName,OverviewPage", _lista("AllName", lote), "AllName"):
            paginas.setdefault(_chave(r["AllName"]), set()).add(r["OverviewPage"])
    # Nick sem redirecionamento (o "Tatu" só existe como "Tatu (Pedro Seixas)"): procura pelo ID da ficha.
    sem = [n for n in nomes if _chave(n) not in paginas]
    for lote in _lotes(sem):
        for r in _todas("Players", "OverviewPage,ID", _lista("ID", lote), "OverviewPage"):
            paginas.setdefault(_chave(r["ID"]), set()).add(r["OverviewPage"])
    unica ={n: next(iter(p)) for n, p in paginas.items() if len(p) == 1}
    unica |= _desambiguar({n: p for n, p in paginas.items() if len(p) > 1})
    nasc = {}
    for lote in _lotes(sorted(set(unica.values()))):
        for r in _todas("Players", "OverviewPage,Birthdate", _lista("OverviewPage", lote), "OverviewPage"):
            if r.get("Birthdate"):
                nasc[_chave(r["OverviewPage"])] = r["Birthdate"][:10]
    return {n: _chave(p) for n, p in unica.items()}, nasc


LIGAS_BR = ("CBLOL", "LTA South", "LTA/", "Circuito Desafiante")


def _desambiguar(ambiguos: dict[str, set]) -> dict[str, str]:
    """Nick com mais de uma página (o "Tatu" da FURIA e outros Tatus): fica com a única página que tem partidas em liga
    brasileira nos scoreboards do Leaguepedia (o Link do scoreboard já vem com a página desambiguada). Se nenhuma ou mais
    de uma tiver, o nick continua sem página, como antes."""
    if not ambiguos:
        return {}
    candidatas = sorted({p for ps in ambiguos.values() for p in ps})
    ligas = " OR ".join(f"OverviewPage LIKE '{l}%'" for l in LIGAS_BR)
    com_jogos = set()
    for lote in _lotes(candidatas):
        for r in _todas("ScoreboardPlayers", "Link", f"{_lista('Link', lote)} AND ({ligas})", "Link", "Link"):
            com_jogos.add(_chave(r["Link"]))
    escolha = {}
    for nick, ps in ambiguos.items():
        br = [p for p in ps if _chave(p) in com_jogos]
        if len(br) == 1:
            escolha[nick] = br[0]
    return escolha


def temporadas(d: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por jogador, nível, ano e rota, com percentis contra o mesmo nível, ano e rota."""
    cols = [c for c, _ in METRICAS.values()]
    m = d.groupby(["nivel", "year", "position", "chave"]).agg(
        jogos=("gameid", "nunique"), liga=("league", lambda s: s.mode().iat[0]),
        time=("teamname", lambda s: s.mode().iat[0]), **{c: (c, "mean") for c in cols}).reset_index()
    m = m[m.jogos >= MIN_JOGOS].copy()
    grupo = m.groupby(["nivel", "year", "position"])
    for nome, (c, maior) in METRICAS.items():
        m[nome] = grupo[c].rank(pct=True, ascending=maior).mul(100)
    m["nota"] = nota_por_rota(m)
    m["pares"] = grupo.chave.transform("size")
    return m


def _idade(nasc: str | None, ano) -> float:
    if not nasc or ano is None or pd.isna(ano):
        return np.nan
    # Idade que o jogador completa no ano (ano − ano de nascimento), como nas categorias de base: o Frosty, de outubro de
    # 2004, tem 22 em 2026 (decisão do usuário, 2026-12-06; antes era a idade no meio do ano).
    return ano - int(nasc[:4])


def trajetorias(d: pd.DataFrame, m: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por jogador que passou pela base: melhor e última nota na base, estreia e permanência no T1."""
    jogos_t1 = d[d.nivel == "t1"].groupby(["chave", "year"]).gameid.nunique().unstack(fill_value=0)
    base = m[m.nivel == "base"].sort_values("year")
    t1 = m[m.nivel == "t1"]
    linhas = []
    for chave, b in base.groupby("chave"):
        anos_t1 = jogos_t1.loc[chave][lambda s: s > 0] if chave in jogos_t1.index else pd.Series(dtype=int)
        antes = anos_t1[anos_t1.index < b.year.min()]
        estreia = anos_t1[anos_t1.index >= b.year.min()]
        ano_e = int(estreia.index.min()) if len(estreia) else None
        pre = b[b.year <= ano_e] if ano_e else b
        pre = pre if len(pre) else b
        t1_e = t1[(t1.chave == chave) & (t1.year == ano_e)] if ano_e else t1.iloc[0:0]
        linhas.append({
            "chave": chave, "rota": b.position.mode().iat[0], "base_de": int(b.year.min()), "base_ate": int(b.year.max()),
            "temporadas_base": len(b), "nota_base": pre.nota.iloc[-1], "nota_base_max": b.nota.max(),
            "vit_base": pre["vitórias"].iloc[-1], "veio_do_t1": len(antes) > 0, "estreia": ano_e,
            "jogos_1o_ano": int(estreia.iloc[0]) if ano_e else 0,
            "nota_1o_ano": t1_e.nota.mean() if len(t1_e) else np.nan,
            "vit_1o_ano": t1_e["vitórias"].mean() if len(t1_e) else np.nan,
            "anos_t1": int((estreia > 0).sum()), "jogos_t1": int(estreia.sum()),
            "seguiu": bool(ano_e and (ano_e + 1) in estreia.index),
            "idade_estreia": _idade(d.attrs["nascimento"].get(chave), ano_e),
            "idade_base": _idade(d.attrs["nascimento"].get(chave), int(pre.year.iloc[-1])),
            "vagas_prox": TIMES.get(ano_e + 1, np.nan) * 5 if ano_e else np.nan,
        })
    t = pd.DataFrame(linhas)
    return t[~t.veio_do_t1].drop(columns="veio_do_t1")


def _taxa(s: pd.Series) -> str:
    return f"{s.mean():.0%} ({int(s.sum())}/{len(s)})" if len(s) else "-"


def _faixas(t: pd.DataFrame, col: str, alvo: str, q: int = 3) -> pd.DataFrame:
    rot = ["baixa", "média", "alta"] if q == 3 else [f"Q{i + 1}" for i in range(q)]
    f = pd.qcut(t[col], q, labels=rot)
    return t.groupby(f, observed=True).agg(
        jogadores=(alvo, "size"), taxa=(alvo, _taxa), **{f"{col} (média)": (col, lambda s: round(s.mean()))})


def run() -> str:
    d = carregar()
    m = temporadas(d)
    t = trajetorias(d, m)
    t["subiu"] = t.estreia.notna()

    # 1. Chance, por temporada na base de quem ainda não estreou: estreou no mesmo ano ou no seguinte?
    est = t.set_index("chave").estreia
    sb = m[(m.nivel == "base") & m.chave.isin(t.chave) & (m.year <= ULTIMO_ANO - 1)].copy()
    sb["estreia"] = sb.chave.map(est)
    sb = sb[sb.estreia.isna() | (sb.estreia >= sb.year)]
    sb["subiu"] = sb.estreia.notna() & (sb.estreia <= sb.year + 1)
    sb = sb.rename(columns={"nota": "nota_base", "vitórias": "vit_base"})
    chance = _faixas(sb, "nota_base", "subiu")
    chance_vit = _faixas(sb, "vit_base", "subiu")
    madura = sb

    # 2. Firmar: estreou até 2025, para haver o ano seguinte.
    e = t[t.subiu & (t.estreia <= ULTIMO_ANO - 1)].copy()
    firmou_base = _faixas(e, "nota_base", "seguiu")
    e1 = e.dropna(subset=["nota_1o_ano"])
    firmou_1o = _faixas(e1, "nota_1o_ano", "seguiu")
    firmou_vit = _faixas(e1, "vit_1o_ano", "seguiu")
    e["oportunidade"] = pd.cut(e.jogos_1o_ano, [0, 7, 24, 999], labels=["1-7 jogos", "8-24", "25+"])
    firmou_jogos = e.groupby("oportunidade", observed=True).agg(jogadores=("seguiu", "size"), taxa=("seguiu", _taxa))
    corr = e1[["nota_base", "nota_1o_ano"]].corr(method="spearman").iat[0, 1]
    por_ano = e.groupby("estreia").agg(estreantes=("seguiu", "size"), firmou=("seguiu", _taxa),
                                       vagas_no_ano_seguinte=("vagas_prox", "first"))
    e1 = e1.assign(jogos_log=np.log(e1.jogos_1o_ano))
    modelo = _logit(e1, ["nota_base", "nota_1o_ano", "vit_1o_ano", "vagas_prox"])
    modelo_j = _logit(e1, ["nota_1o_ano", "vit_1o_ano", "jogos_log", "vagas_prox"])
    idade_e = e.dropna(subset=["idade_estreia"])
    idade = idade_e.groupby(pd.cut(idade_e.idade_estreia, [0, 19, 21, 99], labels=["até 19", "20-21", "22+"]),
                            observed=True).agg(jogadores=("seguiu", "size"), firmou=("seguiu", _taxa))
    sbi = sb.assign(idade_base=[_idade(d.attrs["nascimento"].get(c), y) for c, y in zip(sb.chave, sb.year)])
    sbi = sbi.dropna(subset=["idade_base"])
    chance_idade = sbi.groupby(pd.cut(sbi.idade_base, [0, 18, 20, 22, 99], labels=["até 18", "19-20", "21-22", "23+"]),
                               observed=True).agg(temporadas=("subiu", "size"), taxa=("subiu", _taxa),
                                                  nota=("nota_base", lambda x: round(x.mean())))

    # 3. Gerações pelo ano da estreia.
    sub = t[t.subiu].copy()
    sub["geracao"] = pd.cut(sub.estreia, [2020, 2022, 2024, 2025, 2026], labels=["2021-22", "2023-24", "2025", "2026"])
    ger = sub.groupby("geracao", observed=True).agg(
        estreantes=("chave", "size"), nota_base=("nota_base", "mean"), nota_1o_ano=("nota_1o_ano", "mean"),
        jogos_1o_ano=("jogos_1o_ano", "median"), idade_estreia=("idade_estreia", "median"),
        firmou=("seguiu", _taxa)).round(1)

    # 4. O grupo do usuário.
    g = t[t.chave.isin(GRUPO)].assign(situacao=lambda x: x.chave.map(GRUPO))
    faltam = set(GRUPO) - set(g.chave)
    if faltam:
        raise RuntimeError(f"Do grupo, sem trajetória: {faltam} (a página no Leaguepedia tem outro nome?)")
    g = g[["chave", "situacao", "rota", "idade_estreia", "base_de", "base_ate", "nota_base", "nota_base_max", "estreia",
           "jogos_1o_ano", "nota_1o_ano", "vit_1o_ano", "anos_t1", "jogos_t1"]].round()
    pct_base = {k: (madura.nota_base < v).mean() * 100 for k, v in zip(g.chave, g.nota_base)}  # entre temporadas
    g["percentil entre a base"] = g.chave.map(pct_base).round()

    lista = (e.sort_values(["estreia", "chave"])[["chave", "rota", "idade_estreia", "base_ate", "nota_base", "estreia", "jogos_1o_ano",
                                                   "nota_1o_ano", "anos_t1", "jogos_t1", "seguiu"]].round())
    texto = "\n".join([
        "# A geração recente do CBLOL: quem subiu da base e quem se firmou", "",
        "Gerado por `python -m lolflex geracao` (Oracle's Elixir). Base: CBLOL Academy 2021-2024 e Circuito Desafiante "
        f"2025-2026. Primeira divisão: CBLOL e, em 2025, LTA Sul/LTA (sem os torneios de promoção). Temporadas com "
        f"{MIN_JOGOS}+ jogos. **Nota** = média dos percentis contra a mesma rota, nível e ano das métricas de NOTA_POR_ROTA (começo de jogo contra o rival, parcela do dano; 100 = melhor). "
        "Quem já tinha jogado a primeira divisão antes de aparecer na base fica de fora. Cada nick do OE é levado à "
        "página do jogador no Leaguepedia (junta trocas de nick e dá a idade que o jogador completa no ano).", "",
        f"{len(t)} jogadores passaram pela base; {int(t.subiu.sum())} estrearam na primeira divisão. "
        f"{int(t.idade_base.notna().sum())} com data de nascimento no Leaguepedia.", "",
        "## 1. A nota na base prevê quem ganha chance?", "",
        f"Cada temporada na base (até {ULTIMO_ANO - 1}) de quem ainda não tinha estreado; *taxa* = estreou na primeira "
        f"divisão no mesmo ano ou no seguinte. {len(sb)} temporadas, em terços da nota:", "", chance.to_markdown(), "",
        "E pela taxa de vitórias do time na base (percentil):", "", chance_vit.to_markdown(), "",
        f"E pela idade naquela temporada ({len(sbi)} temporadas com data de nascimento):", "",
        chance_idade.to_markdown(), "",
        "## 2. Entre quem estreou, o que prevê quem se firma?", "",
        f"Estreias até {ULTIMO_ANO - 1}; *firmou* = jogou a primeira divisão também no ano seguinte. "
        f"{len(e)} estreantes, {_taxa(e.seguiu)} firmaram.", "",
        "**Pela nota na base:**", "", firmou_base.to_markdown(), "",
        "**Pela nota no 1º ano na primeira divisão** (só quem teve 8+ jogos):", "", firmou_1o.to_markdown(), "",
        "**Pelas vitórias do time no 1º ano:**", "", firmou_vit.to_markdown(), "",
        "**Pelos jogos recebidos no 1º ano:**", "", firmou_jogos.to_markdown(), "",
        "**Pela idade na estreia:**", "", idade.to_markdown(), "",
        "**Pelo ano da estreia e as vagas no ano seguinte** (5 por time brasileiro na primeira divisão):", "",
        por_ano.to_markdown(), "",
        f"Nota na base × nota no 1º ano (Spearman): {corr:.2f}.", "", modelo, "",
        "Trocando a nota da base pelos jogos recebidos (log). Jogos recebidos são em parte consequência de jogar bem, "
        "então este modelo mede associação, não o efeito de dar mais jogos:", "", modelo_j, "",
        "## 3. As gerações", "",
        "Estreantes pelo ano da estreia. *firmou* não vale para 2026 (falta o ano seguinte).", "",
        ger.to_markdown(), "",
        "## 4. Os casos escolhidos", "",
        "*percentil entre a base*: posição da nota na base (último ano antes de subir) entre todas as temporadas da "
        "pergunta 1.", "",
        g.to_markdown(index=False), "",
        "## Anexo: todos os estreantes até 2025", "", lista.to_markdown(index=False), ""])
    (REPORTS_DIR / "geracao_cblol.md").write_text(texto, encoding="utf8")
    t.to_csv(DATA_DIR / "geracao_trajetorias.csv", index=False)
    return texto


def _logit(e: pd.DataFrame, cols: list[str]) -> str:
    """Regressão logística de firmar, com as variáveis padronizadas, para ver qual pesa mais com as outras fixas."""
    try:
        import statsmodels.api as sm
    except ImportError:
        return ""
    x = e[cols].astype(float)
    x = (x - x.mean()) / x.std()
    r = sm.Logit(e.seguiu.astype(float), sm.add_constant(x)).fit(disp=0)
    linhas = [f"| {c} | {r.params[c]:+.2f} | {r.pvalues[c]:.3f} |" for c in cols]
    return "\n".join([f"**Regressão logística de firmar** (n={len(e)}; coeficiente por desvio-padrão):", "",
                      "| variável | coef. | p |", "|---|--:|--:|", *linhas])
