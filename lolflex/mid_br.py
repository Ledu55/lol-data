"""Por que o CBLOL passou a importar mids? Mids titulares (15+ jogos) do CBLOL 2024-2026, brasileiros contra imports.

Hipóteses medidas:
1. Os imports rendem mais na rota (ouro, XP e CS aos 15 contra o rival, parcela do dano, vitórias)?
2. Os imports chegam com mais jogos profissionais nas costas (qualquer liga do Oracle's Elixir, antes do 1º jogo no CBLOL)?
3. Nos internacionais, o mid import de time brasileiro vai melhor contra o rival de outra região?
4. Os mids da base que subiram (Namiru, Qats e outros estreantes desde 2024): quantos jogos tiveram e como foram.

Fontes: Oracle's Elixir (data/oe/*.csv); país e nascimento pelo Leaguepedia. Experiência anterior casa pelo nick do OE,
sem acento nem caixa (troca de nick conta como jogador novo). Associação não é causa: salário, idioma e mercado não
estão nos dados. Uso: python -m lolflex.mid_br → reports/mid_br.md e data/mid_br.json (+ export para a estação).
"""
import glob
import json
import os
from pathlib import Path

import pandas as pd

from .config import DATA_DIR, REPORTS_DIR
from .estreantes import _chave
from .geracao import _idade, identidades
from .nova_geracao import _fichas
from .potencial import INTER, T1

ANOS = (2024, 2025, 2026)
MIN = 15
COLS = ["gameid", "league", "year", "date", "playername", "teamname", "position", "result", "golddiffat15",
        "xpdiffat15", "csdiffat15", "damageshare", "kills", "deaths", "assists", "dpm"]
BASE = ("CBLOLA", "CD")


def _r(x):
    return None if pd.isna(x) else round(float(x))


def carregar() -> pd.DataFrame:
    partes = []
    for f in sorted(glob.glob(str(DATA_DIR / "oe" / "*.csv"))):
        d = pd.read_csv(f, low_memory=False, usecols=lambda c: c in COLS)
        partes.append(d[d.position != "team"])
    d = pd.concat(partes, ignore_index=True)
    d["nick"] = d.playername.fillna("").map(_chave)
    d["date"] = pd.to_datetime(d.date, errors="coerce")
    return d


EIXOS = {"ouro15": "golddiffat15", "xp15": "xpdiffat15", "cs15": "csdiffat15", "kda": "kda", "dpm": "dpm",
         "dano_pct": "damageshare"}


def radar(d: pd.DataFrame, ligas, ano: int, nick: str, min_jogos: int) -> dict | None:
    """Os eixos do gráfico de zona de um mid numa liga e ano: valor, média e posição entre os mids com min_jogos+ jogos
    (ele entra mesmo abaixo do mínimo)."""
    a = d[d.league.isin(ligas) & (d.year == ano) & (d.position == "mid")].copy()
    a["kda"] = (a.kills + a.assists) / a.deaths.clip(lower=1)
    g = a.groupby("nick").agg(jogos=("gameid", "nunique"), **{k: (c, "mean") for k, c in EIXOS.items()})
    if nick not in g.index:
        return None
    g = g[(g.jogos >= min_jogos) | (g.index == nick)]
    out = {"liga": "/".join(ligas), "ano": ano, "jogos": int(g.loc[nick, "jogos"]), "total_rota": len(g),
           "min_jogos": min_jogos}
    for k in EIXOS:
        v = g.loc[nick, k]
        escala = 100 if k == "dano_pct" else 1
        out[k] = {"valor": round(float(v) * escala, 1), "media": round(float(g[k].mean()) * escala, 1),
                  "pos": int((g[k] > v).sum() + 1)}
    return out


