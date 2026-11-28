"""Mudanças de campeões nas notas de patch oficiais de 2026 (26.1 a 26.23; no jogo, versões 16.1 a 16.23).

  python -m lolflex.patches baixar     # data/patches/26-N.html, uma vez por patch
  python -m lolflex.patches extrair    # data/patches.parquet, uma linha por campeão alterado em cada patch

Direção de cada mudança: compara os números antes e depois do ⇒ (para tempo de recarga, custo e afins, menor é
melhor). A direção do campeão no patch é a soma das linhas; quando há linhas para os dois lados, vale o texto de
contexto da Riot (palavras de nerf ou de buff) e, sem ele, fica "ajuste". Correções feitas à mão ficam em
lolflex/patches_revisao.csv (patch, chave, direcao).
"""
import argparse
import html
import re
import time
import urllib.request

import pandas as pd

from .config import DATA_DIR

PASTA = DATA_DIR / "patches"
URL = "https://www.leagueoflegends.com/en-us/news/game-updates/{}/"
ULTIMO = 23
REVISAO = DATA_DIR.parent / "lolflex" / "patches_revisao.csv"

MENOR_MELHOR = re.compile(r"cooldown|cost|cast time|delay|windup|wind-up|recharge|lockout|channel|damage taken|"
                          r"self-slow|refund time|charge time|static|reduction per", re.I)
NERF = re.compile(r"tone (it |them |him |her )?down|toned down|tap down|too strong|overperform|dominan|pull(ing)? back|"
                  r"nerf|dial(ing)? back|reduc|lower(ing)?|power down|bring (him|her|them|it) down|oppressive|"
                  r"high win rate|stood out as high|outlier|frustrat|less (safe|reliable)", re.I)
BUFF = re.compile(r"buff|struggl|underperform|weak|more power|boost|help (him|her|them)|give (him|her|them) (back|more)|"
                  r"low win rate|up(ping)? (his|her|their)|increase|stronger|lagging", re.I)
PRO = re.compile(r"\bpro\b|pro play|competitive|esports|worlds|msi|elite|organized|coordinated", re.I)


def _slug(n: int) -> str:
    return f"patch-26-{n}-notes" if n <= 3 else f"league-of-legends-patch-26-{n}-notes"


def baixar() -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    for n in range(1, ULTIMO + 1):
        alvo = PASTA / f"26-{n}.html"
        if alvo.exists() and alvo.stat().st_size > 10000:
            continue
        req = urllib.request.Request(URL.format(_slug(n)), headers={"User-Agent": "Mozilla/5.0"})
        alvo.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        print(f"26.{n}")
        time.sleep(1)


def _texto(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _numeros(s: str) -> list[float]:
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", s.replace(",", ""))]


def _sinal(linha: str) -> int:
    """+1 buff, -1 nerf, 0 sem número ou neutro."""
    if "⇒" not in linha:
        return 0
    rotulo, _, resto = linha.partition(":")
    antes, _, depois = resto.partition("⇒")
    a, d = _numeros(antes), _numeros(depois)
    if not a or not d:
        return 0
    da, dd = sum(a) / len(a), sum(d) / len(d)
    if abs(da - dd) < 1e-9:
        return 0
    s = 1 if dd > da else -1
    return -s if MENOR_MELHOR.search(rotulo) else s


def _campeoes(pagina: str) -> list[dict]:
    i = pagina.find('id="patch-champions"')
    if i < 0:
        return []
    fim = pagina.find("<h2", i + 10)
    bloco = pagina[i:fim if fim > 0 else None]
    partes = re.split(r'<h3 class="change-title"[^>]*>', bloco)[1:]
    saida = []
    for p in partes:
        nome = _texto(p[:p.find("</h3>")])
        ctx = re.search(r'<blockquote class="blockquote context">(.*?)</blockquote>', p, re.S)
        contexto = _texto(ctx.group(1)) if ctx else ""
        linhas = [_texto(li) for li in re.findall(r"<li>(.*?)</li>", p, re.S)]
        saida.append({"campeao": nome, "contexto": contexto, "linhas": linhas})
    return saida


def _direcao(contexto: str, sinais: list[int]) -> str:
    pos, neg = sinais.count(1), sinais.count(-1)
    nerf_txt, buff_txt = len(NERF.findall(contexto)), len(BUFF.findall(contexto))
    if pos and not neg:
        return "buff"
    if neg and not pos:
        return "nerf"
    if nerf_txt > buff_txt:
        return "nerf"
    if buff_txt > nerf_txt:
        return "buff"
    if pos > 2 * neg:
        return "buff"
    if neg > 2 * pos:
        return "nerf"
    return "ajuste"


def extrair() -> pd.DataFrame:
    from .solopro import chave

    rows = []
    for n in range(1, ULTIMO + 1):
        pagina = (PASTA / f"26-{n}.html").read_text(encoding="utf-8")
        for c in _campeoes(pagina):
            sinais = [_sinal(l) for l in c["linhas"]]
            rows.append({"patch": f"16.{n}", "n": n, "campeao": c["campeao"], "chave": chave(c["campeao"]),
                         "contexto": c["contexto"], "linhas": " | ".join(c["linhas"]),
                         "buffs": sinais.count(1), "nerfs": sinais.count(-1),
                         "menciona_pro": bool(PRO.search(c["contexto"])),
                         "direcao_auto": _direcao(c["contexto"], sinais)})
    df = pd.DataFrame(rows)
    df["direcao"] = df.direcao_auto
    if REVISAO.exists():
        rev = pd.read_csv(REVISAO, dtype={"patch": str}).set_index(["patch", "chave"]).direcao
        idx = df.set_index(["patch", "chave"]).index
        df.loc[idx.isin(rev.index), "direcao"] = [rev[i] for i in idx[idx.isin(rev.index)]]
    df.to_parquet(DATA_DIR / "patches.parquet", index=False)
    print(f"{len(df)} mudanças de campeão em {df.patch.nunique()} patches")
    print(df.direcao.value_counts().to_string())
    print(f"mencionam o pro: {df.menciona_pro.sum()}")
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="python -m lolflex.patches")
    ap.add_argument("cmd", choices=["baixar", "extrair"])
    a = ap.parse_args()
    baixar() if a.cmd == "baixar" else extrair()
