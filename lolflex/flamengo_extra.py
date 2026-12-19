"""Flamengo de 2019: medidas extras para o roteiro (jogos longos, Barão, draft, lado, visão, rotas, dependência, campeões).

Só imprime; o que entrar no vídeo passa para lolflex.flamengo e o export. Fase de pontos do CBLOL 2019, salvo nas finais.
Rode no WSL: wsl.sh -m lolflex.flamengo_extra
"""
import pandas as pd

from . import golgg
from .flamengo import DIAS, FINAIS, FLA
from .worlds import OE_DIR

LONGO = 35 * 60


def carregar() -> tuple[pd.DataFrame, pd.DataFrame]:
    d = pd.read_csv(OE_DIR / "2019.csv", low_memory=False)
    d = d[d.league == "CBLOL"].copy()
    d["fla"] = d.teamname.astype(str).str.contains(FLA)
    return d[d.position == "team"], d[d.position != "team"]


def titulo(s: str) -> None:
    print(f"\n=== {s}")


def longos(t: pd.DataFrame) -> None:
    titulo("Jogos longos (mais de 35 min), fase de pontos")
    p = t[t.playoffs == 0]
    for s, x in p.groupby("split"):
        f = x[x.fla]
        lo, cu = f[f.gamelength > LONGO], f[f.gamelength <= LONGO]
        liga = x[~x.fla & (x.gamelength > LONGO)]
        frente = f[(f.golddiffat15 > 0) & (f.gamelength > LONGO)]
        print(f"{s}: longos {int(lo.result.sum())}-{int((lo.result == 0).sum())} | curtos {int(cu.result.sum())}-{int((cu.result == 0).sum())}"
              f" | % de jogos longos Fla {len(lo) / len(f):.0%}, liga {len(liga) / max(1, len(x[~x.fla])):.0%}"
              f" | longos na frente aos 15: {int(frente.result.sum())}-{int((frente.result == 0).sum())}")
    print("Playoffs 2019 (semis e finais):")
    po = t[(t.playoffs == 1) & t.fla]
    for s, x in po.groupby(po.date.str[:7] < "2019-06"):
        s = "1º split" if s else "2º split"
        lo = x[x.gamelength > LONGO]
        print(f"  {s}: longos {int(lo.result.sum())}-{int((lo.result == 0).sum())}, curtos {int(x[x.gamelength <= LONGO].result.sum())}-{int(((x.gamelength <= LONGO) & (x.result == 0)).sum())}")


def barao(t: pd.DataFrame) -> None:
    titulo("Barão, fase de pontos")
    p = t[t.playoffs == 0]
    for s, x in p.groupby("split"):
        f, l = x[x.fla], x[~x.fla]
        fb, lb = f[f.firstbaron == 1], l[l.firstbaron == 1]
        print(f"{s}: primeiro Barão em {len(fb)}/{len(f)} jogos ({len(fb) / len(f):.0%}), vitória depois dele {fb.result.mean():.0%}"
              f" | liga: vitória com o primeiro Barão {lb.result.mean():.0%} | Barões por jogo Fla {f.barons.mean():.2f}, liga {l.barons.mean():.2f}")
    titulo("O que cada Barão do Flamengo rendeu nas finais (torres e inibidores nos 3 min seguintes; gol.gg)")
    for k, ids in FINAIS.items():
        for n, gid in enumerate(ids, 1):
            g = golgg.game(gid)
            lado = next(x["side"] for x in g["players"] if x["player"] == "brTT")
            ev = g["events"]
            for b in [e for e in ev if e["action"] == "nashor"]:
                meu = b["side"] == lado
                rendeu = [e for e in ev if e["action"] in ("tower", "inhib", "nexus") and e["side"] == b["side"] and b["t"] < e["t"] <= b["t"] + 180]
                print(f"  {k} J{n} {b['t'] // 60}:{b['t'] % 60:02d} {'FLA ' if meu else 'INTZ'}: "
                      f"{sum(e['action'] == 'tower' for e in rendeu)} torres, {sum(e['action'] == 'inhib' for e in rendeu)} inib"
                      f"{', NEXUS' if any(e['action'] == 'nexus' for e in rendeu) else ''}")


