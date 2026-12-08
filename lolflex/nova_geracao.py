"""Blocos do vídeo "A nova geração do CBLOL" que saem de potencial.py, com o país de cada jogador.

Grava data/nova_geracao_potencial.json; o lol-content junta esses blocos ao src/data/nova-geracao-cblol.json.
Uso: python -m lolflex.nova_geracao
"""
import json

import pandas as pd

from .config import DATA_DIR
from .estreantes import _chave, _lista, _lotes, _todas
from . import geracao
from .geracao import _idade
from .potencial import INTER, MIN_JOGOS, T1, carregar, temporadas_t1

EXTRAS = ["tatu (pedro seixas)", "kaze (lucas fe)", "ayu (andrey saraiva)", "stepz (eloy rodriguez)", "sinatra",
          "uzent", "frosty (jose eduardo)"]
CASOS = ["xyno", "uzent", "duduhh", "zynts", "namiru", "fuuu"] + EXTRAS


def _fichas(chaves) -> dict:
    out = {}
    for lote in _lotes(sorted(set(chaves))):
        for r in _todas("Players", "OverviewPage,ID,Country", _lista("OverviewPage", lote), "OverviewPage"):
            out[_chave(r["OverviewPage"])] = {"nome": r.get("ID") or r["OverviewPage"].split(" (")[0],
                                              "pais": r.get("Country") or ""}
    return out


