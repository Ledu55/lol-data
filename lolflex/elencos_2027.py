"""Elencos do CBLOL 2027: perfil estatístico (Oracle's Elixir 2025-2026) para a live de avaliação.

Reusa a mesma régua de `los2027.py`: cada jogador é medido na sua liga principal mais recente (2026, ou LFL 2025
para o Howling) e comparado aos pares da mesma rota, liga e ano com MIN_JOGOS+ jogos.
Quando o jogador atuou por dois times na mesma liga e ano (ex.: Rabelo, Kaze, ceo, Boal, Morttheus, Curse no CBLOL 2026),
os jogos são somados para refletir o ano inteiro dele na liga.

  python -m lolflex.elencos_2027   # grava EXPORT_DIR/elencos_cblol_2027.json
"""
from __future__ import annotations

import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import DATA_DIR
from .los2027 import COLS, METRICAS, MIN_JOGOS, POR_ROTA
from .procedencia import gravar_export

PERFIS_LP = DATA_DIR / "cblol_2027_perfis.json"
SHRINK_K = 10

# Features do modelo de Nota de Rota (0 a 10 = 10 * P(vitória) fora da amostra).
# Lanes que farmam usam farm/rota (sem visão); suportes trocam farm por visão + participação.
ROTA_FARM_COLS = ["cs10", "plates", "gold_diff10", "xp_diff10", "cs_diff10", "gold_diff15", "xp_diff15", "cs_diff15"]
ROTA_SUP_COLS = ["vision_pm", "vision_adv", "plates", "gold_diff10", "xp_diff10", "gold_diff15", "xp_diff15", "kp"]

LABEL_FEATURE = {
    "cs10": "CS aos 10 min",
    "plates": "Barricadas (plates)",
    "gold_diff10": "Ouro @10",
    "xp_diff10": "XP @10",
    "cs_diff10": "CS @10",
    "gold_diff15": "Ouro @15",
    "xp_diff15": "XP @15",
    "cs_diff15": "CS @15",
    "vision_pm": "Visão / min",
    "vision_adv": "Vantagem de visão",
    "kp": "Participação (KP%)",
}

# Métricas individuais puras (SEM vitórias — vitória depende do time, não do jogador).
# CS entra só para lanes que farmam; visão entra só para suportes.
POR_ROTA_IND = {
    "top": [m for m in POR_ROTA["top"] if m != "vitórias"],
    "jng": [m for m in POR_ROTA["jng"] if m not in ("vitórias", "visão por minuto")],
    "mid": [m for m in POR_ROTA["mid"] if m != "vitórias"],
    "bot": [m for m in POR_ROTA["bot"] if m != "vitórias"],
    "sup": [m for m in POR_ROTA["sup"] if m != "vitórias"],
}

# 6 eixos do gráfico de zona (radar) por perfil de rota
RADAR_FARM = [
    ("CS / min", "CS por minuto"),
    ("Ouro @15", "ouro de vantagem aos 15"),
    ("Dano / min", "dano por minuto"),
    ("KP%", "participação em abates"),
    ("Segurança", "mortes por jogo"),
    ("Parcela Dano", "parcela do dano"),
]
RADAR_SUP = [
    ("Visão / min", "visão por minuto"),
    ("KP%", "participação em abates"),
    ("Ouro @15", "ouro de vantagem aos 15"),
    ("XP @15", "XP de vantagem aos 15"),
    ("Dano / min", "dano por minuto"),
    ("Segurança", "mortes por jogo"),
]

ROTAS_ORDEM = ["top", "jng", "mid", "bot", "sup"]
ROTA_LABEL = {"top": "TOP", "jng": "JNG", "mid": "MID", "bot": "ADC", "sup": "SUP"}

