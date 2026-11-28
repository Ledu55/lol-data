"""Partidas do cenário profissional (CBLOL e LCK) a partir do Oracle's Elixir.

Jogos de campeonato rodam em servidores de torneio que a Riot API pública não alcança. O Oracle's Elixir
publica um CSV por ano, com uma linha por jogador por partida e o placar parcial aos 10, 15, 20 e 25 minutos.
Os CSVs brutos ficam em data/oe/ e não entram no dataset público: a redistribuição é do Oracle's Elixir.
"""
import re
from pathlib import Path

import pandas as pd
import requests
from tqdm import tqdm

from .config import DATA_DIR

OE_FOLDER = "1gLSw0RLjBbtaNy0dgnGQDAZOHIgCe-HH"
OE_DIR = DATA_DIR / "oe"
PLAYERS_PATH = DATA_DIR / "pro_players.parquet"

# Em 2025 o CBLOL virou a conferência sul da LTA (com times de fora do Brasil); CD é a segunda divisão.
LEAGUES = ("CBLOL", "CBLOLA", "CD", "LTA S", "LTA", "LCK", "LCKC")
BASE_COLS = ["gameid", "datacompleteness", "url", "league", "year", "split", "playoffs", "date", "game",
             "patch", "side", "position", "playername", "playerid", "teamname", "teamid", "champion",
             "gamelength", "result", "kills", "deaths", "assists", "teamkills", "teamdeaths"]
MINUTES = (10, 15, 20, 25)
AT_STATS = ("kills", "deaths", "assists", "gold", "cs", "golddiff", "csdiff",
            "opp_kills", "opp_deaths", "opp_assists")
AT_COLS = [f"{s}at{m}" for m in MINUTES for s in AT_STATS]


def oe_files() -> dict[int, str]:
    """Ano -> ID do arquivo no Google Drive do Oracle's Elixir."""
    html = requests.get("https://drive.google.com/embeddedfolderview", params={"id": OE_FOLDER},
                        timeout=30).text
    pairs = re.findall(r'file/d/([\w-]+).*?flip-entry-title">(\d{4})_LoL_esports_match_data', html, re.S)
    return {int(year): file_id for file_id, year in pairs}


def _download(file_id: str, dest: Path) -> None:
    tmp = dest.with_suffix(".part")
    with requests.get("https://drive.usercontent.google.com/download", stream=True, timeout=60,
                      params={"id": file_id, "export": "download", "confirm": "t"}) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    # O Drive responde 200 com uma página HTML quando a cota de download estoura.
    if not tmp.read_bytes()[:6] == b"gameid":
        tmp.unlink()
        raise RuntimeError(f"{dest.name}: o Drive não devolveu um CSV (cota de download?)")
    tmp.replace(dest)


def download(years: list[int], refresh: bool = False) -> None:
    """Baixa os CSVs que faltam. --refresh rebaixa os anos pedidos (o do ano corrente muda toda semana)."""
    OE_DIR.mkdir(parents=True, exist_ok=True)
    files = oe_files()
    for year in tqdm(years, desc="Oracle's Elixir"):
        dest = OE_DIR / f"{year}.csv"
        if year not in files:
            print(f"{year}: não está na pasta do Oracle's Elixir")
        elif refresh or not dest.exists():
            _download(files[year], dest)


def build() -> pd.DataFrame:
    """Linhas jogador-partida de CBLOL, LCK e das ligas de base, de todos os anos baixados."""
    frames = []
    for path in sorted(OE_DIR.glob("*.csv")):
        df = pd.read_csv(path, usecols=lambda c: c in BASE_COLS or c in AT_COLS, low_memory=False)
        frames.append(df[df.league.isin(LEAGUES) & (df.position != "team")])
    players = pd.concat(frames, ignore_index=True).reindex(columns=BASE_COLS + AT_COLS)
    players["date"] = pd.to_datetime(players.date)
    players.to_parquet(PLAYERS_PATH, index=False)
    return players
