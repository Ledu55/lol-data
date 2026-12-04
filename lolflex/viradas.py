"""Viradas na solo queue: o que faz um time atrás no ouro aos 15 minutos ganhar a partida?

Vídeo "'Relaxa, a gente escala'" do Tira a Prova (ideia de 03/12/2026). Usa as partidas Master+ BR já baixadas em
lol.sqlite (matches e timelines), sem chamar a API. Rode no WSL:

    wsl.sh -m lolflex.viradas extrair   # uma linha por partida em data/viradas.parquet
    wsl.sh -m lolflex.viradas explorar  # as primeiras contas

Regra do estudo: os fatores são medidos até o minuto 15, antes da virada. O que acontece depois (Barão, alma, lutas)
faz parte da virada e entra só como "o lance que inverteu o ouro", nunca como causa.
"""
import json
import sqlite3
import sys
import zlib
from collections import Counter

import numpy as np
import pandas as pd

from .config import DATA_DIR, DB_PATH, EXPORT_DIR

MINUTO = 15
SAIDA = DATA_DIR / "viradas.parquet"
CAMPEOES = DATA_DIR / "viradas_campeoes.parquet"
TIPOS_DRAGAO = {"fire": "Infernal", "earth": "Montanha", "water": "Oceano", "air": "Nuvens", "hextech": "Hextec", "chemtech": "Quimtec"}
ROTAS = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]


def _ler(b: bytes) -> dict:
    return json.loads(zlib.decompress(b))


def _time(pid: int) -> int:
    return 100 if pid <= 5 else 200


