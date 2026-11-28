"""Outliers do Mundial 2026: vira reports/worlds2026.md e gráficos em reports/worlds2026/.

Espinha: Oracle's Elixir (data/oe/<ano>.csv), só o Main Event de cada Mundial de 2016 a 2026.
O gol.gg (lista própria em data/golgg/worlds2026_main_ids.json, com a final) confere os números de 2026.
Rode no WSL: wsl.sh -m lolflex.worlds [coletar|conciliar|analisar]
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd

from .config import DATA_DIR, REPORTS_DIR

OE_DIR = DATA_DIR / "oe"
ANOS = range(2016, 2027)
# Primeiro dia (UTC) do Main Event; antes disso, no CSV, há Play-in e qualificatórias regionais com a sigla WLDs.
# Conferido pela agenda de cada ano: o Main Event começa no dia em que 12 a 16 times jogam a fase de grupos ou o Swiss.
INICIO_MAIN = {2016: "2016-09-29", 2017: "2017-10-05", 2018: "2018-10-10", 2019: "2019-10-12",
               2020: "2020-10-03", 2021: "2021-10-11", 2022: "2022-10-07", 2023: "2023-10-19",
               2024: "2024-10-03", 2025: "2025-10-15", 2026: "2026-10-23"}
GOLGG_TORNEIO = "Worlds 2026 Main Event"
GOLGG_IDS = DATA_DIR / "golgg" / "worlds2026_main_ids.json"
SAIDA = REPORTS_DIR / "worlds2026"
POSICOES = ["top", "jng", "mid", "bot", "sup"]


# ---------------------------------------------------------------- dados

def coletar() -> None:
    """Ids de todos os jogos do Main Event no gol.gg, com a final; baixa os que faltam no cache."""
    from . import golgg

    t = golgg._html(f"/tournament/tournament-matchlist/{quote(GOLGG_TORNEIO)}/")
    ids: set[int] = set()
    for serie in sorted({int(x) for x in re.findall(r"game/stats/(\d+)/page-(?:summary|game)", t)}):
        pagina = golgg._html(f"/game/stats/{serie}/page-summary/")
        ids |= {int(x) for x in re.findall(r"game/stats/(\d+)/page-game", pagina)} or {serie}
    for gid in sorted(ids):
        golgg.game(gid)
    GOLGG_IDS.write_text(json.dumps(sorted(ids)), encoding="utf8")
    print(f"gol.gg: {len(ids)} jogos")


def carregar_oe() -> pd.DataFrame:
    """Linhas de jogador e de time do Main Event de cada ano."""
    partes = []
    for ano in ANOS:
        df = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False)
        df = df[(df["league"] == "WLDs") & (df["date"] >= INICIO_MAIN[ano])].copy()
        df["ano"] = ano
        partes.append(df)
    df = pd.concat(partes, ignore_index=True)
    df["minutos"] = df["gamelength"] / 60
    return df


def _golgg_2026() -> list[dict]:
    ids = json.loads(GOLGG_IDS.read_text(encoding="utf8"))
    return [json.loads((DATA_DIR / "golgg" / f"{i}.json").read_text(encoding="utf8")) for i in ids]


def _num(v) -> float:
    try:
        return float(str(v).replace("%", "").replace("+", "").replace(",", ""))
    except ValueError:
        return float("nan")


def conciliar() -> None:
    """Casa cada jogo do gol.gg com o do Oracle's Elixir pelos 10 campeões e compara abates, mortes e assistências."""
    oe = carregar_oe()
    oe = oe[(oe["ano"] == 2026) & (oe["position"] != "team")]
    chave_oe = {frozenset(g["champion"]): gid for gid, g in oe.groupby("gameid")}
    norm = lambda c: re.sub(r"[^a-z]", "", str(c).lower())
    chave_oe = {frozenset(norm(c) for c in k): v for k, v in chave_oe.items()}
    sem_par, difs, casados = [], [], 0
    for jogo in _golgg_2026():
        k = frozenset(norm(p["champion"]) for p in jogo["players"])
        gid = chave_oe.get(k)
        if gid is None:
            sem_par.append(jogo["golgg_id"])
            continue
        casados += 1
        linhas = oe[oe["gameid"] == gid]
        linhas = linhas.set_index(linhas["champion"].map(norm))
        for p in jogo["players"]:
            o = linhas.loc[norm(p["champion"])]
            for campo in ("kills", "deaths", "assists"):
                if _num(p[campo]) != o[campo]:
                    difs.append((jogo["golgg_id"], gid, p["player"], o["playername"], campo, p[campo], o[campo]))
            if norm(p["player"]) != norm(o["playername"]):
                difs.append((jogo["golgg_id"], gid, p["player"], o["playername"], "nome", "", ""))
    print(f"OE 2026 Main Event: {oe['gameid'].nunique()} jogos; gol.gg: {casados} casados, sem par: {sem_par}")
    print(f"divergências: {len(difs)}")
    for d in difs[:40]:
        print(" ", d)


# ---------------------------------------------------------------- métricas (fixadas antes de ver resultados)

CORTE = 8            # jogos no Main Event para a campanha de jogador ou time; escolhas para campeão
CORTES_TESTE = (5, 8, 12)
Z_MIN = 2.0          # para passar num teste: seguir em 1º (ou último) e a 2 desvios ou mais dos pares
PERMUTACOES = 1000
SEMENTE = 2026

# nome: (rótulo, como agrega). "media" = média dos jogos; "soma" = razão de somas, calculada em _campanhas.
MET_JOG = {
    "kda": ("KDA", "soma"), "kp": ("participação em abates", "soma"), "mortes": ("mortes por jogo", "media"),
    "abates": ("abates por jogo", "media"), "dpm": ("dano por minuto", "media"),
    "damageshare": ("parcela do dano do time", "media"), "dtpm": ("dano recebido por minuto", "media"),
    "goldshare": ("parcela do ouro do time", "media"), "cspm": ("CS por minuto", "media"),
    "vspm": ("placar de visão por minuto", "media"), "wcpm": ("wards destruídas por minuto", "media"),
    "gd15": ("ouro de vantagem aos 15", "media"), "xpd15": ("XP de vantagem aos 15", "media"),
    "csd15": ("CS de vantagem aos 15", "media"), "fb": ("participação no primeiro abate", "media"),
    "dano_ouro": ("dano por ouro ganho", "soma"), "torres_pm": ("dano em torres por minuto", "media"),
}
MET_TIME = {
    "vitoria": "vitórias", "gd15": "ouro de vantagem aos 15", "kpm": "abates do time por minuto",
    "ckpm": "abates no jogo por minuto", "mortes_pm": "mortes do time por minuto", "minutos": "duração do jogo",
    "fb": "primeiro abate", "fd": "primeiro dragão", "ft": "primeira torre", "fh": "primeiro arauto",
    "dragoes": "dragões por jogo", "baroes": "barões por jogo", "torres_saldo": "saldo de torres",
    "dpm": "dano por minuto", "vspm": "visão por minuto", "wcpm": "wards destruídas por minuto",
    "gspd": "diferença de ouro gasto",
}
MET_JOGO = ["dpm", "damageshare", "abates", "mortes", "assist", "kda", "cspm", "vspm", "wcpm", "gd15", "xpd15",
            "csd15", "goldshare", "dtpm", "torres_pm"]
