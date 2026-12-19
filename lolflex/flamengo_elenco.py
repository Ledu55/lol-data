"""Flamengo 2018 a 2019: trocas de elenco (Jisu x Robo, esA x Luci), a final de 2018 e o peso de Barão e Dragão Ancião em 2019.

Só imprime. Rode no WSL: wsl.sh -m lolflex.flamengo_elenco
"""
import pandas as pd

from .worlds import OE_DIR

COLS = ["champion", "kills", "deaths", "assists", "kda", "dpm", "damageshare", "golddiffat15", "xpdiffat15", "csdiffat15", "kp", "vspm", "wpm"]


def ler(ano: int) -> pd.DataFrame:
    d = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False)
    d["kp"] = (d.kills + d.assists) / d.teamkills
    d["kda"] = d.kills + d.assists
    return d


def jogador(d: pd.DataFrame, nome: str, time: str, **f) -> None:
    x = d[(d.playername.astype(str).str.lower() == nome.lower()) & d.teamname.astype(str).str.contains(time)]
    for (lg, sp, po), s in x.groupby(["league", "split", "playoffs"], dropna=False):
        print(f"{nome:6} {lg} {sp} po={po} j={len(s)} v={int(s.result.sum())} KDA={(s.kills.sum()+s.assists.sum())/max(1,s.deaths.sum()):.2f} "
              f"mortes={s.deaths.mean():.2f} kp={s.kp.mean():.2f} ouro15={s.golddiffat15.mean():.0f} xp15={s.xpdiffat15.mean():.0f} "
              f"dano%={s.damageshare.mean():.3f} vspm={s.vspm.mean():.2f} campeoes={s.champion.nunique()} {dict(s.champion.value_counts().head(5))}")


def liga(d: pd.DataFrame, pos: str) -> None:
    x = d[(d.league == "CBLOL") & (d.position == pos) & (d.playoffs == 0)]
    g = x.groupby(["split", "playername", "teamname"], dropna=False).agg(j=("result", "size"), v=("result", "sum"), k=("kills", "sum"), a=("assists", "sum"),
        m=("deaths", "sum"), kp=("kp", "mean"), ouro15=("golddiffat15", "mean"), dano=("damageshare", "mean")).reset_index()
    g["KDA"] = (g.k + g.a) / g.m
    print(g[g.j >= 8].sort_values(["split", "KDA"], ascending=[True, False]).round(2).to_string())


def main() -> None:
    a18, a19 = ler(2018), ler(2019)
    print("ligas 2018 com Flamengo:", a18[a18.teamname.astype(str).str.contains("Flamengo")].groupby(["league", "split", "playoffs"], dropna=False).gameid.nunique())
    for n in ("Jisu", "esA"):
        jogador(a18, n, "")
    for n in ("Robo", "Luci"):
        jogador(a18, n, ""); jogador(a19, n, "")
    for p in ("top", "sup"):
        liga(a18, p); liga(a19, p)
    f = a18[a18.date.str[:10] == "2018-09-08"]
    f = f[f.league.astype(str).str.contains("CBLOL|CBLoL")]
    t = f[f.position == "team"]
    print(t[["date", "game", "teamname", "result", "gamelength", "teamkills", "teamdeaths", "towers", "barons", "elders", "dragons", "firstbaron",
             "golddiffat10", "golddiffat15", "golddiffat20", "golddiffat25"]].to_string())
    print(f[f.position != "team"][["game", "teamname", "position", "playername", "champion", "kills", "deaths", "assists", "result", "golddiffat15", "totalgold", "damageshare"]].to_string())
    for nome, d in (("2018+2019 todas", pd.concat([a18, a19])), ("CBLOL 2018+2019", pd.concat([a18, a19]).query("league=='CBLOL'")), ("2019 todas", a19)):
        x = d[(d.position == "team") & (d.datacompleteness == "complete")]
        b = x[(x.barons > 0)]; so_b = x[(x.barons > 0) & (x.opp_barons == 0)]; so_e = x[(x.elders > 0) & (x.opp_elders == 0)]
        eb = x[(x.elders > 0) & (x.opp_elders == 0) & (x.barons == 0) & (x.opp_barons > 0)]
        print(nome, "jogos", x.gameid.nunique(), "| só eles fizeram Barão", len(so_b), round(so_b.result.mean(), 3), "| só eles fizeram Ancião", len(so_e), round(so_e.result.mean(), 3),
              "| Ancião contra Barão", len(eb), round(eb.result.mean(), 3) if len(eb) else None)


if __name__ == "__main__":
    main()