def _partida(m: dict, t: dict) -> tuple[dict, list[dict]] | None:
    info, tl = m["info"], t["info"]
    frames = tl["frames"]
    if len(frames) <= MINUTO or info.get("gameDuration", 0) < 20 * 60:
        return None
    vencedor = next((x["teamId"] for x in info["teams"] if x["win"]), None)
    if vencedor is None:
        return None

    ouro = {100: [], 200: []}
    for f in frames:
        g = {100: 0, 200: 0}
        for k, p in f["participantFrames"].items():
            g[_time(int(k))] += p["totalGold"]
        ouro[100].append(g[100])
        ouro[200].append(g[200])
    dif = np.array(ouro[100]) - np.array(ouro[200])  # pelo azul
    d15 = int(dif[MINUTO])
    atras = 200 if d15 > 0 else 100
    frente = 300 - atras
    sinal = 1 if atras == 100 else -1  # dif pelo time de trás = sinal * dif

    ate = MINUTO * 60_000
    c = Counter()
    sequencia = {pid: 0 for pid in range(1, 11)}
    eventos_depois = []
    for f in frames:
        for e in f["events"]:
            ts, tipo = e.get("timestamp", 0), e["type"]
            if ts <= ate:
                if tipo == "CHAMPION_KILL":
                    k, v = e.get("killerId", 0), e["victimId"]
                    if k:
                        c[("abates", _time(k))] += 1
                        sequencia[k] += 1
                    sequencia[v] = 0
                elif tipo == "ELITE_MONSTER_KILL":
                    nome = e["monsterType"] if e["monsterType"] != "DRAGON" else "DRAGON"
                    c[(nome, e["killerTeamId"])] += 1
                    if nome == "DRAGON":
                        c[("dragao_" + e.get("monsterSubType", "?"), e["killerTeamId"])] += 1
                elif tipo == "BUILDING_KILL":
                    # teamId é o dono da estrutura derrubada
                    c[("torres" if e.get("buildingType") == "TOWER_BUILDING" else "inibidores", 300 - e["teamId"])] += 1
                elif tipo == "TURRET_PLATE_DESTROYED":
                    c[("placas", 300 - e["teamId"])] += 1
                elif tipo == "WARD_PLACED" and e.get("creatorId"):
                    c[("wards", _time(e["creatorId"]))] += 1
                elif tipo == "WARD_KILL" and e.get("killerId"):
                    c[("wards_mortas", _time(e["killerId"]))] += 1
            elif tipo in ("ELITE_MONSTER_KILL", "CHAMPION_KILL", "BUILDING_KILL", "DRAGON_SOUL_GIVEN"):
                eventos_depois.append(e)

    # Onde está o ouro: participantes por time, com rota e ouro aos 15.
    pf = frames[MINUTO]["participantFrames"]
    jog = []
    for p in info["participants"]:
        pid = p["participantId"]
        jog.append({
            "match_id": info.get("gameId"), "time": p["teamId"], "rota": p.get("teamPosition") or "?",
            "campeao": p["championName"], "vitoria": bool(p["win"]), "ouro15": pf[str(pid)]["totalGold"],
            "sequencia15": sequencia[pid],
        })
    jt = pd.DataFrame(jog)
    oa = jt[jt["time"] == atras].set_index("rota")["ouro15"]
    of = jt[jt["time"] == frente].set_index("rota")["ouro15"]
    dif_rota = (oa - of).reindex(ROTAS)

    # O lance que inverte: o último minuto em que o ouro passa para o time de trás e não volta mais.
    pelo_atras = sinal * dif
    virou, minuto_inversao = False, None
    if vencedor == atras:
        frente_depois = np.where(pelo_atras[MINUTO:] > 0)[0]
        if len(frente_depois):
            # último trecho contínuo à frente
            ultimo_atras = np.where(pelo_atras[MINUTO:] <= 0)[0]
            minuto_inversao = int(MINUTO + (ultimo_atras.max() + 1 if len(ultimo_atras) else 0))
            virou = True

    lance = None
    if minuto_inversao is not None:
        janela = [e for e in eventos_depois if (minuto_inversao - 2) * 60_000 <= e["timestamp"] <= minuto_inversao * 60_000]
        lance = _classificar_lance(janela, atras)

    linha = {
        "match_id": m["metadata"]["matchId"], "fila": info.get("queueId"),
        "patch": ".".join(info.get("gameVersion", "").split(".")[:2]),
        "duracao": info["gameDuration"] / 60, "atras": atras, "atras_venceu": vencedor == atras,
        "ouro15": abs(d15), "rendeu": any(x.get("gameEndedInSurrender") for x in info["participants"]),
        "minuto_inversao": minuto_inversao, "lance": lance, "nunca_ficou_na_frente": vencedor == atras and not virou,
    }
    for nome in ("abates", "torres", "inibidores", "placas", "wards", "wards_mortas", "DRAGON", "HORDE", "RIFTHERALD"):
        linha[f"{nome.lower()}_atras"] = c[(nome, atras)]
        linha[f"{nome.lower()}_frente"] = c[(nome, frente)]
    for chave, n in c.items():
        if chave[0].startswith("dragao_"):
            linha[f"{chave[0].lower()}_{'atras' if chave[1] == atras else 'frente'}"] = n
    for r in ROTAS:
        linha[f"dif_{r.lower()}"] = dif_rota.get(r)
    linha["maior_ouro_atras"] = int(oa.max()) if len(oa) else None
    linha["sequencias_frente"] = int(sum(sequencia[pid] for pid in range(1, 11) if _time(pid) == frente and sequencia[pid] >= 3))
    jt["match_id"] = linha["match_id"]
    jt["atras"] = jt["time"] == atras
    return linha, jt.to_dict("records")


def _classificar_lance(eventos: list[dict], atras: int) -> str:
    """O que o time de trás fez nos 2 minutos antes de o ouro virar."""
    meus = lambda e: e.get("killerTeamId") == atras or (e["type"] == "CHAMPION_KILL" and _time(e.get("killerId") or 11) == atras)
    tipos = [e.get("monsterType") for e in eventos if e["type"] == "ELITE_MONSTER_KILL" and meus(e)]
    if "BARON_NASHOR" in tipos:
        return "Barão"
    if "ATAKHAN" in tipos:
        return "Atakhan"
    if any(e["type"] == "DRAGON_SOUL_GIVEN" and e.get("teamId") == atras for e in eventos):
        return "alma"
    if "DRAGON" in tipos:
        return "dragão"
    abates = sum(1 for e in eventos if e["type"] == "CHAMPION_KILL" and meus(e))
    if abates >= 3:
        return "luta"
    if any(e["type"] == "BUILDING_KILL" and e.get("teamId") != atras for e in eventos):
        return "estrutura"
    return "outro"