# Composto para o paradoxo do jogador; CS/min fica de fora do suporte.
COMPOSTO = ["kda", "kp", "dpm", "damageshare", "gd15", "xpd15", "csd15", "cspm", "vspm"]
# Perfil: estilo, não só qualidade.
PERFIL = ["damageshare", "goldshare", "kp", "dtpm", "vspm", "wcpm", "mortes", "gd15", "fb", "torres_pm"]


def tabelas() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = carregar_oe()
    assert (df["datacompleteness"] == "complete").all()
    pg = df[df["position"] != "team"].copy()
    tm = df[df["position"] == "team"].copy()
    pg["jogador"] = pg["playername"] + " (" + pg["teamname"] + ")"
    pg = pg.rename(columns={"kills": "abates", "deaths": "mortes", "assists": "assist", "damagetakenperminute": "dtpm",
                            "earnedgoldshare": "goldshare", "golddiffat15": "gd15", "xpdiffat15": "xpd15",
                            "csdiffat15": "csd15"})
    pg["kda"] = (pg["abates"] + pg["assist"]) / pg["mortes"].clip(lower=1)
    pg["fb"] = (pg["firstbloodkill"].fillna(0) + pg["firstbloodassist"].fillna(0)).clip(upper=1)
    pg["torres_pm"] = pg["damagetotowers"] / pg["minutos"]
    pg["kp"] = (pg["abates"] + pg["assist"]) / pg["teamkills"].replace(0, np.nan)
    pg["dano_ouro"] = pg["damagetochampions"] / pg["earnedgold"]
    pg["vitoria"] = pg["result"]
    adv = tm[["gameid", "side", "teamname"]].copy()
    adv["side"] = adv["side"].map({"Blue": "Red", "Red": "Blue"})
    pg = pg.merge(adv.rename(columns={"teamname": "adversario"}), on=["gameid", "side"], how="left")
    tm = tm.rename(columns={"golddiffat15": "gd15", "team kpm": "kpm", "firstblood": "fb", "firstdragon": "fd",
                            "firsttower": "ft", "firstherald": "fh", "dragons": "dragoes", "barons": "baroes"})
    tm["vitoria"] = tm["result"]
    tm["mortes_pm"] = tm["teamdeaths"] / tm["minutos"]
    tm["torres_saldo"] = tm["towers"] - tm["opp_towers"]
    tm = tm.merge(adv.rename(columns={"teamname": "adversario"}), on=["gameid", "side"], how="left")
    return pg, tm


def campanhas(pg: pd.DataFrame, chave=("ano", "jogador", "position")) -> pd.DataFrame:
    chave = list(chave)
    g = pg.groupby(chave, sort=False)
    medias = g[[m for m, (_, a) in MET_JOG.items() if a == "media"]].mean()
    s = g[["abates", "mortes", "assist", "teamkills", "damagetochampions", "earnedgold", "vitoria"]].sum()
    out = medias.copy()
    out["kda"] = (s["abates"] + s["assist"]) / s["mortes"].clip(lower=1)
    out["kp"] = (s["abates"] + s["assist"]) / s["teamkills"].replace(0, np.nan)
    out["dano_ouro"] = s["damagetochampions"] / s["earnedgold"]
    out["jogos"] = g.size()
    out["vitorias"] = s["vitoria"]
    return out.reset_index()


def campanhas_time(tm: pd.DataFrame, chave=("ano", "teamname")) -> pd.DataFrame:
    g = tm.groupby(list(chave), sort=False)
    out = g[list(MET_TIME)].mean()
    out["jogos"] = g.size()
    return out.reset_index()


