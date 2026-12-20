"""Retrospectiva do CBLOL de um ano, no estilo "year in review" (Spotify Wrapped, yearin.lol): totais, superlativos de
campeões, jogadores e times, recordes de uma partida, horários e os times brasileiros lá fora.

Fonte: Oracle's Elixir (data/oe/<ano>.csv), liga "CBLOL" (Copa, Split 1, Split 2 e os playoffs). As datas do OE são UTC
e viram horário de Brasília (UTC-3, sem horário de verão desde 2019). Série = mesmos dois times no mesmo dia e etapa.
Total de campeões do jogo pelo Data Dragon mais novo em data/ddragon. Internacionais: First Stand (FST), MSI, Mundial
(WLDs, Main Event a partir de worlds.INICIO_MAIN; antes disso é Play-in/qualificatória) e Copa do Mundo de Esports (EWC).

Audiência (horas assistidas, pico, média e tempo no ar): Esports Charts, copiada à mão em lolflex/audiencia_cblol.json.
Os jogos da liga CBLOL sem etapa no OE (fim de setembro e outubro) são o CBLOL 2027 Promotion Tournament e ficam fora.

Uso: python -m lolflex.retro_cblol [ano] → reports/retro_cblol_<ano>.md e o export retro_cblol_<ano>.json (com _meta).
"""
import glob
import json
import sys
from pathlib import Path

import pandas as pd

from .config import DATA_DIR, REPORTS_DIR
from .procedencia import gravar_export
from .worlds import INICIO_MAIN

LIGA = "CBLOL"
MIN_JOGOS = 20       # jogador: KDA, mortes por jogo, participação
MIN_PICKS = 10       # campeão: taxa de vitórias
ETAPAS = {("Cup", 0): "Copa", ("Cup", 1): "Copa (playoffs)", ("Split 1", 0): "Split 1", ("Split 1", 1): "Playoffs do Split 1",
          ("Split 2", 0): "Split 2", ("Split 2", 1): "Playoffs do Split 2"}
TORNEIOS = {"Copa": ["Copa", "Copa (playoffs)"], "Split 1": ["Split 1", "Playoffs do Split 1"],
            "Split 2": ["Split 2", "Playoffs do Split 2"]}
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
POS = {"top": "top", "jng": "jungle", "mid": "mid", "bot": "atirador", "sup": "suporte"}
DRAGOES = {"infernals": "Infernal", "mountains": "Montanha", "clouds": "Nuvem", "oceans": "Oceano",
           "chemtechs": "Quimtec", "hextechs": "Hextec"}


def _i(x):
    return None if pd.isna(x) else int(x)


def _f(x, n=1):
    return None if pd.isna(x) else round(float(x), n)


def carregar(ano: int) -> pd.DataFrame:
    d = pd.read_csv(DATA_DIR / "oe" / f"{ano}.csv", low_memory=False)
    data = pd.to_datetime(d.date, errors="coerce")
    novas = pd.DataFrame({"brt": data - pd.Timedelta(hours=3),
                          "etapa": [ETAPAS.get((s, int(p)), f"{s}{' (playoffs)' if p else ''}")
                                    for s, p in zip(d.split, d.playoffs.fillna(0))]}, index=d.index)
    return pd.concat([d.assign(date=data), novas], axis=1).copy()


