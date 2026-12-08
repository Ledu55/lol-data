"""O 1º dragão faz o time ganhar, ou o time que ganha pega o dragão? Dados do Short "dragao" do Tira a Prova.

Parte de data/angulos_objetivos.parquet e data/angulos_ouro_minuto.parquet (`wsl.sh -m lolflex.angulos objetivos`, sem
API) e refaz a conta do dossiê de ângulos com mais controles:

- linha de base: P(vitória) de um time no mesmo minuto, na mesma faixa de 500 de ouro e, nos controles extras, na mesma
  faixa de diferença de elo médio entre os times e com (ou sem) o first blood. "Acima do esperado" é a vitória real de
  quem pega o 1º dragão menos a média dessa linha de base nas mesmas condições;
- intervalo de 95% por bootstrap sobre as partidas;
- solo e flex separados; o mesmo teste no first blood (o "placebo" que mostra o limite do controle);
- a trajetória do ouro nos 5 minutos depois do dragão, contra times com o mesmo ouro no mesmo minuto.

O elo é o atual de cada jogador na fila da partida (tabela ranks do lol.sqlite), não o da hora do jogo: Mestre, Grão-Mestre
e Desafiante viram uma escala só pelos PDL; abaixo de Mestre, 100 por divisão. O time só tem elo com 3 ou mais jogadores
conhecidos.

    wsl.sh -m lolflex.dragao          # grava LOLFLEX_EXPORT/dragao.json
"""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd

from .angulos import EMPATE, OBJETIVOS, OURO_MINUTO, _faixa_ouro, taxa
from .config import DATA_DIR, DB_PATH, FLEX, SOLO
from .procedencia import gravar_export

FEATURES = DATA_DIR / "features.parquet"
TIERS = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND"]
DIVS = {"IV": 0, "III": 1, "II": 2, "I": 3}
FILAS = {420: SOLO, 440: FLEX}
REAMOSTRAS = 1000
SEMENTE = 42
MIN_MAX = 40


def _elo(tier: str, divisao: str | None, lp: int) -> float:
    if tier in ("MASTER", "GRANDMASTER", "CHALLENGER"):
        return 2800 + lp
    return TIERS.index(tier) * 400 + DIVS.get(divisao or "IV", 0) * 100 + lp


def elo_dos_times() -> pd.DataFrame:
    """Diferença de elo médio (azul menos vermelho) por partida, com quantos jogadores tinham elo em cada lado."""
    con = sqlite3.connect(DB_PATH)
    r = pd.read_sql("select puuid, queue, tier, division, lp from ranks", con)
    r = r[r["tier"].isin(TIERS + ["MASTER", "GRANDMASTER", "CHALLENGER"])]
    r["elo"] = [_elo(t, d, lp or 0) for t, d, lp in zip(r["tier"], r["division"], r["lp"])]
    f = pd.read_parquet(FEATURES, columns=["match_id", "queue_id", "puuid", "team_id"])
    f["queue"] = f["queue_id"].map(FILAS)
    j = f.merge(r[["puuid", "queue", "elo"]], on=["puuid", "queue"], how="left")
    g = j.groupby(["match_id", "team_id"])["elo"].agg(["mean", "count"]).unstack("team_id")
    out = pd.DataFrame({"elo_azul": g[("mean", 100)], "elo_verm": g[("mean", 200)],
                        "n_azul": g[("count", 100)], "n_verm": g[("count", 200)]})
    ok = (out["n_azul"] >= 3) & (out["n_verm"] >= 3)
    out["dif_elo_azul"] = np.where(ok, out["elo_azul"] - out["elo_verm"], np.nan)
    out["elo_medio"] = np.where(ok, (out["elo_azul"] + out["elo_verm"]) / 2, np.nan)
    return out.reset_index()


def _faixa_elo(d: pd.Series, cortes: np.ndarray) -> pd.Series:
    """Quintis da diferença de elo; sem elo, faixa -1 (uma célula própria)."""
    fx = pd.Series(np.searchsorted(cortes, d.fillna(0).to_numpy()), index=d.index)
    return fx.where(d.notna(), -1).astype(int)