def run() -> dict:
    d = carregar()
    m = temporadas_t1(d)
    c = m.dropna(subset=["idade"]).copy()
    c["pct_idade"] = [round((c[c.idade == i].nota < n).mean() * 100) for i, n in zip(c.idade, c.nota)]
    ficha = _fichas(m.chave)

    def jog(r) -> dict:
        f = ficha.get(r.chave, {"nome": r.chave, "pais": ""})
        return {"jogador": f["nome"], "pais": f["pais"], "ano": int(r.year), "idade": int(r.idade),
                "rota": r.position, "time": r.time, "jogos": int(r.jogos), "nota": round(r.nota),
                "rank_rota": f"{int(r.rank_rota)}º de {int(r.n_rota)}", "pct_idade": int(r.pct_idade)}

    top = c[c.idade <= 20].sort_values(["nota", "jogos"], ascending=False).head(15)
    tops = [dict(jog(r), rank=i + 1) for i, r in enumerate(top.itertuples())]

    casos = {}
    for k in CASOS:
        r = c[(c.chave == k) & (c.year == 2026)]
        if len(r):
            casos[ficha.get(k, {"nome": k})["nome"]] = jog(r.iloc[0])

    # Times de até 21 anos por ano: o melhor de cada rota, e o melhor brasileiro quando o melhor é estrangeiro.
    j = c[c.idade <= 21].sort_values("nota", ascending=False)
    j["pais"] = j.chave.map(lambda k: ficha.get(k, {}).get("pais", ""))
    times = []
    for ano, g in j.groupby("year"):
        rotas, rotas_br = {}, {}
        for pos in ["top", "jng", "mid", "bot", "sup"]:
            p = g[g.position == pos]
            if len(p):
                rotas[pos] = jog(p.iloc[0])
            b = p[p.pais == "Brazil"]
            if len(b):
                rotas_br[pos] = jog(b.iloc[0])
        def resumo(rs):
            ns = [rs[p]["nota"] if p in rs else 0 for p in ["top", "jng", "mid", "bot", "sup"]]
            return {"rotas_preenchidas": len(rs), "media": round(sum(ns) / 5), "acima_70": sum(n >= 70 for n in ns)}
        times.append({"ano": int(ano), "rotas": rotas, **resumo(rotas), "so_brasileiros": {"rotas": rotas_br,
                                                                                          **resumo(rotas_br)}})

    # Parecidos (mesma regra de potencial.sec_parecidos).
    carreira = c.groupby("chave").agg(pico=("nota", "max"), temporadas=("nota", "size"), melhor_rank=("rank_rota", "min"))
    parecidos = {}
    for k in ["xyno", "duduhh", "zynts", "tatu (pedro seixas)"]:
        r = c[c.chave == k].sort_values("year").iloc[-1]
        par = c[(c.position == r.position) & c.idade.between(r.idade - 1, r.idade + 1) &
                c.nota.between(r.nota - 8, r.nota + 8) & (c.year <= 2023) & (c.chave != k)]
        par = par.drop_duplicates("chave").join(carreira, on="chave").sort_values("pico", ascending=False)
        parecidos[ficha.get(k, {"nome": k})["nome"]] = [
            {"jogador": ficha.get(p.chave, {"nome": p.chave})["nome"], "ano": int(p.year), "idade": int(p.idade),
             "nota": round(p.nota), "pico": round(p.pico), "melhor_rank": int(p.melhor_rank),
             "temporadas": int(p.temporadas)} for p in par.itertuples()]

    # Força da liga.
    mm = m.assign(pais=m.chave.map(lambda k: ficha.get(k, {}).get("pais", "")))
    br_times = d[d.league.isin(T1)].groupby("year").teamname.agg(set).to_dict()
    i = d[d.league.isin(INTER)].copy()
    i["br"] = [t in br_times.get(y, set()) for t, y in zip(i.teamname, i.year)]
    i = i[i.br & (i.groupby("gameid").br.transform("sum") == 5)]
    forca = []
    for ano, g in mm.groupby("year"):
        ii = i[i.year == ano]
        forca.append({"ano": int(ano), "titulares": len(g),
                      "estrangeiros": int(((g.pais != "") & (g.pais != "Brazil")).sum()),
                      "coreanos": int((g.pais == "South Korea").sum()), "sem_pais": int((g.pais == "").sum()),
                      "ouro15_int": round(ii.golddiffat15.mean()) if len(ii) else None,
                      "vitorias_int_pct": round(ii.result.mean() * 100) if len(ii) else None})

    # Base 2026: os melhores de até 21 anos no Circuito Desafiante, por rota.
    gb = geracao.carregar()
    mb = geracao.temporadas(gb)
    nasc = gb.attrs["nascimento"]
    base = mb[(mb.nivel == "base") & (mb.year == 2026)].copy()
    base["idade"] = [_idade(nasc.get(k), 2026) for k in base.chave]
    base = base[(base.idade <= 21) & ~base.chave.isin(c[c.year == 2026].chave)]
    fb = _fichas(base.chave)
    base26 = {}
    for pos, g in base.sort_values("nota", ascending=False).groupby("position"):
        r = g.iloc[0]
        base26[pos] = {"jogador": fb.get(r.chave, {"nome": r.chave})["nome"], "idade": int(r.idade),
                       "time": r.time, "jogos": int(r.jogos), "nota": round(r.nota)}

    # Estatísticas de 2026 com valores reais e a posição na rota (titulares com MIN_JOGOS+ jogos), para o roteiro falar
    # do que cada um fez sem depender da nota.
    a = d[d.league.isin(T1) & (d.year == 2026)]
    st = a.groupby(["position", "chave"]).agg(
        jogos=("gameid", "nunique"), kda=("kda", "mean"), mortes=("deaths", "mean"), kp=("kp", "mean"),
        dano_pct=("damageshare", "mean"), dpm=("dpm", "mean"), ouro15=("golddiffat15", "mean"),
        xp15=("xpdiffat15", "mean"), cs15=("csdiffat15", "mean"), aam15=("kad15", "mean"), kp15=("kp15", "mean"),
        visao=("vspm", "mean"), vit=("result", "mean")).reset_index()
    st = st[st.jogos >= MIN_JOGOS]
    est = {}
    for r in st.itertuples():
        g = st[st.position == r.position]
        f = ficha.get(r.chave, {"nome": r.chave, "pais": ""})
        linha = {"rota": r.position, "pais": f["pais"], "jogos": int(r.jogos), "titulares_rota": len(g)}
        for x in ["kda", "mortes", "kp", "dano_pct", "dpm", "ouro15", "xp15", "cs15", "aam15", "kp15", "visao", "vit"]:
            v = getattr(r, x)
            pos = int((g[x] < v).sum() + 1) if x == "mortes" else int((g[x] > v).sum() + 1)
            escala = 100 if x in ("kp", "dano_pct", "kp15", "vit") else 1
            linha[x] = {"valor": round(float(v) * escala, 1), "pos": pos}
        est[f["nome"]] = linha

    out = {"estatisticas_2026": est, "_meta": {"fonte": "lol-data lolflex/nova_geracao.py (Oracle's Elixir + Leaguepedia)",
                     "temporadas_curva_idade": len(c), "temporadas_t1": len(m), "min_jogos": MIN_JOGOS},
           "top15_sub20": tops, "casos_2026": casos, "times_sub21": times, "parecidos": parecidos,
           "forca_liga": forca, "base_2026_melhores": base26}
    (DATA_DIR / "nova_geracao_potencial.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf8")
    return out


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    r = run()
    print(json.dumps({k: r[k] for k in ["casos_2026", "base_2026_melhores"]}, ensure_ascii=False, indent=1))
    for t in r["times_sub21"]:
        print(t["ano"], t["media"], t["acima_70"], "| só BR", t["so_brasileiros"]["media"], t["so_brasileiros"]["acima_70"])
