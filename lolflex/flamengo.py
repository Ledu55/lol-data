"""Flamengo de 2019 contra a história do CBLOL (2016 a 2026). Vira dados/flamengo_2019.json do canal Tira a Prova.

Espinha: Oracle's Elixir (data/oe), só liga brasileira (CBLOL e LTA S), linhas de time. Timelines das duas finais: gol.gg.
- Força na fase de pontos: aproveitamento e ouro aos 15, crus e em desvios-padrão da própria liga naquele split (z), porque
  comparar ouro cru entre épocas mistura meta e nível da liga.
- Chance pelo ouro aos 15: regressão logística em todos os jogos da liga, sem os do Flamengo de 2019.
- Série esperada: chance de ganhar 3 ou mais de 5 jogos, dadas as chances de cada um. É descritiva: supõe jogos independentes.
Rode no WSL: wsl.sh -m lolflex.flamengo [explorar|exportar]
"""
import sys
from itertools import product

import numpy as np
import pandas as pd

from . import golgg
from .config import EXPORT_DIR
from .procedencia import gravar_export
from .worlds import OE_DIR

ANOS = range(2016, 2027)
FLA = "Flamengo"
MIN_JOGOS = 10
FINAIS = {"split1": range(17067, 17072), "split2": range(20112, 20117)}
DIAS = {"split1": "2019-04-13", "split2": "2019-09-07"}


def times() -> pd.DataFrame:
    partes = []
    for ano in ANOS:
        d = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False)
        d = d[d.league.isin(["CBLOL", "LTA S"]) & (d.position == "team")].copy()
        d["ano"] = ano
        partes.append(d)
    d = pd.concat(partes, ignore_index=True)
    d["data"] = pd.to_datetime(d.date)
    d["dia"] = d.date.str[:10]
    adv = d[["gameid", "side", "teamname"]].rename(columns={"side": "lado_adv", "teamname": "adv"})
    d = d.merge(adv, on="gameid")
    return d[d.side != d.lado_adv].sort_values(["data", "game"]).reset_index(drop=True)


def ranking(d: pd.DataFrame) -> pd.DataFrame:
    f = d[(d.playoffs == 0) & d.split.notna()]
    g = f.groupby(["ano", "split", "teamname"]).agg(jogos=("result", "size"), vitorias=("result", "sum"),
                                                    ouro15=("golddiffat15", "mean")).reset_index()
    g = g[g.jogos >= MIN_JOGOS].copy()
    g["aprov"] = g.vitorias / g.jogos
    for c in ("aprov", "ouro15"):
        s = g.groupby(["ano", "split"])[c]
        g[f"z_{c}"] = (g[c] - s.transform("mean")) / s.transform(lambda x: x.std(ddof=0))
    for c in ("aprov", "ouro15", "z_aprov", "z_ouro15"):
        g[f"pos_{c}"] = g[c].rank(ascending=False, method="min").astype("Int64")
    return g


def sequencias(d: pd.DataFrame) -> pd.DataFrame:
    """Maior série de vitórias seguidas de cada time dentro de um ano, fase de pontos e playoffs juntas."""
    out = []
    for (ano, t), s in d.groupby(["ano", "teamname"]):
        n = m = 0
        for r in s.result:
            n = n + 1 if r else 0
            m = max(m, n)
        out.append({"ano": ano, "time": t, "seguidas": m})
    return pd.DataFrame(out).sort_values("seguidas", ascending=False)


def logistica(d: pd.DataFrame) -> np.ndarray:
    """Coeficientes de vitória ~ ouro aos 15 (em mil), por Newton. Sem os jogos do Flamengo de 2019."""
    fora = d[(d.ano == 2019) & d.teamname.str.contains(FLA)].gameid
    b = d[~d.gameid.isin(fora) & d.golddiffat15.notna()]
    x = np.c_[np.ones(len(b)), b.golddiffat15 / 1000]
    y = b.result.to_numpy(float)
    w = np.zeros(2)
    for _ in range(25):
        p = 1 / (1 + np.exp(-x @ w))
        w += np.linalg.solve((x * (p * (1 - p))[:, None]).T @ x, x.T @ (y - p))
    return w


def ganha_serie(ps: list[float]) -> float:
    return float(sum(np.prod([p if r else 1 - p for p, r in zip(ps, rs)])
                     for rs in product((0, 1), repeat=5) if sum(rs) >= 3))