def montar() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    ob = pd.read_parquet(OBJETIVOS)
    om = pd.read_parquet(OURO_MINUTO)
    el = elo_dos_times()
    fb = ob[ob["objetivo"] == "PRIMEIRO_ABATE"][["match_id", "time"]].rename(columns={"time": "time_fb"})
    por_partida = (om[["match_id", "fila"]].drop_duplicates("match_id")
                   .merge(el[["match_id", "dif_elo_azul", "elo_medio"]], on="match_id", how="left")
                   .merge(fb, on="match_id", how="left"))
    cortes = np.quantile(por_partida["dif_elo_azul"].dropna(), [0.2, 0.4, 0.6, 0.8])
    om = om.merge(por_partida[["match_id", "dif_elo_azul", "elo_medio", "time_fb"]], on="match_id", how="left")
    # Os dois lados de cada minuto: uma linha por time.
    lados = []
    for time, sinal in ((100, 1), (200, -1)):
        lados.append(pd.DataFrame({
            "match_id": om["match_id"], "fila": om["fila"], "minuto": om["minuto"].clip(upper=MIN_MAX), "time": time,
            "ouro": sinal * om["dif_azul"], "elo": sinal * om["dif_elo_azul"], "elo_medio": om["elo_medio"], "fb": om["time_fb"] == time,
            "venceu": om["azul_venceu"] if time == 100 else ~om["azul_venceu"]}))
    base = pd.concat(lados, ignore_index=True)
    base["faixa"] = _faixa_ouro(base["ouro"])
    base["faixa_elo"] = _faixa_elo(base["elo"], cortes)
    ob = ob.merge(por_partida[["match_id", "dif_elo_azul", "elo_medio", "time_fb"]], on="match_id", how="left")
    ob["elo"] = np.where(ob["time"] == 100, ob["dif_elo_azul"], -ob["dif_elo_azul"])
    ob["fb"] = ob["time_fb"] == ob["time"]
    ob["faixa"] = _faixa_ouro(ob["ouro_antes"])
    ob["faixa_elo"] = _faixa_elo(ob["elo"], cortes)
    ob["min_int"] = ob["minuto"].astype(int).clip(lower=1, upper=MIN_MAX)
    info = {"cortes_elo": [round(float(c)) for c in cortes],
            "partidas_com_elo": round(float(por_partida["dif_elo_azul"].notna().mean()), 4),
            "partidas": int(por_partida["match_id"].nunique())}
    return ob, base, info


CONTROLES = {
    "ouro": ["faixa"],
    "ouro_elo": ["faixa", "faixa_elo"],
    "ouro_elo_fb": ["faixa", "faixa_elo", "fb"],
}


def _esperado(s: pd.DataFrame, base: pd.DataFrame, chaves: list[str]) -> pd.Series:
    tab = base.groupby(["minuto", *chaves])["venceu"].agg(["mean", "count"])
    tab = tab[tab["count"] >= 30]["mean"]
    idx = pd.MultiIndex.from_frame(s[["min_int", *chaves]].rename(columns={"min_int": "minuto"}))
    return pd.Series(tab.reindex(idx).to_numpy(), index=s.index)


def _acima(s: pd.DataFrame, base: pd.DataFrame, chaves: list[str], rng: np.random.Generator) -> dict:
    e = s.assign(esperado=_esperado(s, base, chaves)).dropna(subset=["esperado"])
    dif = (e["venceu"].astype(float) - e["esperado"]).to_numpy()
    # Bootstrap por partida (cada partida tem um só 1º dragão: as linhas já são partidas).
    boots = np.array([dif[rng.integers(0, len(dif), len(dif))].mean() for _ in range(REAMOSTRAS)])
    real, esp = float(e["venceu"].mean()), float(e["esperado"].mean())
    return {"n": int(len(e)), "cobertura": round(len(e) / len(s), 4), "real": round(real, 4), "esperado": round(esp, 4),
            "acima_pontos": round(100 * (real - esp), 1),
            "ic95_pontos": [round(100 * float(np.quantile(boots, 0.025)), 1), round(100 * float(np.quantile(boots, 0.975)), 1)],
            "parte_explicada": round((esp - 0.5) / (real - 0.5), 3) if abs(real - 0.5) > 0.01 else None}


