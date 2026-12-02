"""Zest: o leque de campeões e o counter pick. A LØS deixava o Zest escolher depois do top rival?
E os números dele mudam quando escolhe depois? Short derivado do vídeo zest. Vira reports/zest_counter.md.
Fonte: Oracle's Elixir; a ordem do draft sai de pick1..pick5 das linhas de time e do lado.
Rode no WSL: wsl.sh -m lolflex.zest_counter [explorar|conferir|exportar]
"""
import sys

import pandas as pd

from .worlds import OE_DIR
from .zest import ZEST

# Ordem global do draft: quem tem a 1ª escolha pega 1, 4, 5, 8, 9; o outro, 2, 3, 6, 7, 10. Desde 2026 a 1ª escolha
# não é sempre do lado azul (o gol.gg mostrou isso), então vale a coluna firstPick, não o lado.
ORDEM = {1: [1, 4, 5, 8, 9], 0: [2, 3, 6, 7, 10]}


def carregar(anos=(2024, 2025, 2026)) -> pd.DataFrame:
    partes = []
    for ano in anos:
        d = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False)
        d["ano"] = ano
        partes.append(d)
    return pd.concat(partes, ignore_index=True)


def ordem_dos_campeoes(d: pd.DataFrame) -> pd.DataFrame:
    """gameid, side, champion -> posição global no draft (1 a 10)."""
    t = d[d["position"] == "team"]
    linhas = []
    for _, r in t.iterrows():
        if pd.isna(r["firstPick"]):
            continue
        for k, n in enumerate(ORDEM[int(r["firstPick"])]):
            c = r.get(f"pick{k + 1}")
            if isinstance(c, str):
                linhas.append((r["gameid"], r["side"], c, n))
    return pd.DataFrame(linhas, columns=["gameid", "side", "champion", "ordem"])


def tops(d: pd.DataFrame) -> pd.DataFrame:
    o = ordem_dos_campeoes(d)
    p = d[d["position"] == "top"].merge(o, on=["gameid", "side", "champion"], how="left")
    riv = p[["gameid", "side", "champion", "ordem"]].rename(columns={"champion": "rival_champ", "ordem": "rival_ordem"})
    riv["side"] = riv["side"].map({"Blue": "Red", "Red": "Blue"})
    p = p.merge(riv, on=["gameid", "side"], how="left")
    p = p.dropna(subset=["ordem", "rival_ordem"]).copy()  # sem a ordem dos dois, o jogo sai da conta
    p["depois"] = p["ordem"] > p["rival_ordem"]  # escolheu depois do top rival (não quer dizer counter)
    return p


def conferir_golgg() -> None:
    """Confere a ordem do Oracle's Elixir com o draft do gol.gg nos jogos da LØS no Mundial 2026 (ids em cache)."""
    import json
    import re
    import urllib.request
    from .config import DATA_DIR

    ids = json.loads((DATA_DIR / "golgg" / "worlds2026_main_ids.json").read_text(encoding="utf8"))
    norm = lambda c: re.sub(r"[^a-z]", "", str(c).lower())
    p = tops(carregar((2026,)))
    p = p[p["league"] == "WLDs"]
    chave = {frozenset(norm(c) for c in g["champion"]): gid for gid, g in
             carregar((2026,)).query("league == 'WLDs' and position != 'team'").groupby("gameid")}
    iguais = total = 0
    for i in ids:
        jogo = json.loads((DATA_DIR / "golgg" / f"{i}.json").read_text(encoding="utf8"))
        if not any(t["team"] == "Los Grandes" for t in jogo["teams"]):
            continue
        cache = DATA_DIR / "golgg" / f"draft_{i}.json"
        if not cache.exists():
            req = urllib.request.Request(f"https://gol.gg/game/stats/{i}/page-game/", headers={"User-Agent": "Mozilla/5.0 (lol-data, pesquisa aberta)"})
            t = urllib.request.urlopen(req, timeout=60).read().decode("utf8", "replace")
            t = re.sub(r"<script.*?</script>", "", t, flags=re.S)
            blocos = re.findall(r'col-2">Picks(.*?)</div>\s*<div class="col-10">(.*?)</div>', t, flags=re.S)
            draft = [{"primeira": "First Pick" in a, "picks": re.findall(r"alt='([^']+)'", b)} for a, b in blocos]
            cache.write_text(json.dumps(draft), encoding="utf8")
            import time; time.sleep(2)
        draft = json.loads(cache.read_text(encoding="utf8"))
        ordem = {}
        for time_ in draft:
            for c, n in zip(time_["picks"], ORDEM[1 if time_["primeira"] else 0]):
                ordem[norm(c)] = n
        gid = chave.get(frozenset(ordem))
        if gid is None:
            print(i, "sem par no OE"); continue
        for _, r in p[p["gameid"] == gid].iterrows():
            gg = ordem[norm(r["champion"])]
            total += 1; iguais += gg == r["ordem"]
            if gg != r["ordem"]:
                print(i, r["playername"], r["champion"], "OE", r["ordem"], "gol.gg", gg)
    print(f"ordem do top igual nas duas fontes: {iguais}/{total}")


