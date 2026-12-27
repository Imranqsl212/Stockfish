#!/usr/bin/env bash
# Run from the repository root. Keep the working tree and global flags untouched.
set -euo pipefail
uname -a
echo "MSYSTEM=$MSYSTEM"
command -v g++ make
g++ -v
make --version
pacman -Q msys2-runtime make mingw-w64-ucrt-x86_64-gcc
git rev-parse HEAD

work=$(mktemp -d)
echo "Temporary build directory: $work"
git archive HEAD src scripts tests/signature.sh | tar -xf - -C "$work"
cd "$work"
make -C src net

# A native compiler and GNU Make can see different jobserver transports.
# Check the same link flags on a small independent program first.
printf '%s\n' 'extern int value(); int main() { return value(); }' > main.cpp
printf '%s\n' 'int value() { return 0; }' > value.cpp
cat > Makefile <<'MAKE'
check:
	+@echo "MAKEFLAGS = $$MAKEFLAGS"
	+g++ -O3 -flto -flto-partition=balanced -flto=jobserver main.cpp value.cpp -o example.exe
	./example.exe
MAKE
make -j check
make -j2 check
make check

status=0
compare() {
    local label=$1
    shift
    echo "[test] make $*"
    mkdir "$label"
    cp -R scripts src tests "$label/"
    if (cd "$label/src" && make "$@" && ./stockfish.exe compiler && EXE=./stockfish.exe bash ../tests/signature.sh); then
        echo "[test] $label passed"
    else
        echo "[test] $label failed"
        status=1
    fi
}
compare unlimited -j profile-build
compare bounded -j2 profile-build
compare ordinary build
compare mingw -j2 build COMP=mingw COMPCXX=g++
exit "$status"
