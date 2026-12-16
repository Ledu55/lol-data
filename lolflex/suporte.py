"""Como jogam os suportes que vencem na solo queue brasileira: draft, mapa, visão e lutas.

Usa as partidas já baixadas (data/rotas.sqlite, Mestre ou acima; data/elos.sqlite, Ferro a Diamante) e guarda as
timelines delas em data/suporte.sqlite. Primeiro o topo, depois os outros elos. Retomável: rode de novo e continua.

  python -m lolflex.suporte coletar [--so-topo]
  python -m lolflex.suporte analisar     # EXPORT_DIR/suporte.json (e as etapas `valor` e `checklist`, que refazem só a sua parte)
"""
import argparse
import csv
import datetime as dt
import json
import math
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from tqdm import tqdm

from . import config
from .config import DATA_DIR, EXPORT_DIR
from .db import pack
from .procedencia import gravar_export
from .riot import RiotClient

DB = DATA_DIR / "suporte.sqlite"
FONTES = [("topo", DATA_DIR / "rotas.sqlite"), ("elos", DATA_DIR / "elos.sqlite")]
MIN_MINUTOS = 15

SCHEMA = """
CREATE TABLE IF NOT EXISTS timelines (match_id TEXT PRIMARY KEY, fonte TEXT, data BLOB);
CREATE TABLE IF NOT EXISTS timeline_vazia (match_id TEXT PRIMARY KEY, fonte TEXT);
"""


def conectar() -> sqlite3.Connection:
    con = sqlite3.connect(DB)
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    return con


def _partidas(caminho) -> list[str]:
    """Partidas de solo com 15+ minutos (as outras ficam fora da análise)."""
    from .db import unpack
    fonte = sqlite3.connect(caminho)
    ids = []
    for match_id, data in fonte.execute("SELECT match_id, data FROM partidas ORDER BY match_id"):
        if unpack(data)["info"]["gameDuration"] >= MIN_MINUTOS * 60:
            ids.append(match_id)
    return ids


def coletar(so_topo: bool) -> None:
    cli = RiotClient(config.api_key(), config.PLATFORM, config.REGION, config.RATE_SPEC)
    con = conectar()
    feitos = {r[0] for r in con.execute("SELECT match_id FROM timelines UNION SELECT match_id FROM timeline_vazia")}
    for fonte, caminho in FONTES[:1] if so_topo else FONTES:
        pendentes = [m for m in _partidas(caminho) if m not in feitos]
        for match_id in tqdm(pendentes, desc=f"timelines {fonte}"):
            tl = cli.timeline(match_id)
            if tl and tl.get("info", {}).get("frames"):
                con.execute("INSERT OR REPLACE INTO timelines VALUES (?,?,?)", (match_id, fonte, pack(tl)))
            else:
                con.execute("INSERT OR REPLACE INTO timeline_vazia VALUES (?,?)", (match_id, fonte))
            con.commit()
            feitos.add(match_id)
    print(dict(con.execute("SELECT fonte, COUNT(*) FROM timelines GROUP BY fonte")))


# --- draft (só partidas, sem timeline) -----------------------------------------------------------------------------

CLASSES_CSV = Path(__file__).with_name("suporte_classes.csv")
MIN_JOGOS_CAMPEAO = 150
MIN_JOGOS_CONFRONTO = 40
SEMENTE_BOOT = 1


def _classes() -> dict:
    with open(CLASSES_CSV, encoding="utf-8") as f:
        return {r["campeao"]: r["classe"] for r in csv.DictReader(f)}


def _linhas_suporte():
    """Uma linha por suporte por partida: faixa, campeão, classe, adversário, atiradores, vitória e números do jogo."""
    from .db import unpack
    classes = _classes()
    for fonte, caminho in FONTES:
        for match_id, data in sqlite3.connect(caminho).execute("SELECT match_id, data FROM partidas"):
            info = unpack(data)["info"]
            if info["gameDuration"] < MIN_MINUTOS * 60:
                continue
            por_time = defaultdict(dict)
            for p in info["participants"]:
                por_time[p["teamId"]][p["teamPosition"]] = p
            for time, rotas in por_time.items():
                outro = por_time[300 - time]
                s, adc = rotas.get("UTILITY"), rotas.get("BOTTOM")
                es, eadc = outro.get("UTILITY"), outro.get("BOTTOM")
                if not (s and adc and es and eadc):
                    continue
                c = s.get("challenges", {})
                yield {
                    "match_id": match_id, "faixa": fonte, "minutos": info["gameDuration"] / 60, "vitoria": int(s["win"]),
                    "campeao": s["championName"], "classe": classes.get(s["championName"], "Outros"),
                    "adv": es["championName"], "adv_classe": classes.get(es["championName"], "Outros"),
                    "adc": adc["championName"], "adv_adc": eadc["championName"],
                    "mortes": s["deaths"], "abates": s["kills"], "assist": s["assists"],
                    "kp": c.get("killParticipation"), "visao": s["visionScore"],
                    "sentinelas": s["wardsPlaced"], "destruidas": s["wardsKilled"], "controle": s["detectorWardsPlaced"],
                    "puuid": s["puuid"],
                    **{k: c.get(v) for k, v in STATS_CHALLENGES.items()},
                }


def _taxa(v: int, n: int) -> dict:
    p = v / n
    return {"jogos": n, "vitoria": round(p, 4), "margem95": round(1.96 * math.sqrt(p * (1 - p) / n), 4)}


def draft() -> dict:
    linhas = list(_linhas_suporte())
    saida = {"suportes": len(linhas), "faixas": {}}
    for faixa in ("topo", "elos", "todas"):
        ls = [r for r in linhas if faixa == "todas" or r["faixa"] == faixa]
        n = len(ls)
        cls = defaultdict(lambda: [0, 0])
        for r in ls:
            cls[r["classe"]][0] += r["vitoria"]
            cls[r["classe"]][1] += 1
        # classe contra classe (suporte inimigo)
        mat = defaultdict(lambda: [0, 0])
        for r in ls:
            mat[(r["classe"], r["adv_classe"])][0] += r["vitoria"]
            mat[(r["classe"], r["adv_classe"])][1] += 1
        # campeões: vitória geral e contra cada classe; "seguro às cegas" = pior classe adversária
        camp = defaultdict(lambda: defaultdict(lambda: [0, 0]))
        for r in ls:
            for k in ("_total", r["adv_classe"]):
                camp[r["campeao"]][k][0] += r["vitoria"]
                camp[r["campeao"]][k][1] += 1
        campeoes = []
        for ch, d in camp.items():
            v, j = d["_total"]
            if j < MIN_JOGOS_CAMPEAO:
                continue
            contra = {k: _taxa(*x) for k, x in d.items() if k != "_total" and x[1] >= MIN_JOGOS_CONFRONTO}
            pior = min(contra.items(), key=lambda kv: kv[1]["vitoria"]) if contra else None
            campeoes.append({"campeao": ch, "classe": _classes().get(ch, "Outros"), **_taxa(v, j),
                             "escolha": round(j / n, 4), "contraClasse": contra,
                             "piorClasse": pior[0] if pior else None, "piorVitoria": pior[1]["vitoria"] if pior else None})
        campeoes.sort(key=lambda c: -c["jogos"])
        # duplas com o atirador
        duplas = defaultdict(lambda: [0, 0])
        for r in ls:
            duplas[(r["campeao"], r["adc"])][0] += r["vitoria"]
            duplas[(r["campeao"], r["adc"])][1] += 1
        saida["faixas"][faixa] = {
            "suportes": n,
            "classes": {k: {**_taxa(*x), "escolha": round(x[1] / n, 4)} for k, x in cls.items()},
            "classeContraClasse": [{"classe": a, "contra": b, **_taxa(*x)} for (a, b), x in mat.items() if x[1] >= MIN_JOGOS_CONFRONTO],
            "campeoes": campeoes,
            "duplas": sorted(({"suporte": s, "atirador": a, **_taxa(*x)} for (s, a), x in duplas.items() if x[1] >= MIN_JOGOS_CONFRONTO),
                             key=lambda d: -d["vitoria"]),
        }
    return saida


