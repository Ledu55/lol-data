"""Flamengo de 2018 e 2019: elenco, escalação e jeito de jogar split a split (Oracle's Elixir). Só imprime.
wsl.sh -m lolflex.flamengo_splits"""
import pandas as pd

from .worlds import OE_DIR

pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 200)


def main() -> None:
    d = pd.concat([pd.read_csv(OE_DIR / f"{a}.csv", low_memory=False).assign(ano=a) for a in (2018, 2019)])
    ids = d[d.teamname.astype(str).str.contains("Flamengo")].gameid.unique()
    f = d[d.teamname.astype(str).str.contains("Flamengo")].copy()
    f["min"] = f.gamelength / 60
    k = ["ano", "league", "split", "playoffs"]
    f["split"] = f.split.fillna("-")
    print("jogos", len(ids))
    print(f[f.position != "team"].groupby(k + ["position", "playername"]).agg(
        j=("result", "size"), v=("result", "sum"), ini=("date", "min"), fim=("date", "max")).to_string())
    t = f[f.position == "team"]
    cols = {"result": "mean", "min": "mean", "golddiffat15": "mean", "firstblood": "mean", "firstdragon": "mean",
            "firstherald": "mean", "firstbaron": "mean", "firsttower": "mean", "teamkills": "mean", "teamdeaths": "mean",
            "barons": "mean", "opp_barons": "mean", "visionscore": "mean"}
    print(t.groupby(k).agg(cols).round(2).to_string())
    print(t.groupby(k + ["result"])["min"].agg(["size", "mean"]).round(1).to_string())
    p = f[(f.ano == 2019) & (f.position != "team") & (f.league == "CBLOL")]
    print(p.groupby(["split", "position", "playername"])[["golddiffat15", "kills", "deaths", "assists", "damageshare", "dpm"]]
          .mean().round(2).to_string())
    c = p.groupby(["split", "position", "champion"]).result.agg(["size", "sum"]).reset_index()
    for (s, pos), g in c.groupby(["split", "position"]):
        g = g.sort_values("size", ascending=False)
        print(s, pos, len(g), "campeões:", ", ".join(f"{r.champion} {r['size']}j{r['sum']}v" for _, r in g.head(7).iterrows()))
    for s, g in t[(t.ano == 2019) & (t.league == "CBLOL")].groupby("split"):
        print(s, " ".join(f"{r.date[5:10]}{'V' if r.result else 'D'}" for r in g.sort_values("date").itertuples()))
    liga = d[(d.ano == 2019) & (d.league == "CBLOL") & (d.position == "team") & (d.playoffs == 0)].copy()
    liga["min"] = liga.gamelength / 60
    liga["fla"] = liga.teamname.str.contains("Flamengo")
    print(liga[liga.result == 1].groupby(["split", "fla"])["min"].agg(["size", "mean", "median"]).round(1).to_string())
    print(liga.groupby(["split", "fla"])[["teamkills", "teamdeaths", "firstblood", "firstdragon"]].mean().round(2).to_string())
    n = d[(d.ano == 2019) & (d.league == "CBLOL") & (d.position != "team") & (d.playoffs == 0)]
    print(n.groupby(["split", "teamname"]).champion.nunique().unstack(0).to_string())


if __name__ == "__main__":
    main()
