"""Partidas de um jogador pelo gol.gg: estatísticas completas dos 10 jogadores e a timeline de eventos.

O gol.gg cobre o CBLOL a partir de 2017, com playoffs, que faltam no Oracle's Elixir de 2016 a 2019, e é a única
fonte com o minuto de cada abate. O Leaguepedia (lolflex/leaguepedia.py) não tem dano antes de 2020 nem tempos.

As páginas têm ~600 KB, quase tudo índice de busca, então só o extraído fica em cache: um JSON por partida em
data/golgg/. Uma pausa entre requisições mantém a coleta leve para o site.
"""
import json
import logging
import re
import time
from urllib.parse import quote

import pandas as pd
import requests

from .config import DATA_DIR

BASE = "https://gol.gg"
HEADERS = {"User-Agent": "Mozilla/5.0 (lol-data, pesquisa aberta, github.com/Ledu55/lol-data)"}
CACHE_DIR = DATA_DIR / "golgg"
PAUSE = 2.0
ROLES = {"TOP": "top", "JUNGLE": "jng", "MID": "mid", "ADC": "bot", "SUPPORT": "sup"}
# Linhas da tabela de estatísticas completas que viram colunas (rótulo do gol.gg -> nome).
STATS = {"Kills": "kills", "Deaths": "deaths", "Assists": "assists", "CS": "cs", "Golds": "gold",
         "Total damage to Champion": "damage", "Vision Score": "vision", "Solo kills": "solokills",
         "CSD@15": "csd15", "GD@15": "gd15", "XPD@15": "xpd15", "CSD@10": "csd10", "GD@10": "gd10"}

log = logging.getLogger(__name__)
_session = requests.Session()
_session.headers.update(HEADERS)


def _html(path: str) -> str:
    time.sleep(PAUSE)
    for attempt in range(3):
        try:
            r = _session.get(BASE + path, timeout=60)
            r.raise_for_status()
            return re.sub(r"<script.*?</script>", "", r.text, flags=re.S)
        except requests.RequestException as e:
            log.info("gol.gg %s: %s, repetindo", path, e)
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"gol.gg não respondeu: {path}")