# --- como jogam os que vencem (só partidas, sem timeline) ----------------------------------------------------------

STATS_CHALLENGES = {
    "cobertura_controle": "controlWardTimeCoverageInRiverOrEnemyHalf",  # parcela do jogo com sentinela de controle no rio/lado inimigo
    "sentinelas_tiradas_20": "wardTakedownsBefore20M",
    "visao_vs_adversario": "visionScoreAdvantageLaneOpponent",
    "cura_escudo": "effectiveHealAndShielding",
    "dano_time": "teamDamagePercentage",
    "dano_recebido_time": "damageTakenOnTeamPercentage",
    "imobilizacoes": "enemyChampionImmobilizations",
    "salvou_aliado": "saveAllyFromDeath",
    "missao_no_tempo": "completeSupportQuestInTime",
    "abates_inicio": "takedownsFirstXMinutes",
    "dragoes": "dragonTakedowns",
}
# Médias por minuto de jogo (o resto é parcela ou por partida).
POR_MINUTO = {"mortes", "assist", "visao", "sentinelas", "destruidas", "controle", "imobilizacoes", "cura_escudo"}
METRICAS = ["mortes", "assist", "kp", "visao", "sentinelas", "destruidas", "controle", "cobertura_controle",
            "sentinelas_tiradas_20", "visao_vs_adversario", "cura_escudo", "dano_time", "dano_recebido_time",
            "imobilizacoes", "salvou_aliado", "missao_no_tempo", "abates_inicio", "dragoes"]


def _medias(ls) -> dict:
    out = {}
    for m in METRICAS:
        xs = [(r[m] / r["minutos"] if m in POR_MINUTO else r[m]) for r in ls if r.get(m) is not None]
        out[m] = round(sum(xs) / len(xs), 4) if xs else None
    return out


def como_jogam(linhas) -> dict:
    """Suportes do topo: os de maior vitória na temporada contra os de menor; e o topo contra Ferro a Diamante."""
    from collections import Counter
    con = sqlite3.connect(DATA_DIR / "rotas.sqlite")
    temporada = {p: (v, d) for p, v, d in con.execute("SELECT puuid, vitorias, derrotas FROM jogadores WHERE amostrado = 1")}
    topo = [r for r in linhas if r["faixa"] == "topo"]
    # Rota principal dos amostrados, contando todas as partidas deles no topo.
    from .db import unpack
    rotas = defaultdict(Counter)
    for (data,) in con.execute("SELECT data FROM partidas"):
        info = unpack(data)["info"]
        if info["gameDuration"] < MIN_MINUTOS * 60:
            continue
        for p in info["participants"]:
            if p["puuid"] in temporada and p["teamPosition"]:
                rotas[p["puuid"]][p["teamPosition"]] += 1
    mains = {p for p, c in rotas.items() if sum(c.values()) >= 5 and c.most_common(1)[0][0] == "UTILITY"}
    taxa = {p: v / (v + d) for p, (v, d) in temporada.items() if p in mains}
    ordem = sorted(taxa, key=taxa.get)
    terco = len(ordem) // 3
    baixo, alto = set(ordem[:terco]), set(ordem[-terco:])
    jogos_alto = [r for r in topo if r["puuid"] in alto]
    jogos_baixo = [r for r in topo if r["puuid"] in baixo]
    # Por jogador: média de cada métrica nos jogos de suporte contra a vitória na temporada (correlação, IC por bootstrap).
    import random
    import statistics as st
    por_todos = defaultdict(list)
    for r in topo:
        if r["puuid"] in temporada:
            por_todos[r["puuid"]].append(r)
    taxa_todos = {p: v / (v + d) for p, (v, d) in temporada.items()}
    recortes = {"mains": {p: js for p, js in por_todos.items() if p in mains},
                "todos": {p: js for p, js in por_todos.items() if len(js) >= 5}}  # 5+ jogos de suporte, main ou não

    def correlacoes(por) -> dict:
        rng = random.Random(SEMENTE_BOOT)
        corr = lambda pt: st.correlation([a for a, _ in pt], [b for _, b in pt])
        out = {}
        for m in METRICAS:
            pts = [(med, taxa_todos[p]) for p, js in por.items() if (med := _medias(js)[m]) is not None]
            if len(pts) < 30:
                continue
            boot = sorted(corr([rng.choice(pts) for _ in pts]) for _ in range(1000))
            out[m] = {"r": round(corr(pts), 3), "ic95": [round(boot[25], 3), round(boot[975], 3)], "jogadores": len(pts)}
        return out

    return {
        "mainsSuporteTopo": len(mains),
        "correlacaoComVitoriaTemporada": {k: correlacoes(v) for k, v in recortes.items()},
        "vencedores": {"jogadores": len(alto), "jogos": len(jogos_alto),
                       "vitoriaTemporadaMin": round(min(taxa[p] for p in alto), 4), "medias": _medias(jogos_alto)},
        "outros": {"jogadores": len(baixo), "jogos": len(jogos_baixo),
                   "vitoriaTemporadaMax": round(max(taxa[p] for p in baixo), 4), "medias": _medias(jogos_baixo)},
        "topoContraElos": {"topo": _medias(topo), "elos": _medias([r for r in linhas if r["faixa"] == "elos"])},
        "vitoriaContraDerrota": {f: {"vitoria": _medias([r for r in linhas if r["faixa"] == f and r["vitoria"]]),
                                     "derrota": _medias([r for r in linhas if r["faixa"] == f and not r["vitoria"]])}
                                 for f in ("topo", "elos")},
        "metricasPorMinuto": sorted(POR_MINUTO),
    }


# --- timelines ------------------------------------------------------------------------------------------------------

ITEM_CONTROLE = 2055
ITEM_MISSAO_ULTIMO = 3867  # Bounty of Worlds: destruído quando a missão do item de suporte se completa


