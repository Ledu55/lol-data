"""Fatos candidatos para o dossiê de ângulos do Tira a Prova (`npm run angulos` no lol-content).

Achar o ângulo de um vídeo é achar o número que deixa a pergunta intrigante. Este módulo roda estatísticas descritivas
rápidas sobre os dados que o lol-data JÁ TEM (nenhuma chamada de API) e grava um JSON de fatos candidatos: contrastes
fortes, efeitos ajustados, outliers e distribuições assimétricas, cada um com o valor, o n, a fonte e os cuidados. A IA do
lol-content só pode citar números que estão nesses fatos.

    wsl.sh -m lolflex.angulos catalogo                          # o que o lol-data tem (datasets, relatórios, receitas)
    wsl.sh -m lolflex.angulos objetivos                         # uma vez: data/angulos_objetivos.parquet (lê o lol.sqlite)
    wsl.sh -m lolflex.angulos fatos --tema objetivos --saida x  # fatos de uma receita
    wsl.sh -m lolflex.angulos fatos --consulta-arquivo q.txt --saida <id-da-ideia>   # escolhe as receitas pelo texto

A saída vai para LOLFLEX_EXPORT/angulos/<saida>.json (no lol-content, src/data/angulos/), com `_meta` de procedência.

Receitas (cada uma responde a um tipo de pergunta, com as suas palavras-chave):
- objetivos: causa ou consequência? Para cada objetivo (1º dragão, Vastilarvas, Arauto, Barão, 1ª torre, 1º abate, alma),
  quanto vence quem pega, quanto vence com o ouro empatado na hora e quanto vence ACIMA do esperado para quem tinha o mesmo
  ouro no mesmo minuto (linha de base de todas as partidas). Master+ BR, solo e flex.
- viradas: time atrás no ouro aos 15 minutos (data/viradas.parquet, de lolflex.viradas): faixas e fatores medidos até o 15.
- campeoes: taxa de vitória e presença por campeão na solo e na flex (data/features.parquet), outliers encolhidos.
- relatorios: tabelas e achados dos relatórios de reports/ que casam com a consulta (cenário pro, estudos antigos).

Os fatos são descritivos: associação, não causa. O campo `cuidados` diz o que pode enganar em cada um.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import unicodedata
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from .config import DATA_DIR, DB_PATH, EXPORT_DIR, REPORTS_DIR
from .procedencia import gravar_export

OBJETIVOS = DATA_DIR / "angulos_objetivos.parquet"
OURO_MINUTO = DATA_DIR / "angulos_ouro_minuto.parquet"
VIRADAS = DATA_DIR / "viradas.parquet"
FEATURES = DATA_DIR / "features.parquet"
EMPATE = 500  # ouro: abaixo disso, a diferença conta como empate
MAX_FATOS_RELATORIO = 40


# ---------------------------------------------------------------- números e texto

def _fmt(x: float, casas: int = 1) -> str:
    """Número no jeito brasileiro: 12.345 e 55,1."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "?"
    if casas == 0 or float(x).is_integer() and abs(x) >= 100:
        return f"{int(round(x)):,}".replace(",", ".")
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(p: float, casas: int = 1) -> str:
    return f"{_fmt(100 * p, casas)}%"


def _sem_acento(t: str) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def taxa(s: pd.Series) -> dict:
    """Proporção de verdadeiros com intervalo de Wilson a 95%."""
    s = s.dropna().astype(bool)
    n, k = int(len(s)), int(s.sum())
    if n == 0:
        return {"n": 0, "k": 0, "p": None, "lo": None, "hi": None}
    p, z = k / n, 1.96
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    meio = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return {"n": n, "k": k, "p": round(p, 4), "lo": round(centro - meio, 4), "hi": round(centro + meio, 4)}


def _z_duas(a: dict, b: dict) -> float:
    if not a["n"] or not b["n"]:
        return 0.0
    p = (a["k"] + b["k"]) / (a["n"] + b["n"])
    se = np.sqrt(p * (1 - p) * (1 / a["n"] + 1 / b["n"]))
    return float((a["p"] - b["p"]) / se) if se else 0.0


def _fato(id_: str, receita: str, tipo: str, titulo: str, texto: str, valores: dict, n: int, forca: float,
          fonte: str, cuidados: list[str] | None = None) -> dict:
    return {"id": id_, "receita": receita, "tipo": tipo, "titulo": titulo, "texto": texto, "valores": valores,
            "n": int(n), "forca": round(float(forca), 2), "fonte": fonte, "cuidados": cuidados or []}


# ---------------------------------------------------------------- motor genérico

