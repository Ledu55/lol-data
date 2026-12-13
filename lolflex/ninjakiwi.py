"""Partidas de solo queue de um jogador em duas regiões (o bootcamp na Coreia e a volta ao Brasil), com timelines.

Banco próprio (data/ninjakiwi.sqlite). Os Riot IDs entram por argumento e ficam só no banco, fora do Git (CONTRIBUTING.md).
Todas as etapas são retomáveis: rode de novo e ela continua de onde parou.

  python -m lolflex.ninjakiwi coletar --conta=kr:Nome#Tag --conta=br1:Nome#Tag [--desde=2025-12-01]
  python -m lolflex.ninjakiwi analisar     # EXPORT_DIR/ninja_kiwi.json (só biblioteca padrão: roda no Windows)

Cada conta: a plataforma (kr, br1...) e o Riot ID. A lista de partidas vai do começo (--desde) até hoje, paginada; de cada
partida, o resumo (match-v5) e a timeline. O elo atual de cada conta (league-v4) fica em `elo`.

A match-v5 só lista as ~1.000 partidas mais recentes de cada conta: na Coreia, o começo do bootcamp (antes de 23/07/2026)
não vem. Os períodos da análise são três: o BR antes da primeira partida coreana, a Coreia e o BR depois da última.
"""
import argparse
import datetime as dt
import random
import sqlite3
import statistics as st
from collections import Counter, defaultdict
from urllib.parse import quote

from . import config
from .config import DATA_DIR
from .db import pack, unpack
from .riot import RiotClient

