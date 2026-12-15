#!/bin/bash
# instalar.sh [--checar] : prepara a pasta de ferramentas (~/.editor-de-reels). So Mac com chip Apple.
# --checar so mostra o que existe e o que falta, sem instalar nada.
H="$HOME/.editor-de-reels"; S="$(cd "$(dirname "$0")" && pwd)"; falta=0
tem() { if command -v "$1" >/dev/null 2>&1; then echo "ok     $2"; else echo "FALTA  $2"; falta=1; fi; }
PYB=""; for p in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v $p >/dev/null 2>&1 && $p -c 'import sys; sys.exit(sys.version_info[:2] < (3,10))' 2>/dev/null; then PYB=$p; break; fi; done
[ "$(uname -sm)" = "Darwin arm64" ] && echo "ok     Mac com chip Apple" || { echo "AVISO  nao e Mac com chip Apple: siga a secao 'Outros computadores' do SKILL.md"; falta=1; }
[ -n "$PYB" ] && echo "ok     Python ($PYB)" || { echo "FALTA  Python 3.10 ou mais novo"; falta=1; }
tem ffmpeg "FFmpeg"; tem ffprobe "FFprobe"; tem npx "Node.js"
if xcode-select -p >/dev/null 2>&1; then echo "ok     ferramentas da Apple (swiftc)"; else echo "FALTA  ferramentas da Apple: xcode-select --install"; falta=1; fi
echo "espaco livre: $(df -h "$HOME" | awk 'NR==2{print $4}') (recomendado: 10 GB)"
[ "$1" = "--checar" ] && exit $falta
[ $falta = 1 ] && { echo "Instale o que falta e rode de novo."; exit 1; }
set -e
mkdir -p "$H/bin"; [ -d "$H/venv" ] || "$PYB" -m venv "$H/venv"
"$H/venv/bin/pip" install -q mlx-whisper numpy scipy
for b in mascara mover folha; do swiftc -O "$S/$b.swift" -o "$H/bin/$b"; done
cat > "$H/env.sh" <<X
export PATH="$H/bin:\$PATH" PY="$H/venv/bin/python" ER="$S"
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1
X
echo "Pronto: $H"
