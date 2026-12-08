"""LØS 2027: as três peças novas contra quem elas substituem.

Elenco (apuração da imprensa, Sheep Esports e Mais Esports; a LØS ainda não oficializou em 08/12/2026):
top Zest → Howling, mid Feisty → FIESTA, suporte Ackerman → JoJo. Ficam Curse (caçador) e Duduhh (atirador).

Cada jogador é medido na última liga nacional que jogou (Howling não jogou em 2026: vale a LFL 2025) e comparado com os
jogadores da mesma rota, na mesma liga e no mesmo ano, com MIN_JOGOS+ jogos: o z é a distância à média deles, em desvios
padrão, e o percentil diz quantos ele supera. Ligas diferentes não se comparam em número bruto, só pela distância.
O CBLOL 2026 tem 86 jogos da LØS: os 10 de outubro o Oracle's Elixir marca como 2027 (torneio de acesso, fora como em
geracao.PROMOCAO).

Uso: python -m lolflex.los2027 (no WSL: wsl.sh -m lolflex.los2027) → reports/los2027.md e LOLFLEX_EXPORT/los2027_data.json
"""
import pandas as pd

from .config import DATA_DIR, REPORTS_DIR

MIN_JOGOS = 8
TIME = "LØS"
# (rota, quem sai, quem entra). Cada um: (nome no OE, liga, ano, time).
TROCAS = [
    ("top", ("Zest", "CBLOL", 2026, "LØS"), ("Howling", "LFL", 2025, "Ici Japon Corp. Esport")),
    ("mid", ("Feisty", "CBLOL", 2026, "LØS"), ("FIESTA", "LEC", 2026, "Team Vitality")),
    ("sup", ("Ackerman", "CBLOL", 2026, "LØS"), ("JoJo", "CBLOL", 2026, "FURIA")),
]
# Para mostrar que o perfil se repete: outras temporadas dos que entram.
EXTRAS = [("Howling", "LFL", 2024, "BK ROG Esports"), ("Howling", "LFL", 2023, "BK ROG Esports"),
          ("FIESTA", "LCKC", 2026, "BNK FEARX Youth"), ("FIESTA", "TCL", 2025, "Papara SuperMassive"),
          ("JoJo", "LTA S", 2025, "FURIA")]
COLS = ["gameid", "league", "year", "position", "playername", "teamname", "champion", "result", "kills", "deaths",
        "assists", "teamkills", "dpm", "damageshare", "earnedgoldshare", "cspm", "vspm", "golddiffat15", "xpdiffat15",
        "csdiffat15"]
# Métrica → (coluna, rótulo, maior é melhor?). O suporte fica sem CS e parcela do ouro, que dependem do item de suporte.
METRICAS = {
    "parcela do ouro": ("earnedgoldshare", True),
    "parcela do dano": ("damageshare", True),
    "dano por minuto": ("dpm", True),
    "CS por minuto": ("cspm", True),
    "ouro de vantagem aos 15": ("golddiffat15", True),
    "XP de vantagem aos 15": ("xpdiffat15", True),
    "CS de vantagem aos 15": ("csdiffat15", True),
    "participação em abates": ("kp", True),
    "mortes por jogo": ("deaths", False),
    "visão por minuto": ("vspm", True),
    "vitórias": ("result", True),
}
POR_ROTA = {"top": [m for m in METRICAS if m != "visão por minuto"],
            "mid": [m for m in METRICAS if m != "visão por minuto"],
            "sup": [m for m in METRICAS if m not in ("CS por minuto", "CS de vantagem aos 15", "parcela do ouro")],
            "jng": list(METRICAS), "bot": [m for m in METRICAS if m != "visão por minuto"]}


def carregar(anos=(2023, 2024, 2025, 2026)) -> pd.DataFrame:
    partes = []
    for ano in anos:
        d = pd.read_csv(DATA_DIR / "oe" / f"{ano}.csv", low_memory=False, usecols=lambda c: c in COLS)
        partes.append(d[d.position != "team"])
    d = pd.concat(partes, ignore_index=True)
    d["kp"] = (d.kills + d.assists) / d.teamkills.where(d.teamkills > 0)
    return d


def temporadas(d: pd.DataFrame, liga: str, ano: int, rota: str) -> pd.DataFrame:
    """Uma linha por jogador e time na liga, ano e rota, com MIN_JOGOS+ jogos."""
    x = d[(d.league == liga) & (d.year == ano) & (d.position == rota)]
    cols = [c for c, _ in METRICAS.values()]
    t = x.groupby(["playername", "teamname"]).agg(jogos=("gameid", "nunique"), **{c: (c, "mean") for c in cols})
    return t[t.jogos >= MIN_JOGOS].reset_index()


