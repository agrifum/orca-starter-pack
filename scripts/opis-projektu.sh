#!/usr/bin/env bash
# Mówi, czy projekt ma opis w AGENTS.md. Wypisuje: szablon | opisany | pusty | brak.
# Kod wyjścia 1 tylko dla „brak”: jest kod, a znacznik został.
set -u
root=$(git rev-parse --show-toplevel) || exit 2
cd "$root" || exit 2
if [[ $(git config --get remote.origin.url) =~ /orca-starter-pack(\.git)?$ ]]; then echo szablon; exit 0; fi
if ! grep -qsF 'PROJEKT-NIEOPISANY' AGENTS.md; then echo opisany; exit 0; fi
wlasne=$(git ls-files -co --exclude-standard | grep -vxE 'README\.md|LICENSE|\.gitignore|\.starter-pack/sumy\.json' \
  | grep -vxFf <(awk '!/^#/ && NF==2 {print $2}' .starter-pack/pliki.txt) | head -n 1)
if [[ -z $wlasne ]]; then echo pusty; exit 0; fi
echo brak
exit 1
