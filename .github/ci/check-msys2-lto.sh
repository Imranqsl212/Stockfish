#!/usr/bin/env bash
set -euo pipefail

uname -a
echo "MSYSTEM=$MSYSTEM"
g++ -v
g++ -dumpmachine
make --version
pacman -Q msys2-runtime make mingw-w64-ucrt-x86_64-gcc
base=bdd7e18ed883af61cb429931b0ee4e4a908ec05c
git rev-parse HEAD "$base"
git diff "$base" HEAD -- src/Makefile
case "$1" in
    unlimited) args=(-j profile-build) ;;
    bounded) args=(-j2 profile-build) ;;
    ordinary) args=(build) ;;
    *) exit 1 ;;
esac

work=$(mktemp -d)
git archive "$base" src scripts tests/signature.sh | tar -xf - -C "$work"
git show HEAD:src/Makefile > "$work/candidate.mk"
cd "$work/src"
compare() {
    echo "[test] $1 make ${args[*]}"
    make "${args[@]}" 2>&1 | tee "../$1.log"
    EXE=./stockfish.exe bash ../tests/signature.sh 2753196
    objcopy -O binary --only-section=.text stockfish.exe "../$1.text"
    test -s "../$1.text"
    sha256sum "../$1.text"
    echo "[test] $1 jobserver warnings $(grep -c 'warning: jobserver is not available' "../$1.log" || true)"
}
compare base
cp ../candidate.mk Makefile
compare candidate
grep -qF -- '-flto-partition=balanced -flto=jobserver' ../base.log
grep -qF -- '-flto-partition=balanced -flto=auto' ../candidate.log
if grep -E 'lto-wrapper.*warning:|warning: jobserver' ../candidate.log; then exit 1; fi
git diff --no-index --quiet -- ../base.text ../candidate.text
echo "[test] matched .text"
if [[ $1 == ordinary ]]; then
    make -j2 build COMP=mingw COMPCXX=g++ 2>&1 | tee ../mingw.log
    grep -qF -- '-flto-partition=one -save-temps' ../mingw.log
    EXE=./stockfish.exe bash ../tests/signature.sh 2753196
fi