def perfil(d: pd.DataFrame, rota: str, quem: tuple) -> dict:
    nome, liga, ano, time = quem
    t = temporadas(d, liga, ano, rota)
    eu = t[(t.playername == nome) & (t.teamname == time)]
    if eu.empty:
        raise SystemExit(f"{nome} sem {MIN_JOGOS}+ jogos de {rota} em {liga} {ano} pelo {time}")
    eu = eu.iloc[0]
    outros = t[~((t.playername == nome) & (t.teamname == time))]
    metricas = {}
    for m in POR_ROTA[rota]:
        col, maior = METRICAS[m]
        media, dp = outros[col].mean(), outros[col].std()
        z = (eu[col] - media) / dp if dp else 0.0
        pct = (outros[col] < eu[col]).mean() if maior else (outros[col] > eu[col]).mean()
        metricas[m] = {"valor": round(float(eu[col]), 4), "media_rota": round(float(media), 4),
                       "z": round(float(z if maior else -z), 2), "percentil": round(float(pct) * 100)}
    jogos = d[(d.league == liga) & (d.year == ano) & (d.position == rota) & (d.playername == nome) & (d.teamname == time)]
    campeoes = jogos.champion.value_counts()
    return {"jogador": nome, "liga": liga, "ano": ano, "time": time, "jogos": int(eu.jogos),
            "pares": int(len(outros)), "metricas": metricas, "campeoes_distintos": int(campeoes.size),
            "campeoes_mais_jogados": [{"campeao": c, "jogos": int(n)} for c, n in campeoes.head(3).items()]}


CLASSES_PT = {"Tank": "tanque", "Fighter": "lutador", "Mage": "mago", "Assassin": "assassino", "Marksman": "atirador",
              "Support": "suporte"}


def classes() -> dict:
    """Campeão (chave do solopro) → classe principal no Data Dragon da cópia local."""
    import json

    from .solopro import DDRAGON, chave

    dd = json.loads((DATA_DIR / "ddragon" / f"championFull_{DDRAGON}.json").read_text(encoding="utf-8"))["data"]
    return {chave(c["name"]): CLASSES_PT[c["tags"][0]] for c in dd.values()}


def meta_2026(d: pd.DataFrame) -> pd.DataFrame:
    """Taxa de escolha de cada campeão em cada rota, em todas as ligas de 2026 do Oracle's Elixir."""
    x = d[d.year == 2026]
    jogos = x.groupby("position").gameid.nunique()
    t = x.groupby(["position", "champion"]).gameid.nunique().rename("jogos").reset_index()
    t["taxa"] = t.jogos / t.position.map(jogos) / 2  # dois times por jogo
    return t.set_index(["position", "champion"])


def pool(d: pd.DataFrame, rota: str, quem: tuple, cls: dict, meta: pd.DataFrame) -> dict:
    from .solopro import chave

    nome, liga, ano, time = quem
    j = d[(d.league == liga) & (d.year == ano) & (d.position == rota) & (d.playername == nome) & (d.teamname == time)]
    n = len(j)
    cont = j.groupby("champion").agg(jogos=("gameid", "size"), vitorias=("result", "sum")).sort_values(
        "jogos", ascending=False)
    p = cont.jogos / n
    top3 = cont.head(3)
    resto = cont.iloc[3:]
    classe = j.champion.map(lambda c: cls.get(chave(c), "?")).value_counts(normalize=True)
    # Quanto a pool está no competitivo de 2026: média, pesada pelos jogos dele, da taxa de escolha do campeão na rota.
    taxa = j.champion.map(lambda c: meta.taxa.get((rota, c), 0.0))
    return {
        "jogos": int(n), "distintos": int(len(cont)),
        "numero_efetivo": round(float(1 / (p ** 2).sum()), 1),
        "parcela_top3": round(float(top3.jogos.sum() / n), 3),
        "vitorias_top3": round(float(top3.vitorias.sum() / top3.jogos.sum()), 3),
        "vitorias_resto": round(float(resto.vitorias.sum() / resto.jogos.sum()), 3) if len(resto) else None,
        "classes": {k: round(float(v), 3) for k, v in classe.items()},
        "meta_2026": round(float(taxa.mean()), 3),
        "campeoes": [{"campeao": c, "jogos": int(r.jogos), "vitorias": int(r.vitorias),
                      "classe": cls.get(chave(c), "?"), "taxa_2026": round(float(meta.taxa.get((rota, c), 0.0)), 3)}
                     for c, r in cont.iterrows()],
    }


