#!/usr/bin/env bash
# Isolated viewer smoke check; never installs into the real desktop.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .local
TASK_TMP=$(mktemp -d)
XVFB_PID=""
cleanup() {
    if [[ -n "$XVFB_PID" ]]; then kill "$XVFB_PID" 2>/dev/null || true; fi
    # Session services may finish writing just after the private bus exits.
    for _ in {1..20}; do
        rm -rf "$TASK_TMP" 2>/dev/null && return
        sleep 0.1
    done
    printf 'Preview temporary files retained: %s\n' "$TASK_TMP" >&2
}
trap cleanup EXIT
mkdir -p "$TASK_TMP/config" "$TASK_TMP/cache" "$TASK_TMP/data" "$TASK_TMP/runtime"
chmod 700 "$TASK_TMP/runtime"
export XDG_CONFIG_HOME="$TASK_TMP/config" XDG_CACHE_HOME="$TASK_TMP/cache"
export XDG_DATA_HOME="$TASK_TMP/data" XDG_RUNTIME_DIR="$TASK_TMP/runtime"
export QT_QPA_PLATFORM=xcb
Xvfb -displayfd 3 -screen 0 800x600x24 3>"$TASK_TMP/display" >"$TASK_TMP/xvfb.log" 2>&1 &
XVFB_PID=$!
for _ in {1..50}; do
    [[ -s "$TASK_TMP/display" ]] && break
    sleep 0.1
done
[[ -s "$TASK_TMP/display" ]] || { cat "$TASK_TMP/xvfb.log"; exit 1; }
DISPLAY=":$(cat "$TASK_TMP/display")"
export DISPLAY
if command -v xdotool >/dev/null; then xdotool mousemove 320 240; fi
# The quoted script deliberately expands these variables inside the child shell.
# shellcheck disable=SC2016
dbus-run-session -- bash -c '
    plasmoidviewer -a "$1/package" -s 640x480 -x 0 -y 0 > "$1/.local/preview.log" 2>&1 &
    viewer=$!
    trap '\''kill "$viewer" 2>/dev/null || true'\'' EXIT
    sleep 5
    kill -0 "$viewer"
    # Xvfb has no window manager to place a newly opened Qt window on-screen.
    if command -v xdotool >/dev/null; then
        xdotool search --onlyvisible --pid "$viewer" > "$1/.local/preview-windows" || true
        while IFS= read -r window; do
            xdotool windowmove "$window" 40 40
        done < "$1/.local/preview-windows"
        sleep 0.2
    fi
    if command -v import >/dev/null; then import -window root "$1/.local/preview.png"; fi
' _ "$PWD"
cat .local/preview.log