def campeoes(d: pd.DataFrame) -> list[dict]:
    """Último jogo de playoffs de cada bloco (intervalo de mais de 45 dias separa os splits; conferir na imprensa)."""
    p = d[(d.playoffs == 1) & (d.result == 1)].sort_values("data").drop_duplicates("gameid")
    bloco = (p.data.diff().dt.days > 45).cumsum()
    return [{"dia": s.dia.iloc[-1], "campeao": s.teamname.iloc[-1], "vice": s.adv.iloc[-1]} for _, s in p.groupby(bloco)]


def final(d: pd.DataFrame, w: np.ndarray, chave: str) -> dict:
    s = d[(d.dia == DIAS[chave]) & d.teamname.str.contains(FLA)].sort_values("game")
    jogos = []
    for gid, (_, j) in zip(FINAIS[chave], s.iterrows()):
        g = golgg.game(gid)
        lado = next(x["side"] for x in g["players"] if x["player"] == "brTT")
        assert abs(g["length"] - j.gamelength) < 20, f"gol.gg {gid} não é o jogo {j.game}"
        ev = [{"t": e["t"], "fla": e["side"] == lado, "acao": e["action"], "quem": e["actor"], "alvo": e["target"]}
              for e in g["events"]]
        chance = float(1 / (1 + np.exp(-(w[0] + w[1] * j.golddiffat15 / 1000))))
        jogos.append({"jogo": int(j.game), "golgg": gid, "venceu": bool(j.result), "duracao": int(j.gamelength),
                      **{f"ouro{m}": None if pd.isna(j[f"golddiffat{m}"]) else int(j[f"golddiffat{m}"]) for m in (10, 15, 20, 25)},
                      "chance15": round(chance, 3), "abates": int(j.teamkills), "mortes": int(j.teamdeaths),
                      "picks": {p["player"]: p["champion"] for p in g["players"]}, "eventos": ev})
    ps = [j["chance15"] for j in jogos]
    return {"dia": DIAS[chave], "jogos": jogos, "ouro15_medio": round(float(np.mean([j["ouro15"] for j in jogos]))),
            "vitorias_esperadas": round(sum(ps), 2), "chance_serie": round(ganha_serie(ps), 3)}


def mudanca() -> dict:
    """O que mudou entre os splits de 2019, na fase de pontos: pool, duração das vitórias, mortes, e os jogos sem o Luci."""
    d = pd.read_csv(OE_DIR / "2019.csv", low_memory=False)
    d = d[(d.league == "CBLOL") & (d.playoffs == 0)].copy()
    d["min"] = d.gamelength / 60
    d["fla"] = d.teamname.str.contains(FLA)
    out = {}
    for s, x in d.groupby("split"):
        t, j = x[x.position == "team"], x[x.position != "team"]
        pool = j.groupby("teamname").champion.nunique().sort_values(ascending=False)
        fla, liga = t[t.fla], t[~t.fla]
        luci = set(j[j.fla & (j.playername == "Luci")].gameid)
        com, sem = fla[fla.gameid.isin(luci)], fla[~fla.gameid.isin(luci)]
        out[s] = {
            "campeoes_usados": int(pool[pool.index.str.contains(FLA)].iloc[0]),
            "pos_pool": int(list(pool.index.str.contains(FLA)).index(True)) + 1, "n_times": len(pool),
            "min_vitoria": round(float(fla[fla.result == 1]["min"].mean()), 1),
            "min_vitoria_liga": round(float(liga[liga.result == 1]["min"].mean()), 1),
            "mortes": round(float(fla.teamdeaths.mean()), 1), "mortes_liga": round(float(liga.teamdeaths.mean()), 1),
            "com_luci": [int(com.result.sum()), int((com.result == 0).sum())],
            "sem_luci": [int(sem.result.sum()), int((sem.result == 0).sum())],
            "dias_sem_luci": sorted(sem.date.str[:10]),
        }
    return out


SERIES = {"acesso": "2018-04-15", "final_2018": "2018-09-08", "final_2020": "2020-05-09"}


def series() -> dict:
    """Séries do Flamengo fora das duas finais de 2019, com os resultados na ordem dos jogos."""
    out = {}
    for k, dia in SERIES.items():
        d = pd.read_csv(OE_DIR / f"{dia[:4]}.csv", low_memory=False)
        d = d[(d.position == "team") & (d.date.str[:10] == dia)]
        f = d[d.teamname.astype(str).str.contains(FLA)].sort_values("date")
        adv = d[d.gameid.isin(f.gameid) & ~d.teamname.astype(str).str.contains(FLA)].teamname.unique()
        out[k] = {"dia": dia, "adversario": list(adv), "resultados": [bool(x) for x in f.result],
                  "vitorias": int(f.result.sum()), "derrotas": int((f.result == 0).sum())}
    return out