def contraste(df: pd.DataFrame, mascara: pd.Series, alvo: str, *, id_: str, receita: str, titulo: str, sim: str, nao: str,
              fonte: str, cuidados: list[str] | None = None, min_n: int = 30) -> dict | None:
    """A taxa de `alvo` com e sem a condição: diferença, n e z de duas proporções."""
    m = mascara.fillna(False).astype(bool)
    a, b = taxa(df.loc[m, alvo]), taxa(df.loc[~m, alvo])
    if a["n"] < min_n or b["n"] < min_n:
        return None
    z = _z_duas(a, b)
    dif = a["p"] - b["p"]
    texto = (f"{titulo}: {sim} {_pct(a['p'])} (n={_fmt(a['n'], 0)}), {nao} {_pct(b['p'])} (n={_fmt(b['n'], 0)}); "
             f"diferença de {_fmt(100 * dif)} pontos.")
    cuid = list(cuidados or [])
    if a["n"] < 200 or b["n"] < 200:
        cuid.append("amostra pequena num dos lados (menos de 200)")
    if abs(z) < 2:
        cuid.append("diferença dentro do acaso (|z| < 2)")
    return _fato(id_, receita, "contraste", titulo, texto, {"sim": a, "nao": b, "diferenca_pontos": round(100 * dif, 1), "z": round(z, 2)},
                 a["n"] + b["n"], abs(z), fonte, cuid)


def outliers(df: pd.DataFrame, grupo: str, alvo: str, *, receita: str, rotulo: str, fonte: str, min_n: int = 100,
             k: int = 50, quantos: int = 3, cuidados: list[str] | None = None) -> list[dict]:
    """Os grupos mais acima e mais abaixo da taxa geral, com a taxa encolhida para a média (k pseudo-observações)."""
    geral = float(df[alvo].mean())
    g = df.groupby(grupo)[alvo].agg(["sum", "count"])
    g = g[g["count"] >= min_n]
    if len(g) < 5:
        return []
    g["taxa"] = g["sum"] / g["count"]
    g["encolhida"] = (g["sum"] + k * geral) / (g["count"] + k)
    g["z"] = (g["taxa"] - geral) / np.sqrt(geral * (1 - geral) / g["count"])
    fatos = []
    for lado, sub in (("acima", g.sort_values("encolhida", ascending=False).head(quantos)),
                      ("abaixo", g.sort_values("encolhida").head(quantos))):
        itens = [{"grupo": str(i), "taxa": round(float(r["taxa"]), 4), "n": int(r["count"]), "z": round(float(r["z"]), 2)} for i, r in sub.iterrows()]
        partes = "; ".join(f"{x['grupo']} {_pct(x['taxa'])} (n={_fmt(x['n'], 0)})" for x in itens)
        texto = f"{rotulo}, os mais {lado} da média geral de {_pct(geral)} (mínimo {min_n} jogos): {partes}."
        cuid = list(cuidados or []) + ["ranking ordenado pela taxa encolhida para a média; z contra a média geral"]
        fatos.append(_fato(f"{receita}.{grupo}.{lado}", receita, "outlier", f"{rotulo}: os mais {lado}", texto,
                           {"geral": round(geral, 4), "itens": itens, "min_n": min_n, "grupos": int(len(g))},
                           int(sub["count"].sum()), max(abs(x["z"]) for x in itens), fonte, cuid))
    return fatos