def pools(d: pd.DataFrame) -> list[dict]:
    cls, meta = classes(), meta_2026(d)
    out = []
    for rota, sai, entra in TROCAS:
        a, b = pool(d, rota, sai, cls, meta), pool(d, rota, entra, cls, meta)
        ca = {c["campeao"]: c["jogos"] for c in a["campeoes"]}
        cb = {c["campeao"]: c["jogos"] for c in b["campeoes"]}
        comuns = sorted(set(ca) & set(cb), key=lambda c: (-(ca[c] + cb[c]), c))
        # Referência: a média da rota na mesma liga e ano (jogadores com MIN_JOGOS+ jogos).
        ref = {}
        for nome_liga in dict.fromkeys([sai[1:3], entra[1:3]]):
            liga, ano = nome_liga
            x = d[(d.league == liga) & (d.year == ano) & (d.position == rota)]
            g = x.groupby(["playername", "teamname"])
            dist = g.champion.nunique()[g.size() >= MIN_JOGOS]
            ref[f"{liga} {ano}"] = {"distintos_media": round(float(dist.mean()), 1),
                                    "jogos_media": round(float(g.size()[g.size() >= MIN_JOGOS].mean()), 1)}
        out.append({"rota": rota, "sai": {"jogador": sai[0], **a}, "entra": {"jogador": entra[0], **b},
                    "em_comum": [{"campeao": c, "sai": ca[c], "entra": cb[c]} for c in comuns],
                    "parcela_dos_jogos_de_quem_sai_em_comum": round(sum(ca[c] for c in comuns) / a["jogos"], 3),
                    "referencia_rota": ref})
    return out


FICAM = {"jng": "Curse", "bot": "Duduhh"}
# Temporadas de primeira divisão (e a 2ª divisão do Duduhh, só como referência) para comparar o mesmo jogador em times
# diferentes. Liga, ano, time.
CARREIRA = {"Curse": [("LTA S", 2025, "RED Canids"), ("CBLOL", 2026, "RED Canids"), ("CBLOL", 2026, "LØS")],
            "Duduhh": [("CD", 2025, "KaBuM! Ilha das Lendas"), ("CBLOL", 2026, "LØS")]}
METRICAS_FICAM = ["parcela do ouro", "parcela do dano", "ouro de vantagem aos 15", "participação em abates",
                  "mortes por jogo", "vitórias"]


def ficam(d: pd.DataFrame) -> dict:
    """Curse e Duduhh: (1) jogo a jogo na LØS 2026, o que muda neles quando o top recebe menos ouro; (2) o mesmo jogador
    em outro time, medido contra a própria liga."""
    import numpy as np

    j = d[(d.league == "CBLOL") & (d.year == 2026) & (d.teamname == TIME)]
    piv = j.pivot_table(index="gameid", columns="position", values=["earnedgoldshare", "damageshare", "kp"],
                        aggfunc="first")
    jng = j[j.position == "jng"].set_index("gameid").playername
    piv = piv[jng.reindex(piv.index) == "Curse"]  # Curse jogou 57 dos 86; nos outros o caçador era o Drakehero
    top = piv[("earnedgoldshare", "top")]
    terco = pd.qcut(top, 3, labels=["menos ouro no top", "meio", "mais ouro no top"])
    linhas = {}
    for nome, col in [("ouro do top", ("earnedgoldshare", "top")), ("ouro do mid", ("earnedgoldshare", "mid")),
                      ("ouro do Duduhh", ("earnedgoldshare", "bot")), ("dano do Duduhh", ("damageshare", "bot")),
                      ("ouro do Curse", ("earnedgoldshare", "jng")), ("dano do Curse", ("damageshare", "jng")),
                      ("participação em abates do Curse", ("kp", "jng"))]:
        g = piv[col].groupby(terco, observed=True).mean()
        rho = piv[col].corr(top, method="spearman") if col != ("earnedgoldshare", "top") else 1.0
        linhas[nome] = {**{k: round(float(v), 4) for k, v in g.items()}, "spearman_com_ouro_do_top": round(float(rho), 2)}
    jogo_a_jogo = {"jogos": int(len(piv)), "tercos": terco.value_counts().sort_index().astype(int).to_dict(),
                   "medidas": linhas}

    carreira = {}
    for nome, temporadas in CARREIRA.items():
        rota = next(r for r, n in FICAM.items() if n == nome)
        lista = []
        for liga, ano, time in temporadas:
            try:
                pf = perfil(d, rota, (nome, liga, ano, time))
            except SystemExit as e:
                lista.append({"liga": liga, "ano": ano, "time": time, "erro": str(e)})
                continue
            t = d[(d.league == liga) & (d.year == ano) & (d.teamname == time)]
            jogos_dele = t[(t.position == rota) & (t.playername == nome)].gameid
            tt = t[t.gameid.isin(jogos_dele)]
            div = tt.groupby("position").earnedgoldshare.mean()
            lista.append({"liga": liga, "ano": ano, "time": time, "jogos": pf["jogos"],
                          "metricas": {m: pf["metricas"][m] for m in METRICAS_FICAM},
                          "ouro_do_time_por_rota": {r: round(float(div.get(r, np.nan)), 3)
                                                    for r in ["top", "jng", "mid", "bot", "sup"]}})
        carreira[nome] = lista
    return {"jogo_a_jogo_los_2026": jogo_a_jogo, "carreira": carreira}