MAPA = 15000
ITEM_LENTE = 3364
ITENS_MISSAO = {3865, 3866, 3867, 3869, 3870, 3871, 3876, 3877}
MONSTROS = {"DRAGON": "dragão", "HORDE": "larvas", "RIFTHERALD": "arauto", "BARON_NASHOR": "barão"}
JANELA_VISAO_MS = 90_000
JANELA_LUTA_MS = 20_000
MIN_ABATES_LUTA = 3
DIST_PRESENCA = 3000
DDRAGON_ITENS = DATA_DIR / "ddragon" / "item_pt_BR_16.23.1.json"


def _itens_lendarios() -> dict:
    """id -> nome dos itens completos (2.000+ de ouro, sem evolução), fora botas e a linha do item de suporte."""
    dados = json.loads(DDRAGON_ITENS.read_text(encoding="utf-8"))["data"]
    return {int(i): d["name"] for i, d in dados.items()
            if d.get("gold", {}).get("total", 0) >= 2000 and not d.get("into") and "Boots" not in d.get("tags", [])
            and int(i) not in ITENS_MISSAO}


def _norm(p, vermelho):
    """Posição de 0 a 1 com a base do time embaixo à esquerda (o vermelho é refletido na diagonal top-bot)."""
    x, y = (MAPA - p["y"], MAPA - p["x"]) if vermelho else (p["x"], p["y"])
    return x / MAPA, y / MAPA


def _zona(x, y):
    """Mesma divisão do mapa do Ninja Kiwi (lolflex/ninjakiwi.py), em coordenadas normalizadas."""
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


JANELA_POS_SENTINELA_MS = 5_000  # sentinela até 5 s do registro de posição do minuto


def _regiao(x, y):
    """Região do mapa, com a base do time embaixo à esquerda. O rio é a diagonal do top ao bot (x + y = 1); 'lado bot'
    é a metade abaixo da rota do meio (x > y)."""
    if x < .2 and y < .2:
        return "base"
    if x > .8 and y > .8:
        return "base inimiga"
    if y < .12 or x > .88:
        return "rota bot"
    if x < .12 or y > .88:
        return "rota top"
    if abs(x - y) < .08:
        return "rota mid"
    lado = "lado bot" if x > y else "lado top"
    soma = x + y
    if abs(soma - 1) < .1:
        return f"rio, {lado}"
    return f"selva sua, {lado}" if soma < 1 else f"selva inimiga, {lado}"


def _tercos_suporte() -> tuple[set, set]:
    """Mains de suporte do topo (rotas.sqlite): o terço de maior e o de menor vitória na temporada."""
    from .db import unpack
    con = sqlite3.connect(DATA_DIR / "rotas.sqlite")
    temporada = {p: v / (v + d) for p, v, d in con.execute("SELECT puuid, vitorias, derrotas FROM jogadores WHERE amostrado = 1")}
    rotas = defaultdict(Counter)
    for (data,) in con.execute("SELECT data FROM partidas"):
        info = unpack(data)["info"]
        if info["gameDuration"] < MIN_MINUTOS * 60:
            continue
        for p in info["participants"]:
            if p["puuid"] in temporada and p["teamPosition"]:
                rotas[p["puuid"]][p["teamPosition"]] += 1
    mains = sorted((p for p, c in rotas.items() if sum(c.values()) >= 5 and c.most_common(1)[0][0] == "UTILITY"),
                   key=temporada.get)
    terco = len(mains) // 3
    return set(mains[-terco:]), set(mains[:terco])


def _jogos_com_timeline(fonte, caminho):
    from .db import unpack
    tls = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    partidas = sqlite3.connect(caminho)
    for match_id, data in tls.execute("SELECT match_id, data FROM timelines WHERE fonte = ?", (fonte,)):
        linha = partidas.execute("SELECT data FROM partidas WHERE match_id = ?", (match_id,)).fetchone()
        if not linha:
            continue
        info = unpack(linha[0])["info"]
        if info["gameDuration"] < MIN_MINUTOS * 60:
            continue
        frames = unpack(data)["info"]["frames"]
        if len(frames) < 16:
            continue
        yield info, frames


class _Acum:
    """Contador de vitórias (ou de qualquer sim/não) por grupo."""

    def __init__(self):
        self.d = defaultdict(lambda: [0, 0])

    def add(self, chave, sim):
        self.d[chave][0] += int(sim)
        self.d[chave][1] += 1

    def lista(self, nome="grupo", minimo=1):
        return [{nome: k, **_taxa(v, n)} for k, (v, n) in sorted(self.d.items(), key=lambda kv: str(kv[0])) if n >= minimo]


def _media_lista(xs):
    return round(sum(xs) / len(xs), 2) if xs else None


