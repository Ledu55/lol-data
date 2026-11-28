"""JSON do vídeo "O elo da flex" (repositório lol-content), em EXPORT_DIR (LOLFLEX_EXPORT).

Os testes A, B e C e os estudos complementares gravam cada um a sua seção no mesmo arquivo. Os valores são os mesmos dos
relatórios em reports/, sem arredondar: o vídeo formata os números na hora de mostrar.
"""
import json
import math

import numpy as np

from datetime import datetime, timezone

from .config import EXPORT_DIR
from .procedencia import gravar_export

ARQUIVO = EXPORT_DIR / "elo_flex_data.json"


def _limpo(v):
    """Converte tipos do numpy e troca NaN por None, para o JSON ser válido."""
    if isinstance(v, dict):
        return {str(k): _limpo(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_limpo(x) for x in v]
    if isinstance(v, np.generic):
        v = v.item()
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


def gravar(secao: str, dados: dict) -> None:
    atual = json.loads(ARQUIVO.read_text(encoding="utf-8")) if ARQUIVO.exists() else {}
    atual[secao] = _limpo(dados)
    # Cada seção sai de um comando diferente: `_meta` diz qual foi o último a gravar, e `secoes`, quando cada uma saiu.
    secoes = {**atual.get("_meta", {}).get("secoes", {}), secao: datetime.now(timezone.utc).isoformat(timespec="seconds")}
    gravar_export(ARQUIVO.name, atual, extra={"secoes": secoes}, indent=1, sort_keys=True)
