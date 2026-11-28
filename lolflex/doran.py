"""Doran no Mundial 2026, comparado aos outros top laners: vira reports/doran.md e EXPORT_DIR/doran_data.json.

Lê do cache do gol.gg (data/golgg/<id>.json e pontos_<id>.json) os jogos listados em data/golgg/worlds2026_ids.json.
A análise usa só a biblioteca padrão. Rode com: python -m lolflex.doran

`coletar()` baixa o Main Event e precisa do pandas, porque importa lolflex.golgg. `coletar_pontos()` só precisa do requests.
O gol.gg não publica o trajeto do caçador: a presença dele vem da coordenada dos abates de que participou.
"""
import json
import re
import statistics as st
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

from .config import DATA_DIR, EXPORT_DIR, REPORTS_DIR
from .procedencia import gravar_export

TORNEIO = "Worlds 2026 Main Event"
IDS = DATA_DIR / "golgg" / "worlds2026_ids.json"
JOGADOR = "Doran"
# Ordem dos 13 jogos da T1 no torneio, por id do gol.gg: 5 no Swiss, 4 nas quartas e 4 na semifinal.
FASES = [("swiss", 5), ("quartas", 4), ("semifinal", 4)]
INICIO_QUARTAS = 83694
INICIO_SEMIFINAIS = 83713
JANELA_OBJETIVO = 60
INICIO_DE_JOGO = 900
OBJETIVOS = ("tower", "inhib", "nashor", "herald", "voidgrubs", "nexus", "dragon")
# Rotas no minimapa de 500 px do gol.gg, em fração do lado; a base azul fica embaixo, à esquerda.
ROTAS = {"top": [((.08, .72), (.08, .08)), ((.08, .08), (.72, .08))],
         "mid": [((.28, .72), (.72, .28))],
         "bot": [((.28, .92), (.92, .92)), ((.92, .92), (.92, .28))]}
LIMITE_ROTA = .14


def coletar() -> None:
    from . import golgg

    t = golgg._html(f"/tournament/tournament-matchlist/{quote(TORNEIO)}/")
    ids: set[int] = set()
    for serie in sorted({int(x) for x in re.findall(r"game/stats/(\d+)/page-(?:summary|game)", t)}):
        pagina = golgg._html(f"/game/stats/{serie}/page-summary/")
        ids |= {int(x) for x in re.findall(r"game/stats/(\d+)/page-game", pagina)} or {serie}
    for gid in sorted(ids):
        golgg.game(gid)
    IDS.write_text(json.dumps(sorted(ids)), encoding="utf8")


def _arquivo_pontos(gid: int) -> Path:
    return DATA_DIR / "golgg" / f"pontos_{gid}.json"


def coletar_pontos() -> None:
    """Guarda a coordenada de cada linha da timeline, na ordem da tabela."""
    import requests

    sessao = requests.Session()
    sessao.headers.update({"User-Agent": "Mozilla/5.0 (lol-data, pesquisa aberta, github.com/Ledu55/lol-data)"})
    for gid in json.loads(IDS.read_text(encoding="utf8")):
        destino = _arquivo_pontos(gid)
        if destino.exists():
            continue
        for tentativa in range(3):
            time.sleep(2)
            try:
                r = sessao.get(f"https://gol.gg/game/stats/{gid}/page-timeline/", timeout=60)
                r.raise_for_status()
                break
            except requests.RequestException:
                time.sleep(15 * (tentativa + 1))
        else:
            raise RuntimeError(f"gol.gg não respondeu: {gid}")
        pontos = {a: [int(x), int(y)] for a, x, y in re.findall(r"id='point_(\d+)'[^>]*left:(-?\d+)px;top:(-?\d+)px", r.text)}
        linhas = re.findall(r"<tr onmouseover='ShowPoint\((\d+)\)'", r.text)
        destino.write_text(json.dumps([pontos.get(a) for a in linhas]), encoding="utf8")


def _n(valor) -> float | None:
    try:
        return float(str(valor).replace("%", "").replace("+", "").replace(",", ""))
    except ValueError:
        return None