# Ordem sugerida para a live (crescente de hype, ou editável no JSON).
# Cada titular: (nome_exibicao, nome_oe, liga, ano, origem_label, status_jogador)
# Se nome_oe is None: vaga em aberto.
ELENCOS_2027 = [
    {
        "id": "kabum-idl",
        "nome": "KaBuM! IDL",
        "tag": "KBM",
        "cor": "#FF6B00",
        "status": "Oficial",
        "coach": "Medina",
        "campanha_2026": "Vaga convidada · Torneio de Promoção 2026",
        "resumo": "Mantém a base inteira de 2026 do Circuito Desafiante — entrosamento preservado no salto pro Tier 1.",
        "jogadores": {
            "top": ("Yupps", "Yupps", "CD", 2026, "KaBuM! IDL (CD)", "Mantido"),
            "jng": ("Scary", "SCARY", "CD", 2026, "KaBuM! IDL (CD)", "Mantido"),
            "mid": ("Grevthar", "Grevthar", "CD", 2026, "KaBuM! IDL (CD)", "Mantido"),
            "bot": ("Kojima", "Kojima", "CD", 2026, "KaBuM! IDL (CD)", "Mantido"),
            "sup": ("Guigs", "Guigs", "CD", 2026, "KaBuM! IDL (CD)", "Mantido"),
        },
    },
    {
        "id": "fluxo",
        "nome": "Fluxo",
        "tag": "FX",
        "cor": "#A855F7",
        "status": "Apurado",
        "coach": "Sephis",
        "campanha_2026": "6º no CBLOL 2026 (21–34)",
        "resumo": "Reformulação em torno de CarioK e do retorno de Brance, mantendo apenas cody do elenco de 2026.",
        "jogadores": {
            "top": ("Makes", "Makes", "CD", 2026, "Ei Nerd (CD)", "Novo"),
            "jng": ("CarioK", "CarioK", "CBLOL", 2026, "paiN Gaming", "Novo"),
            "mid": ("cody", "cody", "CBLOL", 2026, "Fluxo W7M", "Mantido"),
            "bot": ("Brance", "Brance", "CD", 2026, "Estral (CD)", "Novo"),
            "sup": ("Telas", "Telas", "CD", 2026, "Estral (CD)", "Novo"),
        },
    },
    {
        "id": "red",
        "nome": "RED Canids",
        "tag": "RED",
        "cor": "#EF4444",
        "status": "Parcial",
        "coach": "tockers",
        "campanha_2026": "4º no CBLOL 2026 (41–36)",
        "resumo": "Reconstrução profunda sob tockers: zynts no topo, import coreano Wayne (DK Challengers) no bot e três vagas ainda em aberto.",
        "jogadores": {
            "top": ("zynts", "zynts", "CBLOL", 2026, "RED Canids", "Mantido"),
            "jng": ("Em aberto", None, None, None, "Em negociação", "Aberto"),
            "mid": ("Em aberto", None, None, None, "Em negociação", "Aberto"),
            "bot": ("Wayne", "Wayne", "LCKC", 2026, "DK Challengers (LCKC)", "Verbal"),
            "sup": ("Ceos (cotado)", "Ceos", "CBLOL", 2026, "paiN Gaming", "Cotado"),
        },
    },
    {
        "id": "keyd",
        "nome": "Keyd Stars",
        "tag": "VKS",
        "cor": "#8B5CF6",
        "status": "Oficial",
        "coach": "Shini",
        "campanha_2026": "5º no CBLOL 2026 (27–36)",
        "resumo": "Elenco 100% brasileiro comandado por Shini: mantém Disamis e traz de volta Guigo e Morttheus, com Fuuu e Momochi.",
        "jogadores": {
            "top": ("Guigo", "Guigo", "CBLOL", 2026, "FURIA", "Novo"),
            "jng": ("Disamis", "Disamis", "CBLOL", 2026, "Keyd Stars", "Mantido"),
            "mid": ("Fuuu", "Fuuu", "CBLOL", 2026, "RED Canids", "Novo"),
            "bot": ("Morttheus", "Morttheus", "CBLOL", 2026, "RED / VKS", "Novo"),
            "sup": ("Momochi", "Momochi", "CBLOL", 2026, "Fluxo W7M", "Novo"),
        },
    },
    {
        "id": "los",
        "nome": "LOS",
        "tag": "LOS",
        "cor": "#F97316",
        "status": "Apurado",
        "coach": "A confirmar",
        "campanha_2026": "2º no CBLOL 2026 (53–33) · Parceira fixa",
        "resumo": "Perdeu o trio Zest, Feisty e Ackerman para LEC/LCS; segura Curse e Duduhh e aposta em Howling, FIESTA e JoJo.",
        "jogadores": {
            "top": ("Howling", "Howling", "LFL", 2025, "Ici Japon (LFL 2025)", "Novo"),
            "jng": ("Curse", "Curse", "CBLOL", 2026, "LOS / RED", "Mantido"),
            "mid": ("FIESTA", "FIESTA", "LEC", 2026, "Vitality (LEC)", "Novo"),
            "bot": ("Duduhh", "Duduhh", "CBLOL", 2026, "LOS", "Mantido"),
            "sup": ("JoJo", "JoJo", "CBLOL", 2026, "FURIA", "Novo"),
        },
    },
    {
        "id": "furia",
        "nome": "FURIA",
        "tag": "FUR",
        "cor": "#E5E7EB",
        "status": "Apurado",
        "coach": "furyz",
        "campanha_2026": "1º no CBLOL 2026 (56–29)",
        "resumo": "Mantém o núcleo Tatu–Tutsz–Ayu (melhor campanha de 2026) e troca as pontas: entram fNb no top e frosty no suporte.",
        "jogadores": {
            "top": ("fNb", "fNb", "CBLOL", 2026, "RED Canids", "Novo"),
            "jng": ("Tatu", "Tatu", "CBLOL", 2026, "FURIA", "Mantido"),
            "mid": ("Tutsz", "Tutsz", "CBLOL", 2026, "FURIA", "Mantido"),
            "bot": ("Ayu", "Ayu", "CBLOL", 2026, "FURIA", "Mantido"),
            "sup": ("frosty", "frosty", "CBLOL", 2026, "RED Canids", "Novo"),
        },
    },
    {
        "id": "loud",
        "nome": "LOUD",
        "tag": "LLL",
        "cor": "#22C55E",
        "status": "Apurado",
        "coach": "Croc / Ti0ben",
        "campanha_2026": "3º no CBLOL 2026 (44–31)",
        "resumo": "Mantém a base de 4 titulares (Xyno, Sinatra, Kaze e uZent) e traz o atirador argentino ceo pra repor Rabelo.",
        "jogadores": {
            "top": ("Xyno", "xyno", "CBLOL", 2026, "LOUD", "Mantido"),
            "jng": ("Sinatra", "Sinatra", "CBLOL", 2026, "LOUD", "Mantido"),
            "mid": ("Kaze", "Kaze", "CBLOL", 2026, "LOUD", "Mantido"),
            "bot": ("ceo", "ceo", "CBLOL", 2026, "VKS / Leviatán", "Novo"),
            "sup": ("uZent", "uZent", "CBLOL", 2026, "LOUD", "Mantido"),
        },
    },
    {
        "id": "pain",
        "nome": "paiN Gaming",
        "tag": "PNG",
        "cor": "#DC2626",
        "status": "Oficial",
        "coach": "Smiley",
        "campanha_2026": "7º no CBLOL 2026 (19–39)",
        "resumo": "Reconstrução pesada: mantém Boal e Namiru, traz STEPZ (melhor jungler de 2026), Rabelo (ex-LOUD) e o import europeu Trymbi.",
        "jogadores": {
            "top": ("Boal", "Boal", "CBLOL", 2026, "paiN / VKS", "Mantido"),
            "jng": ("STEPZ", "STEPZ", "CBLOL", 2026, "RED Canids", "Novo"),
            "mid": ("Namiru", "Namiru", "CBLOL", 2026, "paiN Gaming", "Mantido"),
            "bot": ("Rabelo", "Rabelo", "CBLOL", 2026, "LOUD / RED", "Novo"),
            "sup": ("Trymbi", "Trymbi", "LEC", 2026, "Shifters (LEC)", "Novo"),
        },
    },
]


