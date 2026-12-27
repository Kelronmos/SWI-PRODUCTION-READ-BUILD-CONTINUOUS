#!/data/data/com.termux/files/usr/bin/bash
set -u

PKG="$(cd "$(dirname "$0")/.." && pwd)"
WORKSPACE="${1:-/storage/1291-1611/TERMUX/WORKSPACE}"
INTERVAL="${2:-300}"
OUTPUT="${3:-$PKG/evidence}"

if ! [[ "$INTERVAL" =~ ^[0-9]+$ ]] || [ "$INTERVAL" -lt 60 ]; then
    echo "ERROR: interval must be at least 60 seconds"
    exit 2
fi

mkdir -p "$OUTPUT"

STOP=0
trap 'STOP=1; echo "STOP_REQUESTED=YES"' INT TERM

echo "SWI_READ_BUILD_VERSION=1.0.0"
echo "REPOSITORIES=12"
echo "WORKSPACE=$WORKSPACE"
echo "OUTPUT=$OUTPUT"
echo "INTERVAL=$INTERVAL"
echo "MODE=READ_ONLY"

while [ "$STOP" -eq 0 ]; do
    echo "===== CYCLE $(date -u '+%Y-%m-%dT%H:%M:%SZ') ====="

    PYTHONDONTWRITEBYTECODE=1 python -B \
      "$PKG/swi_readbuild/controller.py" cycle \
      --workspace "$WORKSPACE" \
      --output "$OUTPUT"

    RC=$?
    echo "CYCLE_EXIT=$RC"

    if [ "$RC" -eq 3 ] || [ "$RC" -eq 4 ]; then
        echo "STOP_REASON=EVIDENCE_INTEGRITY_OR_OVERWRITE_GUARD"
        break
    fi

    [ "$STOP" -eq 1 ] && break

    sleep "$INTERVAL" &
    PID=$!
    wait "$PID" || true
done

echo "CONTINUOUS_RUNNER_STOPPED"
echo "PROVEN=NOT_ESTABLISHED"
echo "SEALED=NO"
echo "PRODUCTION_AUTHORIZED=NO"