def _text(cell: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", cell)).strip()


def tournaments(player_id: int) -> list[str]:
    t = _html(f"/players/player-matchlist/{player_id}/season-ALL/split-ALL/tournament-ALL/")
    select = t[t.find("cbtournament"):]
    select = select[:select.find("</select>")]
    return [v for v in re.findall(r"<option value='([^']+)'", select) if v != "ALL"]


def games(player_id: int, tournament: str) -> list[dict]:
    t = _html(f"/players/player-matchlist/{player_id}/season-ALL/split-ALL/tournament-{quote(tournament)}/")
    out = []
    for row in re.findall(r"<tr>(.*?)</tr>", t, re.S):
        m = re.search(r"game/stats/(\d+)/page-game/' title='([^']+) stats'", row)
        if not m:
            continue
        cells = [_text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        out.append({"golgg_id": int(m.group(1)), "match": m.group(2), "tournament": tournament,
                    "date": next((c for c in cells if re.fullmatch(r"\d{4}-\d{2}-\d{2}", c)), None)})
    return out


def _fullstats(gid: int) -> list[dict]:
    t = _html(f"/game/stats/{gid}/page-fullstats/")
    table = t[t.find("<table class='completestats"):]
    table = table[:table.find("</table>")]
    rows = re.findall(r"<tr>(.*?)</tr>", table, re.S)
    champs = re.findall(r"champions_icon/([^.]+)\.png", rows[0]) if rows else []
    players = [{"slot": i, "side": "blue" if i < 5 else "red", "champion": c} for i, c in enumerate(champs)]
    for row in rows[1:]:
        cells = [_text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) != len(players) + 1:
            continue
        label = cells[0]
        key = {"Player": "player", "Role": "role"}.get(label) or STATS.get(label)
        if key is None:
            continue
        for p, v in zip(players, cells[1:]):
            p[key] = ROLES.get(v, v) if key == "role" else v
    return players


def _timeline(gid: int, t: str | None = None) -> dict:
    """`t` é a página já baixada, para quem também lê os gráficos dela (lolflex/dez_minutos.py)."""
    t = t or _html(f"/game/stats/{gid}/page-timeline/")
    teams = re.findall(r"title='([^']+) stats'>[^<]+</a>\s*-\s*(WIN|LOSS)", t)
    length = re.search(r"Game Time<br/>\s*<h1>(\d+):(\d+)</h1>", t)
    patch = re.search(r"Game Time<br/>.*?</div>\s*<div[^>]*>\s*v([\d.]+)", t, re.S)
    events = []
    for row in re.findall(r"<tr onmouseover='ShowPoint\(\d+\)'.*?</tr>", t, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 7:
            continue
        mm, ss = (int(x) for x in _text(cells[0]).split(":"))
        side = "blue" if "blueside" in cells[1] else "red" if "redside" in cells[1] else None
        action = re.search(r"_img/([\w-]+?)(?:-icon)?\.png", cells[4])
        assists = re.findall(r"height:18px[^>]*champions_icon/([^.]+)\.png", cells[3])
        events.append({"t": mm * 60 + ss, "side": side, "actor": _text(cells[2]),
                       "action": action.group(1) if action else None,
                       "target": _text(cells[6]) or None, "assists": assists})
    return {"teams": [{"team": n, "result": r} for n, r in teams],
            "length": int(length.group(1)) * 60 + int(length.group(2)) if length else None,
            "patch": patch.group(1) if patch else None, "events": events}


def game(gid: int) -> dict:
    path = CACHE_DIR / f"{gid}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf8"))
    data = {"golgg_id": gid, "players": _fullstats(gid), **_timeline(gid)}
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    return data


def career(player_id: int, name: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Três tabelas: partidas, 10 linhas de jogador por partida e os eventos da timeline."""
    index = [g for tour in tournaments(player_id) for g in games(player_id, tour)]
    log.info("gol.gg: %d partidas de %s", len(index), name)
    meta, players, events = [], [], []
    for i, g in enumerate(index, 1):
        d = game(g["golgg_id"])
        if i % 25 == 0:
            log.info("gol.gg: %d/%d", i, len(index))
        blue, red = (d["teams"] + [{}, {}])[:2]
        meta.append({**g, "length": d["length"], "patch": d["patch"], "blue": blue.get("team"),
                     "red": red.get("team"), "blue_win": blue.get("result") == "WIN"})
        for p in d["players"]:
            players.append({"golgg_id": g["golgg_id"], **p,
                            "team": blue.get("team") if p["side"] == "blue" else red.get("team")})
        for e in d["events"]:
            events.append({"golgg_id": g["golgg_id"], **e, "assists": ",".join(e["assists"])})
    m, p, e = pd.DataFrame(meta), pd.DataFrame(players), pd.DataFrame(events)
    for c in STATS.values():
        if c in p:
            p[c] = pd.to_numeric(p[c].astype(str).str.replace(",", "").str.replace("%", ""), errors="coerce")
    p["is_target"] = p.player.str.lower() == name.lower()
    m["playoffs"] = m.tournament.str.contains("Playoffs")
    return m, p, e


def run(player_id: int = 438, name: str = "micaO") -> str:
    m, p, e = career(player_id, name)
    slug = name.lower()
    m.to_parquet(DATA_DIR / f"golgg_{slug}_games.parquet", index=False)
    p.to_parquet(DATA_DIR / f"golgg_{slug}_players.parquet", index=False)
    e.to_parquet(DATA_DIR / f"golgg_{slug}_events.parquet", index=False)
    me = p[p.is_target].merge(m, on="golgg_id")
    by = me.groupby("tournament").agg(jogos=("golgg_id", "size"), com_dano=("damage", lambda s: int(s.notna().sum())))
    deaths = e[(e.action == "kill") & (e.target.str.lower() == name.lower())]
    return f"{len(m)} partidas, {len(deaths)} mortes de {name} com minuto\n{by.to_string()}"