def _media(valores) -> float | None:
    lista = [v for v in valores if v is not None]
    return st.mean(lista) if lista else None


def _jogos() -> list[dict]:
    ids = json.loads(IDS.read_text(encoding="utf8"))
    return [json.loads((DATA_DIR / "golgg" / f"{i}.json").read_text(encoding="utf8")) for i in ids]


def _linha(jogo: dict, p: dict) -> dict:
    equipe = [x for x in jogo["players"] if x["side"] == p["side"]]
    dano = sum(_n(x.get("damage")) or 0 for x in equipe)
    indice = 0 if p["side"] == "blue" else 1
    mortes = [e["t"] for e in jogo["events"] if e["action"] == "kill" and e.get("target") == p["player"]]
    return {"jogador": p["player"], "campeao": p["champion"], "id": jogo["golgg_id"],
            "vitoria": jogo["teams"][indice]["result"] == "WIN",
            "abates": _n(p["kills"]), "mortes": _n(p["deaths"]), "assistencias": _n(p["assists"]),
            "ouro15": _n(p.get("gd15")), "cs15": _n(p.get("csd15")), "xp15": _n(p.get("xpd15")),
            "cs_min": (_n(p.get("cs")) or 0) / (jogo["length"] / 60), "solo": _n(p.get("solokills")) or 0,
            "abates_time": sum(_n(x["kills"]) or 0 for x in equipe),
            "parcela_dano": (_n(p.get("damage")) or 0) / dano if dano else None,
            "mortes_minutos": [round(t / 60, 1) for t in mortes],
            "duracao": jogo["length"]}


def _resumo(linhas: list[dict]) -> dict:
    abates, mortes, assist = (sum(x[c] or 0 for x in linhas) for c in ("abates", "mortes", "assistencias"))
    abates_time = sum(x["abates_time"] for x in linhas)
    return {"jogos": len(linhas), "vitorias": sum(x["vitoria"] for x in linhas),
            "kda": (abates + assist) / max(mortes, 1),
            "participacao": (abates + assist) / abates_time if abates_time else None,
            "cs_min": _media(x["cs_min"] for x in linhas), "solo": sum(x["solo"] for x in linhas),
            "xp15": _media(x["xp15"] for x in linhas),
            "mortes": _media(x["mortes"] for x in linhas),
            "mortes_total": mortes,
            "mortes_antes_15": _media(sum(m < INICIO_DE_JOGO / 60 for m in x["mortes_minutos"]) for x in linhas),
            "ouro15": _media(x["ouro15"] for x in linhas), "cs15": _media(x["cs15"] for x in linhas),
            "parcela_dano": _media(x["parcela_dano"] for x in linhas)}


def _fase_do_id(gid: int) -> str:
    """Fase pelo id do gol.gg: as quartas começam em IG x TES e as semifinais em Gen.G x IG."""
    return "swiss" if gid < INICIO_QUARTAS else "quartas" if gid < INICIO_SEMIFINAIS else "semifinal"


def _tem_doran(jogo: dict) -> bool:
    return any(p.get("player") == JOGADOR for p in jogo["players"])


def _lado_doran(jogo: dict) -> str:
    return next(p for p in jogo["players"] if p.get("player") == JOGADOR)["side"]


def _custo(jogos: list[dict]) -> dict:
    """Parcela das mortes seguidas de objetivo inimigo em até JANELA_OBJETIVO segundos: Doran contra o resto da T1."""
    conta = {"doran": [0, 0], "resto": [0, 0]}
    for jogo in jogos:
        lado = _lado_doran(jogo)
        nomes = {p["player"] for p in jogo["players"] if p["side"] == lado}
        inimigos = [e["t"] for e in jogo["events"] if e["side"] and e["side"] != lado and e["action"]
                    and any(o in e["action"] for o in OBJETIVOS)]
        for e in jogo["events"]:
            if e["action"] == "kill" and e.get("target") in nomes:
                chave = "doran" if e["target"] == JOGADOR else "resto"
                conta[chave][0] += 1
                conta[chave][1] += any(0 < t - e["t"] <= JANELA_OBJETIVO for t in inimigos)
    return {k: {"mortes": v[0], "com_objetivo": v[1], "parcela": v[1] / v[0] if v[0] else None} for k, v in conta.items()}


