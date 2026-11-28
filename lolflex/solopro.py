"""Campeões que só funcionam na solo queue: vitória na solo do high elo BR × presença no competitivo (Oracle's Elixir).

Vira reports/solopro.md e EXPORT_DIR/solopro_data.json. Rode com: python -m lolflex.solopro

- Solo: data/features.parquet, fila 420 (Master+ BR, patches 16.19–16.21, outubro de 2026).
- Pro: data/oe/2026.csv, todas as ligas do Oracle's Elixir. A janela principal são os patches 16.17–16.20, o mesmo
  momento do jogo; o ano inteiro entra como conferência.
- Taxa de vitória ajustada pelo ruído da amostra (encolhimento bayesiano empírico): a variação observada entre os
  campeões é a verdadeira mais o ruído binomial, que só depende do número de partidas.
- Grupos: a API não os informa; usa a estimativa de studies.premade_sizes (jogaram juntos em ≥3 partidas da amostra).
"""
import json
import re

import numpy as np
import pandas as pd
from scipy import stats

from .config import DATA_DIR, EXPORT_DIR, REPORTS_DIR
from .procedencia import gravar_export
from .studies import FLEX_ID, SOLO_ID, premade_sizes
from .video_export import _limpo

ANO = 2026
PATCHES = ("16.17", "16.18", "16.19", "16.20")
MIN_JOGOS = 150
# Especialista: o campeão é ≥50% das partidas do jogador na amostra, com ≥5 partidas nele.
ESPEC_MIN, ESPEC_FRACAO = 5, 0.5
ALIAS = {"monkeyking": "wukong", "nunuwillump": "nunu", "nunuandwillump": "nunu", "renataglasc": "renata"}
FAIXAS = [(0, 25, "menos de 25 min"), (25, 32, "25 a 32 min"), (32, 999, "32 min ou mais")]


def chave(nome) -> str:
    k = re.sub(r"[^a-z]", "", str(nome).lower())
    return ALIAS.get(k, k)


def _ic(p, n):
    return 1.96 * np.sqrt(p * (1 - p) / n)


# Solo ---------------------------------------------------------------------------------------------

def _ajustar(g: pd.DataFrame, minimo: int) -> dict:
    """Encolhe a vitória de cada campeão para a média, na proporção do ruído (variância observada = verdadeira +
    média de p(1-p)/n). Acrescenta wr_aj, peso e ic em g e devolve as dispersões."""
    base = g[g.jogos >= minimo]
    media = base.vitorias.sum() / base.jogos.sum()
    obs = base.wr.var()
    ruido = (base.wr * (1 - base.wr) / base.jogos).mean()
    verd = max(obs - ruido, 0.0)
    g["peso"] = verd / (verd + g.wr * (1 - g.wr) / g.jogos)
    g["wr_aj"] = media + g.peso * (g.wr - media)
    g["ic"] = _ic(g.wr, g.jogos)
    return {"media": float(media), "spread_observado": float(np.sqrt(obs)), "spread_ruido": float(np.sqrt(ruido)),
            "spread_verdadeiro": float(np.sqrt(verd)), "fracao_ruido": float(min(ruido / obs, 1.0))}


def _features() -> pd.DataFrame:
    f = pd.read_parquet(DATA_DIR / "features.parquet")
    return f.assign(chave=f.champion.map(chave))