def extrair() -> None:
    con = sqlite3.connect(DB_PATH)
    linhas, jogadores = [], []
    q = "select m.data, t.data from matches m join timelines t using (match_id)"
    for i, (mb, tb) in enumerate(con.execute(q)):
        r = _partida(_ler(mb), _ler(tb))
        if r:
            linhas.append(r[0])
            jogadores.extend(r[1])
        if i % 2000 == 0:
            print(i, file=sys.stderr)
    df = pd.DataFrame(linhas)
    df.to_parquet(SAIDA)
    jg = pd.DataFrame(jogadores)
    jg["match_id"] = jg["match_id"].astype(str)
    jg.to_parquet(CAMPEOES)
    print(f"{len(df)} partidas em {SAIDA}")


def escala_por_campeao(jg: pd.DataFrame, partidas: pd.DataFrame) -> pd.Series:
    """Quanto a taxa de vitória do campeão sobe do jogo curto (<25 min) para o longo (>=32), com encolhimento para 0."""
    x = jg.merge(partidas[["match_id", "duracao"]], left_on="match_id", right_on="match_id")
    x["longo"] = x["duracao"] >= 32
    x["curto"] = x["duracao"] < 25
    g = x.groupby("campeao")
    curto = g.apply(lambda s: pd.Series({"v": s.loc[s["curto"], "vitoria"].sum(), "n": s["curto"].sum()}))
    longo = g.apply(lambda s: pd.Series({"v": s.loc[s["longo"], "vitoria"].sum(), "n": s["longo"].sum()}))
    k = 30  # pseudo-partidas a 50%
    tc = (curto["v"] + k / 2) / (curto["n"] + k)
    tl = (longo["v"] + k / 2) / (longo["n"] + k)
    return (tl - tc).rename("escala")