# Enatron: técnico principal da Ici Japon em 2025 (com o Howling) e da LØS campeã em 2026 (confirmado pelo usuário em
# 08/12/2026); não treinou o Howling na BK ROG. Os dois times dele, cada um contra a própria liga, na mesma régua.
TIMES_ESTILO = [("LFL", 2025, "Ici Japon Corp. Esport"), ("CBLOL", 2026, "LØS")]
COLS_TIME = ["gameid", "league", "year", "split", "position", "teamname", "result", "gamelength", "golddiffat10",
             "golddiffat15", "firstblood", "firstdragon", "firstherald", "firsttower", "dragons", "opp_dragons",
             "barons", "opp_barons", "kills", "deaths", "void_grubs", "opp_void_grubs"]
ESTILO = {  # métrica → coluna calculada
    "vitórias": "result", "duração (min)": "min", "ouro de vantagem aos 10": "golddiffat10",
    "ouro de vantagem aos 15": "golddiffat15", "primeiro abate": "firstblood", "primeiro dragão": "firstdragon",
    "primeiro arauto": "firstherald", "primeira torre": "firsttower", "saldo de dragões": "drag_saldo",
    "saldo de vastilarvas": "grubs_saldo", "saldo de barões": "baron_saldo", "abates no jogo por minuto": "ritmo",
}


def estilo_times() -> dict:
    import numpy as np

    out = {}
    for liga, ano, time in TIMES_ESTILO:
        d = pd.read_csv(DATA_DIR / "oe" / f"{ano}.csv", low_memory=False, usecols=lambda c: c in COLS_TIME)
        t = d[(d.league == liga) & (d.year == ano) & (d.position == "team")].copy()
        t["min"] = t.gamelength / 60
        t["drag_saldo"] = t.dragons - t.opp_dragons
        t["grubs_saldo"] = t.void_grubs - t.opp_void_grubs
        t["baron_saldo"] = t.barons - t.opp_barons
        t["ritmo"] = (t.kills + t.deaths) / t["min"]
        cols = list(ESTILO.values())
        g = t.groupby("teamname").agg(jogos=("gameid", "nunique"), **{c: (c, "mean") for c in cols})
        g = g[g.jogos >= MIN_JOGOS]
        eu, outros = g.loc[time], g.drop(index=time)
        metricas = {}
        for m, c in ESTILO.items():
            dp = outros[c].std()
            metricas[m] = {"valor": round(float(eu[c]), 3), "media_liga": round(float(outros[c].mean()), 3),
                           "z": round(float((eu[c] - outros[c].mean()) / dp), 2) if dp else 0.0,
                           "posicao": int((g[c] > eu[c]).sum() + 1), "times": int(len(g))}
        out[f"{time} {liga} {ano}"] = {"jogos": int(eu.jogos), "metricas": metricas}
    return out


def howling_por_fase(d: pd.DataFrame) -> list[dict]:
    """Howling na Ici Japon 2025, por split da LFL: perfil contra os tops da LFL no ano."""
    nome, liga, ano, time = "Howling", "LFL", 2025, "Ici Japon Corp. Esport"
    sp = pd.read_csv(DATA_DIR / "oe" / f"{ano}.csv", low_memory=False, usecols=["gameid", "split"]).drop_duplicates()
    x = d[(d.league == liga) & (d.year == ano) & (d.position == "top")].merge(sp, on="gameid", how="left")
    ref = temporadas(d, liga, ano, "top")
    ref = ref[ref.playername != nome]
    out = []
    for split, j in x[(x.playername == nome) & (x.teamname == time)].groupby("split"):
        linha = {"split": split, "jogos": int(j.gameid.nunique())}
        for m in ["parcela do ouro", "parcela do dano", "ouro de vantagem aos 15", "XP de vantagem aos 15",
                  "mortes por jogo", "vitórias"]:
            col, maior = METRICAS[m]
            z = (j[col].mean() - ref[col].mean()) / ref[col].std()
            linha[m] = {"valor": round(float(j[col].mean()), 3), "z": round(float(z if maior else -z), 2)}
        linha["campeoes"] = j.champion.value_counts().head(4).to_dict()
        out.append(linha)
    return out


ROTAS = ["top", "jng", "mid", "bot", "sup"]