def _efeitos(s: pd.DataFrame, base: pd.DataFrame, rng) -> dict:
    return {nome: _acima(s, base, chaves, rng) for nome, chaves in CONTROLES.items()}


def trajetoria(s: pd.DataFrame, base: pd.DataFrame, depois: int = 5) -> dict:
    """Ouro do time que pegou o dragão do minuto do dragão até `depois` minutos, contra quem tinha o mesmo ouro no mesmo minuto."""
    b = base[["match_id", "time", "minuto", "ouro", "faixa"]]
    ini = s[["match_id", "time", "min_int", "faixa", "ouro_antes"]].rename(columns={"min_int": "minuto"})
    fim = b.rename(columns={"ouro": "ouro_fim"})[["match_id", "time", "minuto", "ouro_fim"]]
    t = ini.assign(minuto_fim=ini["minuto"] + depois).merge(
        fim.rename(columns={"minuto": "minuto_fim"}), on=["match_id", "time", "minuto_fim"])
    t["ganho"] = t["ouro_fim"] - t["ouro_antes"]
    # Referência: todos os times no mesmo minuto e faixa de ouro, e o ouro deles `depois` minutos mais tarde.
    r = b.merge(fim.assign(minuto=fim["minuto"] - depois), on=["match_id", "time", "minuto"])
    r["ganho"] = r["ouro_fim"] - r["ouro"]
    ref = r.groupby(["minuto", "faixa"])["ganho"].mean()
    t["ganho_ref"] = ref.reindex(pd.MultiIndex.from_frame(t[["minuto", "faixa"]])).to_numpy()
    t = t.dropna(subset=["ganho_ref"])
    return {"minutos": depois, "n": int(len(t)), "ganho_medio": round(float(t["ganho"].mean())),
            "ganho_referencia": round(float(t["ganho_ref"].mean())),
            "a_mais": round(float((t["ganho"] - t["ganho_ref"]).mean()))}


def ouro_equivalente(base: pd.DataFrame, pontos: float, minutos=(7, 8, 9)) -> dict:
    """Quanto de ouro à frente, no minuto do 1º dragão, dá os mesmos `pontos` de vitória acima de 50%."""
    b = base[base["minuto"].isin(minutos) & base["ouro"].abs().lt(4000)]
    curva = b.groupby("faixa")["venceu"].agg(["mean", "count"])
    curva = curva[curva["count"] >= 200]
    pos = curva[curva.index >= 0]["mean"]
    x, y = (pos.index.to_numpy() * 500).astype(float), pos.to_numpy()
    alvo = 0.5 + pontos / 100
    equiv = float(np.interp(alvo, y, x)) if y.max() >= alvo else None
    return {"minutos": list(minutos), "pontos": pontos, "ouro_equivalente": round(equiv, -1) if equiv is not None else None,
            "curva": {int(k * 500): round(float(v), 4) for k, v in pos.items() if k * 500 <= 3000}}


def peso_do_elo(base: pd.DataFrame, s: pd.DataFrame, rng) -> dict:
    """Vitória por quintil da diferença de elo (partida inteira) e o efeito do 1º dragão dentro de cada quintil."""
    p = base[base["minuto"] == 1].dropna(subset=["elo"])  # uma linha por time e partida
    por_q = p.groupby("faixa_elo").agg(vitoria=("venceu", "mean"), n=("venceu", "size"), elo_mediano=("elo", "median"))
    # Regressão linear simples: pontos de vitória por 100 de elo à frente, só com elo de verdade.
    inc = np.polyfit(p["elo"].clip(-600, 600) / 100, p["venceu"].astype(float), 1)[0] * 100
    dentro = {}
    for q, g in s[s["faixa_elo"] >= 0].groupby("faixa_elo"):
        dentro[int(q)] = {"n": int(len(g)), **{k: v for k, v in _acima(g, base, CONTROLES["ouro_elo"], rng).items()
                                                if k in ("acima_pontos", "ic95_pontos", "real", "esperado")}}
    return {"quintis": {int(q): {"vitoria": round(float(r.vitoria), 4), "n": int(r.n), "elo_mediano": round(float(r.elo_mediano))}
                        for q, r in por_q.iterrows()},
            "pontos_por_100_elo": round(float(inc), 2),
            "elo_equivalente_ao_dragao": None,  # preenchido em rodar()
            "dragao_por_quintil_elo": dentro}


