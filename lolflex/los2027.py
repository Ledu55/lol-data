"""LØS 2027: as três peças novas contra quem elas substituem.

Elenco (apuração da imprensa, Sheep Esports e Mais Esports; a LØS ainda não oficializou em 08/12/2026):
top Zest → Howling, mid Feisty → FIESTA, suporte Ackerman → JoJo. Ficam Curse (caçador) e Duduhh (atirador).

Cada jogador é medido na última liga nacional que jogou (Howling não jogou em 2026: vale a LFL 2025) e comparado com os
jogadores da mesma rota, na mesma liga e no mesmo ano, com MIN_JOGOS+ jogos: o z é a distância à média deles, em desvios
padrão, e o percentil diz quantos ele supera. Ligas diferentes não se comparam em número bruto, só pela distância.
O CBLOL 2026 tem 86 jogos da LØS: os 10 de outubro o Oracle's Elixir marca como 2027 (torneio de acesso, fora como em
geracao.PROMOCAO).

Uso: python -m lolflex.los2027 (no WSL: wsl.sh -m lolflex.los2027) → reports/los2027.md e LOLFLEX_EXPORT/los2027_data.json
"""
import pandas as pd

from .config import DATA_DIR, REPORTS_DIR

MIN_JOGOS = 8
TIME = "LØS"
# (rota, quem sai, quem entra). Cada um: (nome no OE, liga, ano, time).
TROCAS = [
    ("top", ("Zest", "CBLOL", 2026, "LØS"), ("Howling", "LFL", 2025, "Ici Japon Corp. Esport")),
    ("mid", ("Feisty", "CBLOL", 2026, "LØS"), ("FIESTA", "LEC", 2026, "Team Vitality")),
    ("sup", ("Ackerman", "CBLOL", 2026, "LØS"), ("JoJo", "CBLOL", 2026, "FURIA")),
]
# Para mostrar que o perfil se repete: outras temporadas dos que entram.
EXTRAS = [("Howling", "LFL", 2024, "BK ROG Esports"), ("Howling", "LFL", 2023, "BK ROG Esports"),
          ("FIESTA", "LCKC", 2026, "BNK FEARX Youth"), ("FIESTA", "TCL", 2025, "Papara SuperMassive"),
          ("JoJo", "LTA S", 2025, "FURIA")]
COLS = ["gameid", "league", "year", "position", "playername", "teamname", "champion", "result", "kills", "deaths",
        "assists", "teamkills", "dpm", "damageshare", "earnedgoldshare", "cspm", "vspm", "golddiffat15", "xpdiffat15",
        "csdiffat15"]
# Métrica → (coluna, rótulo, maior é melhor?). O suporte fica sem CS e parcela do ouro, que dependem do item de suporte.
METRICAS = {
    "parcela do ouro": ("earnedgoldshare", True),
    "parcela do dano": ("damageshare", True),
    "dano por minuto": ("dpm", True),
    "CS por minuto": ("cspm", True),
    "ouro de vantagem aos 15": ("golddiffat15", True),
    "XP de vantagem aos 15": ("xpdiffat15", True),
    "CS de vantagem aos 15": ("csdiffat15", True),
    "participação em abates": ("kp", True),
    "mortes por jogo": ("deaths", False),
    "visão por minuto": ("vspm", True),
    "vitórias": ("result", True),
}
POR_ROTA = {"top": [m for m in METRICAS if m != "visão por minuto"],
            "mid": [m for m in METRICAS if m != "visão por minuto"],
            "sup": [m for m in METRICAS if m not in ("CS por minuto", "CS de vantagem aos 15", "parcela do ouro")]}


def carregar(anos=(2023, 2024, 2025, 2026)) -> pd.DataFrame:
    partes = []
    for ano in anos:
        d = pd.read_csv(DATA_DIR / "oe" / f"{ano}.csv", low_memory=False, usecols=lambda c: c in COLS)
        partes.append(d[d.position != "team"])
    d = pd.concat(partes, ignore_index=True)
    d["kp"] = (d.kills + d.assists) / d.teamkills.where(d.teamkills > 0)
    return d


def temporadas(d: pd.DataFrame, liga: str, ano: int, rota: str) -> pd.DataFrame:
    """Uma linha por jogador e time na liga, ano e rota, com MIN_JOGOS+ jogos."""
    x = d[(d.league == liga) & (d.year == ano) & (d.position == rota)]
    cols = [c for c, _ in METRICAS.values()]
    t = x.groupby(["playername", "teamname"]).agg(jogos=("gameid", "nunique"), **{c: (c, "mean") for c in cols})
    return t[t.jogos >= MIN_JOGOS].reset_index()


