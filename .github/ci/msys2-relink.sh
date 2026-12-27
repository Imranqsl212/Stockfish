#!/usr/bin/env bash
# Compare links in a temporary source tree. Never change the checkout.
set -euo pipefail
pacman -Q msys2-runtime make mingw-w64-ucrt-x86_64-gcc
g++ -dumpmachine
git rev-parse HEAD
work=$(mktemp -d)
git archive HEAD src scripts tests/signature.sh | tar -xf - -C "$work"
cd "$work/src"

# Observe the environment of a native program at the link recipe.
cat > flags.cpp <<'CPP'
#include <cstdio>
#include <cstdlib>
int main() {
    const char* flags = std::getenv("MAKEFLAGS");
    std::printf("Native MAKEFLAGS = %s\n", flags ? flags : "(unset)");
}
CPP
g++ flags.cpp -o flags.exe
awk '/^\t\+@\$\(call build_and_record,\$\(link_cmd\)\)/ {
    print "\t+@echo \"MSYS MAKEFLAGS = $$MAKEFLAGS\""
    print "\t+@./flags.exe"
} {print}' Makefile > original.mk
grep -Fq '+@./flags.exe' original.mk

# Change only the final link command. Make tracks the expanded command.
compare() {
    echo "[test] $1"
    sed "s/-flto=jobserver/$2/" original.mk > Makefile
    make -j2 build
    EXE=./stockfish.exe bash ../tests/signature.sh 2753196
}
compare jobserver -flto=jobserver
compare default ''
compare automatic -flto=auto
compare bounded -flto=2
compare single-partition '-flto=jobserver -flto-partition=one'