NIVEIS = [(-1e9, 2800, "abaixo de Mestre"), (2800, 2900, "Mestre até 100 PDL"), (2900, 3050, "Mestre 100 a 250 PDL"),
          (3050, 3300, "250 a 500 PDL (Grão-Mestre)"), (3300, 1e9, "500+ PDL (Desafiante)")]


def por_nivel(s: pd.DataFrame, base: pd.DataFrame, rng) -> list[dict]:
    """Efeito do 1º dragão por elo médio da partida: linha de base só com partidas do mesmo nível, ouro e diferença de elo."""
    out = []
    for lo, hi, nome in NIVEIS:
        g = s[(s["elo_medio"] >= lo) & (s["elo_medio"] < hi)]
        b = base[(base["elo_medio"] >= lo) & (base["elo_medio"] < hi)]
        if len(g) < 150:
            out.append({"nivel": nome, "n": int(len(g)), "pouco": True})
            continue
        ef = {k: _acima(g, b, CONTROLES[k], rng) for k in ("ouro", "ouro_elo")}
        out.append({"nivel": nome, "n": int(len(g)), "elo_medio_mediano": round(float(g["elo_medio"].median())),
                    "bruto": taxa(g["venceu"]), "solo": round(float((g["fila"] == 420).mean()), 3),
                    "ouro_antes_mediana": round(float(g["ouro_antes"].median())),
                    **{f"acima_{k}": v["acima_pontos"] for k, v in ef.items()},
                    **{f"ic95_{k}": v["ic95_pontos"] for k, v in ef.items()},
                    "esperado_ouro_elo": ef["ouro_elo"]["esperado"]})
    return out


