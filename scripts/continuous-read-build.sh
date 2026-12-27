#!/data/data/com.termux/files/usr/bin/bash
set -u

PKG="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(cd "$PKG/.." && pwd)"
VERSION="$(cat "$PKG/VERSION")"

FOUNDATION="$ROOT/SWI-FOUNDATION-BUILD-20261227T115043Z/repos"
WORKSPACE_INPUT="${1:-$FOUNDATION}"
INTERVAL="${2:-300}"
OUTPUT_INPUT="${3:-$PKG/runtime-evidence-v1.1.1}"

if [ "$VERSION" != "1.1.1" ]; then
    echo "ERROR: VERSION_MISMATCH"
    exit 2
fi

if ! [[ "$INTERVAL" =~ ^[0-9]+$ ]] || [ "$INTERVAL" -lt 60 ]; then
    echo "ERROR: INTERVAL_MUST_BE_AT_LEAST_60_SECONDS"
    exit 2
fi

if [ ! -d "$WORKSPACE_INPUT" ]; then
    echo "ERROR: WORKSPACE_NOT_FOUND=$WORKSPACE_INPUT"
    exit 2
fi

WORKSPACE="$(cd "$WORKSPACE_INPUT" && pwd)"
mkdir -p "$OUTPUT_INPUT"

OUTPUT="$(cd "$OUTPUT_INPUT" && pwd)"

case "$OUTPUT/" in
    "$WORKSPACE/"*)
        echo "ERROR: EVIDENCE_OUTPUT_INSIDE_TARGET_WORKSPACE"
        exit 2
        ;;
esac

if [ ! -f "$PKG/swi_readbuild/controller.py" ]; then
    echo "ERROR: CONTROLLER_MISSING"
    exit 2
fi

STOP=0
trap 'STOP=1; echo "STOP_REQUESTED=YES"' INT TERM

echo "SWI_READ_BUILD_VERSION=$VERSION"
echo "WORKSPACE=$WORKSPACE"
echo "OUTPUT=$OUTPUT"
echo "INTERVAL=$INTERVAL"
echo "MODE=READ_ONLY"
echo "TARGET_EXECUTION=NOT_PERFORMED"
echo "TARGET_TESTS=NOT_PERFORMED"
echo "TARGET_MODIFICATION=NOT_PERFORMED"
echo "REPAIR_APPLICATION=NOT_PERFORMED"
echo "ADMISSION=NOT_PERFORMED"
echo "DEPLOYMENT=NOT_PERFORMED"

while [ "$STOP" -eq 0 ]; do
    echo "===== CYCLE $(date -u '+%Y-%m-%dT%H:%M:%SZ') ====="

    PYTHONDONTWRITEBYTECODE=1 python -B \
        "$PKG/swi_readbuild/controller.py" cycle \
        --workspace "$WORKSPACE" \
        --output "$OUTPUT"

    RC=$?
    echo "CYCLE_EXIT=$RC"

    if [ "$RC" -ne 0 ]; then
        echo "CONTINUOUS_STOP_REASON=NONZERO_CYCLE_EXIT"
        echo "CONTINUOUS_STOP_EXIT_CODE=$RC"
        break
    fi

    [ "$STOP" -eq 1 ] && break

    sleep "$INTERVAL" &
    SLEEP_PID=$!
    wait "$SLEEP_PID" || true
done

echo "CONTINUOUS_RUNNER_STOPPED"
echo "PROVEN=NOT_ESTABLISHED"
echo "SEALED=NO"
echo "PRODUCTION_AUTHORIZED=NO"
echo "LIVE_SIM_OPERATION=NOT_AUTHORIZED"

exit 0
