#!/usr/bin/env bash
set -euo pipefail
BUILD_DIR="${PLASMOID_BUILD_DIR:-build/ci}"
cmake -B "$BUILD_DIR" -DCMAKE_BUILD_TYPE=Debug
cmake --build "$BUILD_DIR" -j"$(nproc)"
QT_QPA_PLATFORM=offscreen ctest --test-dir "$BUILD_DIR" --output-on-failure
shellcheck rename.sh Messages.sh tools/ci-check.sh tools/preview-check.sh
find package/contents -name '*.qml' -print0 | xargs -0 qmllint6
for po in translate/*/*.po; do msgfmt --check --check-format -o /dev/null "$po"; done
rpmspec --parse packaging/widget.spec > /dev/null
python3 tools/build-release.py