def elenco() -> dict:
    """As duas trocas de novembro de 2018. Jisu e Robo no mesmo split de 2018; esA e Luci no Flamengo, um split depois do outro.
    Para os tops, as métricas de rota contra os outros tops do mesmo split (posição entre eles), para o radar do vídeo."""
    def linha(ano, split, nome):
        d = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False)
        x = d[(d.league == "CBLOL") & (d.split == split) & (d.playoffs == 0) & (d.playername.astype(str).str.lower() == nome.lower())]
        return {"ano": ano, "split": split, "time": x.teamname.iloc[0], "jogos": len(x), "vitorias": int(x.result.sum()),
                "kda": round(float((x.kills.sum() + x.assists.sum()) / x.deaths.sum()), 2), "mortes": round(float(x.deaths.mean()), 2),
                "ouro15": round(float(x.golddiffat15.mean()))}
    out = {"Jisu": linha(2018, "Split 2", "Jisu"), "Robo": linha(2018, "Split 2", "Robo"),
           "esA": linha(2018, "Split 2", "esA"), "Luci": linha(2019, "Split 1", "Luci")}
    d = pd.read_csv(OE_DIR / "2018.csv", low_memory=False)
    tops = d[(d.league == "CBLOL") & (d.split == "Split 2") & (d.playoffs == 0) & (d.position == "top")]
    g = tops.groupby("playername").agg(jogos=("gameid", "size"), k=("kills", "sum"), m=("deaths", "sum"), a=("assists", "sum"),
                                       ouro15=("golddiffat15", "mean"), cs15=("csdiffat15", "mean"), dpm=("dpm", "mean"),
                                       dano=("damageshare", "mean"), mortes=("deaths", "mean"))
    g = g[g.jogos >= 5]
    g["kda"] = (g.k + g.a) / g.m
    metricas = {"kda": False, "ouro15": False, "cs15": False, "dpm": False, "dano": False, "mortes": True}  # True: menor é melhor
    for nome in ("Jisu", "Robo"):
        r = g.loc[nome]
        out[nome]["rota"] = {"n_tops": len(g), **{m: {"valor": round(float(r[m]), 3),
                             "pos": int((g[m] < r[m]).sum() + 1 if menor else (g[m] > r[m]).sum() + 1)} for m, menor in metricas.items()}}
    return out


def quinto_2018() -> dict:
    """O quinto jogo da final contra a KaBuM: ouro do Flamengo por minuto marcado e o primeiro Barão."""
    d = pd.read_csv(OE_DIR / "2018.csv", low_memory=False)
    x = d[(d.position == "team") & (d.date.str[:10] == SERIES["final_2018"]) & d.teamname.astype(str).str.contains(FLA) & (d.game == 5)].iloc[0]
    return {"duracao": int(x.gamelength), "venceu": bool(x.result), "primeiro_barao": bool(x.firstbaron),
            **{f"ouro{m}": int(x[f"golddiffat{m}"]) for m in (10, 15, 20, 25)}}


def barao_ou_anciao() -> dict:
    """Jogos de 2019, todas as ligas, em que um time só fez Ancião e o outro só fez Barão. Aproveitamento de quem fez o Ancião."""
    d = pd.read_csv(OE_DIR / "2019.csv", low_memory=False)
    d = d[d.position == "team"]
    x = d[(d.elders > 0) & (d.opp_elders == 0) & (d.barons == 0) & (d.opp_barons > 0)]
    return {"jogos": len(x), "aprov_anciao": round(float(x.result.mean()), 3)}


