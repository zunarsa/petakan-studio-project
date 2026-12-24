#!/usr/bin/env bash
# Run Petakan Studio locally (built binary + built webapp).
#   ./tools/run-local.sh          start on http://localhost:8088
#   ./tools/run-local.sh --build   rebuild server binary + webapp bundle first
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNDIR="${PETAKAN_DATA:-$ROOT/.local-run}"
PORT="${PETAKAN_PORT:-8088}"

if [[ "${1:-}" == "--build" ]]; then
  echo "building server..."
  (cd "$ROOT" && make server)
  echo "building webapp bundle..."
  (cd "$ROOT/webapp" && npm run pack)
fi

[[ -x "$ROOT/bin/focalboard-server" ]] || { echo "no server binary — run: ./tools/run-local.sh --build" >&2; exit 1; }
[[ -f "$ROOT/webapp/pack/index.html" ]] || { echo "no webapp bundle — run: ./tools/run-local.sh --build" >&2; exit 1; }

mkdir -p "$RUNDIR"
rm -rf "$RUNDIR/pack"
cp -r "$ROOT/webapp/pack" "$RUNDIR/pack"

cat > "$RUNDIR/config.json" <<EOF
{
  "serverRoot": "http://localhost:$PORT",
  "port": $PORT,
  "dbtype": "sqlite3",
  "dbconfig": "./petakan-studio.db",
  "useSSL": false,
  "webpath": "./pack",
  "filespath": "./files",
  "telemetry": false,
  "localOnly": true
}
EOF

echo "data dir: $RUNDIR"
echo "open:     http://localhost:$PORT"
cd "$RUNDIR" && exec "$ROOT/bin/focalboard-server"