def vantagem_por_rota(d: pd.DataFrame) -> dict:
    """De onde vinha o ouro de vantagem aos 15 de cada time do CBLOL 2026: soma, por rota, da diferença de ouro de cada
    jogador contra o rival direto (a soma das cinco é a do time)."""
    x = d[(d.league == "CBLOL") & (d.year == 2026)]
    t = x.groupby(["teamname", "position"]).golddiffat15.mean().unstack()[ROTAS]
    jogos = x.groupby("teamname").gameid.nunique()
    t = t[jogos.reindex(t.index) >= MIN_JOGOS]
    t["time"] = t[ROTAS].sum(axis=1)
    los = t.loc[TIME]
    return {"times": int(len(t)),
            "los": {r: round(float(los[r])) for r in ROTAS + ["time"]},
            "parcela_los": {r: round(float(los[r] / los["time"]), 3) for r in ROTAS},
            "media_outros": {r: round(float(t.drop(index=TIME)[r].mean())) for r in ROTAS + ["time"]},
            "posicao_los": {r: int((t[r] > los[r]).sum() + 1) for r in ROTAS + ["time"]},
            "top_por_time": {k: round(float(v)) for k, v in t.top.sort_values(ascending=False).items()}}


def bans_na_pool(d: pd.DataFrame) -> dict:
    """Quantos bans por jogo os adversários gastavam nos campeões do top (os que ele jogou 2+ vezes na temporada), contra
    os outros tops da mesma liga e ano. Bans de flex (campeão de duas rotas) contam também: é o que o top perde."""
    out = {}
    for nome, liga, ano, time in [("Zest", "CBLOL", 2026, "LØS"), ("Howling", "LFL", 2025, "Ici Japon Corp. Esport")]:
        bans = pd.read_csv(DATA_DIR / "oe" / f"{ano}.csv", low_memory=False,
                           usecols=lambda c: c in ["gameid", "league", "year", "position", "teamname"] + [f"ban{i}" for i in range(1, 6)])
        bans = bans[(bans.league == liga) & (bans.year == ano) & (bans.position == "team")]
        x = d[(d.league == liga) & (d.year == ano) & (d.position == "top")]
        linhas = []
        for (jog, tm), j in x.groupby(["playername", "teamname"]):
            if j.gameid.nunique() < MIN_JOGOS:
                continue
            cont = j.champion.value_counts()
            pool_ = set(cont[cont >= 2].index)
            top3 = set(cont.head(3).index)
            adv = bans[bans.gameid.isin(j.gameid) & (bans.teamname != tm)]
            lista = adv[[f"ban{i}" for i in range(1, 6)]]
            na_pool = lista.isin(pool_).sum(axis=1).mean()
            no_top3 = lista.isin(top3).sum(axis=1).mean()
            linhas.append({"jogador": jog, "time": tm, "jogos": int(j.gameid.nunique()), "pool_2mais": len(pool_),
                           "bans_na_pool": float(na_pool), "bans_no_top3": float(no_top3)})
        t = pd.DataFrame(linhas)
        eu = t[(t.jogador == nome) & (t.time == time)].iloc[0]
        outros = t.drop(index=eu.name)
        out[f"{nome} {liga} {ano}"] = {
            "jogos": int(eu.jogos), "campeoes_2mais": int(eu.pool_2mais),
            "bans_por_jogo_na_pool": round(float(eu.bans_na_pool), 2),
            "bans_por_jogo_no_top3": round(float(eu.bans_no_top3), 2),
            "media_tops_pool": round(float(outros.bans_na_pool.mean()), 2),
            "media_tops_top3": round(float(outros.bans_no_top3.mean()), 2),
            "posicao_pool": int((t.bans_na_pool > eu.bans_na_pool).sum() + 1),
            "posicao_top3": int((t.bans_no_top3 > eu.bans_no_top3).sum() + 1), "tops": int(len(t))}
    return out


def dupla_do_bot(d: pd.DataFrame) -> dict:
    """O bot com o suporte encantador ou de iniciar luta: Duduhh (com o Ackerman) e o atirador da FURIA (com o JoJo) no
    CBLOL 2026. Classe do campeão do suporte no Data Dragon: 'suporte' (encantadores) contra 'tanque' (iniciar luta)."""
    from .solopro import chave

    cls = classes()
    x = d[(d.league == "CBLOL") & (d.year == 2026)]
    out = {}
    for time, sup in [(TIME, "Ackerman"), ("FURIA", "JoJo")]:
        t = x[x.teamname == time]
        s = t[(t.position == "sup") & (t.playername == sup)][["gameid", "champion"]].rename(columns={"champion": "sup_champ"})
        b = t[t.position == "bot"].merge(s, on="gameid")
        b["sup_classe"] = b.sup_champ.map(lambda c: cls.get(chave(c), "?"))
        sp = t[t.position == "sup"].set_index("gameid").golddiffat15
        b["dupla_gd15"] = b.golddiffat15 + b.gameid.map(sp)
        grupos = {}
        for classe, g in b.groupby("sup_classe"):
            if len(g) < 5:
                continue
            grupos[classe] = {"jogos": int(len(g)), "vitorias": round(float(g.result.mean()), 3),
                              "ouro_dupla_15": round(float(g.dupla_gd15.mean())),
                              "cs_atirador_15": round(float(g.csdiffat15.mean()), 1),
                              "dano_atirador": round(float(g.damageshare.mean()), 3),
                              "ouro_atirador": round(float(g.earnedgoldshare.mean()), 3)}
        out[f"{time} ({sup})"] = {"atiradores": b.playername.value_counts().to_dict(), "por_classe_do_suporte": grupos,
                                  "total": {"jogos": int(len(b)), "ouro_dupla_15": round(float(b.dupla_gd15.mean())),
                                            "dano_atirador": round(float(b.damageshare.mean()), 3)}}
    return out


