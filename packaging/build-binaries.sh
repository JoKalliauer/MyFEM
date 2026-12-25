#!/usr/bin/env bash
# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:26 CET: Claude Opus 5.6: Builds the packages for Linux, and on Windows also the installer
# 2026-12-25 14:44 CET: Claude Opus 5.6: Lets the packed program calculate from its window

# Usage: packaging/build-binaries.sh [output folder]
# Needs Docker, on Windows also uv; runs on Linux and in Git Bash. It packs the last commit.

set -euo pipefail

cd "$(dirname "$0")/.."
OUTPUT=$(mkdir -p "${1:-../MyFEM-Binary}" && cd "${1:-../MyFEM-Binary}" && pwd)
VERSION=$(git show HEAD:pyproject.toml | sed -n 's/^version = "\(.*\)"/\1/p')
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
native() { if command -v cygpath > /dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
export MSYS_NO_PATHCONV=1  # Keeps Git Bash from changing the paths of the container

docker build -q -t myfem-packaging - < packaging/Dockerfile > /dev/null
mkdir "$WORK/source"
# Git on Windows may write CRLF, which shell scripts do not tolerate.
git -c core.autocrlf=false archive HEAD | tar -x -C "$WORK/source"

linux() {
    git -c core.autocrlf=false archive HEAD | docker run --rm -i \
        -v "$(native "$OUTPUT"):/output" -v myfem-uv-cache:/root/.cache/uv myfem-packaging \
        bash -c "mkdir /source && tar -x -C /source \
            && bash /source/packaging/build-linux.sh /source /output \
            && chown $(id -u):$(id -g) /output/MyFEM-$VERSION-linux-*"
}

windows() {
    (
        cd "$WORK/source"
        UV_PROJECT_ENVIRONMENT=$(native "$WORK/venv") uv run -q --no-dev --python 3.14 \
            --with pyinstaller pyinstaller --noconfirm --log-level WARN \
            --distpath "$(native "$WORK/dist")" --workpath "$(native "$WORK/build")" \
            packaging/myfem.spec
        "$WORK/dist/myfem/MyFEM.exe" packaging/check_calculation.py
    )
    docker run --rm -v "$(native "$WORK"):/work" -v "$(native "$OUTPUT"):/output" \
        myfem-packaging makensis -V2 "-DVERSION=$VERSION" -DBUNDLE=/work/dist/myfem \
        -DICON=/work/source/myfem/gui/icons/myfem.ico \
        "-DOUTPUT=/output/MyFEM-$VERSION-windows-x86_64-setup.exe" \
        /work/source/packaging/myfem.nsi
}

linux &
job=$!
if [ "${OS:-}" = Windows_NT ]; then
    windows
fi
wait "$job"
(
    cd "$OUTPUT"
    sha256sum -b MyFEM-"$VERSION"-* > SHA256SUMS.txt
    ls -l
)