def run() -> dict:
    d = carregar()
    t1 = d[d.league.isin(T1)]
    nicks = sorted(t1[(t1.position == "mid") & t1.year.isin(ANOS)].playername.dropna().unique())
    pagina, nasc = identidades(nicks)
    chave = {_chave(n): pagina.get(_chave(n), _chave(n)) for n in nicks}
    ficha = _fichas(set(chave.values()))

    mids = []
    for ano in ANOS:
        a = t1[(t1.year == ano) & (t1.position == "mid")]
        g = a.groupby("nick").agg(jogos=("gameid", "nunique"), time=("teamname", lambda s: s.mode().iat[0]),
                                  vit=("result", "mean"), ouro15=("golddiffat15", "mean"), xp15=("xpdiffat15", "mean"),
                                  cs15=("csdiffat15", "mean"), dano=("damageshare", "mean"),
                                  estreia=("date", "min")).reset_index()
        g = g[g.jogos >= MIN]
        for r in g.itertuples():
            k = chave.get(r.nick, r.nick)
            f = ficha.get(k, {"nome": r.nick, "pais": ""})
            # Experiência: jogos em qualquer liga antes do 1º jogo no CBLOL (pelo nick).
            primeiro_t1 = t1[t1.nick == r.nick].date.min()
            antes = d[(d.nick == r.nick) & (d.date < primeiro_t1)]
            ligas = antes.groupby("league").gameid.nunique().sort_values(ascending=False)
            mids.append({"ano": ano, "jogador": f["nome"], "pais": f["pais"], "import": f["pais"] not in ("Brazil", ""),
                         "idade": None if pd.isna(i := _idade(nasc.get(k), ano)) else int(i), "time": r.time,
                         "jogos": int(r.jogos), "vit_pct": round(r.vit * 100), "ouro15": round(r.ouro15),
                         "xp15": round(r.xp15), "cs15": round(r.cs15, 1), "dano_pct": round(r.dano * 100, 1),
                         "jogos_antes": int(antes.gameid.nunique()),
                         "primeiro_cblol": int(primeiro_t1.year) if pd.notna(primeiro_t1) else None,
                         "ligas_antes": {str(l): int(n) for l, n in ligas.head(4).items()}})
    m = pd.DataFrame(mids)

    def grupo(x: pd.DataFrame) -> dict:
        # Médias por temporada de jogador, sem pesar pelo número de jogos.
        return {"temporadas": len(x), "jogos": int(x.jogos.sum()), "vit_pct": round(x.vit_pct.mean()),
                "ouro15": round(x.ouro15.mean()), "xp15": round(x.xp15.mean()), "cs15": round(x.cs15.mean(), 1),
                "dano_pct": round(x.dano_pct.mean(), 1), "jogos_antes_mediana": int(x.jogos_antes.median()),
                "idade_media": round(x.idade.dropna().mean(), 1) if x.idade.notna().any() else None}

    por_ano = []
    for ano, g in m.groupby("ano"):
        por_ano.append({"ano": int(ano), "imports": int(g["import"].sum()), "titulares": len(g),
                        "br": grupo(g[~g["import"]]) if (~g["import"]).any() else None,
                        "import": grupo(g[g["import"]]) if g["import"].any() else None})
    juntos = {"br": grupo(m[~m["import"]]), "import": grupo(m[m["import"]])}

    # Internacionais: mids de times brasileiros (do CBLOL do mesmo ano), contra o rival direto.
    br_times = t1.groupby("year").teamname.agg(set).to_dict()
    i = d[d.league.isin(INTER) & (d.position == "mid") & d.year.isin(ANOS)].copy()
    i = i[[tm in br_times.get(y, set()) for tm, y in zip(i.teamname, i.year)]]
    i["k"] = i.nick.map(lambda n: chave.get(n, n))
    i["pais"] = i.k.map(lambda k: ficha.get(k, {}).get("pais", ""))
    inter = []
    for (ano, nick), g in i.groupby(["year", "nick"]):
        inter.append({"ano": int(ano), "jogador": ficha.get(chave.get(nick, nick), {"nome": nick})["nome"],
                      "pais": g.pais.iat[0], "time": g.teamname.mode().iat[0], "jogos": int(g.gameid.nunique()),
                      "vit_pct": round(g.result.mean() * 100), "ouro15": _r(g.golddiffat15.mean()),
                      "com_15min": int(g.golddiffat15.notna().sum())})

    # Mids da base que estrearam no CBLOL desde 2024: jogos na base antes, jogos e resultado no CBLOL.
    base = d[d.league.isin(BASE)]
    estreantes = []
    for nick, g in t1[(t1.position == "mid")].groupby("nick"):
        if g.year.min() < 2024:
            continue
        b = base[(base.nick == nick) & (base.date < g.date.min())]
        if not len(b):
            continue
        k = chave.get(nick, nick)
        f = ficha.get(k, {"nome": nick, "pais": ""})
        estreantes.append({"jogador": f["nome"], "pais": f["pais"], "estreia": int(g.year.min()),
                           "idade_estreia": None if pd.isna(x := _idade(nasc.get(k), g.year.min())) else int(x),
                           "jogos_base_antes": int(b.gameid.nunique()),
                           "anos_base": sorted(int(y) for y in b.year.unique()),
                           "jogos_cblol": int(g.gameid.nunique()), "vit_pct": round(g.result.mean() * 100),
                           "ouro15": _r(g.golddiffat15.mean()),
                           "por_ano": {int(y): int(n) for y, n in g.groupby("year").gameid.nunique().items()}})
    estreantes.sort(key=lambda e: (e["estreia"], -e["jogos_cblol"]))

    radares = {"Namiru": {"base": radar(d, BASE, 2026, "namiru", 10), "cblol": radar(d, T1, 2026, "namiru", MIN)},
               "Qats": {"cblol": radar(d, T1, 2026, "qats", MIN)}}

    out = {"_meta": {"fonte": "lol-data lolflex/mid_br.py (Oracle's Elixir + Leaguepedia)", "min_jogos": MIN,
                     "anos": list(ANOS), "nota": "import = país da ficha do Leaguepedia diferente de Brasil; "
                     "experiência anterior casa pelo nick no OE; médias por temporada de jogador"},
           "mids": mids, "por_ano": por_ano, "juntos": juntos, "internacional": inter, "estreantes_base": estreantes, "radares": radares}
    texto = json.dumps(out, ensure_ascii=False, indent=2)
    (DATA_DIR / "mid_br.json").write_text(texto, "utf8")
    if exp := os.environ.get("LOLFLEX_EXPORT"):
        (Path(exp) / "mid_br.json").write_text(texto, "utf8")
    _relatorio(m, por_ano, juntos, inter, estreantes, radares)
    return out