MUITAS_MORTES = 5


def estabilidade(d: pd.DataFrame) -> dict:
    """Quanto o jogador varia de um jogo para o outro, contra os pares da mesma rota, liga e ano (8+ jogos). Desvio padrão
    por jogo da vantagem de ouro aos 15, da parcela do dano e das mortes (percentil: quantos pares variam MAIS que ele,
    então 100 = o mais estável); parte dos jogos atrás na rota aos 15 e com MUITAS_MORTES+ mortes."""
    def linha(x: pd.DataFrame) -> dict:
        return {"jogos": int(x.gameid.nunique()),
                "dp_ouro_15": float(x.golddiffat15.std()), "dp_dano": float(x.damageshare.std()),
                "dp_mortes": float(x.deaths.std()),
                "atras_aos_15": float((x.golddiffat15 < 0).mean()),
                "muitas_mortes": float((x.deaths >= MUITAS_MORTES).mean())}

    out = {}
    pares_rota = [("mid", TROCAS[1][1]), ("mid", TROCAS[1][2])] + [("mid", e) for e in EXTRAS if e[0] == "FIESTA"]
    for rota, (nome, liga, ano, time) in pares_rota:
        x = d[(d.league == liga) & (d.year == ano) & (d.position == rota)]
        linhas = {k: linha(g) for k, g in x.groupby(["playername", "teamname"]) if g.gameid.nunique() >= MIN_JOGOS}
        t = pd.DataFrame(linhas).T
        chave = (nome, time)
        eu, outros = t.loc[chave], t.drop(index=[chave])
        medidas = {}
        for m in ["dp_ouro_15", "dp_dano", "dp_mortes", "atras_aos_15", "muitas_mortes"]:
            medidas[m] = {"valor": round(float(eu[m]), 4), "media_rota": round(float(outros[m].mean()), 4),
                          "percentil_estavel": round(float((outros[m] > eu[m]).mean()) * 100)}
        out[f"{nome} {liga} {ano}"] = {"jogador": nome, "liga": liga, "ano": ano, "time": time, "jogos": int(eu.jogos),
                                       "pares": int(len(outros)), "medidas": medidas}
    return out


def run() -> dict:
    d = carregar()
    trocas = []
    for rota, sai, entra in TROCAS:
        trocas.append({"rota": rota, "sai": perfil(d, rota, sai), "entra": perfil(d, rota, entra)})
    piscinas = pools(d)
    extras = []
    for q in EXTRAS:
        rota = next(r for r, _, e in TROCAS if e[0] == q[0])
        try:
            extras.append({"rota": rota, **perfil(d, rota, q)})
        except SystemExit as e:
            extras.append({"rota": rota, "jogador": q[0], "liga": q[1], "ano": q[2], "erro": str(e)})
    return {"elenco": {"fonte": "apuração da imprensa (Sheep Esports, Mais Esports); LØS não oficializou até 08/12/2026",
                       "ficam": ["Curse", "Duduhh"]},
            "corte_jogos": MIN_JOGOS, "trocas": trocas, "pools": piscinas, "ficam": ficam(d),
            "enatron": {"estilo_dos_times": estilo_times(), "howling_por_split_2025": howling_por_fase(d)},
            "vantagem_15_por_rota": vantagem_por_rota(d), "bans_na_pool_do_top": bans_na_pool(d),
            "dupla_do_bot": dupla_do_bot(d), "estabilidade_mid": estabilidade(d),
            "outras_temporadas": extras}