def draft(t: pd.DataFrame, j: pd.DataFrame) -> None:
    titulo("Draft e lado nas finais")
    for k, dia in DIAS.items():
        x = t[t.date.str[:10] == dia].sort_values(["game", "fla"])
        for g, y in x.groupby("game"):
            f, i = y[y.fla].iloc[0], y[~y.fla].iloc[0]
            pk = j[(j.gameid == f.gameid)].sort_values("participantid")
            picks = lambda fl: ", ".join(pk[pk.fla == fl].sort_values("position").pipe(lambda z: z.playername + ":" + z.champion))
            print(f"  {k} J{g} Fla {f.side} {'V' if f.result else 'D'} 1ºpick {'Fla' if f.firstPick == 1 else 'INTZ'}"
                  f"\n     bans Fla: {', '.join(str(f[f'ban{b}']) for b in range(1, 6))}\n     bans INTZ: {', '.join(str(i[f'ban{b}']) for b in range(1, 6))}"
                  f"\n     Fla: {picks(True)}\n     INTZ: {picks(False)}")
    titulo("Bans contra o Flamengo, temporada (campeões que os rivais mais baniram)")
    for s, x in t.groupby("split"):
        riv = x[~x.fla & x.gameid.isin(x[x.fla].gameid)]
        b = pd.concat([riv[f"ban{n}"] for n in range(1, 6)]).value_counts().head(8)
        print(f"  {s} ({len(riv)} jogos):", ", ".join(f"{c} {v}" for c, v in b.items()))


def lado(t: pd.DataFrame) -> None:
    titulo("Lado do mapa, fase de pontos")
    for s, x in t[t.playoffs == 0].groupby("split"):
        f = x[x.fla]
        print(f"  {s}: " + " | ".join(f"{sd} {int(y.result.sum())}-{int((y.result == 0).sum())}" for sd, y in f.groupby("side"))
              + f" | liga azul {x[~x.fla & (x.side == 'Blue')].result.mean():.0%}")


def visao(t: pd.DataFrame) -> None:
    titulo("Visão por minuto (time), fase de pontos: Fla, média da liga, posição entre 8")
    for s, x in t[t.playoffs == 0].groupby("split"):
        m = x.groupby("teamname")[["wpm", "wcpm", "vspm", "ckpm", "team kpm"]].mean()
        fl = m[m.index.str.contains(FLA)].iloc[0]
        print(f"  {s}: " + " | ".join(f"{c} {fl[c]:.2f} (liga {m[c].mean():.2f}, {int((m[c] > fl[c]).sum()) + 1}º)" for c in m.columns))


def rotas(j: pd.DataFrame) -> None:
    titulo("Rotas do Flamengo, fase de pontos: médias por jogador")
    f = j[j.fla & (j.playoffs == 0)]
    cols = ["golddiffat10", "golddiffat15", "csdiffat15", "xpdiffat15", "earnedgoldshare", "damageshare", "kills", "deaths", "assists"]
    print(f.groupby(["split", "position", "playername"])[cols].mean().round(3).to_string())
    titulo("Fatias de ouro e dano por jogador nas finais (média dos 5 jogos)")
    x = j[j.fla & j.date.str[:10].isin(DIAS.values())]
    print(x.groupby([x.date.str[:10], "position", "playername"])[["earnedgoldshare", "damageshare", "golddiffat15", "kills", "deaths"]].mean().round(3).to_string())


def campeoes(j: pd.DataFrame) -> None:
    titulo("Campeões mais usados por jogador, fase de pontos (jogos, vitórias)")
    f = j[j.fla & (j.playoffs == 0)]
    for (s, p), x in f.groupby(["split", "playername"]):
        c = x.groupby("champion").result.agg(["size", "sum"]).sort_values("size", ascending=False).head(4)
        print(f"  {s} {p}: " + ", ".join(f"{ch} {int(r['size'])}j {int(r['sum'])}V" for ch, r in c.iterrows()))


if __name__ == "__main__":
    t, j = carregar()
    longos(t); barao(t); draft(t, j); lado(t); visao(t); rotas(j); campeoes(j)