def _dist_segmento(p, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return ((p[0] - a[0] - t * dx) ** 2 + (p[1] - a[1] - t * dy) ** 2) ** 0.5


def _zona(ponto) -> str:
    """Rota mais próxima do abate, ou "selva" quando o ponto fica longe das três."""
    p = (ponto[0] / 500, ponto[1] / 500)
    dist = {nome: min(_dist_segmento(p, *seg) for seg in segs) for nome, segs in ROTAS.items()}
    nome = min(dist, key=dist.get)
    return nome if dist[nome] <= LIMITE_ROTA else "selva"


def _cacadores(jogo: dict) -> dict | None:
    """Antes dos 15 min, por lado: abates com o caçador em cada zona e mortes do top. None se os pontos não alinham com os eventos."""
    arquivo = _arquivo_pontos(jogo["golgg_id"])
    if not arquivo.exists():
        return None
    pontos = json.loads(arquivo.read_text(encoding="utf8"))
    if len(pontos) != len(jogo["events"]):
        return None
    por_lado = {lado: {x["role"]: x for x in jogo["players"] if x["side"] == lado} for lado in ("blue", "red")}
    saida = {lado: {"zonas": defaultdict(int), "sem_ponto": 0, "mortes_top": 0, "mortes_top_jng": 0, "mortes_top_solo": 0,
                    "mortes_top_zona": defaultdict(int)} for lado in por_lado}

    def com(cacador, e):
        return e["actor"] == cacador["player"] or cacador["champion"] in e["assists"]

    for e, ponto in zip(jogo["events"], pontos):
        if e["action"] != "kill" or e["t"] >= INICIO_DE_JOGO or e["side"] not in por_lado:
            continue
        lado, outro = e["side"], "red" if e["side"] == "blue" else "blue"
        if com(por_lado[lado]["jng"], e):
            if ponto:
                saida[lado]["zonas"][_zona(ponto)] += 1
            else:
                saida[lado]["sem_ponto"] += 1
        if e.get("target") == por_lado[outro]["top"]["player"]:
            saida[outro]["mortes_top"] += 1
            saida[outro]["mortes_top_jng"] += com(por_lado[lado]["jng"], e)
            saida[outro]["mortes_top_solo"] += not e["assists"]
            if ponto:
                saida[outro]["mortes_top_zona"][_zona(ponto)] += 1
    return saida


def _soma_cacador(jogos: list[dict], filtro) -> dict:
    """Soma _cacadores nos jogos e lados em que filtro(jogo, lado) é verdadeiro."""
    total = {"jogos": 0, "zonas": defaultdict(int), "sem_ponto": 0, "mortes_top": 0, "mortes_top_jng": 0, "mortes_top_solo": 0,
             "mortes_top_zona": defaultdict(int)}
    for jogo in jogos:
        c = _cacadores(jogo)
        if c is None:
            continue
        for lado, v in c.items():
            if filtro(jogo, lado):
                total["jogos"] += 1
                for k in ("sem_ponto", "mortes_top", "mortes_top_jng", "mortes_top_solo"):
                    total[k] += v[k]
                for k in ("zonas", "mortes_top_zona"):
                    for z, n in v[k].items():
                        total[k][z] += n
    com_ponto = sum(total["zonas"].values())
    return {**total, "zonas": dict(total["zonas"]), "mortes_top_zona": dict(total["mortes_top_zona"]),
            "abates_cacador": com_ponto, "parcela_top": total["zonas"].get("top", 0) / com_ponto if com_ponto else None,
            "top_por_jogo": total["zonas"].get("top", 0) / total["jogos"] if total["jogos"] else None}


def analisar() -> dict:
    jogos = _jogos()
    tops: dict[str, list[dict]] = defaultdict(list)
    for jogo in jogos:
        for p in jogo["players"]:
            if p.get("role") == "top":
                tops[p["player"]].append(_linha(jogo, p))

    da_t1 = sorted((j for j in jogos if _tem_doran(j)), key=lambda j: j["golgg_id"])
    fases, inicio = {}, 0
    for nome, qtd in FASES:
        trecho = da_t1[inicio:inicio + qtd]
        inicio += qtd
        linhas = [_linha(j, next(p for p in j["players"] if p.get("player") == JOGADOR)) for j in trecho]
        por_jogador: dict[str, list[dict]] = defaultdict(list)
        for j in trecho:
            for p in j["players"]:
                if p["side"] == _lado_doran(j):
                    por_jogador[p["player"]].append(_linha(j, p))
        fases[nome] = {**_resumo(linhas), "jogos_detalhe": linhas,
                       "mortes_t1": {k: sum(x["mortes"] or 0 for x in v) for k, v in por_jogador.items()},
                       "total_t1": sum(x["mortes"] or 0 for v in por_jogador.values() for x in v),
                       "custo": _custo(trecho),
                       "time": {k: _resumo(v) for k, v in por_jogador.items()},
                       "cacador_t1": _soma_cacador(trecho, lambda j, lado: _lado_doran(j) == lado),
                       "cacador_rival": _soma_cacador(trecho, lambda j, lado: _lado_doran(j) != lado)}

    # Referências para saber se cada número é bom ou ruim: outros tops na mesma fase, o rival na série e as séries eliminatórias.
    referencias = {nome: _resumo([x for k, v in tops.items() if k != JOGADOR for x in v if _fase_do_id(x["id"]) == nome]) for nome, _ in FASES}
    series: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for k, v in tops.items():
        for x in v:
            if _fase_do_id(x["id"]) != "swiss":
                series[(k, _fase_do_id(x["id"]))].append(x)
    ko = sorted(({"jogador": k, "fase": f, **_resumo(v)} for (k, f), v in series.items()), key=lambda x: x["kda"])
    rival = "Bin"
    mortes_top = mortes_time = 0.0
    for jogo in jogos:
        for lado in ("blue", "red"):
            if _tem_doran(jogo) and _lado_doran(jogo) == lado:
                continue
            equipe = [p for p in jogo["players"] if p["side"] == lado]
            mortes_top += next(_n(p["deaths"]) or 0 for p in equipe if p.get("role") == "top")
            mortes_time += sum(_n(p["deaths"]) or 0 for p in equipe)
    referencias_extra = {"rival_semifinal": {"jogador": rival, **_resumo([x for x in tops[rival] if _fase_do_id(x["id"]) == "semifinal"])},
                         "parcela_mortes_outros_tops": mortes_top / mortes_time,
                         "series_eliminatorias": ko}

    ranking = sorted(({"jogador": k, **_resumo(v)} for k, v in tops.items()), key=lambda x: -x["parcela_dano"])
    outros = [x for k, v in tops.items() if k != JOGADOR for x in v]
    posicoes = {c: 1 + [x["jogador"] for x in sorted(ranking, key=lambda x: -x[c])].index(JOGADOR)
                for c in ("kda", "cs_min", "cs15", "participacao", "parcela_dano", "ouro15")}
    return {"torneio": TORNEIO, "jogos_analisados": len(jogos),
            "observacao": "Sem a final de 14/11/2026, ainda não disputada na coleta de 09/11/2026.",
            "doran": _resumo(tops[JOGADOR]), "outros_tops": _resumo(outros), "ranking_tops": ranking,
            "posicao_parcela_dano": posicoes["parcela_dano"], "posicoes": posicoes,
            "total_tops": len(ranking), "fases": fases,
            "referencias_fase": referencias, **referencias_extra,
            "jogos_sem_mapa": sum(_cacadores(j) is None for j in jogos),
            "cacador_t1_torneio": _soma_cacador(da_t1, lambda j, lado: _lado_doran(j) == lado),
            "cacador_outros_times": _soma_cacador(jogos, lambda j, lado: not (_tem_doran(j) and _lado_doran(j) == lado))}


def _relatorio(d: dict) -> str:
    def f(x, casas=2):
        return "n/d" if x is None else f"{x:.{casas}f}"

    def pct(x):
        return "n/d" if x is None else f"{x * 100:.1f}%"

    linhas = ["# Doran no Mundial 2026", "", f"{d['jogos_analisados']} jogos do Main Event no gol.gg. {d['observacao']}", "",
              "| | Jogos | Vitórias | KDA | Mortes/jogo | Mortes até 15 min | Ouro aos 15 | CS aos 15 | CS/min | Participação | Parcela do dano |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    blocos = [("Doran, torneio", d["doran"]), ("Outros tops", d["outros_tops"])] + [(f"Doran, {k}", v) for k, v in d["fases"].items()]
    for nome, x in blocos:
        linhas.append(f"| {nome} | {x['jogos']} | {x['vitorias']} | {f(x['kda'])} | {f(x['mortes'])} | {f(x['mortes_antes_15'])} | {f(x['ouro15'], 0)} | {f(x['cs15'], 1)} | {f(x['cs_min'])} | {pct(x['participacao'])} | {pct(x['parcela_dano'])} |")
    linhas += ["", f"Posição do Doran entre os {d['total_tops']} tops: " + ", ".join(f"{k} {v}º" for k, v in d["posicoes"].items()) + ".", ""]

    for nome, v in d["fases"].items():
        linhas += [f"## T1, {nome}", "", "| Jogador | KDA | Mortes | CS/min | Ouro aos 15 | CS aos 15 | Participação | Dano |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for jogador, x in v["time"].items():
            linhas.append(f"| {jogador} | {f(x['kda'])} | {f(x['mortes_total'], 0)} | {f(x['cs_min'])} | {f(x['ouro15'], 0)} | {f(x['cs15'], 1)} | {pct(x['participacao'])} | {pct(x['parcela_dano'])} |")
        linhas.append("")

    linhas += ["## Custo das mortes", "", f"Parcela das mortes seguidas de objetivo inimigo em até {JANELA_OBJETIVO} s. É associação no tempo, não prova de causa.", ""]
    for nome, v in d["fases"].items():
        c = v["custo"]
        linhas.append(f"- {nome}: Doran {c['doran']['com_objetivo']}/{c['doran']['mortes']}; resto da T1 {c['resto']['com_objetivo']}/{c['resto']['mortes']}.")

    linhas += ["", "## Caçadores antes dos 15 minutos", "",
               f"Abates com participação do caçador, por zona do mapa. {d['jogos_sem_mapa']} jogos ficaram fora por não alinhar pontos e eventos.", "",
               "| Recorte | Jogos | Abates com ponto | Na rota top | Parcela no top | Top por jogo | Mortes do top | Com o caçador inimigo | Sem assistência |",
               "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    recortes = [("T1, torneio", d["cacador_t1_torneio"]), ("Outros times", d["cacador_outros_times"])]
    for nome, v in d["fases"].items():
        recortes += [(f"T1, {nome}", v["cacador_t1"]), (f"Rival, {nome}", v["cacador_rival"])]
    for nome, c in recortes:
        linhas.append(f"| {nome} | {c['jogos']} | {c['abates_cacador']} | {c['zonas'].get('top', 0)} | {pct(c['parcela_top'])} | {f(c['top_por_jogo'])} | {c['mortes_top']} | {c['mortes_top_jng']} | {c['mortes_top_solo']} |")

    linhas += ["", "## Ressalvas", "",
               "- Amostras pequenas: 13 jogos do Doran e 4 na semifinal.",
               "- O gol.gg não publica o trajeto do caçador. Só há abates: um gank que não matou ninguém não aparece.",
               "- As zonas são uma aproximação geométrica do minimapa.",
               "- A diferença de ouro aos 15 mistura rota, escolha de campeão e visitas do caçador.",
               "- A média dos outros tops inclui times eliminados cedo, e o número de jogos varia por jogador.", ""]
    return "\n".join(linhas)


def run() -> None:
    dados = analisar()
    gravar_export("doran_data.json", dados, extra={"janela": dados.get("torneio")}, indent=1)
    (REPORTS_DIR / "doran.md").write_text(_relatorio(dados), encoding="utf8")
    print(_relatorio(dados))


if __name__ == "__main__":
    run()