def relatorio(r: dict) -> str:
    out = ["# LØS 2027: as peças novas contra quem sai", "",
           "Gerado por `python -m lolflex.los2027`. Ver o docstring do módulo. Elenco: " + r["elenco"]["fonte"] + ".", "",
           f"z = distância à média da rota na mesma liga e ano, em desvios padrão (positivo = melhor; em mortes, menos "
           f"mortes conta como melhor). Percentil = quantos pares ele supera. Pares com {r['corte_jogos']}+ jogos.", ""]
    for t in r["trocas"]:
        s, e = t["sai"], t["entra"]
        out += [f"## {t['rota']}: {s['jogador']} ({s['liga']} {s['ano']}, {s['jogos']} jogos, {s['pares']} pares) → "
                f"{e['jogador']} ({e['time']}, {e['liga']} {e['ano']}, {e['jogos']} jogos, {e['pares']} pares)", ""]
        linhas = []
        for m in s["metricas"]:
            a, b = s["metricas"][m], e["metricas"][m]
            linhas.append({"métrica": m, f"{s['jogador']}": a["valor"], "z sai": a["z"], "pct sai": a["percentil"],
                           f"{e['jogador']}": b["valor"], "z entra": b["z"], "pct entra": b["percentil"]})
        out += [pd.DataFrame(linhas).to_markdown(index=False), "",
                f"Campeões: {s['jogador']} {s['campeoes_distintos']} distintos "
                f"({', '.join(c['campeao'] + ' ' + str(c['jogos']) for c in s['campeoes_mais_jogados'])}); "
                f"{e['jogador']} {e['campeoes_distintos']} "
                f"({', '.join(c['campeao'] + ' ' + str(c['jogos']) for c in e['campeoes_mais_jogados'])}).", ""]
    out += ["## Champion pool", "",
            "*efetivo* = número efetivo de campeões (1 ÷ soma das parcelas ao quadrado: quantos campeões igualmente "
            "jogados dariam a mesma concentração). *meta 2026* = média, pesada pelos jogos dele, da taxa de escolha do "
            "campeão na rota em todas as ligas de 2026 do Oracle's Elixir. Classe = a principal do Data Dragon.", ""]
    for p in r["pools"]:
        s, e = p["sai"], p["entra"]
        linhas = []
        for x in (s, e):
            linhas.append({"jogador": x["jogador"], "jogos": x["jogos"], "distintos": x["distintos"],
                           "efetivo": x["numero_efetivo"], "top 3": f"{x['parcela_top3']:.0%}",
                           "vit. top 3": f"{x['vitorias_top3']:.0%}",
                           "vit. resto": "-" if x["vitorias_resto"] is None else f"{x['vitorias_resto']:.0%}",
                           "meta 2026": f"{x['meta_2026']:.1%}",
                           "classes": ", ".join(f"{k} {v:.0%}" for k, v in x["classes"].items())})
        ref = "; ".join(f"{k}: {v['distintos_media']} distintos em {v['jogos_media']} jogos"
                        for k, v in p["referencia_rota"].items())
        comuns = ", ".join(f"{c['campeao']} ({c['sai']}/{c['entra']})" for c in p["em_comum"]) or "nenhum"
        out += [f"### {p['rota']}: {s['jogador']} → {e['jogador']}", "", pd.DataFrame(linhas).to_markdown(index=False),
                "", f"Média da rota: {ref}.", "",
                f"Em comum (jogos de quem sai/de quem entra): {comuns}. São "
                f"{p['parcela_dos_jogos_de_quem_sai_em_comum']:.0%} dos jogos de {s['jogador']}.", ""]
        for x in (s, e):
            out.append(f"- {x['jogador']}: " + ", ".join(
                f"{c['campeao']} {c['jogos']} ({c['vitorias']}V, {c['classe']}, {c['taxa_2026']:.0%} em 2026)"
                for c in x["campeoes"][:8]))
        out.append("")
    f = r["ficam"]
    jj = f["jogo_a_jogo_los_2026"]
    out += ["## Os que ficam: Curse e Duduhh", "",
            f"### Jogo a jogo na LØS 2026 ({jj['jogos']} jogos do CBLOL com o Curse de caçador)", "",
            "Jogos em terços pela parcela do ouro do time que foi para o Zest. Médias por terço e a correlação de "
            f"Spearman, jogo a jogo, com o ouro do top. Terços: {jj['tercos']}.", "",
            pd.DataFrame(jj["medidas"]).T.to_markdown(), "",
            "### O mesmo jogador em outro time (z contra a rota na própria liga e ano)", ""]
    for nome, temporadas in f["carreira"].items():
        linhas = []
        for t in temporadas:
            if "erro" in t:
                out.append(f"- {nome} {t['liga']} {t['ano']} {t['time']}: {t['erro']}")
                continue
            linhas.append({"temporada": f"{t['time']} {t['liga']} {t['ano']}", "jogos": t["jogos"],
                           **{m: f"{v['valor']:.3g} (z {v['z']:+.2f})" for m, v in t["metricas"].items()},
                           "ouro top/jng/mid/bot/sup": "/".join(f"{x:.0%}" for x in t["ouro_do_time_por_rota"].values())})
        out += [f"**{nome}**", "", pd.DataFrame(linhas).to_markdown(index=False), ""]
    en = r["enatron"]
    out += ["## Howling com o Enatron (Ici Japon, LFL 2025)", "",
            "Enatron foi o técnico principal da Ici Japon em 2025 (com o Howling) e da LØS campeã em 2026; não treinou "
            "o Howling na BK ROG. Estilo de cada time dele contra os outros times da liga (z; posição entre os times).",
            ""]
    linhas = []
    for m in ESTILO:
        linha = {"métrica": m}
        for nome, t in en["estilo_dos_times"].items():
            v = t["metricas"][m]
            linha[nome] = f"{v['valor']:.3g} (liga {v['media_liga']:.3g}; z {v['z']:+.2f}; {v['posicao']}º de {v['times']})"
        linhas.append(linha)
    out += [pd.DataFrame(linhas).to_markdown(index=False), "", "**Howling por split da LFL 2025** (z contra os tops da LFL 2025):", ""]
    for s in en["howling_por_split_2025"]:
        zs = ", ".join(f"{m} {v['valor']:.3g} (z {v['z']:+.2f})" for m, v in s.items() if isinstance(v, dict) and "z" in v)
        camp = ", ".join(f"{c} {n}" for c, n in s["campeoes"].items())
        out.append(f"- {s['split']} ({s['jogos']} jogos): {zs}. Campeões: {camp}.")
    v = r["vantagem_15_por_rota"]
    tab = pd.DataFrame({"LØS": v["los"], "parcela": {k: f"{x:.0%}" for k, x in v["parcela_los"].items()},
                        "média dos outros": v["media_outros"], "posição": v["posicao_los"]})
    out += ["", f"## De onde vinha a vantagem aos 15 (CBLOL 2026, {v['times']} times)", "",
            "Ouro de vantagem aos 15 contra o rival direto, média por jogo; a soma das rotas é a do time.", "",
            tab.to_markdown(), "", "Top de cada time: " + ", ".join(f"{k} {x:+d}" for k, x in v["top_por_time"].items()),
            "", "## Bans dos adversários na pool do top", "",
            "Pool = campeões que ele jogou 2+ vezes na temporada; top 3 = os três mais jogados. Bans por jogo do time "
            "adversário nesses campeões, contra os outros tops da mesma liga (8+ jogos).", ""]
    for nome, b in r["bans_na_pool_do_top"].items():
        out.append(f"- {nome} ({b['jogos']} jogos, {b['campeoes_2mais']} campeões com 2+ jogos): {b['bans_por_jogo_na_pool']} "
                   f"bans por jogo na pool ({b['posicao_pool']}º de {b['tops']}; média {b['media_tops_pool']}) e "
                   f"{b['bans_por_jogo_no_top3']} no top 3 ({b['posicao_top3']}º; média {b['media_tops_top3']}).")
    out += ["", "## A dupla do bot pela classe do campeão do suporte (CBLOL 2026)", ""]
    for nome, b in r["dupla_do_bot"].items():
        out.append(f"**{nome}**, atiradores {b['atiradores']}; no total, ouro da dupla aos 15 {b['total']['ouro_dupla_15']:+d} e "
                   f"dano do atirador {b['total']['dano_atirador']:.1%} em {b['total']['jogos']} jogos.")
        out += ["", pd.DataFrame(b["por_classe_do_suporte"]).T.to_markdown(), ""]
    out += ["", "## Estabilidade dos mids (jogo a jogo)", "",
            "Desvio padrão por jogo (dp) e parte dos jogos atrás aos 15 e com " + str(MUITAS_MORTES) + "+ mortes. Entre "
            "parênteses, a média dos mids da mesma liga e o percentil de estabilidade (100 = o que menos varia).", ""]
    linhas = []
    for nome, e in r["estabilidade_mid"].items():
        m = e["medidas"]
        f = lambda k, pctg=False: (f"{m[k]['valor']:.0%} ({m[k]['media_rota']:.0%}; {m[k]['percentil_estavel']})" if pctg
                                    else f"{m[k]['valor']:.3g} ({m[k]['media_rota']:.3g}; {m[k]['percentil_estavel']})")
        linhas.append({"temporada": f"{nome} ({e['time']})", "jogos": e["jogos"], "dp ouro 15": f("dp_ouro_15"),
                       "dp dano": f("dp_dano"), "dp mortes": f("dp_mortes"), "atrás aos 15": f("atras_aos_15", True),
                       f"{MUITAS_MORTES}+ mortes": f("muitas_mortes", True)})
    out += [pd.DataFrame(linhas).to_markdown(index=False), ""]
    out += ["", "## Outras temporadas dos que entram", ""]
    for x in r["outras_temporadas"]:
        if "erro" in x:
            out.append(f"- {x['jogador']} {x['liga']} {x['ano']}: {x['erro']}")
            continue
        zs = ", ".join(f"{m} {v['z']:+.2f}" for m, v in x["metricas"].items())
        out.append(f"- {x['jogador']} ({x['time']}, {x['liga']} {x['ano']}, {x['jogos']} jogos): {zs}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    from .procedencia import gravar_export

    r = run()
    texto = relatorio(r)
    (REPORTS_DIR / "los2027.md").write_text(texto, encoding="utf8")
    gravar_export("los2027_data.json", r, indent=1, ensure_ascii=False)
    print(texto)
