"""Gravação dos JSON exportados para LOLFLEX_EXPORT, com o bloco `_meta` de procedência.

Os vídeos citam números desses arquivos. Sem dizer quando, de qual commit e com qual comando um arquivo saiu, não dá para
refazer o número nem saber se ele mudou depois que a narração foi gravada. Por isso todo export passa por `gravar_export`,
que acrescenta:

- gerado: data e hora (ISO 8601, UTC);
- commit: commit curto do lol-data, com "-sujo" se havia mudanças não commitadas (o número pode vir de código fora do Git);
- comando: como o export foi chamado (`python -m lolflex ...`);
- e o que mais o chamador souber sem custo, como a janela ou o patch dos dados (`extra`).
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from .config import EXPORT_DIR, ROOT


def _git(*args: str) -> str | None:
    try:
        # core.autocrlf=true: o repositório é do Windows e o export roda no WSL (wsl.sh); sem isso, o git do Linux vê as
        # quebras de linha CRLF como mudança e todo export sai com o commit "-sujo".
        r = subprocess.run(["git", "-c", "core.autocrlf=true", "-C", str(ROOT), *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def commit_atual() -> str | None:
    """Commit curto do repositório, com "-sujo" se há mudanças não commitadas. None sem Git."""
    curto = _git("rev-parse", "--short", "HEAD")
    if not curto:
        return None
    sujo = _git("status", "--porcelain", "--untracked-files=no")
    return f"{curto}-sujo" if sujo else curto


def comando_atual() -> str:
    """O comando sem o caminho do Python, que é da máquina: `python -m lolflex solopro` ou `python -m lolflex.solopro`."""
    principal = sys.modules.get("__main__")
    spec = getattr(principal, "__spec__", None)
    if spec and spec.name:
        return " ".join(["python", "-m", spec.name.removesuffix(".__main__"), *sys.argv[1:]])
    return " ".join(["python", Path(sys.argv[0]).name, *sys.argv[1:]])


def meta(**extra) -> dict:
    """O bloco `_meta`. Campos de `extra` com valor None ficam de fora."""
    m = {"gerado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "commit": commit_atual(), "comando": comando_atual()}
    m.update({k: v for k, v in extra.items() if v is not None})
    return m


def _ordenado(v):
    """O mesmo que sort_keys faria, em todos os níveis."""
    if isinstance(v, dict):
        return {k: _ordenado(v[k]) for k in sorted(v)}
    if isinstance(v, list):
        return [_ordenado(x) for x in v]
    return v


def gravar_export(nome: str, dados: dict, *, extra: dict | None = None, **dumps) -> Path:
    """Grava EXPORT_DIR/<nome> com `_meta` na frente. `dumps` vai para json.dumps (indent, sort_keys, allow_nan...)."""
    dumps.setdefault("ensure_ascii", False)
    corpo = {k: v for k, v in dados.items() if k != "_meta"}
    saida = {"_meta": meta(**(extra or {})), **corpo}
    if dumps.get("sort_keys"):
        # sort_keys poria `_meta` no meio; ordenado à parte, ele continua no topo e o resto segue ordenado.
        dumps.pop("sort_keys")
        saida = {"_meta": saida["_meta"], **_ordenado(corpo)}
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    arquivo = EXPORT_DIR / nome
    texto = json.dumps(saida, **dumps)
    arquivo.write_text(texto + ("\n" if dumps.get("indent") is not None else ""), encoding="utf-8")
    return arquivo