def bans_no_leque(d: pd.DataFrame, liga="CBLOL", ano=2026, min_jogos=2, min_liga=20) -> pd.DataFrame:
    """Por top da liga: quantos bans do time rival por jogo caíram em campeões do leque dele (jogados >= min_jogos vezes
    por ele no ano). Base: quantas vezes esses mesmos campeões são banidos por jogo nos jogos da liga sem esse top."""
    d = d[(d["ano"] == ano) & (d["league"] == liga)]
    t = d[d["position"] == "team"][["gameid", "side"] + [f"ban{k}" for k in range(1, 6)]]
    rival = t.copy()
    rival["side"] = rival["side"].map({"Blue": "Red", "Red": "Blue"})
    bans_rivais = {(r.gameid, r.side): {getattr(r, f"ban{k}") for k in range(1, 6)} for r in rival.itertuples()}
    # Base por time: os 5 bans de cada time, em cada jogo, comparáveis aos 5 bans do rival.
    bans_time = [(r.gameid, {getattr(r, f"ban{k}") for k in range(1, 6)}) for r in t.itertuples()]
    tops_ = d[d["position"] == "top"]
    linhas = []
    for pid, j in tops_.groupby("playerid"):
        if len(j) < min_liga:
            continue
        vc = j["champion"].value_counts()
        leque = set(vc[vc >= min_jogos].index)
        nos_rivais = [len(leque & bans_rivais.get((r.gameid, r.side), set())) for r in j.itertuples()]
        meus = set(j["gameid"])
        outros = [b for g, b in bans_time if g not in meus]
        base = sum(len(leque & b) for b in outros) / max(len(outros), 1)
        linhas.append({"top": j["playername"].iloc[0], "jogos": len(j), "leque": len(leque),
                       "bans_rivais_no_leque": sum(nos_rivais) / len(j), "base_por_time": base,
                       "razao": (sum(nos_rivais) / len(j)) / base if base else float("nan"),
                       "jogos_com_ban_no_leque": sum(n > 0 for n in nos_rivais) / len(j)})
    return pd.DataFrame(linhas).sort_values("bans_rivais_no_leque", ascending=False)


def leque_dos_tops(d: pd.DataFrame, liga="CBLOL", ano=2026, min_liga=20, amostra=20, n=2000) -> pd.DataFrame:
    """Leque de cada top da liga. Quem joga mais tende a usar mais campeões, então a comparação justa é por rarefação:
    campeões distintos esperados em `amostra` jogos sorteados. 'efetivos' = 1/soma(p²) (Simpson inverso):
    quantos campeões igualmente usados dariam a mesma concentração."""
    import numpy as np
    rng = np.random.default_rng(0)
    t = d[(d["ano"] == ano) & (d["league"] == liga) & (d["position"] == "top")]
    linhas = []
    for pid, j in t.groupby("playerid"):
        if len(j) < min_liga:
            continue
        vc = j["champion"].value_counts()
        pr = vc / vc.sum()
        champs = j["champion"].to_numpy()
        rare = np.mean([len(set(rng.choice(champs, amostra, replace=False))) for _ in range(n)])
        top3 = set(vc.index[:3])
        principal, resto = j[j["champion"].isin(top3)], j[~j["champion"].isin(top3)]
        linhas.append({"top": j["playername"].iloc[0], "jogos": len(j), "campeoes": len(vc),
                       f"em_{amostra}_jogos": rare, "efetivos": 1 / (pr ** 2).sum(),
                       "top3_parcela": vc.iloc[:3].sum() / len(j), "vit": j["result"].mean(),
                       "vit_top3": principal["result"].mean(), "vit_resto": resto["result"].mean(),
                       "gd15_top3": principal["golddiffat15"].mean(), "gd15_resto": resto["golddiffat15"].mean()})
    return pd.DataFrame(linhas).sort_values(f"em_{amostra}_jogos", ascending=False)