def assimetria(s: pd.Series, *, id_: str, receita: str, titulo: str, unidade: str, fonte: str, cuidados: list[str] | None = None) -> dict | None:
    """Média contra mediana, p10/p90 e quanto os 10% de cima concentram: distribuições tortas rendem número de abertura."""
    s = s.dropna().astype(float)
    if len(s) < 50:
        return None
    media, mediana = float(s.mean()), float(s.median())
    p10, p90 = float(s.quantile(0.1)), float(s.quantile(0.9))
    assim = float(s.skew())
    pos = s[s > 0]
    topo = float(pos.nlargest(max(1, len(pos) // 10)).sum() / pos.sum()) if pos.sum() > 0 else None
    texto = (f"{titulo}: média {_fmt(media)} {unidade}, mediana {_fmt(mediana)}, p10 {_fmt(p10)}, p90 {_fmt(p90)}"
             + (f"; os 10% de cima somam {_pct(topo)} do total" if topo is not None else "") + f" (n={_fmt(len(s), 0)}).")
    return _fato(id_, receita, "distribuicao", titulo, texto,
                 {"media": round(media, 2), "mediana": round(mediana, 2), "p10": round(p10, 2), "p90": round(p90, 2),
                  "assimetria": round(assim, 2), "topo10": round(topo, 4) if topo is not None else None},
                 len(s), abs(assim), fonte, cuidados)


# ---------------------------------------------------------------- receita: objetivos (causa ou consequência)

def _time(pid: int) -> int:
    return 100 if pid <= 5 else 200


def _eventos_da_partida(m: dict, t: dict) -> tuple[list[dict], list[dict]] | None:
    info = m["info"]
    frames = t["info"]["frames"]
    vencedor = next((x["teamId"] for x in info["teams"] if x["win"]), None)
    if vencedor is None or info.get("gameDuration", 0) < 15 * 60 or len(frames) < 6:
        return None
    dif = []  # ouro do azul menos o do vermelho, minuto a minuto
    for f in frames:
        g = {100: 0, 200: 0}
        for k, p in f["participantFrames"].items():
            g[_time(int(k))] += p["totalGold"]
        dif.append(g[100] - g[200])
    base = {"match_id": m["metadata"]["matchId"], "fila": info.get("queueId"),
            "patch": ".".join(info.get("gameVersion", "").split(".")[:2]), "duracao": info["gameDuration"] / 60}
    minutos = [{**base, "minuto": i, "dif_azul": int(d), "azul_venceu": vencedor == 100} for i, d in enumerate(dif) if i >= 1]
    ordem: dict[str, int] = {}
    linhas = []

    def registrar(objetivo: str, ts: int, time: int, extra: str | None = None):
        ordem[objetivo] = ordem.get(objetivo, 0) + 1
        i = min(int(ts // 60_000), len(dif) - 1)  # o frame do minuto cheio, antes do evento
        sinal = 1 if time == 100 else -1
        linhas.append({**base, "objetivo": objetivo, "ordem": ordem[objetivo], "minuto": ts / 60_000, "time": time,
                       "ouro_antes": int(sinal * dif[i]), "venceu": vencedor == time, "subtipo": extra})

    primeiro_abate = False
    for f in frames:
        for e in f["events"]:
            tipo, ts = e["type"], e.get("timestamp", 0)
            if tipo == "ELITE_MONSTER_KILL" and e.get("killerTeamId") in (100, 200):
                mt = e.get("monsterType")
                if mt == "DRAGON":
                    sub = e.get("monsterSubType") or "?"
                    registrar("DRAGAO_ANCIAO" if sub == "ELDER_DRAGON" else "DRAGAO", ts, e["killerTeamId"], sub)
                elif mt in ("HORDE", "RIFTHERALD", "BARON_NASHOR", "ATAKHAN"):
                    registrar(mt, ts, e["killerTeamId"])
            elif tipo == "DRAGON_SOUL_GIVEN" and e.get("teamId") in (100, 200):
                registrar("ALMA", ts, e["teamId"], e.get("name"))
            elif tipo == "BUILDING_KILL" and e.get("buildingType") == "TOWER_BUILDING" and e.get("teamId") in (100, 200):
                registrar("TORRE", ts, 300 - e["teamId"])
            elif tipo == "CHAMPION_KILL" and not primeiro_abate and e.get("killerId"):
                primeiro_abate = True
                registrar("PRIMEIRO_ABATE", ts, _time(e["killerId"]))
    return linhas, minutos


def extrair_objetivos() -> None:
    """Uma linha por objetivo tomado e outra por minuto de cada partida, do lol.sqlite já baixado (sem API)."""
    con = sqlite3.connect(DB_PATH)
    linhas, minutos = [], []
    q = "select m.data, t.data from matches m join timelines t using (match_id)"
    for i, (mb, tb) in enumerate(con.execute(q)):
        r = _eventos_da_partida(json.loads(zlib.decompress(mb)), json.loads(zlib.decompress(tb)))
        if r:
            linhas.extend(r[0])
            minutos.extend(r[1])
        if i % 2000 == 0:
            print(i, file=sys.stderr)
    pd.DataFrame(linhas).to_parquet(OBJETIVOS)
    pd.DataFrame(minutos).to_parquet(OURO_MINUTO)
    print(f"{len(linhas)} objetivos em {OBJETIVOS}; {len(minutos)} minutos em {OURO_MINUTO}")


def _faixa_ouro(d: pd.Series) -> pd.Series:
    return (d.clip(-8000, 8000) / 500).round().astype(int)


def _linha_de_base(om: pd.DataFrame) -> pd.Series:
    """P(vitória) de um time por minuto e faixa de 500 de ouro, das duas cores (a partida conta dos dois lados)."""
    a = pd.DataFrame({"minuto": om["minuto"], "faixa": _faixa_ouro(om["dif_azul"]), "venceu": om["azul_venceu"]})
    v = pd.DataFrame({"minuto": om["minuto"], "faixa": _faixa_ouro(-om["dif_azul"]), "venceu": ~om["azul_venceu"]})
    t = pd.concat([a, v])
    t["minuto"] = t["minuto"].clip(upper=40)
    return t.groupby(["minuto", "faixa"])["venceu"].mean()


NOMES_OBJ = {"DRAGAO": "dragão", "HORDE": "Vastilarvas", "RIFTHERALD": "Arauto", "BARON_NASHOR": "Barão", "ATAKHAN": "Atakhan",
             "TORRE": "torre", "PRIMEIRO_ABATE": "abate", "ALMA": "alma", "DRAGAO_ANCIAO": "Dragão Ancião"}


def _rotulo_obj(obj: str, ordem: int | None) -> str:
    nome = NOMES_OBJ.get(obj, obj)
    if obj in ("ALMA", "PRIMEIRO_ABATE"):
        return "a alma do dragão" if obj == "ALMA" else "o primeiro abate (first blood)"
    if obj == "HORDE":
        return "a primeira Vastilarva" if ordem == 1 else f"a {ordem}ª Vastilarva"
    return f"o {ordem}º {nome}" if obj in ("DRAGAO", "BARON_NASHOR", "RIFTHERALD", "ATAKHAN", "DRAGAO_ANCIAO") else f"a {ordem}ª {nome}"


def receita_objetivos(consulta: str) -> list[dict]:
    if not OBJETIVOS.exists():
        return [_falta("objetivos", "data/angulos_objetivos.parquet não existe: rode `wsl.sh -m lolflex.angulos objetivos` (lê o lol.sqlite, sem API).")]
    ob = pd.read_parquet(OBJETIVOS)
    om = pd.read_parquet(OURO_MINUTO)
    base = _linha_de_base(om)
    ob["faixa"] = _faixa_ouro(ob["ouro_antes"])
    ob["min_int"] = ob["minuto"].astype(int).clip(lower=1, upper=40)
    ob["esperado"] = [base.get((m, f), np.nan) for m, f in zip(ob["min_int"], ob["faixa"])]
    partidas = ob["match_id"].nunique()
    patches = sorted(ob["patch"].dropna().unique(), key=lambda p: [int(x) for x in p.split(".") if x.isdigit()])
    janela = f"{partidas} partidas Master+ BR de 15 min ou mais, solo e flex, patches {patches[0]} a {patches[-1]}"
    fonte_base = "data/angulos_objetivos.parquet + data/angulos_ouro_minuto.parquet (lolflex.angulos objetivos)"
    cuid_base = [janela, "associação: o time pode pegar o objetivo porque já estava melhor de outro jeito (draft, nível, visão)",
                 "o ouro é medido no minuto cheio antes do objetivo; o ouro do próprio objetivo não entra"]
    fatos: list[dict] = [_fato("objetivos.amostra", "objetivos", "amostra", "A amostra", f"A amostra: {janela}.",
                               {"partidas": int(partidas), "patch_min": patches[0], "patch_max": patches[-1]}, partidas, 0, fonte_base)]
    resumo = []
    alvos = [("DRAGAO", 1), ("DRAGAO", 2), ("DRAGAO", 3), ("DRAGAO", 4), ("HORDE", 1), ("RIFTHERALD", 1), ("TORRE", 1),
             ("PRIMEIRO_ABATE", 1), ("BARON_NASHOR", 1), ("ATAKHAN", 1), ("ALMA", 1), ("DRAGAO_ANCIAO", 1)]
    for obj, ordem in alvos:
        s = ob[(ob["objetivo"] == obj) & (ob["ordem"] == ordem)]
        if len(s) < 100:
            continue
        rot = _rotulo_obj(obj, ordem)
        chave = f"objetivos.{obj.lower()}{ordem}"
        bruto = taxa(s["venceu"])
        igual = taxa(s.loc[s["ouro_antes"].abs() < EMPATE, "venceu"])
        e = s.dropna(subset=["esperado"])
        esperado = float(e["esperado"].mean())
        acima = float(e["venceu"].mean() - esperado)
        se = float(np.sqrt((e["esperado"] * (1 - e["esperado"])).sum()) / len(e))
        mediana_ouro = float(s["ouro_antes"].median())
        frac_igual = float((s["ouro_antes"].abs() < EMPATE).mean())
        frac_frente = float((s["ouro_antes"] >= 1000).mean())
        minuto_med = float(s["minuto"].median())
        consequencia = (esperado - 0.5) / (bruto["p"] - 0.5) if bruto["p"] and abs(bruto["p"] - 0.5) > 0.01 else None
        fonte = f"{fonte_base}: objetivo={obj}, ordem={ordem}"
        fatos.append(_fato(f"{chave}.bruto", "objetivos", "contraste", f"Quem pega {rot} vence",
                           f"Quem pega {rot} vence {_pct(bruto['p'])} das partidas (n={_fmt(bruto['n'], 0)}; IC95 {_pct(bruto['lo'])} a {_pct(bruto['hi'])}). "
                           f"Minuto mediano: {_fmt(minuto_med)}.",
                           {**bruto, "minuto_mediano": round(minuto_med, 1)}, bruto["n"], abs(bruto["p"] - 0.5) * 20, fonte, cuid_base))
        fatos.append(_fato(f"{chave}.ouro_antes", "objetivos", "distribuicao", f"O ouro de quem pega {rot}, na hora",
                           f"Na hora de pegar {rot}, o time estava em mediana {_fmt(mediana_ouro, 0)} de ouro {'à frente' if mediana_ouro >= 0 else 'atrás'}; "
                           f"{_pct(frac_igual)} das vezes com o ouro empatado (diferença menor que {EMPATE}) e {_pct(frac_frente)} com 1.000 ou mais à frente.",
                           {"mediana": round(mediana_ouro), "empatado": round(frac_igual, 4), "frente_1000": round(frac_frente, 4)},
                           len(s), abs(mediana_ouro) / 500, fonte, cuid_base))
        if igual["n"] >= 100:
            fatos.append(_fato(f"{chave}.ouro_igual", "objetivos", "efeito", f"{rot.capitalize()} com o ouro empatado",
                               f"Com o ouro empatado na hora (diferença menor que {EMPATE}), quem pega {rot} vence {_pct(igual['p'])} "
                               f"(n={_fmt(igual['n'], 0)}; IC95 {_pct(igual['lo'])} a {_pct(igual['hi'])}), contra {_pct(bruto['p'])} sem controlar o ouro.",
                               {"igual": igual, "bruto": bruto["p"]}, igual["n"], abs(igual["p"] - 0.5) / max((igual["hi"] - igual["lo"]) / 3.92, 1e-6), fonte,
                               cuid_base + (["amostra pequena com ouro empatado"] if igual["n"] < 500 else [])))
        fatos.append(_fato(f"{chave}.acima_do_esperado", "objetivos", "efeito", f"{rot.capitalize()} acima do esperado pelo ouro",
                           f"Quem pega {rot} vence {_fmt(100 * acima)} pontos acima do esperado para um time com o mesmo ouro no mesmo minuto "
                           f"({_pct(esperado)} esperado, {_pct(e['venceu'].mean())} real, n={_fmt(len(e), 0)})."
                           + (f" O ouro de antes explica uns {_pct(min(max(consequencia, 0), 1), 0)} da vantagem bruta." if consequencia is not None else ""),
                           {"acima_pontos": round(100 * acima, 1), "esperado": round(esperado, 4), "real": round(float(e["venceu"].mean()), 4),
                            "erro_padrao_pontos": round(100 * se, 1), "parte_do_ouro": round(consequencia, 3) if consequencia is not None else None},
                           len(e), abs(acima) / se if se else 0, fonte,
                           cuid_base + ["linha de base: todas as partidas, por minuto e faixa de 500 de ouro, dos dois lados"]))
        resumo.append({"objetivo": rot, "acima_pontos": round(100 * acima, 1), "bruto": bruto["p"], "n": len(e)})
    if resumo:
        resumo.sort(key=lambda r: -r["acima_pontos"])
        partes = "; ".join(f"{r['objetivo']} +{_fmt(r['acima_pontos'])}" for r in resumo)
        fatos.append(_fato("objetivos.ranking", "objetivos", "contraste", "Qual objetivo vale mais, com o mesmo ouro",
                           f"Pontos de vitória acima do esperado pelo ouro no mesmo minuto: {partes}.", {"itens": resumo},
                           sum(r["n"] for r in resumo), 5, fonte_base, cuid_base))
    # Tipo do primeiro dragão, com o ouro empatado: qual elemento muda mais o jogo.
    d1 = ob[(ob["objetivo"] == "DRAGAO") & (ob["ordem"] == 1)].copy()
    d1["elemento"] = d1["subtipo"].str.replace("_DRAGON", "").str.title()
    fatos += outliers(d1, "elemento", "venceu", receita="objetivos", rotulo="Vitória de quem pega o 1º dragão, por elemento",
                      fonte=f"{fonte_base}: objetivo=DRAGAO, ordem=1", min_n=200, k=100, quantos=2, cuidados=cuid_base)
    # Dragões no fim da partida (consequência pura: quem ganha acumula).
    tot = ob[ob["objetivo"] == "DRAGAO"].groupby(["match_id", "time"]).size().rename("dragoes").reset_index()
    if len(tot):
        fatos.append(assimetria(tot["dragoes"], id_="objetivos.dragoes_por_time", receita="objetivos", titulo="Dragões por time que pegou ao menos um",
                                unidade="dragões", fonte=fonte_base, cuidados=cuid_base))
    return [f for f in fatos if f]


# ---------------------------------------------------------------- receita: viradas

def receita_viradas(consulta: str) -> list[dict]:
    if not VIRADAS.exists():
        return [_falta("viradas", "data/viradas.parquet não existe: rode `wsl.sh -m lolflex.viradas extrair`.")]
    d = pd.read_parquet(VIRADAS)
    d = d[d["ouro15"] >= 1000].copy()
    fonte = "data/viradas.parquet (lolflex.viradas extrair): partidas de 20 min ou mais, time atrás 1.000+ de ouro aos 15"
    cuid = [f"{len(d)} partidas Master+ BR, solo e flex", "fatores medidos até o minuto 15, antes da virada"]
    fatos = []
    d["faixa"] = pd.cut(d["ouro15"], [1000, 3000, 5000, 8000, 99999], right=False, labels=["1–3 mil", "3–5 mil", "5–8 mil", "8 mil+"])
    itens = []
    for f, s in d.groupby("faixa", observed=True):
        t = taxa(s["atras_venceu"])
        itens.append({"faixa": str(f), **t})
    fatos.append(_fato("viradas.faixas", "viradas", "distribuicao", "Quanto vira, por tamanho do buraco aos 15",
                       "Time atrás aos 15 que vence: " + "; ".join(f"{x['faixa']} {_pct(x['p'])} (n={_fmt(x['n'], 0)})" for x in itens) + ".",
                       {"itens": itens}, len(d), 5, fonte, cuid))
    m = d[(d["ouro15"] >= 2000) & (d["ouro15"] < 6000)]
    cm = cuid + [f"recorte: atrás entre 2 e 6 mil aos 15 (n={len(m)})"]
    condicoes = {
        "dragões do time de trás >= rival": m["dragon_atras"] >= m["dragon_frente"],
        "rival com 2+ dragões aos 15": m["dragon_frente"] >= 2,
        "4+ Vastilarvas do time de trás": m["horde_atras"] >= 4,
        "nenhuma torre perdida aos 15": m["torres_frente"] == 0,
        "2+ torres perdidas aos 15": m["torres_frente"] >= 2,
        "time de trás no lado azul": m["atras"] == 100,
        "rival com alguém em sequência de 3+ abates": m["sequencias_frente"] >= 1,
        "ADC do time de trás sem desvantagem": m["dif_bottom"] >= 0,
        "mid do time de trás sem desvantagem": m["dif_middle"] >= 0,
        "jungler do time de trás sem desvantagem": m["dif_jungle"] >= 0,
        "top do time de trás sem desvantagem": m["dif_top"] >= 0,
        "mais wards que o rival": m["wards_atras"] > m["wards_frente"],
    }
    for nome, mask in condicoes.items():
        f = contraste(m, mask, "atras_venceu", id_=f"viradas.{_sem_acento(nome).replace(' ', '_')[:40]}", receita="viradas",
                      titulo=f"Virada com {nome}", sim="com", nao="sem", fonte=fonte, cuidados=cm)
        if f:
            fatos.append(f)
    v = d[d["atras_venceu"]]
    if len(v):
        dist = v["lance"].value_counts(normalize=True).round(3).to_dict()
        fatos.append(_fato("viradas.lance", "viradas", "distribuicao", "O lance que inverte o ouro",
                           "Nos 2 minutos antes de o ouro virar de vez: " + "; ".join(f"{k} {_pct(p)}" for k, p in dist.items()) + f" (n={_fmt(len(v), 0)} viradas).",
                           {"dist": dist}, len(v), 3, fonte, cuid))
    return fatos


# ---------------------------------------------------------------- receita: campeões

def receita_campeoes(consulta: str) -> list[dict]:
    if not FEATURES.exists():
        return [_falta("campeoes", "data/features.parquet não existe: rode `python -m lolflex features`.")]
    f = pd.read_parquet(FEATURES, columns=["match_id", "queue_id", "role", "champion", "win", "duration_min", "deaths", "kills"])
    fatos = []
    for fila, nome in ((420, "solo"), (440, "flex")):
        s = f[f["queue_id"] == fila]
        if not len(s):
            continue
        fonte = f"data/features.parquet (lolflex features): queue_id={fila}"
        cuid = [f"{_fmt(s['match_id'].nunique(), 0)} partidas Master+ BR na {nome}", "taxa de vitória de quem joga o campeão, sem controlar o jogador"]
        fatos += outliers(s, "champion", "win", receita=f"campeoes_{nome}", rotulo=f"Vitória por campeão na {nome}", fonte=fonte, min_n=150, cuidados=cuid)
        pres = s["champion"].value_counts()
        topo = float(pres.head(10).sum() / pres.sum())
        fatos.append(_fato(f"campeoes_{nome}.concentracao", f"campeoes_{nome}", "distribuicao", f"Concentração das escolhas na {nome}",
                           f"Na {nome}, os 10 campeões mais jogados somam {_pct(topo)} das escolhas, entre {len(pres)} campeões; "
                           f"o mais jogado é {pres.index[0]} ({_pct(pres.iloc[0] / pres.sum())}).",
                           {"topo10": round(topo, 4), "campeoes": int(len(pres)), "mais_jogado": pres.index[0]}, int(pres.sum()), 2, fonte, cuid))
        dur = s.drop_duplicates("match_id")["duration_min"]
        a = assimetria(dur, id_=f"campeoes_{nome}.duracao", receita=f"campeoes_{nome}", titulo=f"Duração das partidas na {nome}",
                       unidade="min", fonte=fonte, cuidados=cuid)
        if a:
            fatos.append(a)
    return fatos


# ---------------------------------------------------------------- receita: relatórios

_PALAVRAS_VAZIAS = set("a o e de da do das dos que em um uma no na nos nas para pra por com como mais se ou os as ao the of and is to video videos longo short dados data lol ate mas ver desde teve pode quase duas entao porque sai comparar quanto bem tem sao foi ser esta isso".split())


def _palavras(t: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", _sem_acento(t)) if len(w) > 2 and w not in _PALAVRAS_VAZIAS}


def receita_relatorios(consulta: str, maximo: int = 3) -> list[dict]:
    """Tabelas e linhas com número dos relatórios que mais casam com a consulta (pelo vocabulário)."""
    q = _palavras(consulta)
    if not q or not REPORTS_DIR.exists():
        return []
    docs = [(p, p.read_text(encoding="utf-8", errors="ignore")) for p in sorted(REPORTS_DIR.glob("*.md"))]
    vocab = [(_palavras(t[:6000]), _palavras(p.stem.replace("_", " "))) for p, t in docs]
    # Peso pela raridade: palavra que aparece em quase todo relatório ("ouro", "time", "dados") não escolhe nenhum.
    df = {w: sum(w in v for v, _ in vocab) for w in q}
    peso = {w: np.log((len(docs) + 1) / (n + 0.5)) for w, n in df.items() if n and n <= len(docs) / 3}
    notas = []
    for (p, t), (v, nome) in zip(docs, vocab):
        notas.append((sum(peso.get(w, 0) for w in q & v) + 2 * sum(peso.get(w, 0) for w in q & nome), p, t))
    corte = max(17, 0.35 * max((x[0] for x in notas), default=0))
    notas = [x for x in sorted(notas, key=lambda x: -x[0]) if x[0] >= corte][:maximo]
    fatos = []
    for nota, p, t in notas:
        linhas = t.splitlines()
        titulo = next((l.lstrip("# ").strip() for l in linhas if l.startswith("# ")), p.stem)
        secao, tabela, ini = titulo, [], 0
        blocos = []
        for i, l in enumerate(linhas + [""]):
            if l.startswith("#"):
                secao = l.lstrip("# ").strip()
            if l.startswith("|"):
                if not tabela:
                    ini = i
                tabela.append(l)
                continue
            if tabela:
                blocos.append((secao, ini + 1, "\n".join(tabela[:14]) + ("\n| ... |" if len(tabela) > 14 else "")))
                tabela = []
            if re.search(r"\d", l) and len(l) > 40 and not l.startswith(("Gerado", "```")):
                blocos.append((secao, i + 1, l.strip()))
        for secao, n_linha, texto in blocos[: MAX_FATOS_RELATORIO // maximo]:
            fatos.append(_fato(f"relatorio.{p.stem}.{n_linha}", "relatorios", "relatorio", f"{titulo} · {secao}", texto, {}, 0, min(nota / 10, 3),
                               f"lol-data/reports/{p.name}:{n_linha}", ["número de relatório já publicado; confira o recorte na seção"]))
    return fatos


# ---------------------------------------------------------------- catálogo e escolha das receitas

RECEITAS = {
    "objetivos": {"funcao": receita_objetivos, "pergunta": "Pegar o objetivo faz ganhar, ou quem já ganha pega o objetivo? (solo/flex Master+ BR)",
                  "palavras": "dragao dragoes dragon arauto herald vastilarva vastilarvas grubs barao baron atakhan alma soul torre torres first blood primeiro abate objetivo objetivos causa consequencia correlacao"},
    "viradas": {"funcao": receita_viradas, "pergunta": "O que faz um time atrás no ouro aos 15 virar? (solo/flex Master+ BR)",
                "palavras": "virada viradas virar vira atras late escala escalar comeback ff render surrender ouro"},
    "campeoes": {"funcao": receita_campeoes, "pergunta": "Que campeões ganham mais ou menos, e quão concentradas são as escolhas? (solo/flex Master+ BR)",
                 "palavras": "campeao campeoes champion winrate vitoria pick main mono pool solo flex queue ranqueada elo"},
}


def _falta(receita: str, motivo: str) -> dict:
    return _fato(f"{receita}.falta", receita, "falta", "Dado não preparado", motivo, {}, 0, 0, "lol-data", [])


def escolher_receitas(consulta: str) -> list[str]:
    """As receitas com 2+ palavras-chave na consulta; com menos, só a que mais casa (se casar alguma)."""
    q = _palavras(consulta)
    acertos = {nome: len(q & set(r["palavras"].split())) for nome, r in RECEITAS.items()}
    fortes = [n for n, k in acertos.items() if k >= 2]
    if fortes:
        return fortes
    melhor = max(acertos, key=acertos.get)
    return [melhor] if acertos[melhor] else []


def _resumo_arquivo(p: Path) -> dict | None:
    if not p.exists():
        return None
    item = {"arquivo": f"data/{p.name}" if p.parent == DATA_DIR else str(p), "mb": round(p.stat().st_size / 1e6, 1)}
    if p.suffix == ".parquet":
        import pyarrow.parquet as pq
        md = pq.ParquetFile(p).metadata
        item.update({"linhas": md.num_rows, "colunas": [md.schema.column(i).name for i in range(md.num_columns)][:60]})
    return item


DESCRICOES = {
    "lol.sqlite": "partidas e timelines brutas (JSON da Riot) de Master+ BR, solo e flex; elo dos jogadores",
    "features.parquet": "uma linha por jogador e partida: KDA, ouro, dano, visão, diferenças aos 10 e 15 (solo e flex)",
    "match_scores.parquet": "features + nota de desempenho por partida",
    "player_scores.parquet": "nota média de cada jogador por fila",
    "viradas.parquet": "uma linha por partida de 20+ min: ouro aos 15, objetivos e estruturas até o 15, quem virou e o lance",
    "viradas_campeoes.parquet": "jogadores das partidas de viradas.parquet: rota, campeão, ouro aos 15",
    "angulos_objetivos.parquet": "cada objetivo tomado (dragão, Vastilarvas, Arauto, Barão, torre, 1º abate, alma) com minuto e ouro antes",
    "angulos_ouro_minuto.parquet": "diferença de ouro minuto a minuto de cada partida e quem venceu",
    "pro_players.parquet": "cenário pro (Oracle's Elixir) filtrado: CBLOL e LCK, uma linha por jogador e partida",
    "patches.parquet": "taxa de vitória e presença por campeão e patch na solo, cruzada com o pro",
    "elos_linhas.parquet": "partidas por faixa de elo (abaixo de Master)",
}


def catalogo() -> dict:
    arquivos = []
    for nome, desc in DESCRICOES.items():
        r = _resumo_arquivo(DATA_DIR / nome)
        if r:
            arquivos.append({**r, "descricao": desc})
    oe = sorted((DATA_DIR / "oe").glob("*.csv"))
    if oe:
        arquivos.append({"arquivo": "data/oe/<ano>.csv", "anos": [p.stem for p in oe], "descricao": "Oracle's Elixir: todas as ligas pro, por jogador e time, com diferenças aos 10/15 min"})
    relatorios = []
    for p in sorted(REPORTS_DIR.glob("*.md")):
        t = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        relatorios.append({"arquivo": f"reports/{p.name}", "titulo": next((l.lstrip("# ").strip() for l in t if l.startswith("# ")), p.stem)})
    return {"arquivos": arquivos, "relatorios": relatorios,
            "receitas": {k: {"pergunta": v["pergunta"], "palavras": v["palavras"]} for k, v in RECEITAS.items()},
            "nao_tem": ["dados de API além do já baixado (nada é coletado aqui)", "elos abaixo de Master nas timelines",
                        "partidas pro com timeline minuto a minuto fora do gol.gg do CBLOL"]}


def fatos(consulta: str, temas: list[str] | None) -> dict:
    rel = receita_relatorios(consulta)
    if not temas:
        temas = escolher_receitas(consulta)
        # Uma palavra só (ex.: "causa") não basta para rodar uma receita quando os relatórios já casaram com a ideia.
        fracas = {n for n in temas if len(_palavras(consulta) & set(RECEITAS[n]["palavras"].split())) < 2}
        if rel:
            temas = [n for n in temas if n not in fracas]
    todos: list[dict] = []
    for t in temas:
        if t not in RECEITAS:
            raise SystemExit(f"receita desconhecida: {t}. Há: {', '.join(RECEITAS)}")
        todos += RECEITAS[t]["funcao"](consulta)
    todos += rel
    # Os fatos mais fortes primeiro (|z|, efeito), mas a amostra e as faltas abrem a lista.
    todos.sort(key=lambda f: (f["tipo"] not in ("amostra", "falta"), -f["forca"]))
    return {"consulta": consulta, "receitas": temas + (["relatorios"] if rel else []), "catalogo": catalogo(), "fatos": todos}


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m lolflex.angulos")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("catalogo", help="o que o lol-data tem, em JSON")
    sub.add_parser("objetivos", help="extrai os objetivos de cada partida do lol.sqlite (sem API)")
    p = sub.add_parser("fatos", help="fatos candidatos para um tema ou uma consulta")
    p.add_argument("--tema", action="append", help="receita (repetível): " + ", ".join(RECEITAS))
    p.add_argument("--consulta", default="", help="texto da ideia; escolhe as receitas e os relatórios")
    p.add_argument("--consulta-arquivo", help="o mesmo, lido de um arquivo UTF-8")
    p.add_argument("--saida", required=True, help="nome do arquivo em LOLFLEX_EXPORT/angulos/ (sem .json)")
    a = ap.parse_args()
    if a.cmd == "catalogo":
        print(json.dumps(catalogo(), ensure_ascii=False, indent=1))
    elif a.cmd == "objetivos":
        extrair_objetivos()
    else:
        consulta = Path(a.consulta_arquivo).read_text(encoding="utf-8") if a.consulta_arquivo else a.consulta
        if not re.fullmatch(r"[\w.-]+", a.saida):
            raise SystemExit("--saida: só letras, números, ponto, hífen e sublinhado")
        r = fatos(consulta, a.tema)
        (EXPORT_DIR / "angulos").mkdir(parents=True, exist_ok=True)
        arq = gravar_export(f"angulos/{a.saida}.json", _limpo(r), extra={"receitas": r["receitas"]}, indent=1, allow_nan=False)
        print(f"{len(r['fatos'])} fatos ({', '.join(r['receitas']) or 'nenhuma receita casou'}) em {arq}")


def _limpo(v):
    """Tipos do numpy para os do Python e NaN para null, em todos os níveis (o JSON sai sem NaN)."""
    if isinstance(v, dict):
        return {str(k): _limpo(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_limpo(x) for x in v]
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return None if np.isnan(v) else float(v)
    return v


if __name__ == "__main__":
    main()
