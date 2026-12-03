#!/usr/bin/env bash
# Manda un mensaje a Agustín por el bot ADA de Telegram, firmado LINKEDIN.
# Uso: bash scripts/ada.sh "texto"
# La URL del script de Google vive solo en la bitácora privada (SISTEMA.md, sección Telegram): no se copia acá.
set -e
B=/home/user/vietur-bitacora
[ -d "$B/.git" ] || git clone -q --depth 1 https://github.com/agustinkoatz/vietur-bitacora.git "$B"
git -C "$B" pull -q origin main || true
U=$(grep -o 'https://script\.google\.com/macros/s/[A-Za-z0-9_-]*/exec' "$B/SISTEMA.md" | head -1)
[ -n "$U" ] || { echo "ERROR: no encontré la URL de ADA en SISTEMA.md"; exit 1; }
T=$(python3 -c 'import json,sys; print(json.dumps({"from":"LINKEDIN","text":sys.argv[1]}, ensure_ascii=False))' "$1")
curl -sL --max-time 40 "$U" -H "Content-Type: application/json" -d "$T"; echo