def comeco_e_fecho() -> dict:
    """Flamengo, CBLOL: como começava os jogos (2º split de 2018 x 1º de 2019, fase de pontos) e quanto ganhava chegando na frente aos 15
    (2019, fase de pontos em md1 x playoffs em md5). Também a média de campeões por time na liga, por split de 2019."""
    d = pd.concat([pd.read_csv(OE_DIR / f"{a}.csv", low_memory=False).assign(ano=a) for a in (2018, 2019)])
    d = d[d.league == "CBLOL"]
    t = d[(d.position == "team") & d.teamname.astype(str).str.contains(FLA)]
    def comeco(x):
        return {"jogos": len(x), "vitorias": int(x.result.sum()), "ouro15": round(float(x.golddiffat15.mean())),
                **{c: round(float(x[c].mean()), 3) for c in ("firstdragon", "firsttower", "firstblood")}}
    def fecho(x):
        f = x[x.golddiffat15 > 0]
        return {"na_frente15": len(f), "vitorias": int(f.result.sum())}
    p = d[(d.position != "team") & (d.ano == 2019) & (d.playoffs == 0)]
    return {"comeco": {"2018 Split 2": comeco(t[(t.ano == 2018) & (t.split == "Split 2") & (t.playoffs == 0)]),
                       "2019 Split 1": comeco(t[(t.ano == 2019) & (t.split == "Split 1") & (t.playoffs == 0)])},
            "fecho_2019": {"pontos": fecho(t[(t.ano == 2019) & (t.playoffs == 0)]), "playoffs": fecho(t[(t.ano == 2019) & (t.playoffs == 1)])},
            # Só o 1º split de 2019 (nos playoffs o OE deixa o split vazio: separo pela data).
            "fecho_split1": {"pontos": fecho(t[(t.ano == 2019) & (t.split == "Split 1") & (t.playoffs == 0)]),
                             "playoffs": fecho(t[(t.ano == 2019) & (t.playoffs == 1) & (t.date.str[:7] < "2019-06")])},
            "campeoes_por_time_liga": {s: round(float(v), 1) for s, v in p.groupby(["split", "teamname"]).champion.nunique().groupby("split").mean().items()}}


def jogadores_finais() -> dict:
    """Linha de cada jogador do Flamengo nos dez jogos das finais de 2019: ouro aos 15 contra o rival de rota e fatia do ouro e do dano."""
    d = pd.read_csv(OE_DIR / "2019.csv", low_memory=False)
    out = {}
    for k, dia in DIAS.items():
        x = d[(d.date.str[:10] == dia) & (d.position != "team") & d.teamname.astype(str).str.contains(FLA)].sort_values(["game", "position"])
        out[k] = [{"jogo": int(r.game), "jogador": r.playername, "rota": r.position, "campeao": r.champion,
                   "k": int(r.kills), "m": int(r.deaths), "a": int(r.assists),
                   "ouro15": None if pd.isna(r.golddiffat15) else int(r.golddiffat15),
                   "ouro_pct": round(float(r.earnedgoldshare), 3), "dano_pct": round(float(r.damageshare), 3)}
                  for r in x.itertuples()]
    return out


def intz_finais() -> dict:
    """Linha de cada jogador da INTZ nos dez jogos das finais de 2019 (abates, mortes e assistências, campeão)."""
    d = pd.read_csv(OE_DIR / "2019.csv", low_memory=False)
    out = {}
    for k, dia in DIAS.items():
        x = d[(d.date.str[:10] == dia) & (d.position != "team") & d.teamname.astype(str).str.contains("INTZ")].sort_values(["game", "position"])
        out[k] = [{"jogo": int(r.game), "jogador": r.playername, "rota": r.position, "campeao": r.champion,
                   "k": int(r.kills), "m": int(r.deaths), "a": int(r.assists)} for r in x.itertuples()]
    return out


def mundial() -> list[dict]:
    """Jogos do Flamengo no Mundial de 2019 (fase de entrada)."""
    d = pd.read_csv(OE_DIR / "2019.csv", low_memory=False)
    d = d[(d.league == "WLDs") & (d.position == "team")]
    f = d[d.teamname.astype(str).str.contains(FLA)].sort_values("date")
    adv = d[~d.teamname.astype(str).str.contains(FLA)].set_index("gameid").teamname
    return [{"dia": r.date[:10], "adversario": adv.get(r.gameid), "venceu": bool(r.result), "duracao": int(r.gamelength),
             "ouro15": None if pd.isna(r.golddiffat15) else int(r.golddiffat15), "abates": int(r.teamkills), "mortes": int(r.teamdeaths)}
            for r in f.itertuples()]


def estilo_2019() -> dict:
    """Fase de pontos do CBLOL 2019, por split: jogos longos (mais de 35 min) do Flamengo, visão do time contra a liga e
    os campeões mais banidos contra ele."""
    d = pd.read_csv(OE_DIR / "2019.csv", low_memory=False)
    d = d[(d.league == "CBLOL") & (d.playoffs == 0)]
    t = d[d.position == "team"].assign(fla=lambda x: x.teamname.astype(str).str.contains(FLA))
    out = {}
    for s, x in t.groupby("split"):
        f = x[x.fla]
        lo = f[f.gamelength > 35 * 60]
        m = x.groupby("teamname")[["wpm", "wcpm", "vspm", "ckpm"]].mean()
        fl = m[m.index.str.contains(FLA)].iloc[0]
        riv = x[~x.fla & x.gameid.isin(f.gameid)]
        bans = pd.concat([riv[f"ban{n}"] for n in range(1, 6)]).value_counts()
        out[s] = {"longos": {"jogos": len(lo), "vitorias": int(lo.result.sum())},
                  "visao": {c: {"fla": round(float(fl[c]), 2), "liga": round(float(m[c].mean()), 2), "pos": int((m[c] > fl[c]).sum()) + 1}
                            for c in m.columns},
                  "bans_contra": {"jogos": len(riv), "top": [{"campeao": c, "vezes": int(v)} for c, v in bans.head(5).items()]}}
    return out


