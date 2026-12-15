#!/bin/sh
# Instala o calab em um comando:
#   curl -LsSf https://raw.githubusercontent.com/yantavares/ascii.mp4/calab/install.sh | sh
# ou, de um clone local:
#   CALAB_SOURCE=. ./install.sh
set -eu

SOURCE="${CALAB_SOURCE:-git+https://github.com/yantavares/ascii.mp4@calab}"

if ! command -v uv >/dev/null 2>&1; then
    echo "→ instalando o uv (gerenciador de pacotes Python)…"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    PATH="$HOME/.local/bin:$PATH"
    export PATH
fi

echo "→ instalando o calab…"
# baixa um Python compatível se o do sistema não servir (nada a compilar)
UV_PYTHON_DOWNLOADS=automatic uv tool install --force --python ">=3.12,<3.15" "$SOURCE"

echo
echo "Pronto! Rode:  calab        (ou: calab demo)"
if ! command -v calab >/dev/null 2>&1; then
    echo "Obs.: adicione ~/.local/bin ao PATH, ou rode: uv tool update-shell"
fi