def _solo(f: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    s = f[f.queue_id == SOLO_ID]
    partidas = s.match_id.nunique()
    g = s.groupby("chave").agg(nome_riot=("champion", "first"), jogos=("win", "size"), vitorias=("win", "sum"))
    g["rota"] = s.groupby("chave").role.agg(lambda r: r.value_counts().index[0])
    g["wr"] = g.vitorias / g.jogos
    g["escolha_solo"] = g.jogos / partidas

    # Especialistas: participação do campeão nas partidas de cada jogador.
    por_jog = s.groupby(["puuid", "chave"]).size().rename("n").reset_index()
    por_jog["frac"] = por_jog.n / por_jog.groupby("puuid").n.transform("sum")
    esp = por_jog[(por_jog.n >= ESPEC_MIN) & (por_jog.frac >= ESPEC_FRACAO)][["puuid", "chave"]].assign(esp=1)
    s = s.merge(esp, on=["puuid", "chave"], how="left").fillna({"esp": 0})
    sem = s[s.esp == 0].groupby("chave").win.agg(["mean", "size"])
    g["wr_sem_esp"], g["jogos_sem_esp"] = sem["mean"], sem["size"]
    g["frac_esp"] = s.groupby("chave").esp.mean()

    ruido = _ajustar(g, MIN_JOGOS)
    base = g[g.jogos >= MIN_JOGOS]
    info = {"partidas": int(partidas), "escolhas": int(len(s)), "campeoes": int(len(g)),
            "campeoes_min": int(len(base)), "min_jogos": MIN_JOGOS} | ruido | {
            "margem_100": float(_ic(.5, 100)), "margem_1000": float(_ic(.5, 1000)),
            "duracao_media": float(s.groupby("match_id").duration_min.first().mean()),
            "frac_esp": float(s.esp.mean()),
            "corr_com_sem_esp": float(base.wr.corr(g.loc[base.index, "wr_sem_esp"]))}
    return g, info


# Pro ----------------------------------------------------------------------------------------------

def _oe() -> pd.DataFrame:
    cols = ["gameid", "league", "patch", "position", "champion", "result", "gamelength", "datacompleteness",
            *[f"ban{i}" for i in range(1, 6)], *[f"pick{i}" for i in range(1, 6)]]
    o = pd.read_csv(DATA_DIR / "oe" / f"{ANO}.csv", usecols=cols, dtype={"patch": str}, low_memory=False)
    return o


def _pro(o: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    jog = o[o.position != "team"].assign(chave=lambda d: d.champion.map(chave))
    times = o[o.position == "team"]
    jogos = o.gameid.nunique()
    bans = times.melt(value_vars=[f"ban{i}" for i in range(1, 6)]).value.dropna().map(chave).value_counts()
    p = jog.groupby("chave").agg(nome=("champion", "first"), escolhas=("result", "size"), vit_pro=("result", "sum"))
    p = p.join(bans.rename("bans"), how="outer").fillna({"escolhas": 0, "vit_pro": 0, "bans": 0})
    p["presenca"] = (p.escolhas + p.bans) / jogos
    p["escolha_pro"] = p.escolhas / jogos
    p["ban_pro"] = p.bans / jogos
    p["wr_pro"] = np.where(p.escolhas > 0, p.vit_pro / p.escolhas.clip(lower=1), np.nan)
    info = {"jogos": int(jogos), "ligas": int(o.league.nunique()),
            "duracao_media": float(times.groupby("gameid").gamelength.first().mean() / 60)}
    return p, info


# Testes -------------------------------------------------------------------------------------------

def _grupo(f: pd.DataFrame, conjuntos: dict) -> dict:
    """Vitória na flex contra time sem grupo × contra time com grupo de 3+."""
    flex = f[f.queue_id == FLEX_ID].copy()
    flex["grupo"] = premade_sizes(flex).values
    maior = flex.groupby(["match_id", "team_id"]).grupo.max()
    outro = {100: 200, 200: 100}
    flex["grupo_inimigo"] = [maior.get((m, outro[t]), 1) for m, t in zip(flex.match_id, flex.team_id)]
    flex["tipo"] = np.select([flex.grupo_inimigo == 1, flex.grupo_inimigo >= 3], ["solto", "organizado"], "")
    out = {"partidas_flex": int(flex.match_id.nunique()),
           "times": {k: float(v) for k, v in
                     (maior.groupby(level=0).max().pipe(lambda x: x.value_counts(normalize=True).sort_index())).items()}}
    for nome, chaves in conjuntos.items():
        d = flex[flex.chave.isin(chaves) & (flex.tipo != "")]
        r = d.groupby("tipo").win.agg(["mean", "size"])
        so = d[d.grupo == 1].groupby("tipo").win.agg(["mean", "size"])  # o próprio jogador sozinho
        out[nome] = {t: {"wr": float(r.loc[t, "mean"]), "n": int(r.loc[t, "size"]),
                         "wr_sozinho": float(so.loc[t, "mean"]) if t in so.index else None,
                         "n_sozinho": int(so.loc[t, "size"]) if t in so.index else 0}
                     for t in ("solto", "organizado") if t in r.index}
        if {"solto", "organizado"} <= set(r.index):
            a, b = r.loc["solto"], r.loc["organizado"]
            out[nome]["queda"] = float(a["mean"] - b["mean"])
            out[nome]["queda_ic"] = float(1.96 * np.sqrt(a["mean"] * (1 - a["mean"]) / a["size"]
                                                         + b["mean"] * (1 - b["mean"]) / b["size"]))
    a, b = out["so_solo"], out["resto"]
    out["so_solo_menos_resto"] = a["queda"] - b["queda"]
    out["so_solo_menos_resto_ic"] = float(np.hypot(a["queda_ic"], b["queda_ic"]))
    return out


def _duracao(f: pd.DataFrame, conjuntos: dict) -> dict:
    s = f[f.queue_id == SOLO_ID].copy()
    s["faixa"] = pd.cut(s.duration_min, [a for a, _, _ in FAIXAS] + [999], right=False,
                        labels=[n for _, _, n in FAIXAS])
    partidas = s.groupby("match_id").agg(d=("duration_min", "first"), faixa=("faixa", "first"))
    out = {"faixas_solo": {k: float(v) for k, v in partidas.faixa.value_counts(normalize=True).sort_index().items()}}
    for nome, chaves in conjuntos.items():
        r = s[s.chave.isin(chaves)].groupby("faixa", observed=True).win.agg(["mean", "size"])
        out[nome] = {str(k): {"wr": float(v["mean"]), "n": int(v["size"])} for k, v in r.iterrows()}
    return out


def _faixas_pro(o: pd.DataFrame) -> dict:
    t = o[o.position == "team"].groupby("gameid").gamelength.first() / 60
    faixa = pd.cut(t, [a for a, _, _ in FAIXAS] + [999], right=False, labels=[n for _, _, n in FAIXAS])
    return {k: float(v) for k, v in faixa.value_counts(normalize=True).sort_index().items()}


# Elos ---------------------------------------------------------------------------------------------

FAIXAS_ELO = [("Ferro e Bronze", ("IRON", "BRONZE")), ("Prata e Ouro", ("SILVER", "GOLD")),
              ("Platina e Esmeralda", ("PLATINUM", "EMERALD")), ("Diamante", ("DIAMOND",)),
              ("Mestre+", ("MASTER", "GRANDMASTER", "CHALLENGER"))]
MIN_JOGOS_ELO = 80


def _elos(pro: pd.DataFrame, conjuntos: dict) -> dict | None:
    """A mesma conta em cada faixa de elo, com as partidas de lolflex.elos (todos os elos, novembro de 2026)."""
    arq = DATA_DIR / "elos_linhas.parquet"
    if not arq.exists():
        return None
    e = pd.read_parquet(arq)
    e = e.assign(chave=e.campeao.map(chave))
    out = {"patches": {k: int(v) for k, v in e.groupby("patch").match_id.nunique().items()}, "faixas": [],
           "campeoes": {}}
    tabelas = {}
    for nome, tiers in FAIXAS_ELO:
        d = e[e.tier.isin(tiers)]
        partidas = d.match_id.nunique()
        g = d.groupby("chave").agg(nome_riot=("campeao", "first"), jogos=("vitoria", "size"),
                                   vitorias=("vitoria", "sum"))
        g["wr"] = g.vitorias / g.jogos
        ruido = _ajustar(g, MIN_JOGOS_ELO)
        t = g[g.jogos >= MIN_JOGOS_ELO].join(pro[["presenca"]], how="left").fillna({"presenca": 0})
        reg = stats.linregress(t.wr_aj, t.presenca)
        faixa = {"nome": nome, "partidas": int(partidas), "campeoes": int(len(t)),
                 "duracao_media": float(d.groupby("match_id").duracao_min.first().mean()),
                 "r": float(reg.rvalue), "r2": float(reg.rvalue ** 2), "p": float(reg.pvalue),
                 "inclinacao": float(reg.slope), "spearman": float(stats.spearmanr(t.wr_aj, t.presenca)[0])} | ruido
        for k, chaves in conjuntos.items():
            x = d[d.chave.isin(chaves)].vitoria
            faixa[f"wr_{k}"] = float(x.mean()) if len(x) else None
            faixa[f"n_{k}"] = int(len(x))
        out["faixas"].append(faixa)
        tabelas[nome] = g
    # Vitória ajustada de cada campeão em cada faixa, e a variação de Ferro e Bronze até Mestre+.
    nomes = [n for n, _ in FAIXAS_ELO]
    wr = pd.DataFrame({n: tabelas[n].wr_aj for n in nomes})
    jogos = pd.DataFrame({n: tabelas[n].jogos for n in nomes}).fillna(0)
    ok = (jogos >= MIN_JOGOS_ELO).all(axis=1)
    wr = wr[ok]
    eixo = np.arange(len(nomes))
    inclin = wr.apply(lambda r: np.polyfit(eixo, r.values, 1)[0], axis=1)
    for c in wr.index:
        out["campeoes"][c] = {"wr_aj": {n: float(wr.loc[c, n]) for n in nomes},
                              "jogos": {n: int(jogos.loc[c, n]) for n in nomes}, "por_faixa": float(inclin[c])}
    out["sobem"] = list(inclin.sort_values(ascending=False).index[:10])
    out["descem"] = list(inclin.sort_values().index[:10])
    # A ladeira se relaciona com o pro? Campeões que melhoram com o elo são os mais presentes no pro?
    j = inclin.rename("inclin").to_frame().join(pro[["presenca"]], how="left").fillna({"presenca": 0})
    r = stats.linregress(j.inclin, j.presenca)
    out["ladeira_x_pro"] = {"r": float(r.rvalue), "r2": float(r.rvalue ** 2), "p": float(r.pvalue),
                            "spearman": float(stats.spearmanr(j.inclin, j.presenca)[0]), "campeoes": int(len(j))}
    return out


# Análise ------------------------------------------------------------------------------------------

# O que o pro valoriza ------------------------------------------------------------------------------

MIN_PRO = 20  # escolhas no pro para medir rota, ordem de escolha e vitória do campeão


def _corr(x, y) -> dict:
    ok = ~(pd.isna(x) | pd.isna(y))
    x, y = x[ok], y[ok]
    r = stats.pearsonr(x, y)
    return {"r": float(r[0]), "r2": float(r[0] ** 2), "p": float(r[1]), "spearman": float(stats.spearmanr(x, y)[0]),
            "n": int(ok.sum())}


def _o_que_o_pro_valoriza(o: pd.DataFrame, t: pd.DataFrame, pro: pd.DataFrame, conjuntos: dict) -> dict:
    """Três testes sobre o que leva um campeão ao pro: jogar em mais de uma rota (esconde a escolha no draft), ser
    banido em vez de escolhido, e ganhar no próprio pro. Mais a ordem de escolha (cedo = seguro às cegas)."""
    jog = o[o.position != "team"].assign(chave=lambda d: d.champion.map(chave))
    times = o[o.position == "team"]
    jogos = o.gameid.nunique()

    # 1. Flexibilidade: parte das escolhas fora da rota principal.
    rotas = jog.groupby(["chave", "position"]).size().unstack(fill_value=0)
    n = rotas.sum(axis=1)
    flex = pd.DataFrame({"escolhas": n, "fora_da_rota": 1 - rotas.max(axis=1) / n,
                         "rotas": (rotas.div(n, axis=0) >= 0.1).sum(axis=1)})
    flex = flex[flex.escolhas >= MIN_PRO].join(pro[["presenca", "nome"]])
    flex["flex"] = flex.rotas >= 2
    t_flex = {"campeoes": len(flex), "flex": int(flex.flex.sum()),
              "presenca_flex": float(flex[flex.flex].presenca.mean()),
              "presenca_uma_rota": float(flex[~flex.flex].presenca.mean()),
              "corr_fora_da_rota_presenca": _corr(flex.fora_da_rota, flex.presenca),
              "dif": _dif(flex[flex.flex].presenca, flex[~flex.flex].presenca),
              "top": [{"nome": r.nome, "presenca": float(r.presenca), "fora_da_rota": float(r.fora_da_rota),
                       "rotas": int(r.rotas)} for _, r in flex.sort_values("presenca", ascending=False).head(15).iterrows()]}

    # 2. Banido × escolhido: a força na solo puxa banimento ou escolha?
    tt = t[["wr_aj"]].join(pro[["bans", "escolhas", "ban_pro", "escolha_pro"]], how="left").fillna(0)
    def grupo_ban(ix):
        g = tt.loc[ix]
        return {"bans": float(g.bans.sum()), "escolhas": float(g.escolhas.sum()),
                "parte_ban": float(g.bans.sum() / max(g.bans.sum() + g.escolhas.sum(), 1))}
    t_ban = {"corr_wr_solo_ban": _corr(tt.wr_aj, tt.ban_pro), "corr_wr_solo_escolha": _corr(tt.wr_aj, tt.escolha_pro),
             "geral": {"parte_ban": float(pro.bans.sum() / (pro.bans.sum() + pro.escolhas.sum()))},
             **{k: grupo_ban(conjuntos[k]) for k in ("so_solo", "so_pro", "resto")},
             "mais_banidos": [{"nome": r.nome, "bans": float(r.bans), "escolhas": float(r.escolhas),
                               "wr_aj_solo": None if pd.isna(r.wr_aj) else float(r.wr_aj)}
                              for _, r in pro.join(t[["wr_aj"]], how="left").sort_values("bans", ascending=False)
                              .head(10).iterrows()]}

    # 3. Vitória no próprio pro, ajustada pelo ruído.
    g = pro[pro.escolhas >= 1][["nome", "escolhas", "vit_pro", "presenca"]].rename(
        columns={"escolhas": "jogos", "vit_pro": "vitorias"}).copy()
    g["wr"] = g.vitorias / g.jogos
    ruido = _ajustar(g, MIN_PRO)
    g = g[g.jogos >= MIN_PRO].join(t[["wr_aj"]].rename(columns={"wr_aj": "wr_solo"}), how="left")
    t_wr = {"ruido": ruido, "campeoes": len(g),
            "corr_wr_pro_presenca": _corr(g.wr_aj, g.presenca),
            "corr_wr_pro_wr_solo": _corr(g.wr_aj, g.wr_solo),
            "corr_bruta_wr_pro_wr_solo": _corr(g.wr, g.wr_solo)}

    # 4. Ordem de escolha: parte das escolhas feitas na primeira rodada do time (1ª a 3ª escolha).
    ordem = times[["gameid", *[f"pick{i}" for i in range(1, 6)]]].melt(id_vars="gameid", value_vars=[f"pick{i}" for i in range(1, 6)], var_name="ordem",
                       value_name="champion").dropna()
    ordem["chave"] = ordem.champion.map(chave)
    ordem["cedo"] = ordem.ordem.isin(["pick1", "pick2", "pick3"])
    oc = ordem.groupby("chave").agg(n=("cedo", "size"), cedo=("cedo", "mean"))
    oc = oc[oc.n >= MIN_PRO].join(pro[["presenca", "nome"]])
    t_ordem = {"campeoes": len(oc), "media_cedo": float(ordem.cedo.mean()),
               "corr_cedo_presenca": _corr(oc.cedo, oc.presenca),
               "top": [{"nome": r.nome, "presenca": float(r.presenca), "cedo": float(r.cedo)}
                       for _, r in oc.sort_values("presenca", ascending=False).head(15).iterrows()]}

    # O que mais explica a presença: regressão com as três medidas juntas.
    m = flex[["fora_da_rota", "presenca"]].join(oc[["cedo"]], how="inner").join(g[["wr_aj", "wr_solo"]], how="inner")
    m = m.dropna()
    X = np.column_stack([np.ones(len(m)), *(((m[c] - m[c].mean()) / m[c].std()) for c in ("fora_da_rota", "cedo", "wr_aj", "wr_solo"))])
    beta, *_ = np.linalg.lstsq(X, m.presenca.values, rcond=None)
    pred = X @ beta
    r2 = 1 - ((m.presenca - pred) ** 2).sum() / ((m.presenca - m.presenca.mean()) ** 2).sum()
    modelo = {"campeoes": len(m), "r2": float(r2),
              "coef": dict(zip(("fora_da_rota", "cedo", "wr_pro", "wr_solo"), map(float, beta[1:])))}
    return {"jogos": int(jogos), "flex": t_flex, "ban": t_ban, "wr_pro": t_wr, "ordem": t_ordem, "modelo": modelo}


def _dif(a: pd.Series, b: pd.Series) -> dict:
    d = a.mean() - b.mean()
    ic = 1.96 * np.sqrt(a.var() / len(a) + b.var() / len(b))
    return {"dif": float(d), "ic": float(ic), "p": float(stats.mannwhitneyu(a, b).pvalue)}


# O ciclo de balanceamento ----------------------------------------------------------------------------

FAIXAS_PRES = [(-0.001, 0.0, "0%"), (0.0, 0.05, "até 5%"), (0.05, 0.2, "5 a 20%"), (0.2, 0.5, "20 a 50%"),
               (0.5, 0.8, "50 a 80%"), (0.8, 1.01, "80% ou mais")]


def _balanco(o: pd.DataFrame, t: pd.DataFrame, conjuntos: dict) -> dict | None:
    """Presença no pro num patch × nerf ou buff no patch seguinte (notas oficiais, python -m lolflex.patches), e os
    nerfs do ano × vitória na solo de outubro."""
    arq = DATA_DIR / "patches.parquet"
    if not arq.exists():
        return None
    import statsmodels.api as sm

    mud = pd.read_parquet(arq)
    o = o[o.patch.str.match(r"^16\.\d+$", na=False)]
    pres = []
    for patch, sub in o.groupby("patch"):
        pr, _ = _pro(sub)
        pres.append(pr[["presenca", "escolhas", "wr_pro"]].assign(n=int(patch.split(".")[1]),
                                                                   jogos=sub.gameid.nunique()).reset_index())
    pres = pd.concat(pres)
    campeoes = sorted(set(pres.chave) | set(mud.chave))
    painel = []
    for n in sorted(mud.n.unique()):
        ant = pres[pres.n == n - 1].set_index("chave")
        if ant.empty or ant.jogos.iloc[0] < 50:
            continue
        dirs = mud[mud.n == n].set_index("chave").direcao
        painel += [{"n": n, "chave": c, "pres": float(ant.presenca.get(c, 0.0)), "esc": ant.escolhas.get(c, 0),
                    "wr_pro": ant.wr_pro.get(c, np.nan), "dir": dirs.get(c, "nada")} for c in campeoes]
    d = pd.DataFrame(painel)
    d["nerf"], d["buff"] = (d.dir == "nerf").astype(int), (d.dir == "buff").astype(int)
    faixas = []
    for a, b, nome in FAIXAS_PRES:
        x = d[(d.pres > a) & (d.pres <= b)]
        faixas.append({"nome": nome, "casos": len(x), "nerf": float(x.nerf.mean()), "buff": float(x.buff.mean())})

    def logit(y, X):
        m = sm.Logit(y, sm.add_constant(X)).fit(disp=0)
        return {k: {"coef": float(m.params[k]), "p": float(m.pvalues[k])} for k in X.columns}

    e = d[d.esc >= 10]
    # Segundo elo: nerfs até 16.19 (antes da solo de outubro) × vitória na solo.
    ate = mud[mud.n <= 19]
    nerfs = ate[ate.direcao == "nerf"].groupby("chave").size().reindex(t.index).fillna(0)
    pro_nerfs = d[(d.nerf == 1) & (d.pres >= 0.2) & (d.n <= 19)].groupby("chave").size().reindex(t.index).fillna(0)
    m1 = sm.OLS(t.wr_aj, sm.add_constant(t[["presenca_ano"]])).fit()
    m2 = sm.OLS(t.wr_aj, sm.add_constant(t[["presenca_ano"]].assign(nerfs=nerfs))).fit()
    citam = mud[mud.menciona_pro]
    return {
        "patches": int(d.n.nunique()), "casos": len(d), "nerfs": int(d.nerf.sum()), "buffs": int(d.buff.sum()),
        "mudancas": len(mud), "faixas": faixas,
        "logit_nerf": logit(d.nerf, d[["pres"]]), "logit_buff": logit(d.buff, d[["pres"]]),
        "logit_nerf_com_wr_pro": logit(e.nerf, e[["pres", "wr_pro"]]) | {"casos": len(e)},
        "nerfs_total": int((mud.direcao == "nerf").sum()),
        "nerfs_citam_pro": int((citam.direcao == "nerf").sum()),
        "citacoes": [{"patch": r.patch, "chave": r.chave, "campeao": r.campeao, "direcao": r.direcao,
                      "contexto": r.contexto} for _, r in citam.iterrows()],
        "corr_nerfs_wr_solo": _corr(nerfs, t.wr_aj), "corr_nerfs_pro_wr_solo": _corr(pro_nerfs, t.wr_aj),
        "corr_presenca_nerfs": _corr(t.presenca_ano, nerfs),
        "mediacao": {"sem_nerfs": float(m1.params["presenca_ano"]), "p_sem": float(m1.pvalues["presenca_ano"]),
                     "com_nerfs": float(m2.params["presenca_ano"]), "p_com": float(m2.pvalues["presenca_ano"]),
                     "nerfs": float(m2.params["nerfs"]), "p_nerfs": float(m2.pvalues["nerfs"])},
        "cantos": {k: {"nerfs": float(nerfs.loc[conjuntos[k]].mean()),
                       "nerfs_pro": float(pro_nerfs.loc[conjuntos[k]].mean())} for k in ("so_solo", "so_pro", "todos")},
        # Para o gráfico do vídeo: vitória na solo de outubro pelo número de nerfs no ano (até 16.19).
        "por_nerfs": [{"nerfs": rot, "campeoes": int(m.sum()), "wr": float(t.wr_aj[m].mean())}
                      for rot, m in (("0", nerfs == 0), ("1", nerfs == 1), ("2", nerfs == 2), ("3 ou mais", nerfs >= 3))],
        "nerfs_campeao": {c: int(n) for c, n in nerfs.items()},
        "historico": {c: mud[mud.chave == c][["patch", "direcao"]].values.tolist()
                      for c in conjuntos["so_solo"] + conjuntos["so_pro"]},
    }


# O kit dos campeões do pro ---------------------------------------------------------------------------

DDRAGON = "16.20.1"
CC_DURO = (r"stun|knock(?:s|ing)? (?:up|back|aside)|knocked (?:up|back)|airborne|root|suppress|charm|taunt|fear|sleep|"
           r"pull|polymorph|ground(?:ed|s)?\b")
AVANCO = r"dash|leap|blink|teleport|jump|lunge|charges? (?:forward|toward)"
KIT = {"dificuldade": "dificuldade (nota da Riot)", "ranged": "ataque à distância", "alcance": "alcance do ataque",
       "vida": "vida no nível 18", "velocidade": "velocidade de movimento", "cc": "habilidades com controle de grupo",
       "avancos": "habilidades com avanço", "ordem": "ordem de lançamento"}
ROTAS = {"top": "topo", "jng": "selva", "mid": "meio", "bot": "atirador", "sup": "suporte"}


def _kit(o: pd.DataFrame) -> dict:
    """Características do kit (Data Dragon) × presença no pro no ano, dentro de cada rota. Controle de grupo e avanços
    são contados por palavras-chave nas descrições das habilidades: medida aproximada."""
    import urllib.request

    arq = DATA_DIR / "ddragon" / f"championFull_{DDRAGON}.json"
    if not arq.exists():
        arq.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://ddragon.leagueoflegends.com/cdn/{DDRAGON}/data/en_US/championFull.json"
        arq.write_bytes(urllib.request.urlopen(url, timeout=60).read())
    dd = json.loads(arq.read_text(encoding="utf-8"))["data"]

    def txt(x):
        return re.sub(r"<[^>]+>", " ", x or "").lower()

    rows = []
    for c in dd.values():
        desc = [txt(sp["description"]) + " " + txt(sp.get("tooltip", "")) for sp in c["spells"]]
        st = c["stats"]
        rows.append({"chave": chave(c["name"]), "nome": c["name"], "classe": c["tags"][0], "ordem": int(c["key"]),
                     "dificuldade": c["info"]["difficulty"], "alcance": st["attackrange"],
                     "ranged": int(st["attackrange"] > 300), "vida": st["hp"] + 17 * st["hpperlevel"],
                     "velocidade": st["movespeed"], "cc": sum(bool(re.search(CC_DURO, d)) for d in desc),
                     "avancos": sum(bool(re.search(AVANCO, d)) for d in desc)})
    k = pd.DataFrame(rows).drop_duplicates("chave").set_index("chave")
    pro, _ = _pro(o)
    jog = o[o.position != "team"].assign(chave=lambda d: d.champion.map(chave))
    k = k.join(jog.groupby("chave").position.agg(lambda r: r.value_counts().index[0]).rename("rota"), how="inner")
    k["presenca"] = pro.presenca.reindex(k.index).fillna(0)

    def z(x):
        return (x - x.mean()) / x.std() if x.std() > 0 else x * 0

    geral = {}
    for f in KIT:
        a, b = k.groupby("rota")[f].transform(z), k.groupby("rota").presenca.transform(z)
        r = stats.spearmanr(a, b)
        geral[f] = {"rho": float(r[0]), "p": float(r[1])}
    por_rota = {}
    for rota, d in k.groupby("rota"):
        top = d.sort_values("presenca", ascending=False).head(5)
        por_rota[rota] = {
            "campeoes": len(d),
            "top": [{"nome": r.nome, "presenca": float(r.presenca), "classe": r.classe} for _, r in top.iterrows()],
            "rho": {f: {"rho": float(x[0]), "p": float(x[1])}
                    for f in KIT for x in [stats.spearmanr(d[f], d.presenca)]}}
    return {"versao": DDRAGON, "campeoes": len(k), "geral": geral, "por_rota": por_rota}


def analisar(explorar: bool = False) -> dict:
    f = _features()
    solo, info_solo = _solo(f)
    o = _oe()
    janela = o[o.patch.isin(PATCHES)]
    pro, info_pro = _pro(janela)
    pro_ano, info_ano = _pro(o)

    t = solo[solo.jogos >= MIN_JOGOS].join(pro, how="left").join(
        pro_ano[["presenca", "escolhas"]].add_suffix("_ano"), how="left")
    for c in ("presenca", "escolha_pro", "ban_pro", "escolhas", "presenca_ano", "escolhas_ano"):
        t[c] = t[c].fillna(0)
    t["nome"] = t.nome.fillna(pro_ano.nome).fillna(t.nome_riot)

    reg = stats.linregress(t.wr_aj, t.presenca)
    t["esperado"] = reg.intercept + reg.slope * t.wr_aj
    t["distancia"] = t.presenca - t.esperado
    r2_pop = stats.linregress(t.escolha_solo, t.presenca).rvalue ** 2
    r2_ano = stats.linregress(t.wr_aj, t.presenca_ano).rvalue ** 2

    if explorar:
        pd.set_option("display.width", 220, "display.max_rows", 300)
        print(info_solo, info_pro, info_ano, sep="\n")
        print(f"R² wr_aj→presença {reg.rvalue**2:.3f} (inclinação {reg.slope:.2f}, p={reg.pvalue:.3g}); "
              f"popularidade {r2_pop:.3f}; ano {r2_ano:.3f}; spearman {stats.spearmanr(t.wr_aj, t.presenca)[0]:.3f}")
        print(t.sort_values("wr_aj", ascending=False)[
            ["nome", "rota", "jogos", "wr", "wr_aj", "wr_sem_esp", "frac_esp", "presenca", "escolhas", "bans",
             "wr_pro", "presenca_ano", "distancia"]].round(3).to_string())

    q_wr, q_pres = t.wr_aj.quantile(.75), t.presenca.quantile(.5)
    so_solo = t[(t.wr_aj >= q_wr) & (t.presenca < q_pres)].sort_values("wr_aj", ascending=False)
    so_pro = t[(t.presenca >= t.presenca.quantile(.75)) & (t.wr_aj <= t.wr_aj.quantile(.25))].sort_values(
        "presenca", ascending=False)
    resto = t.index.difference(so_solo.index.union(so_pro.index))
    conjuntos = {"so_solo": list(so_solo.index), "so_pro": list(so_pro.index), "todos": list(t.index),
                 "resto": list(resto)}

    campo = ["nome", "rota", "jogos", "wr", "ic", "wr_aj", "wr_sem_esp", "presenca", "escolhas", "bans", "wr_pro",
             "escolhas_ano", "presenca_ano", "esperado", "distancia"]

    def linhas(d):
        return [{k: (None if pd.isna(v) else (float(v) if isinstance(v, (float, np.floating)) else
                     int(v) if isinstance(v, (int, np.integer)) else v))
                 for k, v in r.items()} | {"chave": i} for i, r in d[campo].iterrows()]

    return {
        "solo": info_solo, "pro": info_pro | {"patches": list(PATCHES)}, "pro_ano": info_ano,
        "regressao": {"r2": reg.rvalue ** 2, "inclinacao": reg.slope, "intercepto": reg.intercept,
                      "p": reg.pvalue, "r2_popularidade": r2_pop, "r2_ano": r2_ano,
                      "spearman": float(stats.spearmanr(t.wr_aj, t.presenca)[0])},
        "cortes": {"wr_aj_q75": q_wr, "presenca_mediana": q_pres},
        "so_solo": linhas(so_solo), "so_pro": linhas(so_pro), "campeoes": linhas(t.sort_values("wr_aj")),
        "grupo": _grupo(f, conjuntos),
        "duracao": _duracao(f, conjuntos) | {"faixas_pro": _faixas_pro(janela)},
        "elos": _elos(pro, conjuntos),
        "pro_valoriza": {"janela": _o_que_o_pro_valoriza(janela, t, pro, conjuntos),
                         "ano": _o_que_o_pro_valoriza(o, t, pro_ano, conjuntos)},
        "balanco": _balanco(o, t, conjuntos),
        "kit": _kit(o),
    }


def _relatorio(d: dict) -> str:
    def pct(x, casas=1):
        return "-" if x is None else f"{100 * x:.{casas}f}%"

    s, p, r, g, du = d["solo"], d["pro"], d["regressao"], d["grupo"], d["duracao"]
    linhas = [
        "# Campeões que só funcionam na solo queue", "",
        f"Solo: {s['partidas']:,} partidas da fila 420 (Master+ BR, patches 16.19–16.21), {s['campeoes_min']} campeões "
        f"com ≥{s['min_jogos']} partidas. Pro: {p['jogos']:,} jogos de {p['ligas']} ligas do Oracle's Elixir nos "
        f"patches {', '.join(p['patches'])} ({d['pro_ano']['jogos']:,} no ano inteiro). Gerado por "
        "`python -m lolflex.solopro`.", "",
        "## 1. Força na solo × presença no pro", "",
        f"- Vitória ajustada na solo explica **{pct(r['r2'])}** da presença no pro (R²); a inclinação é negativa "
        f"({r['inclinacao']:.2f}, p = {r['p']:.3f}; Spearman {r['spearman']:.2f}). No ano inteiro, {pct(r['r2_ano'])}.",
        f"- A popularidade na solo (taxa de escolha) explica {pct(r['r2_popularidade'])}.", "",
        "## 2. A conta do ruído", "",
        f"- Margem de 95% de uma taxa de vitória: ±{pct(s['margem_100'])} com 100 partidas, "
        f"±{pct(s['margem_1000'])} com 1000.",
        f"- Dispersão entre campeões: observada {pct(s['spread_observado'], 2)}, ruído {pct(s['spread_ruido'], 2)}, "
        f"verdadeira {pct(s['spread_verdadeiro'], 2)}. O ruído é {pct(s['fracao_ruido'], 0)} da variância observada.",
        f"- Especialistas (≥{ESPEC_MIN} partidas e ≥{int(100 * ESPEC_FRACAO)}% das partidas do jogador no campeão): "
        f"{pct(s['frac_esp'])} das escolhas; correlação da vitória com e sem eles: {s['corr_com_sem_esp']:.2f}.", "",
        "## 3. Os dois cantos", "",
        f"Só na solo: vitória ajustada no quartil de cima (≥{pct(d['cortes']['wr_aj_q75'])}) e presença abaixo da "
        f"mediana ({pct(d['cortes']['presenca_mediana'])}). Só no pro: presença no quartil de cima e vitória no de baixo.",
        "", "| canto | campeão | rota | partidas solo | vitória solo (±IC) | ajustada | presença pro | escolhas pro "
        "(janela / ano) |", "|:--|:--|:--|--:|--:|--:|--:|--:|"]
    for canto, chave_ in (("só solo", "so_solo"), ("só pro", "so_pro")):
        for c in d[chave_]:
            linhas.append(f"| {canto} | {c['nome']} | {c['rota']} | {c['jogos']} | {pct(c['wr'])} ±{pct(c['ic'])} | "
                          f"{pct(c['wr_aj'])} | {pct(c['presenca'])} | {c["escolhas"]:.0f} / {c["escolhas_ano"]:.0f} |")
    linhas += ["", "## 4. Teste do grupo (flex)", "",
               f"Vitória contra time sem grupo × contra time com grupo de 3+ ({g['partidas_flex']:,} partidas de flex).", "",
               "| conjunto | contra solto | contra organizado | queda (±IC) |", "|:--|--:|--:|--:|"]
    for k in ("so_solo", "so_pro", "resto", "todos"):
        x = g[k]
        linhas.append(f"| {k} | {pct(x['solto']['wr'])} (n={x['solto']['n']}) | {pct(x['organizado']['wr'])} "
                      f"(n={x['organizado']['n']}) | {100 * x["queda"]:.1f} p.p. ±{100 * x["queda_ic"]:.1f} |")
    linhas += ["", f"Queda dos só-solo menos a do resto: {100 * g["so_solo_menos_resto"]:+.1f} p.p. "
               f"±{100 * g["so_solo_menos_resto_ic"]:.1f}.", "",
               "## 5. O relógio", "",
               f"Duração média: solo {s['duracao_media']:.1f} min, pro {p['duracao_media']:.1f} min.", "",
               "| conjunto | " + " | ".join(n for _, _, n in FAIXAS) + " |", "|:--|--:|--:|--:|",
               "| partidas solo | " + " | ".join(pct(du["faixas_solo"].get(n)) for _, _, n in FAIXAS) + " |",
               "| partidas pro | " + " | ".join(pct(du["faixas_pro"].get(n)) for _, _, n in FAIXAS) + " |"]
    for k in ("so_solo", "so_pro", "resto"):
        linhas.append(f"| vitória {k} | " + " | ".join(pct(du[k].get(n, {}).get("wr")) for _, _, n in FAIXAS) + " |")
    el = d.get("elos")
    if el:
        nomes = {c["chave"]: c["nome"] for c in d["campeoes"]}
        linhas += ["", "## 6. Todos os elos", "",
                   f"Partidas de `python -m lolflex.elos` (solo, todos os elos, patches "
                   f"{', '.join(f'{k} ({v})' for k, v in el['patches'].items())}). Campeões com ≥{MIN_JOGOS_ELO} "
                   "partidas na faixa. Correlação entre a vitória ajustada na faixa e a presença no pro.", "",
                   "| faixa | partidas | campeões | r | R² | p | ruído | vitória só-solo | vitória só-pro |",
                   "|:--|--:|--:|--:|--:|--:|--:|--:|--:|"]
        for x in el["faixas"]:
            linhas.append(f"| {x['nome']} | {x['partidas']:,} | {x['campeoes']} | {x['r']:+.2f} | {pct(x['r2'])} | "
                          f"{x['p']:.3f} | {pct(x['fracao_ruido'], 0)} | {pct(x['wr_so_solo'])} | {pct(x['wr_so_pro'])} |")
        lx = el["ladeira_x_pro"]
        linhas += ["", f"Quem melhora com o elo aparece mais no pro? r = {lx['r']:+.2f} (p = {lx['p']:.3f}, "
                   f"Spearman {lx['spearman']:+.2f}, {lx['campeoes']} campeões com ≥{MIN_JOGOS_ELO} partidas em todas as faixas).",
                   "", "| | campeão | " + " | ".join(n for n, _ in FAIXAS_ELO) + " | por faixa |",
                   "|:--|:--|" + "--:|" * (len(FAIXAS_ELO) + 1)]
        for rotulo, lista in (("sobe", el["sobem"]), ("desce", el["descem"])):
            for c in lista:
                x = el["campeoes"][c]
                linhas.append(f"| {rotulo} | {nomes.get(c, c)} | " +
                              " | ".join(pct(x["wr_aj"][n]) for n, _ in FAIXAS_ELO) +
                              f" | {100 * x['por_faixa']:+.2f} p.p. |")
    pv = d.get("pro_valoriza")
    if pv:
        def c(x):
            return f"r = {x['r']:+.2f} (R² {pct(x['r2'])}, p = {x['p']:.3f}, {x['n']} campeões)"
        linhas += ["", "## 7. O que o pro valoriza", "",
                   f"Campeões com ≥{MIN_PRO} escolhas no pro. Janela {', '.join(p['patches'])} "
                   f"({pv['janela']['jogos']:,} jogos) e ano inteiro ({pv['ano']['jogos']:,}).", "",
                   "| teste | janela | ano |", "|:--|:--|:--|"]
        j, a = pv["janela"], pv["ano"]
        for rot, f in (
                ("Flexível (≥2 rotas com ≥10%): presença média flex × uma rota",
                 lambda v: f"{pct(v['flex']['presenca_flex'])} × {pct(v['flex']['presenca_uma_rota'])} "
                           f"({v['flex']['flex']} de {v['flex']['campeoes']} flex; dif {100 * v['flex']['dif']['dif']:+.1f} p.p. "
                           f"±{100 * v['flex']['dif']['ic']:.1f})"),
                ("Escolhas fora da rota principal × presença", lambda v: c(v["flex"]["corr_fora_da_rota_presenca"])),
                ("Vitória na solo × banimento no pro", lambda v: c(v["ban"]["corr_wr_solo_ban"])),
                ("Vitória na solo × escolha no pro", lambda v: c(v["ban"]["corr_wr_solo_escolha"])),
                ("Parte da presença que é banimento: só-solo / só-pro / todos",
                 lambda v: f"{pct(v['ban']['so_solo']['parte_ban'])} / {pct(v['ban']['so_pro']['parte_ban'])} / "
                           f"{pct(v['ban']['geral']['parte_ban'])}"),
                ("Ruído na vitória do pro", lambda v: pct(v["wr_pro"]["ruido"]["fracao_ruido"], 0)),
                ("Vitória no pro (ajustada) × presença no pro", lambda v: c(v["wr_pro"]["corr_wr_pro_presenca"])),
                ("Vitória no pro × vitória na solo", lambda v: c(v["wr_pro"]["corr_wr_pro_wr_solo"])),
                ("Escolhido na 1ª rodada do time (1ª a 3ª escolha) × presença", lambda v: c(v["ordem"]["corr_cedo_presenca"])),
                ("Modelo com as quatro medidas juntas: R²", lambda v: pct(v["modelo"]["r2"]))):
            linhas.append(f"| {rot} | {f(j)} | {f(a)} |")
        linhas += ["", "Na média, 60% das escolhas são da 1ª rodada (3 de 5). Ser escolhido cedo é parte do que "
                   "\"prioridade\" quer dizer: o teste mostra que presença é prioridade de draft, não explica de onde ela vem.",
                   "", "Mais banidos na janela: " + ", ".join(
                       f"{x['nome']} ({x['bans']:.0f} bans, {x['escolhas']:.0f} escolhas, solo {pct(x['wr_aj_solo'])})"
                       for x in j["ban"]["mais_banidos"]) + "."]
    b = d.get("balanco")
    if b:
        def c2(x):
            return f"r = {x['r']:+.2f} (p = {x['p']:.3f}, {x['n']} campeões)"
        ln, lb, lw = b["logit_nerf"]["pres"], b["logit_buff"]["pres"], b["logit_nerf_com_wr_pro"]
        me = b["mediacao"]
        linhas += ["", "## 8. O ciclo de balanceamento", "",
                   f"Notas de patch oficiais de 2026 ({b['mudancas']} mudanças de campeão, `python -m lolflex.patches`). "
                   f"Presença no pro num patch × mudança no patch seguinte: {b['casos']:,} casos campeão × patch em "
                   f"{b['patches']} transições ({b['nerfs']} nerfs, {b['buffs']} buffs).", "",
                   "| presença no pro no patch anterior | casos | nerf no seguinte | buff no seguinte |",
                   "|:--|--:|--:|--:|"]
        for f in b["faixas"]:
            linhas.append(f"| {f['nome']} | {f['casos']:,} | {pct(f['nerf'])} | {pct(f['buff'])} |")
        linhas += ["",
                   f"- Regressão logística: presença → nerf, coef. {ln['coef']:+.2f} (p = {ln['p']:.2g}); → buff, "
                   f"{lb['coef']:+.2f} (p = {lb['p']:.2g}). Com a vitória no pro junto ({lw['casos']:,} casos com ≥10 "
                   f"escolhas): presença {lw['pres']['coef']:+.2f} (p = {lw['pres']['p']:.2g}), vitória no pro "
                   f"{lw['wr_pro']['coef']:+.2f} (p = {lw['wr_pro']['p']:.2f}).",
                   f"- {b['nerfs_citam_pro']} de {b['nerfs_total']} nerfs citam o pro, o competitivo ou a elite no texto da Riot.",
                   f"- Nerfs até 16.19 × vitória na solo de outubro: {c2(b['corr_nerfs_wr_solo'])}. Só os nerfs com "
                   f"presença ≥20% no pro: {c2(b['corr_nerfs_pro_wr_solo'])}.",
                   f"- Presença no ano × vitória na solo: inclinação {me['sem_nerfs']:+.4f} (p = {me['p_sem']:.3f}); "
                   f"com os nerfs no modelo, {me['com_nerfs']:+.4f} (p = {me['p_com']:.3f}). Cada nerf: "
                   f"{100 * me['nerfs']:+.2f} p.p. (p = {me['p_nerfs']:.3f}).",
                   f"- Nerfs no ano por campeão: só-solo {b['cantos']['so_solo']['nerfs']:.2f} "
                   f"({b['cantos']['so_solo']['nerfs_pro']:.2f} com presença ≥20%), só-pro "
                   f"{b['cantos']['so_pro']['nerfs']:.2f} ({b['cantos']['so_pro']['nerfs_pro']:.2f}), todos "
                   f"{b['cantos']['todos']['nerfs']:.2f}.", "",
                   "Textos da Riot que citam o pro:", ""]
        for x in b["citacoes"]:
            linhas.append(f"- {x['patch']} {x['campeao']} ({x['direcao']}): \"{x['contexto']}\"")
    kt = d.get("kit")
    if kt:
        linhas += ["", "## 9. O kit dos campeões do pro", "",
                   f"Data Dragon {kt['versao']}, {kt['campeoes']} campeões com rota no pro. Correlação de Spearman entre "
                   "cada característica e a presença no pro no ano, as duas normalizadas dentro da rota. Controle de grupo "
                   "e avanços são contados por palavras-chave nas descrições: medida aproximada.", "",
                   "| característica | todas as rotas | " + " | ".join(ROTAS.values()) + " |",
                   "|:--|--:|" + "--:|" * len(ROTAS)]
        for f, nome in KIT.items():
            g_ = kt["geral"][f]
            cel = [f"{kt['por_rota'][r]['rho'][f]['rho']:+.2f}" for r in ROTAS]
            linhas.append(f"| {nome} | {g_['rho']:+.2f} (p = {g_['p']:.3f}) | " + " | ".join(cel) + " |")
        linhas += ["", "Os cinco mais presentes de cada rota:", ""]
        for r, nome in ROTAS.items():
            x = kt["por_rota"][r]
            linhas.append(f"- {nome} ({x['campeoes']} campeões): " + ", ".join(
                f"{c['nome']} ({pct(c['presenca'], 0)}, {c['classe']})" for c in x["top"]))
    linhas += ["", "## Limites", "",
               "- Solo e pro são momentos parecidos, não iguais: a solo é de outubro (16.19–16.21) e o pro, de setembro "
               "e outubro (16.17–16.20).",
               "- A amostra de solo é do high elo brasileiro; o pro, de 31 ligas do mundo.",
               "- A seção 6 é de novembro, com o patch seguinte ao fim do pro: a distância de meta é maior que na solo "
               "de outubro. O elo de cada partida é o do jogador da amostra que a trouxe.",
               "- Presença mede prioridade no draft, não vitória. Um campeão pode ser banido por medo e quase nunca jogado.",
               "- Grupos são estimados (≥3 partidas juntos na amostra), e a fila flex já é outra população.",
               "- Os cantos dependem de cortes por quartil; mudam um pouco com outros cortes.",
               "- Seção 8: a direção de cada mudança é automática (números antes e depois) e revisada à mão nos casos "
               "mistos (lolflex/patches_revisao.csv). Não inclui micropatches. O Oracle's Elixir termina em 16.20, então "
               "as transições vão até 16.21.", ""]
    return "\n".join(linhas)


def run(explorar: bool = False) -> None:
    dados = analisar(explorar)
    gravar_export("solopro_data.json", _limpo(dados), indent=1, allow_nan=False)
    relatorio = _relatorio(dados)
    (REPORTS_DIR / "solopro.md").write_text(relatorio, encoding="utf8")
    print(relatorio)


if __name__ == "__main__":
    import sys

    run("--explorar" in sys.argv)