def rodar() -> dict:
    ob, base, info = montar()
    rng = np.random.default_rng(SEMENTE)
    d1 = ob[(ob["objetivo"] == "DRAGAO") & (ob["ordem"] == 1)]
    fb = ob[ob["objetivo"] == "PRIMEIRO_ABATE"]
    out = {
        "amostra": {**info, "patches": sorted(ob["patch"].dropna().unique().tolist(),
                                              key=lambda p: [int(x) for x in p.split(".") if x.isdigit()]),
                    "filtro": "Master+ BR, solo e flex, partidas de 15 min ou mais"},
        "dragao1": {
            "bruto": taxa(d1["venceu"]),
            "minuto_mediano": round(float(d1["minuto"].median()), 1),
            "ouro_antes": {"mediana": round(float(d1["ouro_antes"].median())),
                           "empatado": round(float((d1["ouro_antes"].abs() < EMPATE).mean()), 4),
                           "frente_1000": round(float((d1["ouro_antes"] >= 1000).mean()), 4)},
            "ouro_empatado": taxa(d1.loc[d1["ouro_antes"].abs() < EMPATE, "venceu"]),
            "com_elo": round(float(d1["elo"].notna().mean()), 4),
            "fb_mesmo_time": round(float(d1["fb"].mean()), 4),
            "efeito": _efeitos(d1, base, rng),
            "por_fila": {FILAS[q]: {"bruto": taxa(g["venceu"]), "efeito": _efeitos(g, base[base["fila"] == q], rng)}
                         for q, g in d1.groupby("fila") if q in FILAS},
            "trajetoria_ouro": trajetoria(d1, base),
        },
        "alma": (lambda a: {
            "bruto": taxa(a["venceu"]),
            "minuto_mediano": round(float(a["minuto"].median()), 1),
            "ouro_antes": {"mediana": round(float(a["ouro_antes"].median())),
                           "empatado": round(float((a["ouro_antes"].abs() < EMPATE).mean()), 4),
                           "frente_1000": round(float((a["ouro_antes"] >= 1000).mean()), 4)},
            "ouro_empatado": taxa(a.loc[a["ouro_antes"].abs() < EMPATE, "venceu"]),
            "por_que_nao_testa": "quem pega a alma já tem 4 dragões e quase sempre muito ouro à frente: quase não há times "
                                 "no mesmo minuto e com o mesmo ouro para comparar, e o efeito da alma se mistura com o dos 4 dragões",
        })(ob[ob["objetivo"] == "ALMA"]),
        "first_blood": {
            "bruto": taxa(fb["venceu"]),
            "minuto_mediano": round(float(fb["minuto"].median()), 1),
            "efeito": {k: v for k, v in _efeitos(fb, base, rng).items() if k != "ouro_elo_fb"},
        },
        "cuidados": [
            "associação: draft, campeões e nível de cada jogador na partida não entram no controle",
            "o elo é o atual do jogador na fila, não o da hora da partida",
            "o ouro é o do minuto cheio antes do dragão; o ouro do próprio dragão não entra",
            "linha de base: todos os times de todas as partidas no mesmo minuto e nas mesmas faixas; célula com menos de 30 times fica de fora",
        ],
    }
    pts = out["dragao1"]["efeito"]["ouro_elo_fb"]["acima_pontos"]
    elo = peso_do_elo(base, d1, rng)
    elo["elo_equivalente_ao_dragao"] = round(100 * pts / elo["pontos_por_100_elo"]) if elo["pontos_por_100_elo"] > 0 else None
    out["dragao1"]["por_nivel"] = por_nivel(d1, base, rng)
    out["dragao1"]["por_nivel_solo"] = por_nivel(d1[d1["fila"] == 420], base[base["fila"] == 420], rng)
    out["comparacao"] = {
        "ouro": ouro_equivalente(base, pts),
        "elo": elo,
        "elo_por_fila": {FILAS[q]: peso_do_elo(base[base["fila"] == q], g, rng)["pontos_por_100_elo"]
                         for q, g in d1.groupby("fila") if q in FILAS},
    }
    return out


def main() -> None:
    out = rodar()
    arq = gravar_export("dragao.json", out, extra={"janela": "Master+ BR solo e flex, " + out["amostra"]["patches"][0]
                                                   + " a " + out["amostra"]["patches"][-1]}, indent=1, allow_nan=False)
    d = out["dragao1"]
    print(arq)
    print("bruto", d["bruto"]["p"], "empatado", d["ouro_empatado"]["p"], "com elo", d["com_elo"], "fb mesmo time", d["fb_mesmo_time"])
    for k, v in d["efeito"].items():
        print("dragao1", k, v["acima_pontos"], v["ic95_pontos"], "esperado", v["esperado"], "parte", v["parte_explicada"], "cob", v["cobertura"])
    for fila, v in d["por_fila"].items():
        print(fila, {k: (e["acima_pontos"], e["ic95_pontos"]) for k, e in v["efeito"].items()})
    for k, v in out["first_blood"]["efeito"].items():
        print("fb", k, v["acima_pontos"], v["ic95_pontos"])
    print("trajetoria", d["trajetoria_ouro"])
    print("alma", {k: v for k, v in out["alma"].items() if k != "por_que_nao_testa"})
    import json as _j
    for k in ("por_nivel", "por_nivel_solo"):
        print(k)
        for r in out["dragao1"][k]:
            print(" ", r.get("nivel"), r.get("n"), r.get("elo_medio_mediano"), (r.get("bruto") or {}).get("p"), "solo", r.get("solo"),
                  "ouro", r.get("acima_ouro"), r.get("ic95_ouro"), "ouro+elo", r.get("acima_ouro_elo"), r.get("ic95_ouro_elo"), "ouroantes", r.get("ouro_antes_mediana"))


if __name__ == "__main__":
    main()