def _relatorio(m, por_ano, juntos, inter, estreantes, radares) -> None:
    L = ["# Mids do CBLOL 2024-2026: brasileiros e imports", "",
         f"Titulares com {MIN}+ jogos no ano. Associação, não causa: salário, idioma e mercado não estão nos dados.", "",
         "## Por ano", "", "| ano | imports/titulares | grupo | vit% | ouro@15 | XP@15 | CS@15 | % dano | jogos antes (mediana) | idade |",
         "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for a in por_ano + [{"ano": "2024-26", "imports": int(m["import"].sum()), "titulares": len(m), **juntos}]:
        for k in ("br", "import"):
            g = a[k]
            if g:
                L.append(f"| {a['ano']} | {a['imports']}/{a['titulares']} | {k} ({g['temporadas']}) | {g['vit_pct']} | "
                         f"{g['ouro15']} | {g['xp15']} | {g['cs15']} | {g['dano_pct']} | {g['jogos_antes_mediana']} | {g['idade_media']} |")
    L += ["", "## Mids", "", m.drop(columns=["ligas_antes"]).sort_values(["ano", "ouro15"], ascending=[True, False])
          .to_markdown(index=False), "", "Ligas antes do CBLOL:", ""]
    L += [f"- {r.jogador} ({r.pais}): {r.ligas_antes}" for r in m.drop_duplicates("jogador").itertuples()]
    L += ["", "## Internacionais (mids de times brasileiros)", "", pd.DataFrame(inter).to_markdown(index=False), "",
          "## Mids da base que estrearam desde 2024", "", pd.DataFrame(estreantes).to_markdown(index=False), "",
          "## Gráficos de zona (valor · média · posição entre os mids)", ""]
    for nome, rs in radares.items():
        for nivel, r in rs.items():
            if r:
                eixos = "; ".join(f"{k} {r[k]['valor']} · {r[k]['media']} · {r[k]['pos']}º" for k in EIXOS)
                L.append(f"- {nome}, {r['liga']} {r['ano']} ({r['jogos']} jogos, {r['total_rota']} mids com {r['min_jogos']}+): {eixos}")
    (REPORTS_DIR / "mid_br.md").write_text("\n".join(L), "utf8")


if __name__ == "__main__":
    run()
    print((REPORTS_DIR / "mid_br.md").read_text("utf8"))