def perfil(d: pd.DataFrame, rota: str, quem: tuple) -> dict:
    nome, liga, ano, time = quem
    t = temporadas(d, liga, ano, rota)
    eu = t[(t.playername == nome) & (t.teamname == time)]
    if eu.empty:
        raise SystemExit(f"{nome} sem {MIN_JOGOS}+ jogos de {rota} em {liga} {ano} pelo {time}")
    eu = eu.iloc[0]
    outros = t[~((t.playername == nome) & (t.teamname == time))]
    metricas = {}
    for m in POR_ROTA[rota]:
        col, maior = METRICAS[m]
        media, dp = outros[col].mean(), outros[col].std()
        z = (eu[col] - media) / dp if dp else 0.0
        pct = (outros[col] < eu[col]).mean() if maior else (outros[col] > eu[col]).mean()
        metricas[m] = {"valor": round(float(eu[col]), 4), "media_rota": round(float(media), 4),
                       "z": round(float(z if maior else -z), 2), "percentil": round(float(pct) * 100)}
    jogos = d[(d.league == liga) & (d.year == ano) & (d.position == rota) & (d.playername == nome) & (d.teamname == time)]
    campeoes = jogos.champion.value_counts()
    return {"jogador": nome, "liga": liga, "ano": ano, "time": time, "jogos": int(eu.jogos),
            "pares": int(len(outros)), "metricas": metricas, "campeoes_distintos": int(campeoes.size),
            "campeoes_mais_jogados": [{"campeao": c, "jogos": int(n)} for c, n in campeoes.head(3).items()]}


def run() -> dict:
    d = carregar()
    trocas = []
    for rota, sai, entra in TROCAS:
        trocas.append({"rota": rota, "sai": perfil(d, rota, sai), "entra": perfil(d, rota, entra)})
    extras = []
    for q in EXTRAS:
        rota = next(r for r, _, e in TROCAS if e[0] == q[0])
        try:
            extras.append({"rota": rota, **perfil(d, rota, q)})
        except SystemExit as e:
            extras.append({"rota": rota, "jogador": q[0], "liga": q[1], "ano": q[2], "erro": str(e)})
    return {"elenco": {"fonte": "apuração da imprensa (Sheep Esports, Mais Esports); LØS não oficializou até 08/12/2026",
                       "ficam": ["Curse", "Duduhh"]},
            "corte_jogos": MIN_JOGOS, "trocas": trocas, "outras_temporadas": extras}


def relatorio(r: dict) -> str:
    out = ["# LØS 2027: as peças novas contra quem sai", "",
           "Gerado por `python -m lolflex.los2027`. Ver o docstring do módulo. Elenco: " + r["elenco"]["fonte"] + ".", "",
           f"z = distância à média da rota na mesma liga e ano, em desvios padrão (positivo = melhor; em mortes, menos "
           f"mortes conta como melhor). Percentil = quantos pares ele supera. Pares com {r['corte_jogos']}+ jogos.", ""]
    for t in r["trocas"]:
        s, e = t["sai"], t["entra"]
        out += [f"## {t['rota']}: {s['jogador']} ({s['liga']} {s['ano']}, {s['jogos']} jogos, {s['pares']} pares) → "
                f"{e['jogador']} ({e['time']}, {e['liga']} {e['ano']}, {e['jogos']} jogos, {e['pares']} pares)", ""]
        linhas = []
        for m in s["metricas"]:
            a, b = s["metricas"][m], e["metricas"][m]
            linhas.append({"métrica": m, f"{s['jogador']}": a["valor"], "z sai": a["z"], "pct sai": a["percentil"],
                           f"{e['jogador']}": b["valor"], "z entra": b["z"], "pct entra": b["percentil"]})
        out += [pd.DataFrame(linhas).to_markdown(index=False), "",
                f"Campeões: {s['jogador']} {s['campeoes_distintos']} distintos "
                f"({', '.join(c['campeao'] + ' ' + str(c['jogos']) for c in s['campeoes_mais_jogados'])}); "
                f"{e['jogador']} {e['campeoes_distintos']} "
                f"({', '.join(c['campeao'] + ' ' + str(c['jogos']) for c in e['campeoes_mais_jogados'])}).", ""]
    out += ["## Outras temporadas dos que entram", ""]
    for x in r["outras_temporadas"]:
        if "erro" in x:
            out.append(f"- {x['jogador']} {x['liga']} {x['ano']}: {x['erro']}")
            continue
        zs = ", ".join(f"{m} {v['z']:+.2f}" for m, v in x["metricas"].items())
        out.append(f"- {x['jogador']} ({x['time']}, {x['liga']} {x['ano']}, {x['jogos']} jogos): {zs}")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    from .procedencia import gravar_export

    r = run()
    texto = relatorio(r)
    (REPORTS_DIR / "los2027.md").write_text(texto, encoding="utf8")
    gravar_export("los2027_data.json", r, indent=1, ensure_ascii=False)
    print(texto)