def _jogo(t: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por jogo: os dois times (azul e vermelho), vencedor, duração, abates e a etapa."""
    az = t[t.side == "Blue"].set_index("gameid")
    vm = t[t.side == "Red"].set_index("gameid")
    j = pd.DataFrame({
        "azul": az.teamname, "vermelho": vm.teamname, "abates_azul": az.teamkills, "abates_vermelho": vm.teamkills,
        "azul_venceu": az.result == 1, "segundos": az.gamelength, "etapa": az.etapa, "brt": az.brt, "patch": az.patch,
        "game": az.game,
    }).dropna(subset=["vermelho"])
    j["vencedor"] = j.azul.where(j.azul_venceu, j.vermelho)
    j["perdedor"] = j.vermelho.where(j.azul_venceu, j.azul)
    j["abates"] = j.abates_azul + j.abates_vermelho
    j["dia"] = j.brt.dt.date
    return j.reset_index()


def _placar(r) -> str:
    v = r.abates_azul if r.azul_venceu else r.abates_vermelho
    p = r.abates_vermelho if r.azul_venceu else r.abates_azul
    return f"{_i(v)} a {_i(p)}"


def _mil(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def _dur(s) -> str:
    s = int(s)
    return f"{s // 60}:{s % 60:02d}"


def _jogo_curto(r) -> dict:
    return {"gameid": r.gameid, "vencedor": r.vencedor, "perdedor": r.perdedor, "etapa": r.etapa, "data": str(r.dia),
            "jogo_da_serie": _i(r.game), "duracao": _dur(r.segundos), "minutos": _f(r.segundos / 60),
            "abates": _i(r.abates), "placar_abates": _placar(r)}


def series(j: pd.DataFrame) -> pd.DataFrame:
    j = j.copy()
    j["par"] = [" x ".join(sorted((a, b))) for a, b in zip(j.azul, j.vermelho)]
    linhas = []
    for (dia, etapa, par), g in j.groupby(["dia", "etapa", "par"]):
        vit = g.vencedor.value_counts()
        a, b = par.split(" x ")
        va, vb = int(vit.get(a, 0)), int(vit.get(b, 0))
        venc, perd = (a, b) if va > vb else (b, a)
        linhas.append({"dia": dia, "etapa": etapa, "vencedor": venc, "perdedor": perd, "placar": f"{max(va, vb)}-{min(va, vb)}",
                       "jogos": len(g), "minutos": round(g.segundos.sum() / 60, 1)})
    return pd.DataFrame(linhas).sort_values("dia")


def campeoes(p: pd.DataFrame, t: pd.DataFrame, n_jogos: int) -> dict:
    picks = p.groupby("champion").agg(picks=("gameid", "size"), vitorias=("result", "sum"), abates=("kills", "sum"),
                                      mortes=("deaths", "sum"), pentas=("pentakills", "sum"))
    bans = pd.concat([t[f"ban{i}"] for i in range(1, 6)]).dropna().value_counts().rename("bans")
    c = picks.join(bans, how="outer").fillna(0)
    c["presenca"] = (c.picks + c.bans) / n_jogos * 100
    c["wr"] = c.vitorias / c.picks.where(c.picks > 0) * 100
    c = c.sort_values(["picks", "bans"], ascending=False)
    c["rank_picks"] = range(1, len(c) + 1)

    def lin(nome):
        r = c.loc[nome]
        return {"campeao": nome, "picks": _i(r.picks), "bans": _i(r.bans), "vitorias": _i(r.vitorias),
                "wr": _f(r.wr), "presenca": _f(r.presenca), "abates": _i(r.abates), "pentas": _i(r.pentas),
                "rank_picks": _i(r.rank_picks)}

    jogo = sorted(glob.glob(str(DATA_DIR / "ddragon" / "championFull_*.json")))
    total_jogo = len(json.loads(open(jogo[-1], encoding="utf8").read())["data"]) if jogo else None
    escolhidos = c[c.picks > 0]
    qual = escolhidos[escolhidos.picks >= MIN_PICKS]
    por_pos = {}
    for pos, g in p.groupby("position"):
        v = g.champion.value_counts()
        por_pos[POS.get(pos, pos)] = [{"campeao": k, "picks": int(n)} for k, n in v.head(3).items()]
    return {
        "total_no_jogo": total_jogo,
        "diferentes_escolhidos": int(len(escolhidos)),
        "diferentes_banidos": int((c.bans > 0).sum()),
        "nunca_escolhidos": (total_jogo - len(escolhidos)) if total_jogo else None,
        "escolhidos_uma_vez": sorted(escolhidos[escolhidos.picks == 1].index.tolist()),
        "mais_escolhido": lin(c.picks.idxmax()),
        "mais_banido": lin(c.bans.idxmax()),
        "maior_presenca": lin(c.presenca.idxmax()),
        "maior_wr": lin(qual.wr.idxmax()),
        "menor_wr": lin(qual.wr.idxmin()),
        "mais_abates": lin(c.abates.idxmax()),
        "mais_vitorias": lin(c.vitorias.idxmax()),
        "mais_rotas": [{"campeao": k, "rotas": sorted(POS.get(x, x) for x in v)} for k, v in
                       p.groupby("champion").position.unique().sort_values(key=lambda s: -s.map(len)).head(5).items()],
        "min_picks_wr": MIN_PICKS,
        "top10_picks": [lin(k) for k in c.head(10).index],
        "top10_bans": [lin(k) for k in c.sort_values("bans", ascending=False).head(10).index],
        "top10_presenca": [lin(k) for k in c.sort_values("presenca", ascending=False).head(10).index],
        "top5_wr": [lin(k) for k in qual.sort_values("wr", ascending=False).head(5).index],
        "pior5_wr": [lin(k) for k in qual.sort_values("wr").head(5).index],
        "por_rota": por_pos,
        "todos": [lin(k) for k in escolhidos.index],
    }


def duplas(p: pd.DataFrame) -> dict:
    """Jogador + campeão: a dupla mais jogada do ano, a que mais venceu e a melhor campanha com 8 jogos ou mais."""
    d = p.groupby(["playername", "champion"]).agg(time=("teamname", "last"), jogos=("gameid", "size"),
                                                 vitorias=("result", "sum"), abates=("kills", "sum"))
    d["wr"] = d.vitorias / d.jogos * 100

    def lin(k):
        r = d.loc[k]
        return {"jogador": k[0], "campeao": k[1], "time": r.time, "jogos": _i(r.jogos), "vitorias": _i(r.vitorias),
                "derrotas": _i(r.jogos - r.vitorias), "wr": _f(r.wr)}

    q = d[d.jogos >= 8]
    return {"mais_jogadas": [lin(k) for k in d.sort_values(["jogos", "vitorias"], ascending=False).head(5).index],
            "mais_vitorias": [lin(k) for k in d.sort_values(["vitorias", "wr"], ascending=False).head(5).index],
            "melhor_wr_8": [lin(k) for k in q.sort_values(["wr", "jogos"], ascending=False).head(5).index],
            "pior_wr_8": [lin(k) for k in q.sort_values(["wr", "jogos"], ascending=[True, False]).head(5).index]}


def sequencias(t: pd.DataFrame) -> dict:
    """A maior sequência de vitórias e de derrotas de cada time no ano, na ordem dos jogos (Copa, splits e playoffs juntos)."""
    out = {}
    for time, g in t.sort_values("brt").groupby("teamname"):
        melhor = {1: (0, None, None), 0: (0, None, None)}
        atual, ini, valor = 0, None, None
        for _, r in g.iterrows():
            if r.result == valor:
                atual += 1
            else:
                valor, atual, ini = r.result, 1, r.brt
            if atual > melhor[valor][0]:
                melhor[valor] = (atual, ini, r.brt)
        out[time] = {k: {"jogos": n, "de": str(a.date()) if a is not None else None, "ate": str(b.date()) if b is not None else None}
                     for k, (n, a, b) in (("vitorias", melhor[1]), ("derrotas", melhor[0]))}
    v = max(out, key=lambda k: out[k]["vitorias"]["jogos"])
    dd = max(out, key=lambda k: out[k]["derrotas"]["jogos"])
    return {"por_time": out, "maior_vitorias": {"time": v, **out[v]["vitorias"]},
            "maior_derrotas": {"time": dd, **out[dd]["derrotas"]}}


def audiencia(ano: int, tempo_de_jogo_h: float) -> dict | None:
    """Os números do Esports Charts (lolflex/audiencia_cblol.json, copiados à mão), somados no ano."""
    f = Path(__file__).with_name("audiencia_cblol.json")
    a = json.loads(f.read_text(encoding="utf8")).get(str(ano))
    if not a:
        return None
    ts = a["torneios"]
    no_ar = sum(int(x["tempo_no_ar"].split(":")[0]) * 60 + int(x["tempo_no_ar"].split(":")[1]) for x in ts)
    horas = sum(x["horas_assistidas"] for x in ts)
    pico = max(ts, key=lambda x: x["pico"])
    return {"fonte": "Esports Charts (com co-streams)", "coletado_em": a["coletado_em"], "torneios": ts,
            "horas_assistidas": horas, "anos_assistidos": round(horas / (24 * 365.25), 1),
            "tempo_no_ar_min": no_ar, "tempo_no_ar_h": round(no_ar / 60, 1),
            "tempo_de_jogo_h": tempo_de_jogo_h, "parte_com_jogo_pct": round(tempo_de_jogo_h / (no_ar / 60) * 100, 1),
            "maior_pico": pico, "fora_da_conta": a.get("fora_da_conta"),
            # Os 5 jogos (séries) de maior pico do ano, juntando os 5 de cada torneio.
            "top5_jogos": sorted(({"torneio": x["torneio"], **m} for x in ts for m in x.get("jogos_mais_vistos", [])),
                                 key=lambda m: -m["pico"])[:5]}


def jogadores(p: pd.DataFrame) -> dict:
    p = p.copy()
    p["kp"] = (p.kills + p.assists) / p.teamkills.where(p.teamkills > 0)
    g = p.groupby("playername").agg(
        time=("teamname", lambda s: " / ".join(dict.fromkeys(s))), rota=("position", lambda s: POS.get(s.mode()[0], s.mode()[0])),
        jogos=("gameid", "size"), vitorias=("result", "sum"), abates=("kills", "sum"), mortes=("deaths", "sum"),
        assistencias=("assists", "sum"), pool=("champion", "nunique"), pentas=("pentakills", "sum"),
        quadras=("quadrakills", "sum"), triplos=("triplekills", "sum"), first_bloods=("firstbloodkill", "sum"),
        vitima_fb=("firstbloodvictim", "sum"), dano=("damagetochampions", "sum"), ouro=("totalgold", "sum"),
        cs=("total cs", "sum"), wards=("wardsplaced", "sum"), kp=("kp", "mean"), dpm=("dpm", "mean"),
        cspm=("cspm", "mean"), vspm=("vspm", "mean"), wards_destruidas=("wardskilled", "sum"),
        sentinelas=("controlwardsbought", "sum"), dano_torres=("damagetotowers", "sum"),
        recebido_min=("damagetakenperminute", "mean"),
        ouro15=("golddiffat15", "mean"), cs15=("csdiffat15", "mean"), sem_morrer=("deaths", lambda s: int((s == 0).sum())),
        segundos=("gamelength", "sum"))
    g["kda"] = (g.abates + g.assistencias) / g.mortes.clip(lower=1)
    g["mortes_jogo"] = g.mortes / g.jogos
    q = g[g.jogos >= MIN_JOGOS]

    def lin(nome, extra=None):
        r = g.loc[nome]
        o = {"jogador": nome, "time": r.time, "rota": r.rota, "jogos": _i(r.jogos), "vitorias": _i(r.vitorias),
             "abates": _i(r.abates), "mortes": _i(r.mortes), "assistencias": _i(r.assistencias), "kda": _f(r.kda, 2),
             "pool": _i(r.pool), "pentas": _i(r.pentas), "quadras": _i(r.quadras), "first_bloods": _i(r.first_bloods),
             "cs": _i(r.cs), "ouro": _i(r.ouro), "dano": _i(r.dano), "wards": _i(r.wards), "horas": _f(r.segundos / 3600)}
        if extra:
            o.update(extra(r))
        return o

    def top(col, n=5, base=g, asc=False, extra=None):
        return [lin(k, extra) for k in base.sort_values(col, ascending=asc).head(n).index]

    def recorde(col, rotulo):
        r = p.loc[p[col].idxmax()]
        return {"jogador": r.playername, "time": r.teamname, "campeao": r.champion, "valor": _i(r[col]), "medida": rotulo,
                "contra": None, "etapa": r.etapa, "data": str(r.brt.date()), "gameid": r.gameid, "venceu": bool(r.result),
                "kda": f"{_i(r.kills)}/{_i(r.deaths)}/{_i(r.assists)}", "minutos": _f(r.gamelength / 60)}

    rec = {k: recorde(c, k) for k, c in [("abates", "kills"), ("mortes", "deaths"), ("assistencias", "assists"),
                                          ("dano", "damagetochampions"), ("cs", "total cs"), ("placar_visao", "visionscore"),
                                          ("wards", "wardsplaced"), ("ouro", "totalgold")]}
    oponente = p.groupby(["gameid", "teamname"]).size().reset_index()[["gameid", "teamname"]]
    for v in rec.values():
        outros = oponente[(oponente.gameid == v["gameid"]) & (oponente.teamname != v["time"])].teamname
        v["contra"] = outros.iloc[0] if len(outros) else None

    pentas = []
    for _, r in p[p.pentakills > 0].sort_values("brt").iterrows():
        outros = oponente[(oponente.gameid == r.gameid) & (oponente.teamname != r.teamname)].teamname
        pentas.append({"jogador": r.playername, "time": r.teamname, "campeao": r.champion, "contra": outros.iloc[0] if len(outros) else None,
                       "etapa": r.etapa, "data": str(r.brt.date()), "venceu": bool(r.result), "gameid": r.gameid,
                       "kda": f"{_i(r.kills)}/{_i(r.deaths)}/{_i(r.assists)}", "n": _i(r.pentakills)})
    return {
        "total": int(len(g)), "min_jogos": MIN_JOGOS,
        "mais_jogos": top("jogos", 3),
        "mais_abates": top("abates"), "mais_mortes": top("mortes"), "mais_assistencias": top("assistencias"),
        "melhor_kda": top("kda", base=q), "menos_mortes_jogo": top("mortes_jogo", base=q, asc=True,
                                                                    extra=lambda r: {"mortes_jogo": _f(r.mortes_jogo, 2)}),
        "maior_pool": top("pool"), "menor_pool": top("pool", base=q, asc=True),
        "mais_first_bloods": top("first_bloods"),
        "mais_vitima_fb": top("vitima_fb", extra=lambda r: {"vitima_fb": _i(r.vitima_fb)}),
        "mais_quadras": top("quadras", 3), "mais_triplos": top("triplos", 3),
        "maior_kp": top("kp", base=q, extra=lambda r: {"kp": _f(r.kp * 100)}),
        "maior_dpm": top("dpm", base=q, extra=lambda r: {"dpm": _i(r.dpm)}),
        "mais_vitorias": top("vitorias", 3),
        # Farm, ouro, dano e visão: total do ano (quem jogou mais soma mais) e por minuto, só com MIN_JOGOS+.
        "mais_cs": top("cs"), "maior_cspm": top("cspm", base=q, extra=lambda r: {"cspm": _f(r.cspm, 2)}),
        "mais_ouro": top("ouro"), "mais_dano": top("dano"),
        "mais_dano_recebido_min": top("recebido_min", base=q, extra=lambda r: {"recebido_min": _i(r.recebido_min)}),
        "mais_wards": top("wards"), "mais_wards_destruidas": top("wards_destruidas", extra=lambda r: {"wards_destruidas": _i(r.wards_destruidas)}),
        "mais_sentinelas": top("sentinelas", extra=lambda r: {"sentinelas": _i(r.sentinelas)}),
        "maior_vspm": top("vspm", base=q, extra=lambda r: {"vspm": _f(r.vspm, 2)}),
        "mais_dano_torres": top("dano_torres", extra=lambda r: {"dano_torres": _i(r.dano_torres)}),
        "maior_ouro15": top("ouro15", base=q, extra=lambda r: {"ouro15": _i(r.ouro15), "cs15": _f(r.cs15)}),
        "menor_ouro15": top("ouro15", base=q, asc=True, extra=lambda r: {"ouro15": _i(r.ouro15), "cs15": _f(r.cs15)}),
        "mais_jogos_sem_morrer": top("sem_morrer", extra=lambda r: {"sem_morrer": _i(r.sem_morrer)}),
        "maior_cs_por_rota": {POS.get(pos, pos): lin(gg.groupby("playername")["total cs"].sum().idxmax())
                              for pos, gg in p.groupby("position")},
        "duplas": duplas(p),
        "pentas": pentas,
        "recordes_partida": rec,
        "por_rota_mais_abates": {POS.get(pos, pos): lin(gg.groupby("playername").kills.sum().idxmax())
                                 for pos, gg in p.groupby("position")},
    }


def times(t: pd.DataFrame, j: pd.DataFrame, s: pd.DataFrame) -> dict:
    g = t.groupby("teamname").agg(
        jogos=("gameid", "size"), vitorias=("result", "sum"), abates=("teamkills", "sum"), mortes=("teamdeaths", "sum"),
        segundos=("gamelength", "mean"), fb=("firstblood", "mean"), primeiro_dragao=("firstdragon", "mean"),
        dragoes=("dragons", "sum"), baroes=("barons", "sum"), torres=("towers", "sum"), elders=("elders", "sum"),
        atakhans=("atakhans", "sum"), larvas=("void_grubs", "sum"), primeiro_barao=("firstbaron", "mean"),
        ouro15=("golddiffat15", "mean"), almas=("elementaldrakes", lambda s: int((s >= 4).sum())),
        primeira_torre=("firsttower", "mean"))
    g["derrotas"] = g.jogos - g.vitorias
    g["wr"] = g.vitorias / g.jogos * 100
    vit = t[t.result == 1].groupby("teamname").gamelength.mean()
    g["min_vitoria"] = vit / 60
    tab = g.sort_values(["vitorias", "wr"], ascending=False)

    def lin(nome):
        r = g.loc[nome]
        return {"time": nome, "jogos": _i(r.jogos), "vitorias": _i(r.vitorias), "derrotas": _i(r.derrotas), "wr": _f(r.wr),
                "abates_jogo": _f(r.abates / r.jogos), "mortes_jogo": _f(r.mortes / r.jogos), "min_jogo": _f(r.segundos / 60),
                "min_vitoria": _f(r.min_vitoria), "fb_pct": _f(r.fb * 100), "primeiro_dragao_pct": _f(r.primeiro_dragao * 100),
                "dragoes_jogo": _f(r.dragoes / r.jogos, 2), "baroes_jogo": _f(r.baroes / r.jogos, 2),
                "ouro15": _i(r.ouro15), "almas": _i(r.almas), "primeira_torre_pct": _f(r.primeira_torre * 100)}

    por_etapa = {}
    for nome, etapas in TORNEIOS.items():
        e = t[t.etapa.isin(etapas)]
        if e.empty:
            continue
        rr = e.groupby("teamname").result.agg(["size", "sum"]).sort_values("sum", ascending=False)
        final = s[s.etapa.isin(etapas)].iloc[-1]
        por_etapa[nome] = {"campeao": final.vencedor, "vice": final.perdedor, "placar_final": final.placar,
                           "data_final": str(final.dia),
                           "tabela": [{"time": k, "vitorias": int(v["sum"]), "derrotas": int(v["size"] - v["sum"])} for k, v in rr.iterrows()]}

    sv = s.groupby("vencedor").size()
    sp = s.groupby("perdedor").size()
    return {
        "tabela_ano": [lin(k) for k in tab.index],
        "por_torneio": por_etapa,
        "mais_abates_jogo": lin((g.abates / g.jogos).idxmax()), "menos_abates_jogo": lin((g.abates / g.jogos).idxmin()),
        "vitoria_mais_rapida_media": lin(g.min_vitoria.idxmin()), "jogo_mais_longo_medio": lin(g.segundos.idxmax()),
        "mais_fb": lin(g.fb.idxmax()), "mais_dragoes_jogo": lin((g.dragoes / g.jogos).idxmax()),
        "mais_baroes_jogo": lin((g.baroes / g.jogos).idxmax()), "melhor_ouro15": lin(g.ouro15.idxmax()),
        "mais_almas": lin(g.almas.idxmax()), "mais_primeira_torre": lin(g.primeira_torre.idxmax()),
        "sequencias": sequencias(t),
        "series_ano": {k: {"vencidas": int(sv.get(k, 0)), "perdidas": int(sp.get(k, 0))} for k in g.index},
    }


def recordes_jogo(t: pd.DataFrame, j: pd.DataFrame) -> dict:
    vence = t[t.result == 1].copy()
    viradas = []
    for col in ("golddiffat15", "golddiffat20", "golddiffat25"):
        r = vence.loc[vence[col].idxmin()]
        jj = j[j.gameid == r.gameid].iloc[0]
        viradas.append({"aos": int(col[-2:]), "time": r.teamname, "contra": jj.perdedor, "ouro": _i(r[col]),
                        **{k: v for k, v in _jogo_curto(jj).items() if k not in ("vencedor", "perdedor")}})
    atropelo = vence.loc[vence.golddiffat15.idxmax()]
    ja = j[j.gameid == atropelo.gameid].iloc[0]
    return {
        "mais_longo": _jogo_curto(j.loc[j.segundos.idxmax()]),
        "mais_curto": _jogo_curto(j.loc[j.segundos.idxmin()]),
        "mais_abates": _jogo_curto(j.loc[j.abates.idxmax()]),
        "menos_abates": _jogo_curto(j.loc[j.abates.idxmin()]),
        "maior_virada": viradas,
        "maior_atropelo_15": {"ouro": _i(atropelo.golddiffat15), **_jogo_curto(ja)},
        "jogos_sub25": int((j.segundos < 25 * 60).sum()), "jogos_40mais": int((j.segundos >= 40 * 60).sum()),
        "top5_longos": [_jogo_curto(r) for _, r in j.nlargest(5, "segundos").iterrows()],
        "top5_curtos": [_jogo_curto(r) for _, r in j.nsmallest(5, "segundos").iterrows()],
    }


def totais(p: pd.DataFrame, t: pd.DataFrame, j: pd.DataFrame, s: pd.DataFrame) -> dict:
    seg = j.segundos.sum()
    drag = {DRAGOES[c]: _i(t[c].sum()) for c in DRAGOES if c in t}
    patches = j.patch.astype(str).value_counts()
    azul = j.azul_venceu.mean() * 100
    return {
        "jogos": int(len(j)), "series": int(len(s)), "times": int(t.teamname.nunique()), "jogadores": int(p.playername.nunique()),
        "dias_de_jogo": int(j.dia.nunique()), "primeiro_dia": str(j.dia.min()), "ultimo_dia": str(j.dia.max()),
        "horas": _f(seg / 3600), "dias_seguidos": _f(seg / 86400, 2), "duracao_media": _dur(j.segundos.mean()),
        "minutos_medio": _f(j.segundos.mean() / 60),
        "abates": _i(p.kills.sum()), "mortes": _i(p.deaths.sum()), "assistencias": _i(p.assists.sum()),
        "abates_por_jogo": _f(j.abates.mean()), "abates_por_minuto": _f(j.abates.sum() / (seg / 60), 2),
        "duplos": _i(p.doublekills.sum()), "triplos": _i(p.triplekills.sum()), "quadras": _i(p.quadrakills.sum()),
        "pentas": _i(p.pentakills.sum()),
        "ouro": _i(p.totalgold.sum()), "dano": _i(p.damagetochampions.sum()), "cs": _i(p["total cs"].sum()),
        "wards": _i(p.wardsplaced.sum()), "wards_destruidas": _i(p.wardskilled.sum()),
        "sentinelas_controle": _i(p.controlwardsbought.sum()), "placar_visao": _i(p.visionscore.sum()),
        "dragoes": _i(t.dragons.sum()), "dragoes_por_tipo": drag, "elders": _i(t.elders.sum()),
        "almas": int((t.elementaldrakes >= 4).sum()), "baroes": _i(t.barons.sum()), "arautos": _i(t.heralds.sum()),
        "larvas": _i(t.void_grubs.sum()), "atakhans": _i(t.atakhans.sum()), "torres": _i(t.towers.sum()),
        "plates": _i(t.turretplates.sum()), "inibidores": _i(t.inhibitors.sum()),
        "patches": int(len(patches)), "patch_mais_jogado": {"patch": patches.index[0], "jogos": int(patches.iloc[0])},
        "patch_menos_jogado": {"patch": patches.index[-1], "jogos": int(patches.iloc[-1])},
        "jogos_por_patch": [{"patch": k, "jogos": int(v)} for k, v in patches.sort_index().items()],
        "lado_azul_wr": _f(azul), "lado_azul_vitorias": int(j.azul_venceu.sum()),
        "placares_series": {k: int(v) for k, v in s.placar.value_counts().items()},
        "series_por_jogos": {str(k): int(v) for k, v in s.jogos.value_counts().sort_index().items()},
    }


def horarios(j: pd.DataFrame) -> dict:
    h = j.brt.dt.hour.value_counts().sort_index()
    d = j.brt.dt.day_of_week.value_counts().sort_index()
    dia = j.groupby("dia").size()
    tarde = j.loc[(j.brt.dt.hour * 60 + j.brt.dt.minute).idxmax()]
    cedo = j.loc[(j.brt.dt.hour * 60 + j.brt.dt.minute).idxmin()]
    fim = (j.brt + pd.to_timedelta(j.segundos, unit="s"))
    ult = j.loc[(fim.dt.hour * 60 + fim.dt.minute).idxmax()]
    fim_ult = fim.loc[ult.name]
    return {
        "por_hora": {f"{k}h": int(v) for k, v in h.items()},
        "por_dia_semana": {DIAS[k]: int(v) for k, v in d.items()},
        "dia_com_mais_jogos": {"data": str(dia.idxmax()), "jogos": int(dia.max())},
        "inicio_mais_tarde": {"hora": tarde.brt.strftime("%H:%M"), **_jogo_curto(tarde)},
        "inicio_mais_cedo": {"hora": cedo.brt.strftime("%H:%M"), **_jogo_curto(cedo)},
        "terminou_mais_tarde": {"hora": fim_ult.strftime("%H:%M"), **_jogo_curto(ult)},
    }


def _inter(e: pd.DataFrame, todos: pd.DataFrame) -> list[dict]:
    """Por time: vitórias, derrotas e as séries (adversário, placar, data em Brasília)."""
    op = todos[["gameid", "teamname"]].rename(columns={"teamname": "adversario"})
    e = e.merge(op, on="gameid")
    e = e[e.adversario != e.teamname].assign(dia=lambda x: x.brt.dt.date)
    out = []
    for time, g in e.groupby("teamname"):
        ss = [{"adversario": a, "data": str(dia), "placar": f"{int(s.result.sum())}-{int(len(s) - s.result.sum())}",
               "venceu": bool(s.result.sum() > len(s) - s.result.sum())}
              for (dia, a), s in g.sort_values("brt").groupby(["dia", "adversario"], sort=False)]
        out.append({"time": time, "vitorias": int(g.result.sum()), "derrotas": int(len(g) - g.result.sum()),
                    "series_vencidas": sum(s["venceu"] for s in ss), "series": ss})
    return out


def internacionais(d: pd.DataFrame, ano: int, br: set) -> dict:
    todos = d[d.position == "team"]
    t = todos[todos.teamname.isin(br)]
    nomes = {"FST": "First Stand", "MSI": "MSI", "EWC": "Copa do Mundo de Esports"}
    out = {}
    for liga, nome in nomes.items():
        e = t[t.league == liga]
        if len(e):
            out[nome] = _inter(e, todos)
    w = t[t.league == "WLDs"]
    if len(w):
        ini = pd.Timestamp(INICIO_MAIN.get(ano, f"{ano}-12-31"))
        for rot, e in (("Mundial (antes do Main Event)", w[w.date < ini]), ("Mundial (Main Event)", w[w.date >= ini])):
            if len(e):
                out[rot] = _inter(e, todos)
    return out


def run(ano: int = 2026) -> dict:
    d = carregar(ano)
    todos = d[d.league == LIGA]
    # Sem split no OE: série de fim de setembro e outubro com times do CD e da LRS (KaBuM, Estral, 9z, Golden Lions) e a
    # LØS, fora das páginas do CBLOL no Leaguepedia (Copa, Split 1 e 2 com playoffs). Fica fora e registrada.
    fora = todos[todos.split.isna() & (todos.position == "team")]
    c = todos[todos.split.notna()]
    p = c[c.position != "team"]
    t = c[c.position == "team"]
    j = _jogo(t)
    s = series(j)
    dados = {
        "ano": ano, "liga": LIGA, "fonte": "Oracle's Elixir",
        "fora_da_conta": {"jogos": int(fora.gameid.nunique()), "times": sorted(fora.teamname.unique().tolist()),
                          "de": str(fora.date.min().date()) if len(fora) else None,
                          "ate": str(fora.date.max().date()) if len(fora) else None,
                          "motivo": "CBLOL 2027 Promotion Tournament (Esports Charts): sem etapa no Oracle's Elixir"},
        "totais": totais(p, t, j, s),
        "campeoes": campeoes(p, t, len(j)),
        "jogadores": jogadores(p),
        "times": times(t, j, s),
        "recordes_jogo": recordes_jogo(t, j),
        "horarios": horarios(j),
        "internacionais": internacionais(d, ano, set(t.teamname)),
    }
    dados["audiencia"] = audiencia(ano, dados["totais"]["horas"])
    longo = dados["recordes_jogo"]["mais_longo"]["gameid"]
    rec = dados["jogadores"]["recordes_partida"]
    dados["recordes_jogo"]["recordes_individuais_no_mais_longo"] = {
        "quantos": sum(r["gameid"] == longo for r in rec.values()), "de": len(rec),
        "quais": [k for k, r in rec.items() if r["gameid"] == longo]}
    topo = dados["campeoes"]["mais_escolhido"]["picks"]
    dados["campeoes"]["empatados_mais_escolhido"] = [r["campeao"] for r in dados["campeoes"]["todos"] if r["picks"] == topo]
    gravar_export(f"retro_cblol_{ano}.json", dados, indent=1)
    relatorio(dados)
    return dados


def relatorio(x: dict) -> None:
    tt, ca, jo, ti, rj = x["totais"], x["campeoes"], x["jogadores"], x["times"], x["recordes_jogo"]
    L = [f"# Retrospectiva do CBLOL {x['ano']}", "",
         f"Fonte: Oracle's Elixir, liga CBLOL ({tt['primeiro_dia']} a {tt['ultimo_dia']}). Gerado por `python -m lolflex.retro_cblol {x['ano']}`.", "",
         "## Títulos", ""]
    for nome, e in ti["por_torneio"].items():
        L.append(f"- {nome}: **{e['campeao']}** {e['placar_final']} {e['vice']} ({e['data_final']})")
    L += ["", "## Totais", "",
          f"- {tt['jogos']} jogos em {tt['series']} séries, {tt['dias_de_jogo']} dias; {tt['horas']} horas de jogo ({tt['dias_seguidos']} dias seguidos); média {tt['duracao_media']}",
          f"- {tt['abates']} abates ({tt['abates_por_jogo']} por jogo), {tt['assistencias']} assistências; {tt['pentas']} pentas, {tt['quadras']} quadras",
          f"- Ouro {tt['ouro']:,}; dano {tt['dano']:,}; CS {tt['cs']:,}; wards {tt['wards']:,}".replace(",", "."),
          f"- {tt['dragoes']} dragões ({tt['almas']} almas, {tt['elders']} anciões), {tt['baroes']} barões, {tt['atakhans']} Atakhans, {tt['larvas']} larvas, {tt['torres']} torres",
          f"- Lado azul venceu {tt['lado_azul_wr']}%; patch mais jogado {tt['patch_mais_jogado']['patch']} ({tt['patch_mais_jogado']['jogos']})",
          "", "## Campeões", "",
          f"- {ca['diferentes_escolhidos']} de {ca['total_no_jogo']} escolhidos; {ca['nunca_escolhidos']} nunca; {len(ca['escolhidos_uma_vez'])} uma vez só",
          f"- Mais escolhido: {ca['mais_escolhido']['campeao']} ({ca['mais_escolhido']['picks']}); mais banido: {ca['mais_banido']['campeao']} ({ca['mais_banido']['bans']}); presença: {ca['maior_presenca']['campeao']} ({ca['maior_presenca']['presenca']}%)",
          f"- Maior WR (≥{ca['min_picks_wr']}): {ca['maior_wr']['campeao']} {ca['maior_wr']['wr']}% em {ca['maior_wr']['picks']}; menor: {ca['menor_wr']['campeao']} {ca['menor_wr']['wr']}% em {ca['menor_wr']['picks']}",
          "", "## Jogadores", ""]
    for rot, k in [("Abates", "mais_abates"), ("Mortes", "mais_mortes"), ("Assistências", "mais_assistencias"), ("KDA", "melhor_kda"),
                   ("Pool", "maior_pool"), ("First bloods", "mais_first_bloods")]:
        L.append(f"- {rot}: " + "; ".join(f"{r['jogador']} ({r['time']}) {r.get(k.split('_', 1)[1], '')}" for r in jo[k][:3]))
    L.append("- Pentas: " + "; ".join(f"{r['jogador']} de {r['campeao']} contra {r['contra']} ({r['etapa']}, {r['data']})" for r in jo["pentas"]))
    for rot, k, c in [("Farm no ano", "mais_cs", "cs"), ("Farm por minuto", "maior_cspm", "cspm"), ("Ouro", "mais_ouro", "ouro"),
                      ("Dano", "mais_dano", "dano"), ("Wards colocadas", "mais_wards", "wards"),
                      ("Wards destruídas", "mais_wards_destruidas", "wards_destruidas"), ("Sentinelas", "mais_sentinelas", "sentinelas"),
                      ("Ouro aos 15", "maior_ouro15", "ouro15"), ("Jogos sem morrer", "mais_jogos_sem_morrer", "sem_morrer"),
                      ("Dano em torres", "mais_dano_torres", "dano_torres")]:
        L.append(f"- {rot}: " + "; ".join(f"{r['jogador']} ({r['time']}) {r[c]}" for r in jo[k][:3]))
    du = jo["duplas"]
    L.append("- Dupla mais jogada: " + "; ".join(f"{r['jogador']} de {r['campeao']} {r['vitorias']}-{r['derrotas']}" for r in du["mais_jogadas"][:3]))
    L.append("- Pior dupla (8+ jogos): " + "; ".join(f"{r['jogador']} de {r['campeao']} {r['vitorias']}-{r['derrotas']}" for r in du["pior_wr_8"][:3]))
    L += ["", "## Recordes de uma partida", ""]
    for k, r in jo["recordes_partida"].items():
        L.append(f"- {k}: {r['jogador']} ({r['time']}) de {r['campeao']} contra {r['contra']}: {r['valor']} ({r['etapa']}, {r['data']})")
    L += [f"- Mais longo: {rj['mais_longo']['vencedor']} x {rj['mais_longo']['perdedor']} {rj['mais_longo']['duracao']} ({rj['mais_longo']['etapa']})",
          f"- Mais curto: {rj['mais_curto']['vencedor']} x {rj['mais_curto']['perdedor']} {rj['mais_curto']['duracao']} ({rj['mais_curto']['etapa']})",
          f"- Mais abates: {rj['mais_abates']['vencedor']} x {rj['mais_abates']['perdedor']} {rj['mais_abates']['placar_abates']}",
          "- Maior virada: " + "; ".join(f"aos {v['aos']} {v['time']} perdia por {-v['ouro']} contra {v['contra']} ({v['etapa']})" for v in rj["maior_virada"]),
          "", "## Tabela do ano", ""]
    for r in ti["tabela_ano"]:
        L.append(f"- {r['time']}: {r['vitorias']}-{r['derrotas']} ({r['wr']}%)")
    sq = ti["sequencias"]
    L += [f"- Maior sequência: {sq['maior_vitorias']['time']} {sq['maior_vitorias']['jogos']} vitórias ({sq['maior_vitorias']['de']} a {sq['maior_vitorias']['ate']}); "
          f"{sq['maior_derrotas']['time']} {sq['maior_derrotas']['jogos']} derrotas ({sq['maior_derrotas']['de']} a {sq['maior_derrotas']['ate']})"]
    au = x.get("audiencia")
    if au:
        L += ["", "## Audiência (Esports Charts, com co-streams)", "",
              f"- {_mil(au['horas_assistidas'])} horas assistidas ({au['anos_assistidos']} anos); {au['tempo_no_ar_h']} h no ar, {au['parte_com_jogo_pct']}% com jogo",
              f"- Maior pico: {_mil(au['maior_pico']['pico'])} ({au['maior_pico']['pico_jogo']}, {au['maior_pico']['pico_data']})"]
        for t_ in au["torneios"]:
            L.append(f"- {t_['torneio']}: pico {_mil(t_['pico'])}, média {_mil(t_['media'])}, {_mil(t_['horas_assistidas'])} horas, {t_['tempo_no_ar']} no ar")
    L += ["", "## Lá fora", ""]
    for nome, rs in x["internacionais"].items():
        L.append(f"- {nome}: " + "; ".join(f"{r['time']} {r['vitorias']}-{r['derrotas']}" for r in rs))
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / f"retro_cblol_{x['ano']}.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 2026)
