"""T1 nos Mundiais de 2023 a 2026: o time e a dupla Oner x Keria. Vira src/data/t1_*.json para o vídeo
o-jogador-que-quebrou-as-estatisticas-do-worlds. Espinha: Oracle's Elixir, Main Event (mesmo corte do worlds.py).
Rode no WSL: wsl.sh -m lolflex.t1 [explorar]
"""
import sys

import pandas as pd

from .worlds import INICIO_MAIN, OE_DIR

ANOS_T1 = range(2023, 2027)
NOMES_T1 = ["T1", "SK Telecom T1"]


def carregar(anos=ANOS_T1) -> pd.DataFrame:
    partes = []
    for ano in anos:
        df = pd.read_csv(OE_DIR / f"{ano}.csv", low_memory=False)
        df = df[(df["league"] == "WLDs") & (df["date"] >= INICIO_MAIN[ano])].copy()
        df["ano"] = ano
        partes.append(df)
    df = pd.concat(partes, ignore_index=True)
    df["minutos"] = df["gamelength"] / 60
    return df


def explorar() -> None:
    df = carregar()
    t1 = df[df["teamname"].isin(NOMES_T1)]
    jog = t1[t1["position"] != "team"]
    print(jog.groupby(["ano", "position", "playername"]).size().to_string())
    tm = t1[t1["position"] == "team"]
    print(tm.groupby("ano").agg(jogos=("result", "size"), vit=("result", "sum"), min=("minutos", "mean")).to_string())


if __name__ == "__main__":
    {"explorar": explorar}[(sys.argv[1:] or ["explorar"])[0]]()
