"""Carreira de um jogador profissional pelos scoreboards do Leaguepedia (Cargo API).

O Oracle's Elixir não tem os playoffs do CBLOL de 2016 a 2019 nem nada antes de 2016. O Leaguepedia tem o
scoreboard de cada partida desde 2014: campeão, KDA, ouro, CS e (quase sempre) dano aos campeões, mas não
tem tempos de morte nem diferenças aos 10/15 minutos.

Para calcular fatias do time e comparar com o adversário, guardamos as 10 linhas de cada partida do jogador.
A API limita com rigor as requisições anônimas. Com LEAGUEPEDIA_USER e LEAGUEPEDIA_PASSWORD no .env (uma
senha de bot criada em https://lol.fandom.com/wiki/Special:BotPasswords), a coleta entra na conta e o limite é bem
maior. Cada resposta fica em cache em data/leaguepedia/, e um "ratelimited" espera e repete poucas vezes: insistir
por muito tempo só prolonga o bloqueio.
"""
import hashlib
import json
import logging
import os
import time

import pandas as pd
import requests

from .config import DATA_DIR

API = "https://lol.fandom.com/api.php"
HEADERS = {"User-Agent": "lol-data (pesquisa aberta, github.com/Ledu55/lol-data)"}
CACHE_DIR = DATA_DIR / "leaguepedia"
PAGE = 500
PAUSE = 4.0  # segundos entre requisições novas

PLAYER_FIELDS = ("GameId,Link,Name,Team,TeamVs,Side,Role,Champion,Kills,Deaths,Assists,Gold,CS,"
                 "DamageToChampions,VisionScore,PlayerWin,OverviewPage,DateTime_UTC")
GAME_FIELDS = ("GameId,MatchId,N_GameInMatch,OverviewPage,Tournament,DateTime_UTC,Gamelength_Number,Patch,"
               "Team1,Team2,WinTeam,Team1Kills,Team2Kills,Team1Gold,Team2Gold")
PLAYOFF_WORDS = ("Playoffs", "Post-Season", "Regional Finals", "Finals")
NUMERIC = ["Kills", "Deaths", "Assists", "Gold", "CS", "DamageToChampions", "VisionScore"]

log = logging.getLogger(__name__)
_session: requests.Session | None = None


def _sessao() -> requests.Session:
    """Sessão HTTP, autenticada quando há senha de bot no .env."""
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update(HEADERS)
        user, password = os.getenv("LEAGUEPEDIA_USER"), os.getenv("LEAGUEPEDIA_PASSWORD")
        if user and password:
            token = _session.get(API, params={"action": "query", "meta": "tokens", "type": "login",
                                              "format": "json"}, timeout=60).json()["query"]["tokens"]["logintoken"]
            r = _session.post(API, data={"action": "login", "lgname": user, "lgpassword": password,
                                         "lgtoken": token, "format": "json"}, timeout=60).json()
            if r.get("login", {}).get("result") != "Success":
                raise RuntimeError(f"Leaguepedia: login recusado ({r.get('login', r)})")
            log.info("Leaguepedia: autenticado como %s", user)
        else:
            log.info("Leaguepedia: sem LEAGUEPEDIA_USER no .env, coleta anônima (limite baixo)")
    return _session


def _get(params: dict) -> list[dict]:
    """Uma página da Cargo API, com cache em disco e espera quando a API limita."""
    params = {"action": "cargoquery", "format": "json", "limit": PAGE, **params}
    key = hashlib.sha1(json.dumps(params, sort_keys=True).encode()).hexdigest()[:16]
    path = CACHE_DIR / f"{key}.json"
    if path.exists():
        return [{k.replace(" ", "_"): v for k, v in r.items()} for r in json.loads(path.read_text(encoding="utf8"))]
    wait = 60
    for _ in range(4):
        time.sleep(PAUSE)
        j = _sessao().get(API, params=params, timeout=60).json()
        if "error" not in j:
            # A Cargo devolve os campos com espaço no lugar do sublinhado ("DateTime UTC").
            rows = [{k.replace(" ", "_"): v for k, v in r["title"].items()} for r in j.get("cargoquery", [])]
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf8")
            return rows
        if j["error"].get("code") != "ratelimited":
            raise RuntimeError(f"Leaguepedia: {j['error']}")
        log.info("Leaguepedia limitou as requisições; esperando %ss", wait)
        time.sleep(wait)
        wait *= 2
    raise RuntimeError("Leaguepedia: limite de requisições não liberou. Espere algumas horas ou configure "
                       "LEAGUEPEDIA_USER e LEAGUEPEDIA_PASSWORD no .env")


def _all(table: str, fields: str, where: str, order: str) -> list[dict]:
    rows, offset = [], 0
    while True:
        page = _get({"tables": table, "fields": fields, "where": where, "order_by": order, "offset": offset})
        rows += page
        if len(page) < PAGE:
            return rows
        offset += PAGE


def _in(ids: list[str]) -> str:
    return "GameId IN (" + ",".join("'" + i.replace("'", "''") + "'" for i in ids) + ")"


def career(link: str, chunk: int = 40) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Todas as partidas do jogador: 10 linhas de jogador por partida e uma linha por partida."""
    mine = _all("ScoreboardPlayers", "GameId", f"Link='{link}'", "DateTime_UTC")
    ids = sorted({r["GameId"] for r in mine})
    log.info("%s: %d partidas no Leaguepedia", link, len(ids))
    players, games = [], []
    for i in range(0, len(ids), chunk):
        part = ids[i:i + chunk]
        players += _all("ScoreboardPlayers", PLAYER_FIELDS, _in(part), "GameId")
        games += _all("ScoreboardGames", GAME_FIELDS, _in(part), "GameId")

    p = pd.DataFrame(players)
    g = pd.DataFrame(games)
    for c in NUMERIC:
        p[c] = pd.to_numeric(p[c], errors="coerce")
    g["Gamelength_Number"] = pd.to_numeric(g["Gamelength_Number"], errors="coerce")
    g["playoffs"] = g.OverviewPage.str.contains("|".join(PLAYOFF_WORDS))
    g["date"] = pd.to_datetime(g["DateTime_UTC"], errors="coerce")

    # Fatias dentro do próprio time; o dano fica vazio se algum jogador do time não tiver o número.
    team = p.groupby(["GameId", "Team"])
    for c, share in (("DamageToChampions", "damageshare"), ("Gold", "goldshare"), ("Deaths", "deathshare")):
        total = team[c].transform("sum", min_count=1)
        p[share] = (p[c] / total).where(team[c].transform(lambda s: s.notna().all()))
    p["kp"] = (p.Kills + p.Assists) / team["Kills"].transform("sum")
    p["is_target"] = p.Link.str.lower() == link.lower()
    return p, g


def run(link: str = "MicaO") -> str:
    p, g = career(link)
    slug = link.lower()
    p.to_parquet(DATA_DIR / f"lp_{slug}_players.parquet", index=False)
    g.to_parquet(DATA_DIR / f"lp_{slug}_games.parquet", index=False)
    me = p[p.is_target].merge(g[["GameId", "playoffs", "OverviewPage"]], on="GameId", suffixes=("", "_g"))
    by = me.groupby("OverviewPage").agg(jogos=("GameId", "size"), playoffs=("playoffs", "first"),
                                        com_dano=("DamageToChampions", lambda s: int(s.notna().sum())))
    return f"{len(g)} partidas, {len(p)} linhas de jogador\n{by.to_string()}"