def _carregar() -> pd.DataFrame:
    cols_extra = set(COLS) | {
        "earned gpm", "side", "gamelength", "csat10", "turretplates",
        "golddiffat10", "xpdiffat10", "csdiffat10",
    }
    partes = []
    for ano in (2025, 2026):
        d = pd.read_csv(DATA_DIR / "oe" / f"{ano}.csv", low_memory=False, usecols=lambda c: c in cols_extra)
        d = d[d.position != "team"].copy()
        # Usa o ano real do arquivo (evita que qualificatórios de set/2025 marcados como year=2026 entrem no pool de 2026)
        d["year"] = ano
        partes.append(d)
    d = pd.concat(partes, ignore_index=True)
    d["kp"] = (d.kills + d.assists) / d.teamkills.where(d.teamkills > 0)
    d["cs10"] = d["csat10"]
    d["plates"] = d["turretplates"]
    d["vision_pm"] = d["vspm"]
    d["gold_diff10"] = d["golddiffat10"]
    d["xp_diff10"] = d["xpdiffat10"]
    d["cs_diff10"] = d["csdiffat10"]
    d["gold_diff15"] = d["golddiffat15"]
    d["xp_diff15"] = d["xpdiffat15"]
    d["cs_diff15"] = d["csdiffat15"]
    # Vantagem de visão contra o oponente direto na mesma rota/jogo
    rival = d[["gameid", "position", "side", "vision_pm"]].copy()
    rival["side"] = rival["side"].map({"Blue": "Red", "Red": "Blue"})
    d = d.merge(rival.rename(columns={"vision_pm": "_vr"}), on=["gameid", "position", "side"], how="left")
    d["vision_adv"] = d["vision_pm"] - d["_vr"]
    d = d.drop(columns="_vr")
    return d