def z_loo(x: np.ndarray) -> np.ndarray:
    """Desvios de cada um contra a média e o desvio padrão dos outros."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 4:
        return np.full(n, np.nan)
    s, s2 = np.nansum(x), np.nansum(x * x)
    m = (s - x) / (n - 1)
    v = ((s2 - x * x) - (n - 1) * m * m) / (n - 2)
    return (x - m) / np.sqrt(np.where(v > 0, v, np.nan))


def com_z(camp: pd.DataFrame, metricas, grupo=("ano", "position"), corte=CORTE) -> pd.DataFrame:
    c = camp[camp["jogos"] >= corte].copy()
    for m in metricas:
        c["z_" + m] = c.groupby(list(grupo))[m].transform(lambda s: pd.Series(z_loo(s.values), index=s.index))
    return c


def extremos(cz: pd.DataFrame, metricas, rotulo, grupo=("ano", "position"), nome="jogador") -> pd.DataFrame:
    """Para cada métrica e grupo de 2026: o 1º e o último, com distância para o 2º e posição na história."""
    linhas = []
    for m in metricas:
        col = "z_" + m
        for chave, d in cz[cz["ano"] == 2026].groupby(list(grupo)[1:] or (lambda _: "todos")):
            d = d.dropna(subset=[col]).sort_values(col)
            if len(d) < 4:
                continue
            for lado, a, b in (("alto", d.iloc[-1], d.iloc[-2]), ("baixo", d.iloc[0], d.iloc[1])):
                hist = cz.dropna(subset=[col])
                if len(list(grupo)) > 1:
                    hist = hist[hist[list(grupo)[1]] == a[list(grupo)[1]]]
                pos = int((hist[col] > a[col]).sum() + 1) if lado == "alto" else int((hist[col] < a[col]).sum() + 1)
                linhas.append({"tipo": rotulo, "metrica": m, "grupo": chave, "lado": lado, "nome": a[nome],
                               "valor": a[m], "z": a[col], "segundo": b[nome], "valor2": b[m],
                               "gap_z": abs(a[col] - b[col]), "jogos": a["jogos"],
                               "rank_hist": pos, "n_hist": len(hist)})
    return pd.DataFrame(linhas)


def _desvios(camp: pd.DataFrame, metricas, grupo) -> dict:
    """Maior e menor distância à média dos outros, em unidades da métrica, por métrica e grupo; com o dono."""
    c = camp[camp["jogos"] >= CORTE]
    out = {}
    for chave, d in (c.groupby(grupo) if grupo else [("todos", c)]):
        n = len(d)
        for m in metricas:
            x = d[m].values.astype(float)
            dev = x - (np.nansum(x) - x) / (n - 1)
            nome = d.iloc[:, 0 if not grupo else 0]
            i, j = np.nanargmax(dev), np.nanargmin(dev)
            out[(m, str(chave), "alto")] = dev[i]
            out[(m, str(chave), "baixo")] = -dev[j]
    return out


def acaso(obs: dict, nulos: list[dict]) -> pd.DataFrame:
    """p de cada teste pela permutação e p corrigido pela varredura inteira (Westfall-Young, min-p)."""
    chaves = list(obs)
    N = np.array([[nl[k] for k in chaves] for nl in nulos])
    O = np.array([obs[k] for k in chaves])
    n = len(N)
    p_obs = (1 + (N >= O).sum(0)) / (n + 1)
    S = np.sort(N, axis=0)
    p_perm = np.column_stack([n - np.searchsorted(S[:, t], N[:, t], "left") for t in range(N.shape[1])]) / n
    minp = p_perm.min(1)
    p_corr = np.array([(1 + (minp <= p).sum()) / (n + 1) for p in p_obs])
    return pd.DataFrame([{"metrica": k[0], "grupo": k[1], "lado": k[2], "desvio": o, "p": p, "p_corr": pc}
                         for k, o, p, pc in zip(chaves, O, p_obs, p_corr)])


def nulo_jogadores(pg26: pd.DataFrame, n=PERMUTACOES) -> list[dict]:
    """Embaralha as partidas entre jogadores da mesma rota, mantendo quantas cada um jogou."""
    rng = np.random.default_rng(SEMENTE)
    nulos = []
    for _ in range(n):
        p = pg26.copy()
        p["jogador"] = p.groupby("position")["jogador"].transform(lambda s: rng.permutation(s.values))
        nulos.append(_desvios(campanhas(p), list(MET_JOG), "position"))
    return nulos


def nulo_times(tm26: pd.DataFrame, n=PERMUTACOES) -> list[dict]:
    rng = np.random.default_rng(SEMENTE)
    nulos = []
    for _ in range(n):
        t = tm26.copy()
        t["teamname"] = rng.permutation(t["teamname"].values)
        nulos.append(_desvios(campanhas_time(t), list(MET_TIME), None))
    return nulos


def campeoes(pg: pd.DataFrame, tm: pd.DataFrame) -> pd.DataFrame:
    jogos = tm.groupby("ano")["gameid"].nunique()
    picks = pg.groupby(["ano", "champion"]).agg(escolhas=("vitoria", "size"), vitorias=("vitoria", "sum")).reset_index()
    cols_ban = [f"ban{i}" for i in range(1, 6)]
    bans = tm[["ano", "gameid", *cols_ban]].melt(id_vars=["ano", "gameid"], value_vars=cols_ban, value_name="champion")
    bans = bans.dropna(subset=["champion"]).groupby(["ano", "champion"]).size().rename("bans").reset_index()
    c = picks.merge(bans, on=["ano", "champion"], how="outer").fillna({"escolhas": 0, "vitorias": 0, "bans": 0})
    c["presenca"] = (c["escolhas"] + c["bans"]) / c["ano"].map(jogos)
    c["taxa"] = c["vitorias"] / c["escolhas"].replace(0, np.nan)
    c["z_taxa"] = (c["vitorias"] - c["escolhas"] / 2) / np.sqrt(c["escolhas"] / 4).replace(0, np.nan)
    return c


def nulo_campeao(c26: pd.DataFrame, n=10000) -> np.ndarray:
    rng = np.random.default_rng(SEMENTE)
    ns = c26.loc[c26["escolhas"] >= CORTE, "escolhas"].astype(int).values
    w = rng.binomial(ns, 0.5, size=(n, len(ns)))
    return np.abs((w - ns / 2) / np.sqrt(ns / 4)).max(axis=1)


def paradoxo_time(tm: pd.DataFrame) -> pd.DataFrame:
    """Vitórias reais contra as esperadas pelo ouro aos 15 (logística em todos os jogos de Mundial)."""
    import statsmodels.api as sm

    d = tm.dropna(subset=["gd15"])
    fit = sm.Logit(d["vitoria"], sm.add_constant(d["gd15"] / 1000)).fit(disp=0)
    d = d.assign(p=fit.predict(sm.add_constant(d["gd15"] / 1000)))
    g = d.groupby(["ano", "teamname"]).agg(jogos=("vitoria", "size"), vitorias=("vitoria", "sum"),
                                            esperadas=("p", "sum"), var=("p", lambda p: (p * (1 - p)).sum()),
                                            gd15=("gd15", "mean")).reset_index()
    g["z"] = (g["vitorias"] - g["esperadas"]) / np.sqrt(g["var"])
    return g[g["jogos"] >= CORTE]


def paradoxo_jogador(cz: pd.DataFrame) -> pd.DataFrame:
    """Composto de desvios do jogador contra a taxa de vitória do time: quem joga muito e perde, ou o contrário."""
    import statsmodels.api as sm

    c = cz.copy()
    cols = ["z_" + m for m in COMPOSTO]
    c["composto"] = c[cols].where(~((c["position"] == "sup").values[:, None] & np.array([m == "cspm" for m in COMPOSTO])))\
        .mean(axis=1)
    c["taxa"] = c["vitorias"] / c["jogos"]
    fit = sm.OLS(c["composto"], sm.add_constant(c["taxa"])).fit()
    c["resid"] = fit.resid / fit.resid.std()
    return c


def perfil_unico(cz: pd.DataFrame) -> pd.DataFrame:
    """Distância de cada campanha à mais parecida de outro jogador, na mesma rota, de 2016 a 2026."""
    cols = ["z_" + m for m in PERFIL]
    linhas = []
    for pos, d in cz.dropna(subset=cols).groupby("position"):
        x = d[cols].values
        nomes = d["jogador"].str.replace(r" \(.*", "", regex=True).to_numpy(dtype=object)
        dist = np.sqrt(((x[:, None, :] - x[None, :, :]) ** 2).sum(-1))
        dist[nomes[:, None] == nomes[None, :]] = np.inf
        j = dist.argmin(1)
        for i in range(len(d)):
            linhas.append({"ano": d["ano"].iat[i], "jogador": d["jogador"].iat[i], "position": pos,
                           "dist": dist[i, j[i]], "vizinho": f"{d['jogador'].iat[j[i]]} {d['ano'].iat[j[i]]}"})
    p = pd.DataFrame(linhas)
    p["z_dist"] = p.groupby("position")["dist"].transform(lambda s: (s - s.mean()) / s.std())
    p["rank_hist"] = p.groupby("position")["dist"].rank(ascending=False)
    return p


def nulo_perfil(pg: pd.DataFrame, camp_hist: pd.DataFrame, n=500) -> tuple[float, np.ndarray]:
    """Maior distância ao vizinho que o acaso produz em 2026: embaralha as partidas entre jogadores da mesma rota."""
    rng = np.random.default_rng(SEMENTE)
    cols = ["z_" + m for m in PERFIL]
    hist = camp_hist[camp_hist["ano"] < 2026].dropna(subset=cols)

    def maior(c26):
        c26 = com_z(c26, PERFIL).dropna(subset=cols)
        out = []
        for pos, d in c26.groupby("position"):
            h = hist[hist["position"] == pos]
            x, y = d[cols].values, h[cols].values
            dist = np.sqrt(((x[:, None, :] - y[None, :, :]) ** 2).sum(-1))
            nx = d["jogador"].str.replace(r" \(.*", "", regex=True).to_numpy(dtype=object)
            ny = h["jogador"].str.replace(r" \(.*", "", regex=True).to_numpy(dtype=object)
            dist[nx[:, None] == ny[None, :]] = np.inf
            out.append(dist.min(1).max())
        return max(out)

    p26 = pg[pg["ano"] == 2026]
    obs = maior(campanhas(p26))
    nulos = []
    for _ in range(n):
        p = p26.copy()
        p["jogador"] = p.groupby("position")["jogador"].transform(lambda s: rng.permutation(s.values))
        nulos.append(maior(campanhas(p)))
    return obs, np.array(nulos)


def series(pg: pd.DataFrame) -> pd.DataFrame:
    """Numera as séries: mesmo par de times, jogos seguidos, número do jogo crescente."""
    g = pg[["ano", "gameid", "date", "game", "teamname", "adversario"]].drop_duplicates("gameid").copy()
    g["par"] = [" x ".join(sorted([a, b])) for a, b in zip(g["teamname"], g["adversario"])]
    g = g.sort_values(["ano", "par", "date"])
    novo = (g["par"] != g["par"].shift()) | (g["game"] <= g.groupby("par")["game"].shift().fillna(99).where(
        g["par"] == g["par"].shift(), 99)) | (pd.to_datetime(g["date"]).diff().dt.total_seconds() > 86400)
    g["serie"] = novo.cumsum()
    return pg.merge(g[["gameid", "serie"]], on="gameid")


def jogo_unico(pg: pd.DataFrame) -> pd.DataFrame:
    """Para cada métrica de jogo: z na própria edição e rota; o 1º e o último da história, e onde está o melhor de 2026."""
    d = pg.copy()
    linhas = []
    for m in MET_JOGO:
        d["z"] = d.groupby(["ano", "position"])[m].transform(lambda s: (s - s.mean()) / s.std())
        for lado in ("alto", "baixo"):
            o = d.dropna(subset=["z"]).sort_values("z", ascending=(lado == "baixo"))
            topo = o.iloc[0]
            o26 = o[o["ano"] == 2026].iloc[0]
            linhas.append({"metrica": m, "lado": lado, "recorde": f"{topo['jogador']} {topo['ano']} ({topo['champion']})",
                           "z_rec": topo["z"], "valor_rec": topo[m], "melhor26": f"{o26['jogador']} ({o26['champion']})",
                           "gameid26": o26["gameid"], "z26": o26["z"], "valor26": o26[m],
                           "rank26": int((o["z"] > o26["z"]).sum() + 1) if lado == "alto" else int((o["z"] < o26["z"]).sum() + 1),
                           "n": len(o)})
    return pd.DataFrame(linhas)


def varredura() -> None:
    pg, tm = tabelas()
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_rows", 400)
    camp = com_z(campanhas(pg), MET_JOG)
    nperm = int(sys.argv[2]) if len(sys.argv) > 2 else PERMUTACOES
    ext = extremos(camp, MET_JOG, "jogador")
    c26 = campanhas(pg[pg["ano"] == 2026])
    ac = acaso(_desvios(c26, list(MET_JOG), "position"), nulo_jogadores(pg[pg["ano"] == 2026], nperm))
    ext["grupo"] = ext["grupo"].map(lambda g: str(g[0] if isinstance(g, tuple) else g))
    ext = ext.merge(ac, on=["metrica", "grupo", "lado"])
    print(f"\nJOGADORES ({nperm} permutações)")
    print(ext.sort_values("p").head(40).round(4).to_string())

    ct = com_z(campanhas_time(tm), MET_TIME, grupo=("ano",))
    et = extremos(ct, MET_TIME, "time", grupo=("ano",), nome="teamname")
    act = acaso(_desvios(campanhas_time(tm[tm["ano"] == 2026]), list(MET_TIME), None), nulo_times(tm[tm["ano"] == 2026], nperm))
    et["grupo"] = "todos"
    et = et.merge(act, on=["metrica", "grupo", "lado"])
    print("\nTIMES")
    print(et.sort_values("p").head(20).round(4).to_string())

    c = campeoes(pg, tm)
    c26 = c[c["ano"] == 2026]
    nc = nulo_campeao(c26)
    print(f"\nNULO campeões: p95={np.quantile(nc, .95):.2f}")
    print(c26[c26["escolhas"] >= CORTE].sort_values("z_taxa", key=abs, ascending=False).head(10).round(2).to_string())
    ch = c[c["escolhas"] >= CORTE]
    print("histórico z_taxa: top", ch.nlargest(5, "z_taxa")[["ano", "champion", "escolhas", "taxa", "z_taxa"]].round(2).values.tolist())
    print("histórico z_taxa: fundo", ch.nsmallest(5, "z_taxa")[["ano", "champion", "escolhas", "taxa", "z_taxa"]].round(2).values.tolist())
    print("presença 2026:", c26.nlargest(5, "presenca")[["champion", "presenca", "escolhas", "bans", "taxa"]].round(2).values.tolist())
    print("presença história:", c.nlargest(8, "presenca")[["ano", "champion", "presenca"]].round(2).values.tolist())

    pt = paradoxo_time(tm)
    print("\nPARADOXO times 2026:\n", pt[pt["ano"] == 2026].sort_values("z").round(2).to_string())
    print("história extremos:", pt.nlargest(3, "z")[["ano", "teamname", "z"]].round(2).values.tolist(),
          pt.nsmallest(3, "z")[["ano", "teamname", "z"]].round(2).values.tolist())

    pj = paradoxo_jogador(camp)
    p26 = pj[pj["ano"] == 2026].sort_values("resid")
    print("\nPARADOXO jogador 2026 (resid):\n", pd.concat([p26.head(4), p26.tail(4)])[["jogador", "position", "jogos", "taxa", "composto", "resid"]].round(2).to_string())
    print("rank hist do maior |resid| 2026:", pj["resid"].abs().rank(ascending=False)[p26["resid"].abs().idxmax()], "de", len(pj))

    pu = perfil_unico(camp)
    print("\nPERFIL único 2026:\n", pu[pu["ano"] == 2026].sort_values("dist", ascending=False).head(8).round(2).to_string())

    ju = jogo_unico(pg)
    print("\nJOGO único:\n", ju.round(2).to_string())

    ps = series(pg)
    sc = campanhas(ps, chave=("ano", "serie", "jogador", "position"))
    sc = sc[sc["jogos"] >= 3].copy()
    for m in MET_JOG:
        sc["z_" + m] = sc.groupby(["ano", "position"])[m].transform(lambda s: (s - s.mean()) / s.std())
    zs = sc[["z_" + m for m in MET_JOG]]
    sc["zmax"], sc["met"] = zs.abs().max(axis=1), zs.abs().idxmax(axis=1)
    print("\nSÉRIES (≥3 jogos) maiores |z| da história:\n", sc.nlargest(8, "zmax")[["ano", "jogador", "jogos", "met", "zmax"]].round(2).to_string())
    s26 = sc[sc["ano"] == 2026]
    print("2026:\n", s26.nlargest(5, "zmax")[["jogador", "jogos", "met", "zmax"]].round(2).to_string())


# ---------------------------------------------------------------- testes

INICIO_QUARTAS = "2026-11-01"
BOOT = 2000
MIN_JOGOS_FORTES = 4     # jogos contra times das quartas, para entrar na comparação do teste de adversários
MIN_BASE_CAMPEAO = 20    # partidas do campeão na rota, em 2026 no mundo todo, para servir de régua


def _posto(c: pd.DataFrame, m: str, jogador: str, lado: str) -> tuple[int, float, float]:
    """Posição do jogador (1 = mais extremo no lado pedido), z contra os outros e valor do 2º."""
    c = c.dropna(subset=[m])
    z = pd.Series(z_loo(c[m].values), index=c.index)
    sinal = 1 if lado == "alto" else -1
    ordem = (sinal * c[m]).sort_values(ascending=False)
    i = c.index[c["jogador"] == jogador]
    if len(i) == 0:
        return 0, float("nan"), float("nan")
    posto = int(list(ordem.index).index(i[0]) + 1)
    outro = ordem.index[1] if posto == 1 else ordem.index[0]
    return posto, float(z[i[0]]), float(c.loc[outro, m])


def _passa(posto, z, lado) -> bool:
    return posto == 1 and (z >= Z_MIN if lado == "alto" else z <= -Z_MIN)


def testes_jogador(pg: pd.DataFrame, jogador: str, m: str, lado: str) -> list[dict]:
    p26 = pg[pg["ano"] == 2026].copy()
    pos = p26.loc[p26["jogador"] == jogador, "position"].iat[0]
    rota = p26[p26["position"] == pos].copy()
    out = []

    def linha(teste, variante, c, corte=CORTE, fica=True):
        # O corte vale para os pares; o candidato fica mesmo se o teste tirou jogos dele, menos no teste do próprio corte.
        c = c[(c["jogos"] >= corte) | ((c["jogador"] == jogador) & fica)]
        posto, z, v2 = _posto(c, m, jogador, lado)
        v = c.loc[c["jogador"] == jogador, m]
        out.append({"teste": teste, "variante": variante, "valor": v.iat[0] if len(v) else np.nan,
                    "posto": posto, "z": z, "valor_2o": v2, "passa": _passa(posto, z, lado)})

    base = campanhas(rota)
    # amostra
    for corte in CORTES_TESTE:
        linha("amostra", f"corte de {corte} jogos", base, corte, fica=False)
    meus = rota[rota["jogador"] == jogador]
    melhor = meus[m].idxmax() if lado == "alto" else meus[m].idxmin()
    linha("amostra", "sem o melhor jogo dele", campanhas(rota.drop(index=melhor)))
    rng = np.random.default_rng(SEMENTE)
    c8 = base[base["jogos"] >= CORTE]
    _, _, v2 = _posto(c8, m, jogador, lado)
    boots = []
    for _ in range(BOOT):
        amostra = meus.sample(len(meus), replace=True, random_state=int(rng.integers(1 << 31)))
        boots.append(campanhas(amostra)[m].iat[0])
    lo, hi = np.quantile(boots, [.025, .975])
    ok = lo > v2 if lado == "alto" else hi < v2
    out.append({"teste": "amostra", "variante": f"intervalo de 95% ({lo:.3g} a {hi:.3g}) contra o 2º", "valor": np.nan,
                "posto": np.nan, "z": np.nan, "valor_2o": v2, "passa": bool(ok)})
    # adversários
    fortes = set(p26.loc[p26["date"] >= INICIO_QUARTAS, "teamname"])
    linha("adversários", "só contra times das quartas", campanhas(rota[rota["adversario"].isin(fortes)]), MIN_JOGOS_FORTES)
    if MET_JOG[m][1] == "media":
        r = rota.copy()
        soma = r.groupby("adversario")[m].transform("sum")
        n = r.groupby("adversario")[m].transform("count")
        cedido = (soma - r[m]) / (n - 1)
        r[m] = r[m] - (cedido - r[m].mean())
        linha("adversários", "ajustado pelo que cada adversário cede na rota", campanhas(r))
    # campeão
    mais = meus["champion"].value_counts().index[0]
    linha("campeão", f"sem o campeão mais jogado ({mais}, {int((meus['champion'] == mais).sum())} jogos)",
          campanhas(rota[~((rota["jogador"] == jogador) & (rota["champion"] == mais))]))
    if MET_JOG[m][1] == "media":
        ano = pd.read_csv(OE_DIR / "2026.csv", low_memory=False, usecols=["playername", "position", "champion",
                                                                          "earnedgoldshare", "cspm", "golddiffat15",
                                                                          "xpdiffat15", "csdiffat15", "dpm",
                                                                          "damageshare", "damagetakenperminute",
                                                                          "vspm", "wcpm", "deaths", "kills",
                                                                          "damagetotowers", "gamelength"])
        ano = ano.rename(columns={"earnedgoldshare": "goldshare", "golddiffat15": "gd15", "xpdiffat15": "xpd15",
                                  "csdiffat15": "csd15", "damagetakenperminute": "dtpm", "deaths": "mortes",
                                  "kills": "abates"})
        ano["torres_pm"] = ano["damagetotowers"] / (ano["gamelength"] / 60)
        ano = ano[ano["position"] == pos]
        r = rota.copy()
        regua = {}
        for (nome, camp), _ in r.groupby(["playername", "champion"]):
            b = ano[(ano["champion"] == camp) & (ano["playername"] != nome)][m].dropna()
            regua[(nome, camp)] = b.mean() if len(b) >= MIN_BASE_CAMPEAO else ano[m].mean()
        r[m] = r[m] - [regua[(a, b)] for a, b in zip(r["playername"], r["champion"])]
        linha("campeão", "acima do que o mesmo campeão rende na rota em 2026 (todas as ligas)", campanhas(r))
    # posição
    linha("posição", f"só contra os {pos} (régua do método)", base)
    return out


def testes_campeao(pg: pd.DataFrame, tm: pd.DataFrame, campeao: str) -> list[dict]:
    """Adaptação declarada: amostra = cortes e uma vitória a mais; adversários = força dos dois times;
    campeão -> jogador: sem o time que mais o escolheu; posição = rota a rota e o resto do mundo em 2026."""
    p26 = pg[pg["ano"] == 2026]
    c = campeoes(pg, tm)
    c26 = c[c["ano"] == 2026]
    out = []
    r = c26.set_index("champion").loc[campeao]
    for corte in CORTES_TESTE:
        d = c26[c26["escolhas"] >= corte].sort_values("z_taxa")
        out.append({"teste": "amostra", "variante": f"corte de {corte} escolhas", "valor": r["taxa"],
                    "posto": int(list(d["champion"]).index(campeao) + 1), "z": r["z_taxa"],
                    "passa": d["champion"].iat[0] == campeao and r["z_taxa"] <= -Z_MIN})
    w, n = r["vitorias"] + 1, r["escolhas"]
    z1 = (w - n / 2) / np.sqrt(n / 4)
    out.append({"teste": "amostra", "variante": "com uma vitória a mais", "valor": w / n, "z": z1, "passa": z1 <= -Z_MIN})
    # adversários: chance de vitória pela campanha dos dois times sem os jogos do campeão (log5)
    jogos = p26[p26["champion"] == campeao]
    sem = tm[(tm["ano"] == 2026) & ~tm["gameid"].isin(jogos["gameid"])]
    taxa = sem.groupby("teamname")["vitoria"].mean()
    ps = []
    for _, j in jogos.iterrows():
        a, b = taxa.get(j["teamname"], .5), taxa.get(j["adversario"], .5)
        ps.append(a * (1 - b) / (a * (1 - b) + b * (1 - a)) if 0 < a + b < 2 else .5)
    ps = np.array(ps)
    zadv = (jogos["vitoria"].sum() - ps.sum()) / np.sqrt((ps * (1 - ps)).sum())
    out.append({"teste": "adversários", "variante": f"esperadas pela força dos times: {ps.sum():.1f} vitórias",
                "valor": jogos["vitoria"].sum(), "z": zadv, "passa": zadv <= -Z_MIN})
    # campeão -> jogador
    time_mais = jogos["teamname"].value_counts()
    sem_t = jogos[jogos["teamname"] != time_mais.index[0]]
    z2 = (sem_t["vitoria"].sum() - len(sem_t) / 2) / np.sqrt(len(sem_t) / 4)
    out.append({"teste": "campeão", "variante": f"sem o time que mais o escolheu ({time_mais.index[0]}, {time_mais.iat[0]})",
                "valor": sem_t["vitoria"].mean(), "z": z2, "passa": z2 <= -Z_MIN})
    # posição e mundo
    for pos, d in jogos.groupby("position"):
        out.append({"teste": "posição", "variante": f"{pos}: {int(d['vitoria'].sum())}/{len(d)}", "valor": d["vitoria"].mean(),
                    "z": (d["vitoria"].sum() - len(d) / 2) / np.sqrt(len(d) / 4), "passa": None})
    ano = pd.read_csv(OE_DIR / "2026.csv", low_memory=False, usecols=["league", "champion", "result", "position"])
    resto = ano[(ano["champion"] == campeao) & (ano["league"] != "WLDs")]
    out.append({"teste": "posição", "variante": f"resto do mundo em 2026: {int(resto['result'].sum())}/{len(resto)}",
                "valor": resto["result"].mean(), "z": np.nan, "passa": None})
    return out


CANDIDATOS = [("Zest (LØS)", "goldshare", "alto"), ("Zest (LØS)", "cspm", "alto"),
              ("Jojopyun (Movistar KOI)", "xpd15", "baixo"), ("Jojopyun (Movistar KOI)", "gd15", "baixo"),
              ("Isles (LYON)", "dpm", "baixo"), ("Keria (T1)", "gd15", "alto"), ("Keria (T1)", "torres_pm", "alto"),
              ("Oner (T1)", "damageshare", "baixo"), ("Knight (Bilibili Gaming)", "goldshare", "alto"),
              ("Elyoya (Movistar KOI)", "kp", "alto")]


def testar() -> None:
    pg, tm = tabelas()
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 90)
    for j, m, lado in CANDIDATOS:
        t = pd.DataFrame(testes_jogador(pg, j, m, lado))
        print(f"\n== {j} · {MET_JOG[m][0]} ({lado}) · passa em {t['passa'].sum()}/{len(t)}")
        print(t.round(3).to_string(index=False))
    for camp in ("Rumble", "Akali"):
        print(f"\n== {camp}")
        print(pd.DataFrame(testes_campeao(pg, tm, camp)).round(3).to_string(index=False))
    obs, nl = nulo_perfil(pg, com_z(campanhas(pg), MET_JOG))
    print(f"\n== perfil único: maior distância de 2026 = {obs:.2f}; acaso p50={np.median(nl):.2f} "
          f"p95={np.quantile(nl, .95):.2f}; p={(1 + (nl >= obs).sum()) / (len(nl) + 1):.3f}")


# ---------------------------------------------------------------- relatório

DESTAQUE, CINZA, TINTA = "#B45309", "#B8B8B8", "#333333"
# Ordem do top 5 (decidida pelos testes: ver a seção "Decisão"). (nome, métrica, lado, posição, rótulo curto)
TOP5 = [("Rumble", "taxa", "baixo", None, "Rumble"),
        ("Zest (LØS)", "goldshare", "alto", "top", "Zest"),
        ("Jojopyun (Movistar KOI)", "xpd15", "baixo", "mid", "Jojopyun"),
        ("Oner (T1)", "damageshare", "baixo", "jng", "Oner"),
        ("Keria (T1)", "gd15", "alto", "sup", "Keria")]


def _faixa(pontos: pd.DataFrame, y: str, alvo, rotulo: str, titulo: str, eixo: str, arquivo: Path, pct=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    rng = np.random.default_rng(1)
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    x = pontos["ano"] + rng.uniform(-.25, .25, len(pontos))
    eh = pontos.index == alvo
    ax.scatter(x[~eh], pontos.loc[~eh, y], s=26, color=CINZA, edgecolor="white", linewidth=.6, zorder=2)
    ax.scatter(x[eh], pontos.loc[eh, y], s=90, color=DESTAQUE, edgecolor="white", linewidth=1.5, zorder=3)
    ax.annotate(rotulo, (x[eh].iloc[0], pontos.loc[alvo, y]), xytext=(-12, 0), textcoords="offset points",
                ha="right", va="center", color=TINTA, fontsize=10, fontweight="bold")
    ax.set_title(titulo, loc="left", color=TINTA, fontsize=12)
    ax.set_ylabel(eixo, color=TINTA)
    ax.set_xticks(list(ANOS))
    if pct:
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#999999")
    ax.tick_params(colors="#555555")
    ax.grid(axis="y", color="#EEEEEE", zorder=0)
    fig.tight_layout()
    fig.savefig(arquivo)
    plt.close(fig)


def _f(v, m):
    if m in ("goldshare", "damageshare", "kp", "fb", "taxa"):
        return f"{v:.1%}".replace(".", ",")
    if m in ("gd15", "xpd15"):
        return f"{v:+.0f}"
    return f"{v:.2f}".replace(".", ",")


def _tabela_testes(t: pd.DataFrame) -> str:
    linhas = ["| Teste | Variante | Resultado | Passa |", "|---|---|---|:-:|"]
    for _, r in t.iterrows():
        res = []
        if pd.notna(r.get("posto")) and r.get("posto"):
            res.append(f"{int(r['posto'])}º")
        if pd.notna(r.get("z")):
            res.append(f"z {r['z']:+.2f}".replace(".", ","))
        if r.get("posto") == 0:
            res = ["fica de fora"]
        p = {True: "sim", False: "**não**", None: "—"}[r["passa"] if r["passa"] in (True, False) else None]
        linhas.append(f"| {r['teste']} | {r['variante']} | {', '.join(res) or '—'} | {p} |")
    return "\n".join(linhas)


def relatorio() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    pg, tm = tabelas()
    p26 = pg[pg["ano"] == 2026]
    camp = com_z(campanhas(pg), MET_JOG)
    c26 = campanhas(p26)
    ac = acaso(_desvios(c26, list(MET_JOG), "position"), nulo_jogadores(p26))
    act = acaso(_desvios(campanhas_time(tm[tm["ano"] == 2026]), list(MET_TIME), None), nulo_times(tm[tm["ano"] == 2026]))
    champs = campeoes(pg, tm)
    ch26 = champs[champs["ano"] == 2026]
    nc = nulo_campeao(ch26)
    obs_perfil, nl_perfil = nulo_perfil(pg, camp)
    pu = perfil_unico(camp)
    ju = jogo_unico(pg)
    jogos26 = tm[tm["ano"] == 2026]["gameid"].nunique()

    def p_de(nome, m, lado):
        pos = camp.loc[(camp["ano"] == 2026) & (camp["jogador"] == nome), "position"].iat[0]
        r = ac[(ac["metrica"] == m) & (ac["grupo"] == pos) & (ac["lado"] == lado)].iloc[0]
        return r["p"], r["p_corr"]

    rumble = ch26.set_index("champion").loc["Rumble"]
    p_rumble = (1 + (nc >= abs(rumble["z_taxa"])).sum()) / (len(nc) + 1)
    hist_ch = champs[champs["escolhas"] >= CORTE].sort_values("z_taxa")

    md = [f"# Outliers do Mundial 2026",
          "",
          f"Gerado por `python -m lolflex.worlds relatorio` (no WSL: `wsl.sh -m lolflex.worlds relatorio`). "
          f"Plano em `lol-content/canais/tira-a-prova/producoes/o-jogador-que-quebrou-as-estatisticas-do-worlds/pesquisa/plano-busca.md`.",
          "",
          "## Resumo",
          "",
          f"- Só um candidato passa no teste de acaso e em todos os testes: **Rumble**, {int(rumble['vitorias'])} vitórias em "
          f"{int(rumble['escolhas'])} escolhas ({_f(rumble['taxa'], 'taxa')}), com {int(rumble['bans'])} bans. É a pior taxa de "
          f"vitória de um campeão com {CORTE}+ escolhas em um Main Event de Mundial desde 2016.",
          f"- O jogador mais fora da curva é **Zest (LØS)**: {_f(c26.set_index('jogador').loc['Zest (LØS)', 'goldshare'], 'goldshare')} "
          f"do ouro do time e {_f(c26.set_index('jogador').loc['Zest (LØS)', 'cspm'], 'cspm')} CS/min. Nas duas, é o top mais "
          "distante dos outros tops da mesma edição desde 2016. O CS/min também é o maior de um top em número bruto "
          "(o 2º é Wunder 2018, 9,71); a parcela do ouro não, porque os tops de 2026 ficaram com pouco ouro (o bruto é 16º). "
          "É o único jogador que passa no teste de acaso, mas cai em dois testes: tem 10 jogos (o corte de 12 o tira) e, "
          "nos 4 jogos contra times das quartas, fica em 3º.",
          "- Times, paradoxos, perfil único, jogo único e série: nada passa no teste de acaso ou é 1º da história.",
          "",
          "## Dados",
          "",
          f"- Oracle's Elixir baixado de novo em 27/11/2026, com a final de 14/11. Main Event de 2026: {jogos26} jogos.",
          "- Ficam de fora a qualificatória regional da LPL (17 a 19/09) e o Play-in (15 a 18/10), que o CSV marca como `WLDs`.",
          "  O Main Event de cada ano começa em: " + ", ".join(f"{a} {d[8:]}/{d[5:7]}" for a, d in INICIO_MAIN.items()) + ".",
          "- Conferência com o gol.gg (lista própria com a final, `data/golgg/worlds2026_main_ids.json`): os 76 jogos casam pelos "
          "10 campeões, sem nenhuma divergência em abates, mortes, assistências e nomes.",
          "- Os jogos `partial` do Oracle's Elixir (sem números aos 15 nem multiabates) caem todos fora do Main Event: o histórico é completo.",
          f"- Corte: {CORTE} jogos no Main Event para jogador e time ({int((c26['jogos'] >= CORTE).sum())} jogadores em 2026, "
          f"9 por rota), {CORTE} escolhas para campeão.",
          "",
          "## Método",
          "",
          "Fixado antes de olhar resultados (ver o plano). Cada número é comparado com os pares da mesma edição: jogador com a "
          "mesma rota, time com os times, campeão com 50%. O z é a distância à média dos outros, em desvios padrão dos outros.",
          "",
          "- Jogador, 17 métricas: " + ", ".join(v[0] for v in MET_JOG.values()) + ".",
          "- Time, 17 métricas: " + ", ".join(MET_TIME.values()) + ".",
          "- Campeão: taxa de vitória (z binomial contra 50%) e presença (escolhas + bans por jogo).",
          "- Paradoxo: vitórias do time contra as esperadas pelo ouro aos 15; composto do jogador contra a vitória do time.",
          "- Perfil único: distância (em desvios) à campanha mais parecida de outro jogador da rota, de 2016 a 2026, em "
          + ", ".join(MET_JOG[m][0] for m in PERFIL) + ".",
          "- Jogo único e série (3+ jogos): z na edição e na rota; para vencer, 1º entre todos de 2016 a 2026.",
          "",
          "**Teste de acaso.** Com 9 jogadores por rota e 170 comparações (17 métricas, 5 rotas, alto e baixo), alguém sai "
          f"extremo por sorte. Embaralho as partidas entre jogadores da mesma rota {PERMUTACOES} vezes, mantendo quantos jogos "
          "cada um jogou, e corrijo pelo conjunto das comparações (Westfall-Young). Passa com p corrigido abaixo de 0,05. "
          "O mesmo para times. Para campeões, sorteio cada campanha como moeda de 50%. O z sozinho não serve como régua "
          "aqui: com 8 pares, o acaso puro já produz |z| de 6 a 10 em alguma métrica.",
          "",
          f"**Testes de robustez** (passa se seguir 1º, ou último, a {Z_MIN:.0f}+ desvios): amostra (cortes de 5, 8 e 12 jogos; "
          "sem o melhor jogo; intervalo de 95% por reamostragem que não alcança o 2º), adversários (só contra os 8 times das "
          "quartas, com 4+ jogos; ajuste pelo que cada adversário cede na rota), campeão (sem o mais jogado; descontado o que o "
          "mesmo campeão rende na rota em 2026, em todas as ligas) e posição (já é a régua do método). Campeão tem testes "
          "adaptados: cortes e uma vitória a mais; vitórias esperadas pela força dos dois times sem os jogos do campeão; sem o "
          "time que mais o escolheu; rota a rota e o resto do mundo.",
          "",
          "A correção de acaso vale dentro de cada família (jogadores, times, campeões, perfil). Somando as famílias, o p do "
          "Rumble ficaria perto de 0,1; o do Zest continua no mínimo medível.",
          ""]

    # ---------- top 5
    md += ["## Top 5", ""]

    # 1. Rumble
    jr = p26[p26["champion"] == "Rumble"]
    t = pd.DataFrame(testes_campeao(pg, tm, "Rumble"))
    pts = champs[champs["escolhas"] >= CORTE].reset_index(drop=True)
    alvo = pts.index[(pts["ano"] == 2026) & (pts["champion"] == "Rumble")][0]
    _faixa(pts, "taxa", alvo, "Rumble 2026", "Taxa de vitória dos campeões com 8+ escolhas, Main Event 2016–2026",
           "vitórias", SAIDA / "1_rumble.png", pct=True)
    seg = hist_ch.iloc[1]
    md += ["### 1. Rumble, o campeão que mais perdeu",
           "",
           "![Rumble](worlds2026/1_rumble.png)",
           "",
           f"- {int(rumble['vitorias'])}/{int(rumble['escolhas'])} vitórias, {int(rumble['bans'])} bans, presença de "
           f"{_f(rumble['presenca'], 'taxa')} dos jogos. z {rumble['z_taxa']:+.2f}; o acaso dá |z| ≥ {np.quantile(nc, .95):.2f} "
           f"em 5% das vezes entre os {int((ch26['escolhas'] >= CORTE).sum())} campeões: p = {p_rumble:.3f}.",
           f"- Na história: o 2º pior é {seg['champion']} {int(seg['ano'])} ({int(seg['vitorias'])}/{int(seg['escolhas'])}).",
           f"- Escolhido por {jr['teamname'].nunique()} times; mais vezes pela {jr['teamname'].value_counts().index[0]}. "
           "Times e resultados: " + "; ".join(f"{k} {int(v['vitoria'].sum())}/{len(v)}" for k, v in jr.groupby("teamname")) + ".",
           "",
           _tabela_testes(t), ""]

    # 2-5. jogadores
    titulos = {"Zest (LØS)": "Zest, o top que ficou com o ouro do time",
               "Jojopyun (Movistar KOI)": "Jojopyun, o pior início de jogo de um mid",
               "Oner (T1)": "Oner, o caçador que quase não deu dano",
               "Keria (T1)": "Keria, o suporte que saía na frente"}
    for i, (nome, m, lado, pos, curto) in enumerate(TOP5[1:], start=2):
        t = pd.DataFrame(testes_jogador(pg, nome, m, lado))
        p, pc = p_de(nome, m, lado)
        pts = camp[camp["position"] == pos].reset_index(drop=True)
        alvo = pts.index[(pts["ano"] == 2026) & (pts["jogador"] == nome)][0]
        arq = f"{i}_{curto.lower()}.png"
        _faixa(pts, m, alvo, f"{curto} 2026", f"{MET_JOG[m][0].capitalize()}, {pos}, Main Event 2016–2026 (8+ jogos)",
               MET_JOG[m][0], SAIDA / arq, pct=m in ("goldshare", "damageshare"))
        eu = pts.loc[alvo]
        d26 = pts[pts["ano"] == 2026].sort_values(m, ascending=(lado == "baixo"))
        hist = pts.sort_values("z_" + m, ascending=(lado == "baixo"))
        posto_h = list(hist.index).index(alvo) + 1
        outros = hist[hist.index != alvo].head(2)
        bruto = pts.sort_values(m, ascending=(lado == "baixo"))
        posto_b = list(bruto.index).index(alvo) + 1
        rec_b = bruto.iloc[0] if posto_b > 1 else bruto.iloc[1]
        md += [f"### {i}. {titulos[nome]}", "", f"![{curto}](worlds2026/{arq})", "",
               f"- {MET_JOG[m][0].capitalize()}: {_f(eu[m], m)} em {int(eu['jogos'])} jogos; o 2º de 2026 é "
               f"{d26.iloc[1]['jogador']} ({_f(d26.iloc[1][m], m)}). z {eu['z_' + m]:+.2f}.",
               f"- Na história da rota: {posto_h}º de {len(hist)} campanhas (em z da edição). Seguem "
               + ", ".join(f"{r['jogador']} {int(r['ano'])} ({_f(r[m], m)})" for _, r in outros.iterrows()) + ".",
               f"- Em número bruto, sem comparar com a edição: {posto_b}º; "
               + (f"o recorde é {rec_b['jogador']} {int(rec_b['ano'])} ({_f(rec_b[m], m)})." if posto_b > 1
                  else f"o 2º é {rec_b['jogador']} {int(rec_b['ano'])} ({_f(rec_b[m], m)})."),
               f"- Acaso: p {p:.4f} sozinho, **{pc:.3f} corrigido** pela varredura "
               f"({'passa' if pc < .05 else 'não passa'}).",
               f"- Robustez: passa em {int(t['passa'].sum())} de {len(t)}.", "", _tabela_testes(t), ""]
        if nome == "Zest (LØS)":
            ano = pd.read_csv(OE_DIR / "2026.csv", low_memory=False)
            z = ano[(ano["playername"] == "Zest") & (ano["league"] == "CBLOL")]
            md += [f"Fora do Mundial: {len(z)} jogos no CBLOL 2026 com {_f(z['cspm'].mean(), 'cspm')} CS/min e "
                   f"{_f(z['earnedgoldshare'].mean(), 'goldshare')} do ouro. O padrão é do time na temporada, não de 10 jogos. "
                   f"Campeões no Mundial: " + ", ".join(f"{k} {v}" for k, v in
                                                        p26[p26['jogador'] == nome]['champion'].value_counts().items()) + ".", ""]

    # ---------- o resto
    md += ["## O que não passou", "",
           "Jogadores com p corrigido abaixo de 0,2 no teste de acaso:", "",
           "| Jogador | Métrica | Lado | Valor | p | p corrigido |", "|---|---|---|--:|--:|--:|"]
    ext = extremos(camp, MET_JOG, "jogador")
    ext["grupo"] = ext["grupo"].map(lambda g: str(g[0] if isinstance(g, tuple) else g))
    ext = ext.merge(ac, on=["metrica", "grupo", "lado"]).sort_values("p")
    for _, r in ext[ext["p_corr"] < .2].iterrows():
        md.append(f"| {r['nome']} | {MET_JOG[r['metrica']][0]} | {r['lado']} | {_f(r['valor'], r['metrica'])} | "
                  f"{r['p']:.4f} | {r['p_corr']:.3f} |")
    et = extremos(com_z(campanhas_time(tm), MET_TIME, grupo=("ano",)), MET_TIME, "time", grupo=("ano",), nome="teamname")
    et["grupo"] = "todos"
    et = et.merge(act, on=["metrica", "grupo", "lado"]).sort_values("p")
    r = et.iloc[0]
    pt = paradoxo_time(tm)
    pj = paradoxo_jogador(camp)
    p26j = pj[pj["ano"] == 2026]
    top_pu = pu[pu["ano"] == 2026].sort_values("dist", ascending=False).iloc[0]
    md += ["",
           f"- **Times**: o mais extremo é {r['nome']} ({MET_TIME[r['metrica']]}, {r['lado']}), p corrigido {r['p_corr']:.2f}.",
           f"- **Paradoxo de time**: o maior desvio entre vitórias reais e esperadas pelo ouro aos 15 é da "
           f"{pt[pt['ano'] == 2026].sort_values('z').iloc[-1]['teamname']} (z {pt[pt['ano'] == 2026]['z'].max():+.2f}); na história "
           f"chega a {pt['z'].max():+.2f} ({pt.loc[pt['z'].idxmax(), 'teamname']} {int(pt.loc[pt['z'].idxmax(), 'ano'])}).",
           f"- **Paradoxo de jogador**: o maior é {p26j.loc[p26j['resid'].abs().idxmax(), 'jogador']} "
           f"(resíduo {p26j['resid'].abs().max():.2f} desvios), {int(pj['resid'].abs().rank(ascending=False)[p26j['resid'].abs().idxmax()])}º "
           f"de {len(pj)} campanhas na história.",
           f"- **Perfil único**: {top_pu['jogador']} é a campanha de caçador mais distante de qualquer outra desde 2016 "
           f"(vizinho mais próximo: {top_pu['vizinho']}), mas o acaso produz distância igual ou maior em "
           f"{(nl_perfil >= obs_perfil).mean():.0%} das vezes (p {(1 + (nl_perfil >= obs_perfil).sum()) / (len(nl_perfil) + 1):.2f}).",
           "- **Jogo único**: nenhum jogo de 2026 é o 1º da história em nenhuma métrica (empates em zero não contam). Os mais altos:",
           ""]
    ju26 = ju[(ju["rank26"] <= 5) & ~((ju["metrica"] == "torres_pm") & (ju["lado"] == "baixo"))]
    for _, r in ju26.iterrows():
        md.append(f"  - {r['melhor26']}: {r['metrica']} {r['lado']} = {r['valor26']:.4g}, {r['rank26']}º de {r['n']} "
                  f"(recorde: {r['recorde']}, {r['valor_rec']:.4g}).")
    md += ["- **Série**: nenhuma série de 2026 é a 1ª da história; a mais alta é Kiin (Gen.G), KDA numa série de 3 jogos, 6º.",
           "",
           "## Decisão",
           "",
           "Regra acertada: primeiro sobreviver aos testes, depois a distância para o 2º. Ordem do top 5:",
           "",
           "1. Rumble: passa no acaso e em todos os testes adaptados.",
           "2. Zest: passa no acaso com folga, cai em 2 testes de robustez (amostra de 10 jogos e só contra as quartas).",
           "3. Jojopyun: cai no corte de 12 (8 jogos) e fica a um passo do acaso.",
           "4. Oner: passa nos 10 testes de robustez, mas não no acaso.",
           "5. Keria: cai no intervalo de reamostragem e no acaso.",
           "",
           "Pela regra, só o Rumble venceu. A escolha final é do usuário.",
           ""]
    (REPORTS_DIR / "worlds2026.md").write_text("\n".join(md), encoding="utf8")
    print("reports/worlds2026.md")


if __name__ == "__main__":
    {"coletar": coletar, "conciliar": conciliar, "varredura": varredura, "testar": testar, "relatorio": relatorio}[sys.argv[1] if len(sys.argv) > 1 else "conciliar"]()