def explorar() -> None:
    d = carregar()
    p = tops(d)
    print("linhas com ordem:", len(p))
    z = p[p["playerid"] == ZEST]
    print(z.groupby(["ano", "league"]).agg(jogos=("result", "size"), depois=("depois", "mean"),
                                           vit=("result", "mean"), campeoes=("champion", "nunique")).to_string())
    z26 = z[z["ano"] == 2026]
    print(z26.groupby("champion").agg(jogos=("result", "size"), vit=("result", "mean"), depois=("depois", "mean"))
          .sort_values("jogos", ascending=False).to_string())
    print(z26.groupby("depois").agg(jogos=("result", "size"), vit=("result", "mean"), gd15=("golddiffat15", "mean"),
                                     csd15=("csdiffat15", "mean"), dpm=("dpm", "mean")).to_string())
    # Permutação: a diferença de ouro aos 15 entre escolher depois e antes é maior que o acaso?
    import numpy as np
    x = z26.dropna(subset=["golddiffat15"])
    dif = x[x["depois"]]["golddiffat15"].mean() - x[~x["depois"]]["golddiffat15"].mean()
    rng = np.random.default_rng(0)
    v, f = x["golddiffat15"].to_numpy(), x["depois"].to_numpy()
    sims = [v[g].mean() - v[~g].mean() for g in (rng.permutation(f) for _ in range(10000))]
    print(f"gd15 depois - antes: {dif:.0f}; p bicaudal {np.mean(np.abs(sims) >= abs(dif)):.3f}; n={len(x)}")
    print(bans_no_leque(d).round(2).to_string(index=False))
    print(leque_dos_tops(d).round(2).to_string(index=False))
    br = p[(p["ano"] == 2026) & (p["league"] == "CBLOL")]
    print(br.groupby("playername").agg(jogos=("result", "size"), depois=("depois", "mean"),
                                       campeoes=("champion", "nunique")).query("jogos >= 20")
          .sort_values("depois", ascending=False).to_string())


def _linhas(df: pd.DataFrame) -> list[dict]:
    return [{k: (round(float(v), 3) if isinstance(v, float) else (int(v) if hasattr(v, "item") and not isinstance(v, str) else v))
             for k, v in r.items()} for r in df.to_dict("records")]


def exportar() -> None:
    """src/data/zest_counter.json para o short. Só o CBLOL 2026 (onde estão 96 dos jogos de 2026 dele)."""
    import numpy as np
    from .procedencia import gravar_export

    d = carregar((2026,))
    p = tops(d)
    br = p[p["league"] == "CBLOL"]
    z = br[br["playerid"] == ZEST]
    por_top = (br.groupby("playerid").agg(top=("playername", "first"), jogos=("result", "size"), depois=("depois", "mean"))
               .query("jogos >= 20").sort_values("depois", ascending=False).reset_index(drop=True))
    x = z.dropna(subset=["golddiffat15"])
    v, f = x["golddiffat15"].to_numpy(), x["depois"].to_numpy()
    dif = v[f].mean() - v[~f].mean()
    rng = np.random.default_rng(0)
    sims = np.array([v[g].mean() - v[~g].mean() for g in (rng.permutation(f) for _ in range(10000))])
    lados = {}
    for nome, grupo in (("antes", z[~z["depois"]]), ("depois", z[z["depois"]])):
        lados[nome] = {"jogos": len(grupo), "vitorias": round(grupo["result"].mean(), 3),
                       "gd15": round(grupo["golddiffat15"].mean()), "csd15": round(grupo["csdiffat15"].mean(), 1)}
    campeoes = (z.groupby("champion").agg(jogos=("result", "size"), vitorias=("result", "mean"), depois=("depois", "mean"),
                                          gd15=("golddiffat15", "mean"))
                .sort_values(["jogos", "vitorias"], ascending=False).reset_index())
    bans = bans_no_leque(d).reset_index(drop=True)
    leque = leque_dos_tops(d).reset_index(drop=True)
    out = {
        "fonte": "Oracle's Elixir, CBLOL 2026; ordem do draft por pick1..pick5 e firstPick",
        "conferencia": {"jogos": 10, "tops": 20, "iguais": 20,
                        "como": "ordem dos dois tops conferida com o draft do gol.gg nos 10 jogos da LØS no Mundial 2026"},
        "aviso": "'depois' = escolheu depois do top rival; não quer dizer counter. Jogos sem ordem saem da conta.",
        "draft": {"jogos": len(z), "depois": round(z["depois"].mean(), 3),
                  "posto": int(por_top.index[por_top["top"] == "Zest"][0] + 1), "de": len(por_top),
                  "mediana": round(por_top["depois"].median(), 3), "tops": _linhas(por_top)},
        "desempenho": {**lados, "diferenca_gd15": round(dif), "p_permutacao": round(float(np.mean(np.abs(sims) >= abs(dif))), 3)},
        "campeoes": _linhas(campeoes),
        "bans": {"como": "bans do time rival por jogo em campeões que o top jogou 2+ vezes; base = bans de um time qualquer "
                         "nesses campeões nos jogos sem ele; razao = rivais / base",
                 "tops": _linhas(bans)},
        "leque": {"como": "em_20_jogos = campeões distintos esperados em 20 jogos sorteados; efetivos = 1/soma(p²); "
                          "top3 = os 3 campeões mais jogados",
                  "tops": _linhas(leque)},
    }
    gravar_export("zest_counter.json", out, extra={"janela": "Oracle's Elixir 2026, CBLOL"}, indent=1, allow_nan=False)
    print("zest_counter.json")


if __name__ == "__main__":
    {"explorar": explorar, "conferir": conferir_golgg, "exportar": exportar}[(sys.argv[1:] or ["explorar"])[0]]()