def analisar_timelines(fonte, caminho, tercos=None) -> dict:
    """Uma passada pelas timelines de uma faixa: missão, roam, ganks, visão em objetivos, lente, nível 2, primeira
    volta, lutas, presença em objetivos e primeiro item."""
    import statistics as st
    itens = _itens_lendarios()
    n_jogos = 0
    missao = defaultdict(lambda: [0, 0, []])
    roam = defaultdict(lambda: defaultdict(list))
    roam_base = defaultdict(list)
    gank_tempo = Counter()          # ganks no bot por meio minuto
    gank_zona_cacador = Counter()   # de onde veio o caçador inimigo (minuto anterior)
    gank_risco_posicao = _Acum()    # posição do atirador no minuto -> gank fatal no minuto seguinte
    gank_risco_visao = _Acum()      # sentinelas do suporte nos 90 s antes -> gank fatal no minuto seguinte
    gank_pos = []                   # onde a vítima morreu (normalizado)
    obj_visao = _Acum()
    obj_limpeza = _Acum()
    obj_presenca = _Acum()
    lente = _Acum()
    lente_min = []
    sentinelas_minuto = defaultdict(list)
    nivel2 = defaultdict(lambda: {"jogos": 0, "abate4": 0, "morte4": 0, "vitoria": 0, "ouro5": [], "ouro10": [], "xp5": [],
                                  "tropas10": [], "ganks10": [], "avanco": [],
                                  "tropas5": [], "abates5": [], "limpo5": []})
    roam_objetivos = Counter()
    volta = _Acum()
    volta_min = []
    lutas = _Acum()
    lutas_freq = Counter()
    item = defaultdict(_Acum)
    item_min = defaultdict(list)
    alto, baixo = tercos or (set(), set())
    sent_regiao = defaultdict(Counter)  # (grupo, fase) -> região
    sent_grade = defaultdict(lambda: [[0] * 12 for _ in range(12)])
    sent_total = sent_usadas = 0
    posicao_rota = []  # (avanço médio do atirador nos min 2-10, tropas do atirador -rival aos 10, ouro da dupla aos 10, mortes da dupla até 10, vitória)

    for info, fr in _jogos_com_timeline(fonte, caminho):
        n_jogos += 1
        eventos = [e for f in fr for e in f["events"]]
        ps = {p["participantId"]: p for p in info["participants"]}
        papel = {(p["teamId"], p["teamPosition"]): p["participantId"] for p in info["participants"]}
        minutos = info["gameDuration"] / 60

        def F(m, pid):
            return fr[min(m, len(fr) - 1)]["participantFrames"][str(pid)]

        def morto(pid, t, janela=30_000):
            return any(e["type"] == "CHAMPION_KILL" and e["victimId"] == pid and t - janela <= e["timestamp"] <= t
                       for e in eventos)

        abates = [e for e in eventos if e["type"] == "CHAMPION_KILL"]
        sentinelas = [e for e in eventos if e["type"] == "WARD_PLACED" and e.get("wardType") != "UNDEFINED"]
        limpezas = [e for e in eventos if e["type"] == "WARD_KILL"]
        monstros = [e for e in eventos if e["type"] == "ELITE_MONSTER_KILL" and e.get("monsterType") in MONSTROS]
        compras = [e for e in eventos if e["type"] == "ITEM_PURCHASED"]

        # lutas do jogo: grupos de 3+ abates com no máximo 20 s entre eles
        grupos, atual = [], []
        for e in abates:
            if atual and e["timestamp"] - atual[-1]["timestamp"] > JANELA_LUTA_MS:
                grupos.append(atual)
                atual = []
            atual.append(e)
        if atual:
            grupos.append(atual)
        grupos = [g for g in grupos if len(g) >= MIN_ABATES_LUTA]

        for time in (100, 200):
            outro = 300 - time
            try:
                s, a = papel[(time, "UTILITY")], papel[(time, "BOTTOM")]
                es, ea, ej = papel[(outro, "UTILITY")], papel[(outro, "BOTTOM")], papel[(outro, "JUNGLE")]
            except KeyError:
                continue
            verm = time == 200
            venceu = ps[s]["win"]
            ids_time = {pid for (t, _), pid in papel.items() if t == time}
            classe = _classes().get(ps[s]["championName"], "Outros")

            def dif(m, x, y, k="totalGold"):
                return F(m, x)[k] - F(m, y)[k]

            def dif_time(m):
                return sum(v["totalGold"] * (1 if int(k) in ids_time else -1)
                           for k, v in fr[min(m, len(fr) - 1)]["participantFrames"].items())

            # missão e sentinelas de controle antes dela
            fim_missao = next((e["timestamp"] / 60000 for e in eventos if e["type"] == "ITEM_DESTROYED"
                               and e.get("participantId") == s and e.get("itemId") == ITEM_MISSAO_ULTIMO), None)
            if fim_missao is not None:
                k = min(3, sum(1 for e in compras if e["participantId"] == s and e["itemId"] == ITEM_CONTROLE
                               and e["timestamp"] / 60000 < fim_missao))
                missao[k][0] += int(venceu)
                missao[k][1] += 1
                missao[k][2].append(fim_missao)

            # roam: suporte vivo no mid ou no lado de cima, atirador no bot, minutos 3 a 14
            fora = {}
            for m in range(3, 15):
                xs, ys = _norm(F(m, s)["position"], verm)
                xa, ya = _norm(F(m, a)["position"], verm)
                adc_bot = (ya < .3 or xa > .7) and not (xa < .2 and ya < .2)
                sup_longe = (xs - ys) < -0.05 and not (xs < .2 and ys < .2)
                fora[m] = adc_bot and sup_longe and not morto(s, m * 60000, 40_000)
            m = 3
            while m < 15:
                if fora[m]:
                    i = m
                    while i < 15 and fora[i]:
                        i += 1
                    t0, t1 = (m - 1) * 60000, i * 60000
                    abate = any(t0 <= e["timestamp"] <= t1 and (e["killerId"] == s or s in e.get("assistingParticipantIds", []))
                                for e in abates)
                    objetivo = any(t0 <= e["timestamp"] <= t1 and e.get("killerTeamId") == time for e in monstros)
                    tipo = "abate" if abate else "objetivo" if objetivo else "nada"
                    if tipo == "objetivo":
                        roam_objetivos.update({e["monsterType"] for e in monstros
                                               if t0 <= e["timestamp"] <= t1 and e.get("killerTeamId") == time})
                    janela = i - m + 1
                    r = roam[tipo]
                    r["sup_ouro"].append(dif(i, s, es) - dif(m - 1, s, es))
                    r["adc_ouro"].append(dif(i, a, ea) - dif(m - 1, a, ea))
                    r["sup_xp"].append(dif(i, s, es, "xp") - dif(m - 1, s, es, "xp"))
                    r["adc_tropas"].append((F(i, a)["minionsKilled"] - F(i, ea)["minionsKilled"])
                                           - (F(m - 1, a)["minionsKilled"] - F(m - 1, ea)["minionsKilled"]))
                    r["placas"].append(sum(1 for e in eventos if e["type"] == "TURRET_PLATE_DESTROYED"
                                           and t0 <= e["timestamp"] <= t1 and e.get("laneType") == "BOT_LANE"
                                           and e.get("teamId") == time))
                    r["adc_morreu"].append(int(any(t0 <= e["timestamp"] <= t1 and e["victimId"] == a for e in abates)))
                    r["time_ouro"].append(dif_time(i) - dif_time(m - 1))
                    r["janela"].append(janela)
                    r["vitoria"].append(int(venceu))
                    m = i
                else:
                    if m >= 4 and not fora[m - 1]:
                        roam_base["time_ouro"].append(dif_time(m) - dif_time(m - 1))
                        roam_base["sup_ouro"].append(dif(m, s, es) - dif(m - 1, s, es))
                        roam_base["adc_ouro"].append(dif(m, a, ea) - dif(m - 1, a, ea))
                        roam_base["sup_xp"].append(dif(m, s, es, "xp") - dif(m - 1, s, es, "xp"))
                        roam_base["adc_tropas"].append((F(m, a)["minionsKilled"] - F(m, ea)["minionsKilled"])
                                                       - (F(m - 1, a)["minionsKilled"] - F(m - 1, ea)["minionsKilled"]))
                        roam_base["placas"].append(sum(1 for e in eventos if e["type"] == "TURRET_PLATE_DESTROYED"
                                                       and (m - 1) * 60000 <= e["timestamp"] < m * 60000
                                                       and e.get("laneType") == "BOT_LANE" and e.get("teamId") == time))
                        roam_base["adc_morreu"].append(int(any((m - 1) * 60000 <= e["timestamp"] < m * 60000
                                                               and e["victimId"] == a for e in abates)))
                    m += 1

            # ganks no bot: abate em atirador ou suporte com o caçador inimigo, de 1:30 a 14:00
            ganks = [e for e in abates if e["victimId"] in (a, s) and 90_000 <= e["timestamp"] <= 14 * 60000
                     and (e["killerId"] == ej or ej in e.get("assistingParticipantIds", []))]
            for e in ganks:
                gank_tempo[int(e["timestamp"] // 30000)] += 1
                if "position" in e:
                    gank_pos.append(_norm(e["position"], verm))
                anterior = int(e["timestamp"] // 60000)
                xj, yj = _norm(F(anterior, ej)["position"], verm)
                gank_zona_cacador[_zona(xj, yj)] += 1
            for m in range(2, 14):
                t = m * 60000
                if morto(a, t) or morto(s, t):
                    continue
                xa, ya = _norm(F(m, a)["position"], verm)
                if not (ya < .3 or xa > .7) or (xa < .2 and ya < .2):
                    continue  # atirador fora da rota bot
                sofreu = any(t < e["timestamp"] <= t + 60000 for e in ganks)
                avanco = round(min(.95, max(.05, (xa + ya) / 2)) * 10) / 10  # 0 = perto da sua base, 1 = da inimiga
                gank_risco_posicao.add(avanco, sofreu)
                vis = sum(1 for e in sentinelas if e["creatorId"] == s and t - JANELA_VISAO_MS <= e["timestamp"] <= t)
                fase = "2 a 5" if m <= 5 else "6 a 9" if m <= 9 else "10 a 13"
                gank_risco_visao.add((fase, min(vis, 3)), sofreu)

            # objetivos: sentinelas e limpezas do suporte nos 90 s antes, e presença dele
            for e in monstros:
                t = e["timestamp"]
                pegou = e.get("killerTeamId") == time
                vis = sum(1 for w in sentinelas if w["creatorId"] == s and t - JANELA_VISAO_MS <= w["timestamp"] <= t)
                limp = sum(1 for w in limpezas if w["killerId"] == s and t - JANELA_VISAO_MS <= w["timestamp"] <= t)
                obj_visao.add(min(vis, 3), pegou)
                obj_limpeza.add(min(limp, 2), pegou)
                if "position" in e:
                    pos = F(round(t / 60000), s)["position"]
                    perto = (math.hypot(pos["x"] - e["position"]["x"], pos["y"] - e["position"]["y"]) <= DIST_PRESENCA
                             and not morto(s, t, 45_000))
                    obj_presenca.add(("perto" if perto else "longe"), pegou)

            # onde a dupla passa a fase de rotas: avanço médio do atirador (0 = sua base, 1 = base inimiga), minutos 2 a 10
            avancos = []
            for m in range(2, 11):
                x, y = _norm(F(m, a)["position"], verm)
                if (y < .3 or x > .7) and not (x < .2 and y < .2):
                    avancos.append((x + y) / 2)
            if len(avancos) >= 5:
                posicao_rota.append((sum(avancos) / len(avancos), F(10, a)["minionsKilled"] - F(10, ea)["minionsKilled"],
                                     F(10, a)["totalGold"] + F(10, s)["totalGold"] - F(10, ea)["totalGold"] - F(10, es)["totalGold"],
                                     sum(1 for e in abates if e["timestamp"] < 600_000 and e["victimId"] in (a, s)), int(venceu)))

            # onde o suporte sentinela (aproximado): posição dele no registro do minuto, se a sentinela caiu a até 5 s
            grupos_sup = ["todos"] + (["vencedores"] if ps[s]["puuid"] in alto else ["outros"] if ps[s]["puuid"] in baixo else [])
            for w in sentinelas:
                if w["creatorId"] != s:
                    continue
                sent_total += 1
                m = round(w["timestamp"] / 60000)
                if abs(w["timestamp"] - m * 60000) > JANELA_POS_SENTINELA_MS or m >= len(fr) or morto(s, w["timestamp"]):
                    continue
                sent_usadas += 1
                x, y = _norm(F(m, s)["position"], verm)
                fase = "rotas" if m <= 14 else "depois"
                for g in grupos_sup:
                    sent_regiao[(g, fase)][_regiao(x, y)] += 1
                    sent_grade[(g, fase)][11 - min(11, int(y * 12))][min(11, int(x * 12))] += 1

            # lente do oráculo
            t_lente = next((e["timestamp"] / 60000 for e in compras if e["participantId"] == s and e["itemId"] == ITEM_LENTE), None)
            faixa_lente = ("nunca" if t_lente is None else "antes de 6" if t_lente < 6 else "6 a 10" if t_lente < 10
                           else "10 a 15" if t_lente < 15 else "15 ou mais")
            lente.add(faixa_lente, venceu)
            if t_lente is not None:
                lente_min.append(t_lente)
            for mm in range(0, min(int(minutos), 30)):
                sentinelas_minuto[mm].append(sum(1 for e in sentinelas if e["creatorId"] == s
                                                 and mm * 60000 <= e["timestamp"] < (mm + 1) * 60000))

            # nível 2: quem da dupla chega primeiro
            def lvl2(pid):
                return next((e["timestamp"] for e in eventos if e["type"] == "LEVEL_UP" and e["participantId"] == pid
                             and e.get("level") == 2), None)
            nosso = [x for x in (lvl2(a), lvl2(s)) if x]
            deles = [x for x in (lvl2(ea), lvl2(es)) if x]
            if nosso and deles and min(nosso) != min(deles):
                chave = "primeiro" if min(nosso) < min(deles) else "segundo"
                n2 = nivel2[chave]
                n2["jogos"] += 1
                n2["abate4"] += int(any(e["timestamp"] < 4 * 60000 and e["victimId"] in (ea, es) for e in abates))
                n2["morte4"] += int(any(e["timestamp"] < 4 * 60000 and e["victimId"] in (a, s) for e in abates))
                n2["vitoria"] += int(venceu)
                n2["ouro5"].append(F(5, a)["totalGold"] + F(5, s)["totalGold"] - F(5, ea)["totalGold"] - F(5, es)["totalGold"])
                n2["ouro10"].append(F(10, a)["totalGold"] + F(10, s)["totalGold"] - F(10, ea)["totalGold"] - F(10, es)["totalGold"])
                n2["xp5"].append(F(5, a)["xp"] + F(5, s)["xp"] - F(5, ea)["xp"] - F(5, es)["xp"])
                # de onde vem o ouro dos 5 min: tropas da dupla, abates entre as duplas e o recorte sem nenhum abate no bot
                tropas5 = sum(F(5, x)["minionsKilled"] for x in (a, s)) - sum(F(5, x)["minionsKilled"] for x in (ea, es))
                mortes5 = [e["victimId"] for e in abates if e["timestamp"] < 5 * 60000]
                n2["tropas5"].append(tropas5)
                n2["abates5"].append(sum(v in (ea, es) for v in mortes5) - sum(v in (a, s) for v in mortes5))
                if not any(v in (a, s, ea, es) for v in mortes5):
                    n2["limpo5"].append((n2["ouro5"][-1], tropas5))
                n2["tropas10"].append(F(10, a)["minionsKilled"] - F(10, ea)["minionsKilled"])
                n2["ganks10"].append(sum(1 for e in ganks if e["timestamp"] < 600_000))
                if avancos:
                    n2["avanco"].append(sum(avancos) / len(avancos))

            # primeira volta à base: primeira compra depois de 1:30
            t_volta = next((e["timestamp"] / 60000 for e in compras if e["participantId"] == s and e["timestamp"] > 90_000), None)
            if t_volta is not None:
                volta_min.append(t_volta)
                volta.add("antes de 3" if t_volta < 3 else "3 a 4" if t_volta < 4 else "4 a 5" if t_volta < 5 else "5 ou mais",
                          venceu)

            # lutas (a partir do minuto 10): suporte morre primeiro do time, morre depois, ou sobrevive
            for g in grupos:
                if g[0]["timestamp"] < 10 * 60000:
                    continue
                nossos = sum(e["killerId"] in ids_time for e in g)
                if nossos * 2 == len(g):
                    continue  # empate
                ganhou = nossos * 2 > len(g)
                mortes_time = [e for e in g if e["victimId"] in ids_time]
                esteve = any(e["killerId"] == s or e["victimId"] == s or s in e.get("assistingParticipantIds", []) for e in g)
                if not esteve:
                    estado = "fora da luta"
                elif mortes_time and mortes_time[0]["victimId"] == s:
                    estado = "morreu primeiro"
                elif any(e["victimId"] == s for e in g):
                    estado = "morreu depois"
                else:
                    estado = "sobreviveu"
                lutas.add(estado, ganhou)
                lutas_freq[estado] += 1

            # primeiro item completo
            prim = next((e for e in compras if e["participantId"] == s and e["itemId"] in itens), None)
            if prim:
                nome = itens[prim["itemId"]]
                item[classe].add(nome, venceu)
                item_min[nome].append(prim["timestamp"] / 60000)

    def roam_resumo(r):
        # desconta o que muda num minuto normal com o suporte na rota (a janela do roam tem 'janela' minutos)
        base = {k: sum(v) / len(v) for k, v in roam_base.items() if v}
        out = {"casos": len(r["janela"]), "vitoria": _media_lista(r["vitoria"]), "janelaMin": _media_lista(r["janela"])}
        for k in ("sup_ouro", "adc_ouro", "sup_xp", "adc_tropas", "time_ouro"):
            out[k] = round(sum(v - base[k] * j for v, j in zip(r[k], r["janela"])) / len(r[k]), 1) if r[k] else None
        out["placasPerdidas"] = _media_lista(r["placas"])
        out["placasNormal"] = round(base["placas"] * out["janelaMin"], 2) if r["janela"] else None
        out["adcMorreu"] = _media_lista(r["adc_morreu"])
        out["adcMorreuNormal"] = round(1 - (1 - base["adc_morreu"]) ** out["janelaMin"], 3) if r["janela"] else None
        return out

    posicao_rota.sort()
    terco = len(posicao_rota) // 3
    tercos_rota = {}
    for nome, g in (("perto da sua torre", posicao_rota[:terco]), ("meio", posicao_rota[terco:-terco or None]),
                    ("empurrando", posicao_rota[-terco:] if terco else [])):
        if g:
            tercos_rota[nome] = {"duplas": len(g), "avanco": round(st.mean(x[0] for x in g), 3),
                                 "tropasAtirador10": round(st.mean(x[1] for x in g), 1), "ouroDupla10": round(st.mean(x[2] for x in g), 1),
                                 "mortesDupla10": round(st.mean(x[3] for x in g), 2), **_taxa(sum(x[4] for x in g), len(g))}
    total_lutas = sum(lutas_freq.values()) or 1
    grade = 12
    calor = [[0] * grade for _ in range(grade)]
    for x, y in gank_pos:
        calor[grade - 1 - min(grade - 1, int(y * grade))][min(grade - 1, int(x * grade))] += 1
    return {
        "jogos": n_jogos,
        "missao": [{"controles": k, "maisDe": k == 3, **_taxa(v, n), "missaoMedianaMin": round(st.median(ms), 2)}
                   for k, (v, n, ms) in sorted(missao.items())],
        "roam": {tipo: roam_resumo(r) for tipo, r in roam.items()},
        "roamObjetivos": dict(roam_objetivos.most_common()),
        "ganks": {
            "total": sum(gank_tempo.values()),
            "porMeioMinuto": [{"de": k * 30, "ganks": v} for k, v in sorted(gank_tempo.items())],
            "deOndeVeioOCacador": {k: round(v / max(1, sum(gank_zona_cacador.values())), 4) for k, v in gank_zona_cacador.most_common()},
            "riscoPorAvancoDoAtirador": gank_risco_posicao.lista("avanco"),
            "riscoPorSentinelasDoSuporte": [{"minutos": k[0], "sentinelas90s": k[1], **_taxa(v, n)}
                                            for k, (v, n) in sorted(gank_risco_visao.d.items())],
            "mapaDeCalor": {"grade": grade, "nota": "linha 0 = topo do mapa; base do time embaixo à esquerda", "celulas": calor},
        },
        "objetivos": {"pegouPorSentinelas90s": obj_visao.lista("sentinelas"), "pegouPorLimpezas90s": obj_limpeza.lista("limpezas"),
                      "pegouPorPresencaDoSuporte": obj_presenca.lista("suporte")},
        "lente": {"vitoriaPorMinutoDaTroca": lente.lista("troca"), "minutoMediano": round(st.median(lente_min), 2) if lente_min else None},
        "sentinelasPorMinuto": [{"minuto": mm, "media": round(sum(v) / len(v), 3)} for mm, v in sorted(sentinelas_minuto.items())],
        "nivel2": {k: {"jogos": v["jogos"], "abateAte4": round(v["abate4"] / v["jogos"], 4), "morteAte4": round(v["morte4"] / v["jogos"], 4),
                       "vitoria": round(v["vitoria"] / v["jogos"], 4), "ouroDupla5": round(st.mean(v["ouro5"]), 1),
                       "ouroDupla10": round(st.mean(v["ouro10"]), 1), "xpDupla5": round(st.mean(v["xp5"]), 1),
                       "tropasAtirador10": round(st.mean(v["tropas10"]), 1), "mortesPorGank10": round(st.mean(v["ganks10"]), 3),
                       "tropasDupla5": round(st.mean(v["tropas5"]), 2), "abatesSaldo5": round(st.mean(v["abates5"]), 3),
                       "semAbate5": {"jogos": len(v["limpo5"]), "ouroDupla5": round(st.mean(x[0] for x in v["limpo5"]), 1),
                                     "tropasDupla5": round(st.mean(x[1] for x in v["limpo5"]), 2)} if v["limpo5"] else None,
                       "avancoMedio": round(st.mean(v["avanco"]), 4) if v["avanco"] else None}
                   for k, v in nivel2.items() if v["jogos"]},
        "primeiraVolta": {"vitoriaPorMinuto": volta.lista("minuto"), "minutoMediano": round(st.median(volta_min), 2) if volta_min else None},
        "lutas": {"vitoriaDaLuta": lutas.lista("suporte"), "frequencia": {k: round(v / total_lutas, 4) for k, v in lutas_freq.items()}},
        "posicaoNaRota": {"nota": "terços das duplas pelo avanço médio do atirador na rota bot, minutos 2 a 10 (0 = sua base, 1 = base inimiga)",
                          "tercos": tercos_rota},
        "sentinelas": {
            "nota": "posição aproximada: a do suporte no registro do minuto, só para sentinelas a até 5 s dele (erro até ~1.700 unidades); base do time embaixo à esquerda; grade linha 0 = topo",
            "total": sent_total, "usadas": sent_usadas,
            "regioes": {f"{g}|{f}": {"sentinelas": sum(c.values()), "parcela": {k: round(v / sum(c.values()), 4) for k, v in c.most_common()}}
                        for (g, f), c in sent_regiao.items()},
            "grade": {f"{g}|{f}": v for (g, f), v in sent_grade.items()},
        },
        "primeiroItem": {c: [{**x, "minutoMediano": round(st.median(item_min[x["item"]]), 1)} for x in a.lista("item", MIN_JOGOS_CONFRONTO)]
                         for c, a in item.items()},
    }


# --- quanto vale um objetivo, em ouro ------------------------------------------------------------------------------------

MINUTOS_VALOR = (12, 14, 16)


def _logit(X, y, passos=30):
    """Regressão logística sem penalidade (Newton). Devolve coeficientes e covariância."""
    import numpy as np
    b = np.zeros(X.shape[1])
    for _ in range(passos):
        p = 1 / (1 + np.exp(-X @ b))
        H = (X * (p * (1 - p))[:, None]).T @ X
        d = np.linalg.solve(H, X.T @ (y - p))
        b += d
        if abs(d).max() < 1e-9:
            break
    return b, np.linalg.inv(H)


def valor_objetivos(fonte, caminho) -> dict:
    """Valor de cada objetivo em ouro: entre partidas com a mesma diferença de ouro (do time azul) no minuto M, quanto cada
    larva, dragão, arauto e torre a mais soma à chance de vitória, dividido pelo que soma 1 de ouro. O ouro que o objetivo já
    rendeu até ali (abates, torres) está na diferença de ouro; o valor é o que vem além dele. É ligação, não prova de causa."""
    import numpy as np
    linhas = {m: [] for m in MINUTOS_VALOR}
    for info, fr in _jogos_com_timeline(fonte, caminho):
        azul = {p["participantId"] for p in info["participants"] if p["teamId"] == 100}
        venceu = int(next(p["win"] for p in info["participants"] if p["teamId"] == 100))
        eventos = [e for f in fr for e in f["events"] if e["type"] in ("ELITE_MONSTER_KILL", "BUILDING_KILL")]
        for m in MINUTOS_VALOR:
            if len(fr) <= m + 1:
                continue
            pf = fr[m]["participantFrames"]
            saldo = lambda k: sum(v[k] * (1 if int(i) in azul else -1) for i, v in pf.items())
            c = Counter()
            for e in eventos:
                if e["timestamp"] > fr[m]["timestamp"]:
                    continue
                if e["type"] == "BUILDING_KILL":
                    if e.get("buildingType") == "TOWER_BUILDING":
                        c["torre"] += 1 if e["teamId"] == 200 else -1  # teamId = dono da torre
                elif e.get("killerTeamId") in (100, 200):
                    c[e["monsterType"]] += 1 if e["killerTeamId"] == 100 else -1
            linhas[m].append((venceu, saldo("totalGold") / 1000, c["HORDE"], c["DRAGON"], c["RIFTHERALD"], c["torre"], saldo("xp") / 1000))
    nomes = {2: "larva", 3: "dragao", 4: "arauto", 5: "torre"}
    out = {}
    for m, ls in linhas.items():
        a = np.array(ls, float)
        y = a[:, 0]
        res = {"jogos": len(a), "saldoDeLarvas": {str(k): int(v) for k, v in sorted(Counter(a[:, 2].astype(int).tolist()).items())}}
        for rotulo, cols in (("comOuro", [1, 2, 3, 4, 5]), ("comOuroEXp", [1, 2, 3, 4, 5, 6])):
            cols = [c for c in cols if a[:, c].any()]  # o arauto ainda não nasceu nos primeiros minutos
            X = np.column_stack([np.ones(len(a)), a[:, cols]])
            b, V = _logit(X, y)
            g = b[1]
            res[rotulo] = {"pontosPorMilDeOuro": round(float(g) * 25, 2)}  # no 50%, 1 unidade de logit = 25 pontos
            for j, nome in ((k + 1, nomes[c]) for k, c in enumerate(cols) if c in nomes):
                r = b[j] / g
                se = math.sqrt(max(0, (V[j, j] - 2 * r * V[1, j] + r * r * V[1, 1]) / g ** 2))  # método delta
                res[rotulo][nome] = {"ouro": round(float(r) * 1000), "margem95": round(1960 * se), "pontosDeVitoria": round(float(b[j]) * 25, 2)}
        # jogos parelhos (até 1.000 de ouro): quem tem 3+ larvas de saldo vence quanto?
        par = a[abs(a[:, 1]) <= 1]
        v = sum(int((r[0] == 1) == (r[2] > 0)) for r in par if abs(r[2]) >= 3)
        res["parelhosCom3Larvas"] = _taxa(v, int((abs(par[:, 2]) >= 3).sum()))
        out[str(m)] = res
    return out


def analisar_valor() -> None:
    """Só a parte do valor dos objetivos, gravada no suporte.json que já existe."""
    destino = EXPORT_DIR / "suporte.json"
    saida = json.loads(destino.read_text(encoding="utf-8"))
    saida["valorObjetivos"] = {fonte: valor_objetivos(fonte, caminho) for fonte, caminho in FONTES}
    gravar_export("suporte.json", saida, indent=2)
    print(json.dumps(saida["valorObjetivos"], ensure_ascii=False, indent=1))


# --- checklist: quanto vence quem cumpre cada item do vídeo -----------------------------------------------------------------

AVANCO_MIN = 0.43  # o terço das duplas mais coladas na própria torre fica abaixo disto (posicaoNaRota)
CONTROLE_POR_MIN = 0.2  # 6 sentinelas de controle numa partida de 30 min, a média do topo
ITENS_CHECKLIST = ("nivel2", "rota", "roam", "controle", "objetivo", "luta")


def checklist(fonte, caminho) -> dict:
    """Por suporte e partida, quais itens ele cumpriu, e quanto vence quem cumpre cada um e quantos. Os limites foram escolhidos
    antes de ver o resultado. Item sem como medir na partida (nenhum roam, nenhuma luta) fica None. É ligação, não causa: em
    "luta" e "objetivo", quem já está ganhando cumpre mais fácil."""
    partidas = []
    for info, fr in _jogos_com_timeline(fonte, caminho):
        eventos = [e for f in fr for e in f["events"]]
        ps = {p["participantId"]: p for p in info["participants"]}
        papel = {(p["teamId"], p["teamPosition"]): p["participantId"] for p in info["participants"]}
        minutos = info["gameDuration"] / 60
        abates = [e for e in eventos if e["type"] == "CHAMPION_KILL"]
        sent = [e for e in eventos if e["type"] == "WARD_PLACED" and e.get("wardType") != "UNDEFINED"]
        monstros = [e for e in eventos if e["type"] == "ELITE_MONSTER_KILL" and e.get("monsterType") in MONSTROS]
        nv2 = {e["participantId"]: e["timestamp"] for e in reversed(eventos) if e["type"] == "LEVEL_UP" and e.get("level") == 2}
        grupos, atual = [], []
        for e in abates:
            if atual and e["timestamp"] - atual[-1]["timestamp"] > JANELA_LUTA_MS:
                grupos.append(atual)
                atual = []
            atual.append(e)
        grupos = [g for g in grupos + [atual] if len(g) >= MIN_ABATES_LUTA and g[0]["timestamp"] >= 600_000]
        for time in (100, 200):
            outro = 300 - time
            try:
                s, a = papel[(time, "UTILITY")], papel[(time, "BOTTOM")]
                es, ea = papel[(outro, "UTILITY")], papel[(outro, "BOTTOM")]
            except KeyError:
                continue
            verm = time == 200
            pos = lambda m, pid: _norm(fr[min(m, len(fr) - 1)]["participantFrames"][str(pid)]["position"], verm)
            it = dict.fromkeys(ITENS_CHECKLIST)
            nos, eles = [nv2[x] for x in (a, s) if x in nv2], [nv2[x] for x in (ea, es) if x in nv2]
            if nos and eles and min(nos) != min(eles):
                it["nivel2"] = min(nos) < min(eles)
            av = [(x + y) / 2 for x, y in (pos(m, a) for m in range(2, 11)) if (y < .3 or x > .7) and not (x < .2 and y < .2)]
            if len(av) >= 5:
                it["rota"] = sum(av) / len(av) >= AVANCO_MIN
            # roam: cumpre quem só saiu da rota para render abate ou objetivo
            m, roams = 3, []
            while m < 15:
                def fora(k):
                    (xs, ys), (xa, ya) = pos(k, s), pos(k, a)
                    vivo = not any(e["victimId"] == s and k * 60000 - 40_000 <= e["timestamp"] <= k * 60000 for e in abates)
                    return ((ya < .3 or xa > .7) and not (xa < .2 and ya < .2) and (xs - ys) < -0.05
                            and not (xs < .2 and ys < .2) and vivo)
                if fora(m):
                    i = m
                    while i < 15 and fora(i):
                        i += 1
                    t0, t1 = (m - 1) * 60000, i * 60000
                    roams.append(any(t0 <= e["timestamp"] <= t1 and (e["killerId"] == s or s in e.get("assistingParticipantIds", []))
                                     for e in abates)
                                 or any(t0 <= e["timestamp"] <= t1 and e.get("killerTeamId") == time for e in monstros))
                    m = i
                else:
                    m += 1
            if roams:
                it["roam"] = all(roams)
            ctrl = sum(1 for e in eventos if e["type"] == "ITEM_PURCHASED" and e["participantId"] == s and e["itemId"] == ITEM_CONTROLE)
            it["controle"] = ctrl / minutos >= CONTROLE_POR_MIN
            if monstros:
                com = sum(any(w["creatorId"] == s and e["timestamp"] - JANELA_VISAO_MS <= w["timestamp"] <= e["timestamp"] for w in sent)
                          for e in monstros)
                it["objetivo"] = com >= .75 * len(monstros)
            if grupos:
                # cumpre quem esteve na maioria das lutas e não foi o primeiro do time a morrer nela
                ids = {pid for (t, _), pid in papel.items() if t == time}
                ok = 0
                for g in grupos:
                    mortes = [e["victimId"] for e in g if e["victimId"] in ids]
                    esteve = any(s in (e["killerId"], e["victimId"]) or s in e.get("assistingParticipantIds", []) for e in g)
                    ok += esteve and not (mortes and mortes[0] == s)
                it["luta"] = ok >= .75 * len(grupos)
            partidas.append((it, bool(ps[s]["win"])))
    out = {"jogos": len(partidas), "itens": {}}
    for k in ITENS_CHECKLIST:
        sim = [v for it, v in partidas if it[k] is True]
        nao = [v for it, v in partidas if it[k] is False]
        out["itens"][k] = {"cumpre": _taxa(sum(sim), len(sim)), "naoCumpre": _taxa(sum(nao), len(nao))}
    # quantos dos 5 itens que existem em toda partida (o roam fica fora: quase metade não sai da rota)
    cinco = [k for k in ITENS_CHECKLIST if k != "roam"]
    for nome, ks in (("porQuantos", cinco), ("porQuantosSemLuta", [k for k in cinco if k != "luta"])):
        c = defaultdict(lambda: [0, 0])
        for it, v in partidas:
            if all(it[k] is not None for k in ks):
                q = sum(it[k] for k in ks)
                c[q][0] += v
                c[q][1] += 1
        out[nome] = [{"itens": q, **_taxa(*c[q])} for q in sorted(c)]
    return out


def analisar_checklist() -> None:
    """Só o checklist, gravado no suporte.json que já existe."""
    destino = EXPORT_DIR / "suporte.json"
    saida = json.loads(destino.read_text(encoding="utf-8"))
    saida["checklist"] = {fonte: checklist(fonte, caminho) for fonte, caminho in FONTES}
    gravar_export("suporte.json", saida, indent=2)
    print(json.dumps(saida["checklist"], ensure_ascii=False))


def analisar() -> None:
    saida = {"geradoEm": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "fonte": "Riot API, solo queue BR (br1); topo = Mestre a Desafiante (coleta 14/12/2026), elos = Ferro a Diamante (24/11/2026)",
             "regras": {"minMinutos": MIN_MINUTOS, "minJogosCampeao": MIN_JOGOS_CAMPEAO, "minJogosConfronto": MIN_JOGOS_CONFRONTO,
                        "classes": "lolflex/suporte_classes.csv (classificação do canal; Outros = fora da lista)"},
             "draft": draft(), "comoJogam": como_jogam(list(_linhas_suporte())),
             "timelines": {fonte: analisar_timelines(fonte, caminho, _tercos_suporte() if fonte == "topo" else None)
                           for fonte, caminho in FONTES},
             "valorObjetivos": {fonte: valor_objetivos(fonte, caminho) for fonte, caminho in FONTES},
             "checklist": {fonte: checklist(fonte, caminho) for fonte, caminho in FONTES}}
    destino = gravar_export("suporte.json", saida, indent=2)
    print(f"gravado {destino}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="python -m lolflex.suporte")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("coletar")
    p.add_argument("--so-topo", action="store_true")
    sub.add_parser("analisar")
    sub.add_parser("checklist", help="quanto vence quem cumpre cada item do vídeo (atualiza só essa parte do suporte.json)")
    sub.add_parser("valor", help="quanto vale cada objetivo em ouro (atualiza só essa parte do suporte.json)")
    a = ap.parse_args()
    if a.cmd == "coletar":
        coletar(a.so_topo)
    elif a.cmd == "valor":
        analisar_valor()
    elif a.cmd == "checklist":
        analisar_checklist()
    else:
        analisar()