def _treinar_nota_rota(d: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Treina regressão logística por rota (GroupKFold fora da amostra) -> nota_rota (0 a 10)."""
    d = d.copy()
    d["nota_rota"] = np.nan
    resumo_modelo = {}
    for pos, grp in d.groupby("position"):
        if pos not in ("top", "jng", "mid", "bot", "sup"):
            continue
        cols_cand = ROTA_SUP_COLS if pos == "sup" else ROTA_FARM_COLS
        dl = grp[grp["gold_diff15"].notna()].copy()
        cols = [c for c in cols_cand if c in dl and dl[c].notna().mean() > 0.7]
        X = dl[cols].astype(float).fillna(dl[cols].median())
        y = dl["result"].to_numpy()
        oof = np.zeros(len(dl))
        for tr, te in GroupKFold(n_splits=5).split(X, y, groups=dl["gameid"]):
            mod = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=2000)).fit(X.iloc[tr], y[tr])
            oof[te] = mod.predict_proba(X.iloc[te])[:, 1]
        final = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=2000)).fit(X, y)
        pesos = pd.Series(final[-1].coef_[0], index=cols).sort_values(key=abs, ascending=False)
        d.loc[dl.index, "nota_rota"] = 10.0 * oof
        resumo_modelo[pos] = {
            "jogos_treino": int(len(dl)),
            "auc": round(float(roc_auc_score(y, oof)), 3),
            "top_features": [
                {"feature": LABEL_FEATURE.get(k, k), "peso": round(float(v), 2)}
                for k, v in pesos.head(4).items()
            ],
        }
    return d, resumo_modelo


def _temporadas_jogador(d: pd.DataFrame, liga: str, ano: int, rota: str) -> pd.DataFrame:
    """Agrupa por playername (somando times do mesmo ano/liga) com MIN_JOGOS+ jogos."""
    x = d[(d.league == liga) & (d.year == ano) & (d.position == rota)]
    prior = float(x["nota_rota"].mean()) if x["nota_rota"].notna().any() else 5.0
    cols = [c for c, _ in METRICAS.values()]
    agg_dict = {
        "jogos": ("gameid", "nunique"),
        "kills_sum": ("kills", "sum"),
        "deaths_sum": ("deaths", "sum"),
        "assists_sum": ("assists", "sum"),
        "gpm": ("earned gpm", "mean"),
        "nota_bruta": ("nota_rota", "mean"),
        "nota_n": ("nota_rota", "count"),
        **{c: (c, "mean") for c in cols},
    }
    t = x.groupby("playername").agg(**agg_dict)
    t["kda"] = (t["kills_sum"] + t["assists_sum"]) / t["deaths_sum"].clip(lower=1)
    # Shrinkage de SHRINK_K partidas fantasmas na média da rota (evita inflar amostra curta)
    t["nota_rota"] = (t["nota_n"] * t["nota_bruta"].fillna(prior) + SHRINK_K * prior) / (t["nota_n"] + SHRINK_K)
    return t[t.jogos >= MIN_JOGOS].reset_index()


def _fmt_metrica(nome_m: str, v: float) -> str:
    if nome_m in ("participação em abates", "parcela do dano", "parcela do ouro"):
        return f"{v * 100:.1f}%"
    if nome_m in ("ouro de vantagem aos 15", "XP de vantagem aos 15", "dano por minuto"):
        sinal = "+" if (nome_m != "dano por minuto" and v >= 0) else ""
        return f"{sinal}{round(v)}"
    if nome_m == "visão por minuto":
        return f"{v:.2f}"
    return f"{v:.1f}"


def _perfil_jogador(
    d: pd.DataFrame,
    perfis_lp: dict,
    rota: str,
    nome_exib: str,
    nome_oe: str | None,
    liga: str | None,
    ano: int | None,
    origem: str,
    status: str,
) -> dict:
    lp_info = perfis_lp.get(nome_oe or "", {}) if nome_oe else {}
    base = {
        "rota": rota,
        "rota_label": ROTA_LABEL[rota],
        "jogador": nome_exib,
        "origem": origem,
        "status": status,
        "idade": lp_info.get("idade"),
        "pais": lp_info.get("pais"),
        "foto_url": lp_info.get("foto_url"),
        "disponivel": False,
    }
    if not nome_oe or not liga or not ano:
        return base

    t = _temporadas_jogador(d, liga, ano, rota)
    eu_df = t[t.playername == nome_oe]
    if eu_df.empty:
        return {**base, "erro": f"Sem {MIN_JOGOS}+ jogos em {liga} {ano}"}

    eu = eu_df.iloc[0]
    outros = t[t.playername != nome_oe]
    total_rota = int(len(t))
    metricas = {}
    zs = []
    pcts = []
    for m in POR_ROTA_IND[rota]:
        col, maior = METRICAS[m]
        media, dp = outros[col].mean(), outros[col].std()
        z = (eu[col] - media) / dp if dp and pd.notna(dp) else 0.0
        z_dir = float(z if maior else -z)
        pct = (outros[col] < eu[col]).mean() if maior else (outros[col] > eu[col]).mean()
        rank = int((t[col] > eu[col]).sum() + 1) if maior else int((t[col] < eu[col]).sum() + 1)
        metricas[m] = {
            "valor": round(float(eu[col]), 4),
            "media_rota": round(float(media), 4),
            "z": round(z_dir, 2),
            "percentil": round(float(pct) * 100),
            "rank": rank,
            "total_rota": total_rota,
        }
        zs.append(z_dir)
        pcts.append(float(pct) * 100)

    kda_val = round(float(eu["kda"]), 2)
    kda_rank = int((t["kda"] > eu["kda"]).sum() + 1)
    gpm_val = round(float(eu["gpm"])) if pd.notna(eu["gpm"]) else None
    gpm_rank = int((t["gpm"] > eu["gpm"]).sum() + 1) if gpm_val is not None else None

    jogos_df = d[(d.league == liga) & (d.year == ano) & (d.position == rota) & (d.playername == nome_oe)]
    champs = jogos_df.champion.value_counts()

    ind = list(metricas.items())
    melhor = max(ind, key=lambda kv: kv[1]["z"])
    pior = min(ind, key=lambda kv: kv[1]["z"])

    eixos = RADAR_SUP if rota == "sup" else RADAR_FARM
    radar = [
        {
            "rotulo": rotulo,
            "metrica": chave_m,
            "percentil": metricas[chave_m]["percentil"],
            "z": metricas[chave_m]["z"],
            "rank": metricas[chave_m]["rank"],
            "total_rota": total_rota,
            "valor_fmt": _fmt_metrica(chave_m, metricas[chave_m]["valor"]),
            "media_fmt": _fmt_metrica(chave_m, metricas[chave_m]["media_rota"]),
        }
        for rotulo, chave_m in eixos
        if chave_m in metricas
    ]

    # Scatter 2D contra todos os pares da mesma rota/liga (estilo Luke Shaw):
    # Lanes que farmam: Ouro @15 (X) vs Dano/min (Y); Suporte: Visão/min (X) vs KP% (Y)
    if rota == "sup":
        sx_col, sy_col, sx_lbl, sy_lbl = "vspm", "kp", "Visão / min", "KP%"
        sx_mul, sy_mul = 1.0, 100.0
    else:
        sx_col, sy_col, sx_lbl, sy_lbl = "golddiffat15", "dpm", "Ouro @15", "Dano / min"
        sx_mul, sy_mul = 1.0, 1.0
    scatter = {
        "x_label": sx_lbl,
        "y_label": sy_lbl,
        "x_med": round(float(t[sx_col].median()) * sx_mul, 2),
        "y_med": round(float(t[sy_col].median()) * sy_mul, 1),
        "pontos": [
            {
                "n": str(r.playername),
                "x": round(float(getattr(r, sx_col)) * sx_mul, 2),
                "y": round(float(getattr(r, sy_col)) * sy_mul, 1),
                "eu": bool(r.playername == nome_oe),
            }
            for r in t.itertuples()
            if pd.notna(getattr(r, sx_col)) and pd.notna(getattr(r, sy_col))
        ],
    }

    return {
        **base,
        "disponivel": True,
        "liga": liga,
        "ano": ano,
        "jogos": int(eu.jogos),
        "pares": int(len(outros)),
        "total_rota": total_rota,
        "z_geral": round(sum(zs) / len(zs), 2),
        "nota": round(float(eu["nota_rota"]), 2),
        "nota_rank": int((t["nota_rota"] > eu["nota_rota"]).sum() + 1),
        "percentil_medio": round(sum(pcts) / len(pcts)),
        "kda": kda_val,
        "kda_rank": kda_rank,
        "gpm": gpm_val,
        "gpm_rank": gpm_rank,
        "gd15": round(metricas["ouro de vantagem aos 15"]["valor"]),
        "dpm": round(metricas["dano por minuto"]["valor"]),
        "kp_pct": round(metricas["participação em abates"]["valor"] * 100, 1),
        "mortes": round(metricas["mortes por jogo"]["valor"], 1),
        "cspm": round(metricas["CS por minuto"]["valor"], 1) if "CS por minuto" in metricas else None,
        "vspm": round(metricas["visão por minuto"]["valor"], 2) if "visão por minuto" in metricas else None,
        "destaque_positivo": {"metrica": melhor[0], "z": melhor[1]["z"], "percentil": melhor[1]["percentil"]},
        "destaque_negativo": {"metrica": pior[0], "z": pior[1]["z"], "percentil": pior[1]["percentil"]},
        "campeoes_distintos": int(champs.size),
        "top_campeoes": [{"campeao": c, "jogos": int(n)} for c, n in champs.head(4).items()],
        "radar": radar,
        "scatter": scatter,
        "metricas": metricas,
    }


def _medir_salto_cd(d: pd.DataFrame) -> dict:
    """Mede a queda real de z-score em jogadores que atuaram no CD (Tier 2) e no CBLOL/LTA S (Tier 1) em 2025-2026."""
    def _league_z(liga: str, ano: int) -> pd.DataFrame:
        rows = []
        for rota in ROTAS_ORDEM:
            t = _temporadas_jogador(d, liga, ano, rota)
            if len(t) < 6:
                continue
            for _, eu in t.iterrows():
                outros = t[t.playername != eu.playername]
                zs = []
                for m in POR_ROTA_IND[rota]:
                    col, maior = METRICAS[m]
                    med, dp = outros[col].mean(), outros[col].std()
                    z = (eu[col] - med) / dp if dp and pd.notna(dp) else 0.0
                    zs.append(float(z if maior else -z))
                rows.append({"player": eu.playername, "rota": rota, "z": sum(zs) / len(zs)})
        return pd.DataFrame(rows)

    cd = pd.concat([_league_z("CD", 2025), _league_z("CD", 2026)], ignore_index=True)
    t1 = pd.concat([_league_z("LTA S", 2025), _league_z("CBLOL", 2026)], ignore_index=True)
    both = cd.groupby(["player", "rota"])["z"].mean().reset_index(name="z_cd").merge(
        t1.groupby(["player", "rota"])["z"].mean().reset_index(name="z_t1"), on=["player", "rota"]
    )
    both["diff"] = both["z_t1"] - both["z_cd"]
    return {
        "n_jogadores": int(len(both)),
        "cairam": int((both["diff"] < 0).sum()),
        "queda_mediana_z": round(float(both["diff"].median()), 2),
        "queda_media_z": round(float(both["diff"].mean()), 2),
    }


def main() -> None:
    d, resumo_modelo = _treinar_nota_rota(_carregar())
    penalidade_cd = _medir_salto_cd(d)
    pen_z = penalidade_cd["queda_mediana_z"]
    perfis_lp = json.loads(PERFIS_LP.read_text(encoding="utf-8")) if PERFIS_LP.exists() else {}
    times_out = []
    for t in ELENCOS_2027:
        jogadores = []
        for rota in ROTAS_ORDEM:
            nome_exib, nome_oe, liga, ano, origem, status = t["jogadores"][rota]
            jogadores.append(_perfil_jogador(d, perfis_lp, rota, nome_exib, nome_oe, liga, ano, origem, status))

        validos = [j for j in jogadores if j["disponivel"]]
        idades = [j["idade"] for j in jogadores if j.get("idade") is not None]
        z_time = round(sum(j["z_geral"] for j in validos) / len(validos), 2) if validos else 0.0
        z_ajustado = round(
            sum(j["z_geral"] + (pen_z if j.get("liga") == "CD" else 0.0) for j in validos) / len(validos), 2
        ) if validos else 0.0
        n_cd = sum(1 for j in validos if j.get("liga") == "CD")
        nota_time = round(sum(j["nota"] for j in validos) / len(validos), 2) if validos else 0.0
        idade_media = round(sum(idades) / len(idades), 1) if idades else None
        melhor = max(validos, key=lambda j: j["z_geral"]) if validos else None
        pior = min(validos, key=lambda j: j["z_geral"]) if validos else None

        tier2 = [j["jogador"] for j in validos if j.get("liga") in ("CD", "LCKC", "LFL")]
        imports = [j["jogador"] for j in validos if j.get("liga") in ("LEC", "LCKC", "LFL")]

        times_out.append({
            "id": t["id"],
            "nome": t["nome"],
            "tag": t["tag"],
            "cor": t["cor"],
            "status": t["status"],
            "coach": t["coach"],
            "campanha_2026": t["campanha_2026"],
            "resumo": t["resumo"],
            "z_time": z_time,
            "z_ajustado": z_ajustado,
            "n_cd": n_cd,
            "nota_time": nota_time,
            "idade_media": idade_media,
            "jogadores_medidos": len(validos),
            "melhor_peca": {"jogador": melhor["jogador"], "rota": melhor["rota_label"], "z": melhor["z_geral"], "nota": melhor["nota"]} if melhor else None,
            "ponto_atencao": {"jogador": pior["jogador"], "rota": pior["rota_label"], "z": pior["z_geral"], "nota": pior["nota"]} if pior else None,
            "jogadores_tier2": tier2,
            "imports_fora_cblol": imports,
            "jogadores": jogadores,
        })

    # Ranking no papel (bruto e ajustado pelo salto CD -> Tier 1)
    ordenados = sorted(times_out, key=lambda x: x["z_time"], reverse=True)
    for rank, item in enumerate(ordenados, start=1):
        item["ranking_papel"] = rank

    ordenados_aj = sorted(times_out, key=lambda x: x["z_ajustado"], reverse=True)
    for rank, item in enumerate(ordenados_aj, start=1):
        item["ranking_ajustado"] = rank

    # Ranking geral dos jogadores (com penalidade do salto CD -> CBLOL aplicada)
    todos_jogadores = []
    for t in times_out:
        for j in t["jogadores"]:
            if j["disponivel"]:
                is_cd = j.get("liga") == "CD"
                z_aj = round(j["z_geral"] + (pen_z if is_cd else 0.0), 2)
                todos_jogadores.append({
                    "jogador": j["jogador"],
                    "time": t["nome"],
                    "tag": t["tag"],
                    "rota": j["rota_label"],
                    "liga": f"{j['liga']} {j['ano']}",
                    "foto_url": j.get("foto_url"),
                    "penalizado_cd": is_cd,
                    "z_geral": j["z_geral"],
                    "z_ajustado": z_aj,
                    "nota": j["nota"],
                    "gd15": j["gd15"],
                })
    todos_bruto = sorted(todos_jogadores, key=lambda x: x["z_geral"], reverse=True)
    todos_jogadores.sort(key=lambda x: x["z_ajustado"], reverse=True)

    saida = {
        "titulo": "CBLOL 2027 · Avaliação dos Elencos com Dados",
        "metodo": "Nota de Rota (0–10): regressão logística treinada nos jogos pro 2025–2026 prevendo chance de vitória só pelas métricas da rota (farm nas 4 lanes, visão + KP nos suportes). Z-score mede distância à média da rota na própria liga.",
        "modelo_nota": {
            "escala": "0 a 10 (10 × chance de vitória prevista pela fase de rotas)",
            "shrinkage_k": SHRINK_K,
            "auc_medio": round(sum(v["auc"] for v in resumo_modelo.values()) / len(resumo_modelo), 3),
            "por_rota": resumo_modelo,
        },
        "penalidade_cd": penalidade_cd,
        "times": times_out,
        "ranking_times": [
            {"ranking": t["ranking_papel"], "id": t["id"], "nome": t["nome"], "tag": t["tag"], "status": t["status"], "z_time": t["z_time"], "nota_time": t["nota_time"], "n_cd": t["n_cd"]}
            for t in ordenados
        ],
        "ranking_ajustado": [
            {"ranking": t["ranking_ajustado"], "ranking_bruto": t["ranking_papel"], "id": t["id"], "nome": t["nome"], "tag": t["tag"], "status": t["status"], "z_ajustado": t["z_ajustado"], "z_time": t["z_time"], "nota_time": t["nota_time"], "n_cd": t["n_cd"]}
            for t in ordenados_aj
        ],
        "top_jogadores_bruto": todos_bruto[:10],
        "top_jogadores": todos_jogadores[:10],
        "bottom_jogadores": todos_jogadores[-5:],
    }

    arq = gravar_export("elencos_cblol_2027.json", saida, indent=2)
    print(f"Exportado: {arq}")
    for r in saida["ranking_times"]:
        print(f"  #{r['ranking']} {r['nome']:14} z={r['z_time']:+.2f}  nota={r['nota_time']}  ({r['status']})")


if __name__ == "__main__":
    main()