def bans_finais() -> dict:
    """Bans de cada time em cada jogo das duas finais de 2019."""
    d = pd.read_csv(OE_DIR / "2019.csv", low_memory=False)
    out = {}
    for k, dia in DIAS.items():
        x = d[(d.league == "CBLOL") & (d.position == "team") & (d.date.str[:10] == dia)]
        x = x[x.gameid.isin(x[x.teamname.astype(str).str.contains(FLA)].gameid)].sort_values("game")
        assert len(x) == 10, f"final {k}: esperava 10 linhas de time, achei {len(x)}"
        out[k] = [{"jogo": int(g), **{("fla" if FLA in str(r.teamname) else "intz"): [str(r[f"ban{n}"]) for n in range(1, 6)] for _, r in y.iterrows()}}
                  for g, y in x.groupby("game")]
    return out


def montar() -> dict:
    d = times()
    r = ranking(d)
    w = logistica(d)
    fla = d[(d.ano == 2019) & d.teamname.str.contains(FLA)]
    pontos = fla[fla.playoffs == 0]
    cols = ["ano", "split", "teamname", "jogos", "vitorias", "aprov", "ouro15", "z_aprov", "z_ouro15",
            "pos_aprov", "pos_ouro15", "pos_z_aprov", "pos_z_ouro15"]
    fechar = d[(d.playoffs == 0) & (d.golddiffat15 < 0)].groupby(["ano", "split", "teamname"]).result.agg(["size", "sum"])
    return {
        "n_times_split": len(r),
        "n_jogos": int(d.gameid.nunique()),
        "ranking": r.sort_values("pos_aprov").head(15)[cols].round(3).to_dict("records"),
        "ranking_ouro": r.sort_values("pos_ouro15").head(10)[cols].round(3).to_dict("records"),
        "ranking_z_ouro": r.sort_values("pos_z_ouro15").head(10)[cols].round(3).to_dict("records"),
        "flamengo": r[(r.ano == 2019) & r.teamname.str.contains(FLA)][cols].round(3).to_dict("records"),
        "sequencias": sequencias(d).head(8).to_dict("records"),
        "campeoes": campeoes(d),
        "logistica": [round(float(x), 4) for x in w],
        "atras_aos15": {s: {"jogos": int(v["size"]), "vitorias": int(v["sum"])} for (a, s, t), v in fechar.iterrows()
                        if a == 2019 and FLA in t},
        "derrotas_pontos": [{"dia": x.dia, "adversario": x.adv, "ouro15": int(x.golddiffat15)} for x in pontos[pontos.result == 0].itertuples()],
        "contra_intz": [{"dia": x.dia, "playoffs": bool(x.playoffs), "venceu": bool(x.result), "ouro15": int(x.golddiffat15)}
                        for x in fla[fla.adv.str.contains("INTZ")].itertuples()],
        "finais": {k: final(d, w, k) for k in FINAIS},
        "mudanca": mudanca(),
        "series": series(),
        "elenco": elenco(),
        "quinto_2018": quinto_2018(),
        "barao_ou_anciao": barao_ou_anciao(),
        "comeco_e_fecho": comeco_e_fecho(),
        "jogadores_finais": jogadores_finais(),
        "intz_finais": intz_finais(),
        "mundial": mundial(),
        "estilo_2019": estilo_2019(),
        "bans_finais": bans_finais(),
    }


if __name__ == "__main__":
    j = montar()
    if (sys.argv[1:] or ["explorar"])[0] == "exportar":
        print(gravar_export(EXPORT_DIR / "flamengo_2019.json", j))
    for k, v in j.items():
        if k == "finais":
            for n, f in v.items():
                print(n, {a: b for a, b in f.items() if a != "jogos"})
                for x in f["jogos"]:
                    print("  ", {a: b for a, b in x.items() if a not in ("eventos", "picks")})
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            print(k); print(pd.DataFrame(v).to_string())
        else:
            print(k, v)