DB = DATA_DIR / "ninjakiwi.sqlite"
FILA_ID = config.QUEUE_IDS[config.SOLO]
REGIAO = {"kr": "asia", "jp1": "asia", "br1": "americas", "na1": "americas", "la1": "americas", "la2": "americas",
          "euw1": "europe", "eun1": "europe", "tr1": "europe", "ru": "europe"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS contas (plataforma TEXT PRIMARY KEY, riot_id TEXT, puuid TEXT, coletado TEXT);
CREATE TABLE IF NOT EXISTS elo (plataforma TEXT, coletado TEXT, data BLOB, PRIMARY KEY (plataforma, coletado));
CREATE TABLE IF NOT EXISTS listas (plataforma TEXT, match_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS partidas (match_id TEXT PRIMARY KEY, plataforma TEXT, criada INT, data BLOB);
CREATE TABLE IF NOT EXISTS timelines (match_id TEXT PRIMARY KEY, data BLOB);
CREATE TABLE IF NOT EXISTS vazias (match_id TEXT PRIMARY KEY, motivo TEXT);
"""


def _agora() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def conectar() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    return con


def _cliente(plataforma: str) -> RiotClient:
    if plataforma not in REGIAO:
        raise SystemExit(f"plataforma desconhecida: {plataforma} (use uma de {', '.join(REGIAO)})")
    return RiotClient(config.api_key(), plataforma, REGIAO[plataforma], config.RATE_SPEC)


def _conta(cli: RiotClient, con, plataforma: str, riot_id: str) -> str:
    nome, _, tag = riot_id.partition("#")
    if not tag:
        raise SystemExit(f"Riot ID sem tag: {riot_id} (use Nome#Tag)")
    a = cli._get(cli.region, f"/riot/account/v1/accounts/by-riot-id/{quote(nome)}/{quote(tag)}")
    if not a:
        raise SystemExit(f"conta não encontrada: {riot_id} ({cli.region})")
    con.execute("INSERT OR REPLACE INTO contas VALUES (?,?,?,?)", (plataforma, riot_id, a["puuid"], _agora()))
    con.execute("INSERT OR REPLACE INTO elo VALUES (?,?,?)", (plataforma, _agora(), pack(cli.entries_by_puuid(a["puuid"]))))
    con.commit()
    return a["puuid"]


def listar(cli: RiotClient, con, plataforma: str, puuid: str, desde: int) -> None:
    inicio, novos = 0, 0
    while True:
        ids = cli._get(cli.region, f"/lol/match/v5/matches/by-puuid/{puuid}/ids",
                       {"queue": FILA_ID, "type": "ranked", "start": inicio, "count": 100, "startTime": desde}) or []
        antes = con.total_changes
        con.executemany("INSERT OR IGNORE INTO listas VALUES (?,?)", [(plataforma, m) for m in ids])
        novos += con.total_changes - antes
        con.commit()
        if len(ids) < 100:
            break
        inicio += 100
    total = con.execute("SELECT COUNT(*) FROM listas WHERE plataforma = ?", (plataforma,)).fetchone()[0]
    print(f"{plataforma}: {total} partidas de solo desde {dt.date.fromtimestamp(desde)} ({novos} novas)")


def baixar(cli: RiotClient, con, plataforma: str) -> None:
    from tqdm import tqdm  # só a coleta precisa; a análise roda sem dependências
    pendentes = [r[0] for r in con.execute(
        "SELECT match_id FROM listas WHERE plataforma = ? AND match_id NOT IN (SELECT match_id FROM timelines) "
        "AND match_id NOT IN (SELECT match_id FROM vazias) ORDER BY match_id", (plataforma,))]
    for match_id in tqdm(pendentes, desc=f"{plataforma}: partidas"):
        if not con.execute("SELECT 1 FROM partidas WHERE match_id = ?", (match_id,)).fetchone():
            m = cli.match(match_id)
            if not m or m["info"].get("queueId") != FILA_ID:
                con.execute("INSERT OR REPLACE INTO vazias VALUES (?,?)", (match_id, "sem resumo ou outra fila"))
                con.commit()
                continue
            con.execute("INSERT OR REPLACE INTO partidas VALUES (?,?,?,?)",
                        (match_id, plataforma, m["info"]["gameCreation"], pack(m)))
        t = cli.timeline(match_id)
        if t:
            con.execute("INSERT OR REPLACE INTO timelines VALUES (?,?)", (match_id, pack(t)))
        else:
            con.execute("INSERT OR REPLACE INTO vazias VALUES (?,?)", (match_id, "sem timeline"))
        con.commit()


def resumo(con) -> str:
    linhas = con.execute(
        "SELECT l.plataforma, COUNT(*), COUNT(p.match_id), COUNT(t.match_id) FROM listas l "
        "LEFT JOIN partidas p USING (match_id) LEFT JOIN timelines t USING (match_id) GROUP BY l.plataforma").fetchall()
    return "\n".join(f"{p:5} listadas {n:5}  com resumo {r:5}  com timeline {t:5}" for p, n, r, t in linhas)


def coletar(contas: list[str], desde: str) -> None:
    con = conectar()
    inicio = int(dt.datetime.fromisoformat(desde).replace(tzinfo=dt.timezone.utc).timestamp())
    for conta in contas:
        plataforma, _, riot_id = conta.partition(":")
        cli = _cliente(plataforma)
        puuid = _conta(cli, con, plataforma, riot_id)
        listar(cli, con, plataforma, puuid, inicio)
        baixar(cli, con, plataforma)
    print(resumo(con))


# ---------------------------------------------------------------- elo das partidas
# A match-v5 não traz o elo de ninguém, e a league-v4 só dá o de hoje. Para estimar em que elo ele jogava no começo e no
# fim de cada período, olho o elo de hoje dos outros nove jogadores dessas partidas. Vale bem para a volta ao Brasil
# (semanas atrás) e pior para julho na Coreia (meses: os jogadores sobem, caem ou param).

N_JANELA = 10
ORDEM_TIER = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER"]
DIV = {"IV": 0, "III": 1, "II": 2, "I": 3}


def _escala(e) -> int:
    """Elo numa escala só: 400 por tier abaixo do Mestre (100 por divisão), e o PDL corrido do Mestre para cima."""
    i = ORDEM_TIER.index(e["tier"])
    if i >= 7:
        return 7 * 400 + e["leaguePoints"]
    return i * 400 + DIV[e["rank"]] * 100 + e["leaguePoints"]


def _rotulo(v: float) -> str:
    if v >= 2800:
        return f"Mestre+ ({int(v - 2800)} PDL)"
    i, resto = divmod(int(v), 400)
    nomes = ["Ferro", "Bronze", "Prata", "Ouro", "Platina", "Esmeralda", "Diamante"]
    return f"{nomes[i]} {['IV', 'III', 'II', 'I'][resto // 100]}"


def _janelas(con):
    """As primeiras e as últimas partidas de cada período (os mesmos da análise), por id."""
    linhas = con.execute("SELECT match_id, plataforma, criada FROM partidas ORDER BY criada").fetchall()
    kr = [r for r in linhas if r[1] == "kr"]
    br = [r for r in linhas if r[1] == "br1"]
    antes = [r for r in br if r[2] < kr[0][2]]
    volta = [r for r in br if r[2] > kr[-1][2]]
    # A sequência da volta, pelo mesmo critério de _sequencia (maior série de vitórias), para saber contra quem foi.
    meu = dict(con.execute("SELECT plataforma, puuid FROM contas"))["br1"]
    vit = [next(p["win"] for p in unpack(con.execute("SELECT data FROM partidas WHERE match_id = ?", (r[0],)).fetchone()[0])
                ["info"]["participants"] if p["puuid"] == meu) for r in volta]
    melhor = fim = s = 0
    for i, v in enumerate(vit):
        s = s + 1 if v else 0
        if s > melhor:
            melhor, fim = s, i
    seq = volta[fim - melhor + 1:fim + 1]
    return {"br_volta_sequencia_inicio": seq[:N_JANELA], "br_volta_sequencia_fim": seq[-N_JANELA:],
            "br_antes_inicio": antes[:N_JANELA], "br_antes_fim": antes[-N_JANELA:], "kr_inicio": kr[:N_JANELA],
            "kr_fim": kr[-N_JANELA:], "br_volta_inicio": volta[:N_JANELA], "br_volta_fim": volta[-N_JANELA:]}


def coletar_lobbies() -> None:
    from tqdm import tqdm
    con = conectar()
    con.execute("CREATE TABLE IF NOT EXISTS elo_jogadores (puuid TEXT, plataforma TEXT, coletado TEXT, data BLOB, "
                "PRIMARY KEY (puuid, plataforma))")
    meus = {r[0] for r in con.execute("SELECT puuid FROM contas")}
    feitos = {(r[0], r[1]) for r in con.execute("SELECT puuid, plataforma FROM elo_jogadores")}
    pedidos = set()
    for jogos in _janelas(con).values():
        for mid, plat, _ in jogos:
            info = unpack(con.execute("SELECT data FROM partidas WHERE match_id = ?", (mid,)).fetchone()[0])["info"]
            pedidos |= {(p["puuid"], plat) for p in info["participants"] if p["puuid"] not in meus}
    clientes = {}
    for puuid, plat in tqdm(sorted(pedidos - feitos), desc="elo dos jogadores"):
        cli = clientes.setdefault(plat, _cliente(plat))
        con.execute("INSERT OR REPLACE INTO elo_jogadores VALUES (?,?,?,?)", (puuid, plat, _agora(), pack(cli.entries_by_puuid(puuid))))
        con.commit()
    print(f"{len(pedidos)} jogadores nas janelas ({len(pedidos - feitos)} novos)")


def _elo_lobbies(con) -> dict:
    if not con.execute("SELECT name FROM sqlite_master WHERE name = 'elo_jogadores'").fetchone():
        return {}
    elos = {}
    for puuid, plat, blob in con.execute("SELECT puuid, plataforma, data FROM elo_jogadores"):
        e = next((x for x in unpack(blob) if x["queueType"] == config.SOLO), None)
        if e:
            elos[(puuid, plat)] = _escala(e)
    out = {}
    for nome, jogos in _janelas(con).items():
        medianas = []
        for mid, plat, _ in jogos:
            info = unpack(con.execute("SELECT data FROM partidas WHERE match_id = ?", (mid,)).fetchone()[0])["info"]
            v = [elos[(p["puuid"], plat)] for p in info["participants"] if (p["puuid"], plat) in elos]
            if v:
                medianas.append(st.median(v))
        if medianas:
            m = st.median(medianas)
            out[nome] = {"partidas": len(medianas), "mediana_escala": m, "elo": _rotulo(m),
                         "de": dt.date.fromtimestamp(jogos[0][2] / 1000).isoformat(),
                         "ate": dt.date.fromtimestamp(jogos[-1][2] / 1000).isoformat()}
    return out


# ---------------------------------------------------------------- análise

MAPA = 14870          # lado do mapa em unidades do jogo (posição das timelines)
GRADE = 24            # células por lado no mapa de calor
MIN_PARTIDA = 5       # menos que isso é remake
JANELA_LUTA = 20_000  # ms: abates a até 20 s um do outro fazem parte da mesma luta
MIN_ABATES_LUTA = 3
FUSO = {"kr": 9, "br1": -3}
SEMENTE = 42


def _partidas(con):
    """Uma linha por partida do jogador, em ordem de criação, com o resumo e a timeline já abertos."""
    puuid = dict(con.execute("SELECT plataforma, puuid FROM contas"))
    linhas = []
    for mid, plat, criada, blob in con.execute("SELECT match_id, plataforma, criada, data FROM partidas ORDER BY criada"):
        info = unpack(blob)["info"]
        if info["gameDuration"] / 60 < MIN_PARTIDA:
            continue
        t = con.execute("SELECT data FROM timelines WHERE match_id = ?", (mid,)).fetchone()
        linhas.append((mid, plat, criada, info, unpack(t[0])["info"] if t else None, puuid[plat]))
    return linhas


def _lutas(frames, ids_time, pid):
    """Lutas = grupos de 3+ abates com no máximo 20 s entre um e o seguinte. Para cada luta: se ele participou (abate,
    assistência ou morte), se morreu e se foi o primeiro do time a morrer, e se o time dele ganhou (mais abates)."""
    abates = [e for f in frames for e in f["events"] if e["type"] == "CHAMPION_KILL"]
    grupos, atual = [], []
    for e in abates:
        if atual and e["timestamp"] - atual[-1]["timestamp"] > JANELA_LUTA:
            grupos.append(atual)
            atual = []
        atual.append(e)
    if atual:
        grupos.append(atual)
    out = []
    for g in grupos:
        if len(g) < MIN_ABATES_LUTA:
            continue
        nossos = sum(e["killerId"] in ids_time for e in g)
        mortes_time = [e for e in g if e["victimId"] in ids_time]
        esteve = any(e["killerId"] == pid or e["victimId"] == pid or pid in e.get("assistingParticipantIds", []) for e in g)
        out.append({"esteve": esteve, "morreu": any(e["victimId"] == pid for e in g),
                    "primeiro": bool(mortes_time) and mortes_time[0]["victimId"] == pid,
                    "ganhou": nossos > len(g) - nossos, "minuto": g[0]["timestamp"] / 60000})
    return out


def _jogo(mid, plat, criada, info, tl, puuid):
    ps = info["participants"]
    eu = next(p for p in ps if p["puuid"] == puuid)
    rival = next((p for p in ps if p["teamPosition"] == eu["teamPosition"] and p["teamId"] != eu["teamId"]), None)
    time = [p for p in ps if p["teamId"] == eu["teamId"]]
    mins = info["gameDuration"] / 60
    abates_time = sum(p["kills"] for p in time)
    hora = dt.datetime.fromtimestamp(criada / 1000, dt.timezone(dt.timedelta(hours=FUSO.get(plat, 0))))
    j = {"id": mid, "plat": plat, "criada": criada, "dia": hora.date().isoformat(), "hora": hora.hour,
         "vitoria": eu["win"], "minutos": mins, "campeao": eu["championName"], "rota": eu["teamPosition"] or "?",
         "k": eu["kills"], "d": eu["deaths"], "a": eu["assists"],
         "kp": (eu["kills"] + eu["assists"]) / abates_time if abates_time else 0,
         "dano_time": eu["totalDamageDealtToChampions"] / max(1, sum(p["totalDamageDealtToChampions"] for p in time)),
         "cs_min": (eu["totalMinionsKilled"] + eu["neutralMinionsKilled"]) / mins,
         "rendicao": bool(eu.get("gameEndedInSurrender")),
         "first_blood": bool(eu.get("firstBloodKill") or eu.get("firstBloodAssist")),
         "solo_kills": (eu.get("challenges") or {}).get("soloKills"),
         "aliados": [p["puuid"] for p in time if p["puuid"] != puuid]}
    if not tl:
        return j
    fr = tl["frames"]
    pid = eu["participantId"]
    ids_time = {p["participantId"] for p in time}
    if rival:
        for m in (10, 15):
            if len(fr) > m:
                a, b = fr[m]["participantFrames"][str(pid)], fr[m]["participantFrames"][str(rival["participantId"])]
                j[f"cs{m}"] = (a["minionsKilled"] + a["jungleMinionsKilled"]) - (b["minionsKilled"] + b["jungleMinionsKilled"])
                j[f"ouro{m}"] = a["totalGold"] - b["totalGold"]
                j[f"xp{m}"] = a["xp"] - b["xp"]
    dif = [sum(v["totalGold"] * (1 if int(k) in ids_time else -1) for k, v in f["participantFrames"].items()) for f in fr]
    j["ouro_time15"] = dif[15] if len(dif) > 15 else None
    j["pior_ouro_time"] = min(dif) if dif else 0
    # Posições: o time vermelho é refletido na diagonal que vai do top ao bot, para a base dele ficar embaixo à esquerda e
    # cada rota continuar sendo a mesma (um giro de 180° trocaria a rota bot pela top).
    vermelho = eu["teamId"] == 200
    pos = []
    for m, f in enumerate(fr[1:], start=1):
        p = f["participantFrames"][str(pid)].get("position")
        if p:
            x, y = (MAPA - p["y"], MAPA - p["x"]) if vermelho else (p["x"], p["y"])
            pos.append((m, x, y))
    j["posicoes"] = pos
    j["lutas"] = _lutas(fr, ids_time, pid)
    return j


def _media(js, k):
    v = [j[k] for j in js if j.get(k) is not None]
    return round(st.mean(v), 3) if v else None


def _resumo(js):
    n = len(js)
    vit = sum(j["vitoria"] for j in js)
    camp = Counter(j["campeao"] for j in js)
    dias = Counter(j["dia"] for j in js)
    lutas = [l for j in js for l in j.get("lutas", [])]
    suas = [l for l in lutas if l["esteve"]]
    seq = mx = 0
    for j in js:
        seq = seq + 1 if j["vitoria"] else 0
        mx = max(mx, seq)
    return {
        "partidas": n, "vitorias": vit, "taxa_vitoria": round(vit / n, 4),
        "de": js[0]["dia"], "ate": js[-1]["dia"], "dias_jogados": len(dias),
        "jogos_por_dia": round(n / len(dias), 2), "max_jogos_dia": max(dias.values()),
        "maior_sequencia_vitorias": mx,
        # Jogos em cada dia de calendário, do primeiro ao último do período (0 nos dias sem jogo).
        "jogos_por_dia_serie": _serie_diaria(dias),
        "rotas": dict(Counter(j["rota"] for j in js).most_common()),
        "campeoes_distintos": len(camp), "campeoes_top": camp.most_common(8),
        "parcela_top3_campeoes": round(sum(v for _, v in camp.most_common(3)) / n, 4),
        "duracao_media": _media(js, "minutos"),
        "vitorias_antes_25min": round(sum(j["vitoria"] and j["minutos"] < 25 for j in js) / max(1, vit), 4),
        "derrotas_antes_25min": round(sum(not j["vitoria"] and j["minutos"] < 25 for j in js) / max(1, n - vit), 4),
        "rendicao": round(sum(j["rendicao"] for j in js) / n, 4),
        "kda": [_media(js, "k"), _media(js, "d"), _media(js, "a")],
        "kp": _media(js, "kp"), "dano_time": _media(js, "dano_time"), "cs_min": _media(js, "cs_min"),
        "first_blood": round(sum(j["first_blood"] for j in js) / n, 4), "solo_kills": _media(js, "solo_kills"),
        "rival": {f"{k}{m}": _media(js, f"{k}{m}") for k in ("cs", "ouro", "xp") for m in (10, 15)},
        "a_frente_ouro15": round(sum((j.get("ouro15") or 0) > 0 for j in js) / n, 4),
        "ouro_time15": _media(js, "ouro_time15"),
        "viradas": {"atras_2k": sum(j["vitoria"] and j["pior_ouro_time"] < -2000 for j in js),
                    "atras_5k": sum(j["vitoria"] and j["pior_ouro_time"] < -5000 for j in js)},
        "lutas": {"total": len(lutas), "presenca": round(len(suas) / max(1, len(lutas)), 4),
                  "morre_nas_suas": round(sum(l["morreu"] for l in suas) / max(1, len(suas)), 4),
                  "primeiro_a_morrer": round(sum(l["primeiro"] for l in suas) / max(1, len(suas)), 4),
                  "vence_as_suas": round(sum(l["ganhou"] for l in suas) / max(1, len(suas)), 4),
                  "vence_sem_ele": round(sum(l["ganhou"] for l in lutas if not l["esteve"]) / max(1, len(lutas) - len(suas)), 4),
                  "por_partida": round(len(lutas) / n, 2)},
        "mapa_calor": {fase: _grade(js, a, b) for fase, (a, b) in {"rotas": (1, 14), "depois": (15, 99)}.items()},
        "zonas": {fase: _zonas(js, a, b) for fase, (a, b) in {"rotas": (1, 14), "depois": (15, 99)}.items()},
        # Só as vitórias: quem ganha pisa mais na base inimiga, então comparar períodos com taxas diferentes pede o mesmo recorte.
        "zonas_vitorias": {fase: _zonas([j for j in js if j["vitoria"]], a, b)
                           for fase, (a, b) in {"rotas": (1, 14), "depois": (15, 99)}.items()},
    }


def _zona(x, y):
    """Zona aproximada do mapa, com a base do jogador embaixo à esquerda (coordenadas de 0 a 1). Rota bot: a faixa junto à
    borda de baixo e à direita; top: junto à esquerda e ao alto; mid: a diagonal. O resto é selva e rio, do lado dele ou do
    inimigo (a diagonal que vai do top ao bot separa as metades)."""
    x, y = x / MAPA, y / MAPA
    if x < .2 and y < .2:
        return "base"
    if x > .8 and y > .8:
        return "base_inimiga"
    if y < .17 or x > .83:
        return "rota_bot"
    if x < .17 or y > .83:
        return "rota_top"
    if abs(x - y) < .1:
        return "mid"
    return "selva_sua" if x + y < 1 else "selva_inimiga"


def _zonas(js, de, ate):
    c = Counter(_zona(x, y) for j in js for m, x, y in j.get("posicoes", []) if de <= m <= ate)
    total = sum(c.values()) or 1
    return {k: round(v / total, 4) for k, v in sorted(c.items())}


def _serie_diaria(dias: Counter) -> list[int]:
    ini, fim = (dt.date.fromisoformat(d) for d in (min(dias), max(dias)))
    return [dias.get((ini + dt.timedelta(days=i)).isoformat(), 0) for i in range((fim - ini).days + 1)]


def _grade(js, de, ate):
    g = [[0] * GRADE for _ in range(GRADE)]
    for j in js:
        for m, x, y in j.get("posicoes", []):
            if de <= m <= ate:
                cx, cy = min(GRADE - 1, int(x / MAPA * GRADE)), min(GRADE - 1, int(y / MAPA * GRADE))
                g[GRADE - 1 - cy][cx] += 1  # linha 0 = topo do mapa
    total = sum(map(sum, g)) or 1
    return [[round(v / total, 5) for v in linha] for linha in g]


def _sequencia(js):
    """A maior sequência de vitórias, jogo a jogo, e a chance de um jogador com a mesma taxa fazer uma igual."""
    melhor, fim, s = 0, 0, 0
    for i, j in enumerate(js):
        s = s + 1 if j["vitoria"] else 0
        if s > melhor:
            melhor, fim = s, i
    ini = fim - melhor + 1
    seq = js[ini:fim + 1]
    taxa = sum(j["vitoria"] for j in js) / len(js)
    rng, sims, acertos = random.Random(SEMENTE), 200_000, 0
    for _ in range(sims):
        s = mx = 0
        for _ in range(len(js)):
            s = s + 1 if rng.random() < taxa else 0
            mx = max(mx, s)
        acertos += mx >= melhor
    aliados = Counter(a for j in seq for a in j["aliados"])
    return {
        "vitorias": melhor, "jogo_inicial": ini + 1, "jogo_final": fim + 1, "de_partidas": len(js),
        "por_dia": dict(Counter(j["dia"] for j in seq)),
        "antes": "".join("V" if j["vitoria"] else "D" for j in js[:ini]),
        "depois": "".join("V" if j["vitoria"] else "D" for j in js[fim + 1:]),
        "aliado_mais_repetido": max(aliados.values()) if aliados else 0,
        "chance_simulada": {"taxa": round(taxa, 4), "partidas": len(js), "simulacoes": sims,
                            "chance": round(acertos / sims, 5), "uma_em": int(round(sims / max(1, acertos), -1))},
        # As derrotas que abrem e fecham a sequência, com o mesmo recorte dos jogos dela.
        "derrota_antes": _ficha(js[ini - 1]) if ini > 0 else None,
        "derrota_depois": _ficha(js[fim + 1]) if fim + 1 < len(js) else None,
        "resumo": {k: v for k, v in _resumo(seq).items() if k != "mapa_calor"},
        "resto": {k: v for k, v in _resumo(js[:ini] + js[fim + 1:]).items() if k != "mapa_calor"},
        "jogos": [_ficha(j) for j in seq],
    }


def _ficha(j):
    return {k: j.get(k) for k in ("dia", "hora", "campeao", "rota", "vitoria", "minutos", "k", "d", "a", "ouro15",
                                  "ouro_time15", "pior_ouro_time", "rendicao")}


def analisar() -> None:
    from .procedencia import gravar_export
    con = conectar()
    js = [_jogo(*linha) for linha in _partidas(con)]
    kr = [j for j in js if j["plat"] == "kr"]
    br = [j for j in js if j["plat"] == "br1"]
    if not kr or not br:
        raise SystemExit("faltam partidas de uma das contas: rode a coleta primeiro.")
    ini_kr, fim_kr = kr[0]["criada"], kr[-1]["criada"]
    periodos = {"br_antes": [j for j in br if j["criada"] < ini_kr], "kr": kr,
                "br_depois": [j for j in br if j["criada"] > fim_kr]}
    n = len(periodos["br_depois"])
    periodos[f"kr_primeiros_{n}"] = kr[:n]
    periodos[f"kr_ultimos_{n}"] = kr[-n:]
    periodos[f"br_antes_primeiros_{n}"] = periodos["br_antes"][:n]
    elo = {}
    for plat, blob in con.execute("SELECT plataforma, data FROM elo ORDER BY coletado"):
        e = next((x for x in unpack(blob) if x["queueType"] == config.SOLO), None)
        if e:
            elo[plat] = {"tier": e["tier"], "divisao": e["rank"], "pdl": e["leaguePoints"],
                         "vitorias": e["wins"], "derrotas": e["losses"], "partidas": e["wins"] + e["losses"]}
    resumos = {k: _resumo(v) for k, v in periodos.items() if v}
    # Os mapas de calor vão num arquivo à parte: são milhares de números que só as cenas usam, e o roteiro lê o principal.
    mapas = {k: r.pop("mapa_calor") for k, r in resumos.items()}
    gravar_export("ninja_kiwi_mapa.json", {"grade": GRADE, "nota": "linha 0 = topo do mapa; base do jogador embaixo à "
                  "esquerda (vermelho espelhado); parcela das posições minuto a minuto; rotas = min 1-14, depois = 15+",
                  "periodos": mapas}, extra={"janela": f"{js[0]['dia']} a {js[-1]['dia']}, solo (420)"})
    dados = {"periodos": resumos,
             "sequencia_br": _sequencia(periodos["br_depois"]),
             "elo_atual": elo,
             # Elo de hoje dos outros nove jogadores, mediana por partida e mediana das partidas (ver coletar_lobbies).
             "elo_das_partidas": _elo_lobbies(con),
             "mapa": "ninja_kiwi_mapa.json",
             "limites": ["A match-v5 só lista as ~1.000 partidas mais recentes: a Coreia começa em "
                         f"{kr[0]['dia']}, não no início do bootcamp.",
                         f"Lutas: {MIN_ABATES_LUTA}+ abates com até {JANELA_LUTA // 1000} s entre um e o seguinte."]}
    arq = gravar_export("ninja_kiwi.json", dados, extra={"janela": f"{js[0]['dia']} a {js[-1]['dia']}, solo (420)"}, indent=1)
    print(f"{arq}: {len(js)} partidas ({len(kr)} KR, {len(br)} BR)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("coletar")
    c.add_argument("--conta", action="append", required=True, help="plataforma:Nome#Tag, ex.: kr:Nome#Tag")
    c.add_argument("--desde", default="2025-12-01", help="data (AAAA-MM-DD) da partida mais antiga a listar")
    sub.add_parser("analisar")
    sub.add_parser("lobbies", help="elo de hoje dos outros jogadores das primeiras e últimas partidas de cada período")
    a = ap.parse_args()
    if a.cmd == "coletar":
        coletar(a.conta, a.desde)
    elif a.cmd == "lobbies":
        coletar_lobbies()
    else:
        analisar()
