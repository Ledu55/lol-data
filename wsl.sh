#!/usr/bin/env bash
# Roda o lolflex no WSL, porque o Smart App Control do Windows bloqueia as DLL sem assinatura do pandas.
# Uso, no Windows: wsl.exe -d Ubuntu-24.04 -- /mnt/e/lol-data/wsl.sh micao
# Sem argumentos conhecidos do lolflex, rode um módulo: wsl.sh -m lolflex.doran
# O ambiente fica em ~/.venvs/lol-data. O caminho de exportação do .env é do Windows, por isso é definido aqui.
set -euo pipefail
cd /mnt/e/lol-data
export LOLFLEX_EXPORT=/mnt/e/lol-content/src/data
if [ "${1:-}" = "-m" ]; then
  exec ~/.venvs/lol-data/bin/python "$@"
fi
exec ~/.venvs/lol-data/bin/python -m lolflex "$@"