def explorar() -> None:
    d = pd.read_parquet(SAIDA)
    jg = pd.read_parquet(CAMPEOES)
    pd.set_option("display.width", 200)
    print(f"{len(d)} partidas; filas {d['fila'].value_counts().to_dict()}")
    d = d[d["ouro15"] >= 1000]
    d["faixa"] = pd.cut(d["ouro15"], [1000, 3000, 5000, 8000, 99999], right=False)
    print("\nAtrás aos 15 e venceu, por faixa:")
    print(d.groupby("faixa", observed=True)["atras_venceu"].agg(["count", "mean"]).round(3).to_string())

    # Escala: metade das partidas mede o campeão, a outra metade testa (sem usar a partida para medir ela mesma).
    ids = d["match_id"].unique()
    rng = np.random.default_rng(7)
    metade = set(rng.choice(ids, len(ids) // 2, replace=False))
    todas = pd.read_parquet(SAIDA)
    jg_a = jg[jg["match_id"].isin(metade)]
    jg_b = jg[~jg["match_id"].isin(metade)]
    esc_a, esc_b = escala_por_campeao(jg_a, todas), escala_por_campeao(jg_b, todas)
    jg = jg.copy()
    jg["escala"] = np.where(jg["match_id"].isin(metade), jg["campeao"].map(esc_b), jg["campeao"].map(esc_a))
    comp = jg.groupby(["match_id", "atras"])["escala"].sum().unstack()
    d = d.merge((comp[True] - comp[False]).rename("escala_rel"), left_on="match_id", right_index=True)
    d["comp"] = pd.qcut(d["escala_rel"], 3, labels=["menos escala", "igual", "mais escala"])
    print("\nTime de trás com composição que escala mais que a do rival (terços):")
    print(d.groupby(["faixa", "comp"], observed=True)["atras_venceu"].agg(["count", "mean"]).round(3).to_string())

    print("\nOs que mais escalam (metade A):", esc_a.sort_values().tail(10).round(3).to_dict())
    print("Os que menos escalam (metade A):", esc_a.sort_values().head(10).round(3).to_dict())

    m = d[(d["ouro15"] >= 2000) & (d["ouro15"] < 6000)]
    print(f"\nFatores aos 15 (atrás entre 2 e 6 mil, n={len(m)}, viradas {m['atras_venceu'].mean():.3f}):")
    fatores = {
        "dragões do time de trás >= rival": m["dragon_atras"] >= m["dragon_frente"],
        "rival com 2+ dragões": m["dragon_frente"] >= 2,
        "Vastilarvas: trás com 4+": m["horde_atras"] >= 4,
        "Arauto do time de trás": m["riftherald_atras"] >= 1,
        "torres perdidas 0": m["torres_frente"] == 0,
        "torres perdidas 2+": m["torres_frente"] >= 2,
        "lado azul (100)": m["atras"] == 100,
        "rival com alguém em sequência 3+": m["sequencias_frente"] >= 1,
        "ADC de trás não está atrás": m["dif_bottom"] >= 0,
        "mid de trás não está atrás": m["dif_middle"] >= 0,
        "jungle de trás não está atrás": m["dif_jungle"] >= 0,
        "top de trás não está atrás": m["dif_top"] >= 0,
        "mais wards que o rival": m["wards_atras"] > m["wards_frente"],
    }
    for nome, mask in fatores.items():
        sim, nao = m[mask.fillna(False)], m[~mask.fillna(False)]
        print(f"  {nome:40s} sim {sim['atras_venceu'].mean():.3f} (n={len(sim)})  não {nao['atras_venceu'].mean():.3f} (n={len(nao)})")

    v = d[d["atras_venceu"]]
    print(f"\nViradas: {len(v)}; nunca ficou na frente antes do fim: {v['nunca_ficou_na_frente'].mean():.3f}")
    print("Lance nos 2 minutos antes de o ouro virar de vez:", v["lance"].value_counts(normalize=True).round(3).to_dict())
    print("Minuto da inversão (mediana):", v["minuto_inversao"].median())


def preparar(minimo: int = 1000, maximo: int = 8000, por_tipo: bool = False) -> pd.DataFrame:
    """Partidas com o time de trás entre `minimo` e `maximo` de ouro aos 15, com os fatores do ponto de vista dele."""
    todas = pd.read_parquet(SAIDA)
    jg = pd.read_parquet(CAMPEOES)
    # Escala do campeão medida na outra metade das partidas (a partida não mede a si mesma).
    ids = todas["match_id"].unique()
    metade = set(np.random.default_rng(7).choice(ids, len(ids) // 2, replace=False))
    esc_a = escala_por_campeao(jg[jg["match_id"].isin(metade)], todas)
    esc_b = escala_por_campeao(jg[~jg["match_id"].isin(metade)], todas)
    jg = jg.copy()
    jg["escala"] = np.where(jg["match_id"].isin(metade), jg["campeao"].map(esc_b), jg["campeao"].map(esc_a))
    comp = jg.groupby(["match_id", "atras"])["escala"].sum().unstack()
    d = todas.merge((comp[True] - comp[False]).rename("escala_rel"), left_on="match_id", right_index=True)
    d = d[(d["ouro15"] >= minimo) & (d["ouro15"] < maximo)].copy()

    rotas = d[[f"dif_{r.lower()}" for r in ROTAS]]
    f = pd.DataFrame(index=d.index)
    f["ouro_mil"] = d["ouro15"] / 1000
    if por_tipo:
        for t in TIPOS_DRAGAO:
            f[f"dragao_{t}"] = d.get(f"dragao_{t}_dragon_atras", 0).fillna(0) - d.get(f"dragao_{t}_dragon_frente", 0).fillna(0)
    else:
        f["dragoes"] = d["dragon_atras"] - d["dragon_frente"]
    f["larvas"] = d["horde_atras"] - d["horde_frente"]
    f["torres"] = d["torres_atras"] - d["torres_frente"]
    f["placas"] = d["placas_atras"] - d["placas_frente"]
    f["abates"] = d["abates_atras"] - d["abates_frente"]
    f["escala"] = (d["escala_rel"] - d["escala_rel"].mean()) / d["escala_rel"].std()
    f["melhor_rota_mil"] = rotas.max(axis=1) / 1000  # a rota do time de trás que está melhor contra o rival direto
    f["sequencias_rival"] = d["sequencias_frente"]
    f["wards_10"] = (d["wards_atras"] - d["wards_frente"]) / 10
    f["vermelho"] = (d["atras"] == 200).astype(int)
    f["flex"] = (d["fila"] == 440).astype(int)
    f["virou"] = d["atras_venceu"].astype(int)
    return f.dropna()


NOMES = {
    "ouro_mil": "cada mil a mais de desvantagem", "dragoes": "cada dragão de saldo", "larvas": "cada Vastilarva de saldo",
    "torres": "cada torre de saldo", "placas": "cada placa de saldo", "abates": "cada abate de saldo",
    "escala": "composição que escala (1 desvio)", "melhor_rota_mil": "melhor rota: cada mil à frente do rival",
    "sequencias_rival": "cada rival em sequência de 3+ abates", "wards_10": "cada 10 wards de saldo",
    "vermelho": "lado vermelho", "flex": "fila flex",
    **{f"dragao_{t}": f"cada dragão {n} de saldo" for t, n in TIPOS_DRAGAO.items()},
}


def _logit(f: pd.DataFrame):
    import statsmodels.api as sm
    y, X = f["virou"], f.drop(columns="virou")
    r = sm.Logit(y, sm.add_constant(X)).fit(disp=0, cov_type="HC1")
    return r, r.get_margeff().summary_frame()


def modelo(por_tipo: bool = False) -> dict:
    import statsmodels.api as sm
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_score

    f = preparar(por_tipo=por_tipo)
    y, X = f["virou"], f.drop(columns="virou")
    r = sm.Logit(y, sm.add_constant(X)).fit(disp=0, cov_type="HC1")
    me = r.get_margeff().summary_frame()
    print(f"n={len(f)}  viradas {y.mean():.3f}  pseudo-R² {r.prsquared:.3f}")
    print("Efeito médio na chance de virar (pontos percentuais), com o resto fixo:")
    for v, row in me.sort_values("dy/dx", key=abs, ascending=False).iterrows():
        print(f"  {NOMES[v]:42s} {100 * row['dy/dx']:+5.1f} pp  [{100 * row.iloc[4]:+.1f}, {100 * row.iloc[5]:+.1f}]  p={row['Pr(>|z|)']:.3g}")

    # Quanto cada bloco acrescenta à previsão, fora da amostra (AUC em 5 dobras).
    def auc(cols):
        return cross_val_score(LogisticRegression(max_iter=2000), X[cols], y, cv=5, scoring="roc_auc").mean()
    base = ["ouro_mil"]
    print(f"\nAUC só com o ouro: {auc(base):.3f}")
    if por_tipo:
        return {}
    for extra in (["dragoes"], ["escala"], ["melhor_rota_mil"], ["abates", "torres", "placas"], list(X.columns)):
        print(f"  + {', '.join(extra) if len(extra) < 6 else 'tudo'}: {auc(base + [c for c in extra if c not in base]):.3f}")
    return {"me": me, "n": len(f), "taxa": float(y.mean())}


def exportar() -> None:
    """src/data/viradas.json no lol-content: tudo o que o vídeo mostra."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_score

    todas = pd.read_parquet(SAIDA)
    d = todas[todas["ouro15"] >= 1000].copy()
    faixas = [(1000, 3000), (3000, 5000), (5000, 8000), (8000, None)]
    por_faixa = []
    for a, b in faixas:
        x = d[(d["ouro15"] >= a) & ((d["ouro15"] < b) if b else True)]
        por_faixa.append({"de": a, "ate": b, "partidas": len(x), "viradas": int(x["atras_venceu"].sum()), "taxa": round(x["atras_venceu"].mean(), 4)})

    # Escala: terços da composição, dentro de cada faixa (a mesma divisão em metades do modelo).
    f = preparar(1000, 99999)
    f["faixa"] = pd.cut(f["ouro_mil"], [1, 3, 5, 8, 999], right=False, labels=["1-3", "3-5", "5-8", "8+"])
    f["comp"] = pd.qcut(f["escala"], 3, labels=["menos", "igual", "mais"])
    escala_faixas = [{"faixa": str(k[0]), "composicao": str(k[1]), "partidas": int(g.size), "taxa": round(g.mean(), 4)}
                     for k, g in f.groupby(["faixa", "comp"], observed=True)["virou"]]

    jg = pd.read_parquet(CAMPEOES)
    jg_long = jg.merge(todas[["match_id", "duracao"]], on="match_id")
    n = jg_long.groupby("campeao").size()
    esc = escala_por_campeao(jg, todas)
    esc = esc[n.reindex(esc.index).fillna(0) >= 300].sort_values()
    campeoes = {"mais": [{"campeao": c, "escala": round(v, 4), "partidas": int(n[c])} for c, v in esc.tail(8)[::-1].items()],
                "menos": [{"campeao": c, "escala": round(v, 4), "partidas": int(n[c])} for c, v in esc.head(8).items()]}

    # Placar de dragões aos 15 (time entre 2 e 6 mil atrás).
    m = todas[(todas["ouro15"] >= 2000) & (todas["ouro15"] < 6000)]
    dragoes = [{"atras": int(k[0]), "frente": int(k[1]), "partidas": int(g.size), "taxa": round(g.mean(), 4)}
               for k, g in m.groupby(["dragon_atras", "dragon_frente"])["atras_venceu"] if g.size >= 100]

    fm = preparar()
    r, me = _logit(fm)
    efeitos = [{"fator": v, "nome": NOMES[v], "pp": round(100 * row["dy/dx"], 2), "ic": [round(100 * row.iloc[4], 2), round(100 * row.iloc[5], 2)],
                "p": float(row["Pr(>|z|)"])} for v, row in me.iterrows()]
    ouro_pp = -float(me.loc["ouro_mil", "dy/dx"])
    em_ouro = {v: round(1000 * float(me.loc[v, "dy/dx"]) / ouro_pp) for v in ("dragoes", "escala", "vermelho", "larvas")}
    _, me_t = _logit(preparar(por_tipo=True))
    tipos = [{"tipo": TIPOS_DRAGAO[v.split("_")[1]], "pp": round(100 * row["dy/dx"], 2), "p": float(row["Pr(>|z|)"])}
             for v, row in me_t.iterrows() if v.startswith("dragao_")]

    y, X = fm["virou"], fm.drop(columns="virou")
    auc = lambda cols: round(cross_val_score(LogisticRegression(max_iter=2000), X[cols], y, cv=5, scoring="roc_auc").mean(), 4)

    v = d[d["atras_venceu"]]
    out = {
        "_sobre": "lol-data/lolflex/viradas.py exportar. Partidas Master+ BR (solo e flex) de 20 min ou mais; 'atrás' é o time com menos ouro aos 15.",
        "amostra": {"partidas": len(todas), "patches": sorted(todas["patch"].unique().tolist()), "atras_1000": len(d),
                    "viradas": int(d["atras_venceu"].sum()), "azul_vence": round(((todas["atras"] == 100) == todas["atras_venceu"]).mean(), 4)},
        "por_faixa": por_faixa,
        "escala_faixas": escala_faixas,
        "campeoes_escala": campeoes,
        "dragoes_placar": dragoes,
        "dragoes_placar_recorte": {"de": 2000, "ate": 6000, "sobre": "time de trás entre 2 e 6 mil de ouro atrás aos 15; dragões até o minuto 15"},
        "modelo": {"partidas": len(fm), "taxa": round(y.mean(), 4), "efeitos": efeitos, "em_ouro": em_ouro, "dragao_por_tipo": tipos,
                   "auc_ouro": auc(["ouro_mil"]), "auc_tudo": auc(list(X.columns))},
        "lances_sobre": "o lance dos 2 minutos antes de o ouro passar de vez para o time de trás; luta = 3 abates ou mais dele",
        "lances": {k: round(x, 4) for k, x in v["lance"].value_counts(normalize=True).items()},
        "minuto_inversao_mediana": float(v["minuto_inversao"].median()),
    }
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    (EXPORT_DIR / "viradas.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("amostra", "modelo")}, ensure_ascii=False, indent=1)[:3000])


if __name__ == "__main__":
    {"extrair": extrair, "explorar": explorar, "modelo": modelo, "dragoes": lambda: modelo(True), "exportar": exportar}[
        sys.argv[1] if len(sys.argv) > 1 else "explorar"]()
