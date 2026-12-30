#!/usr/bin/env bash
# Wypisuje: szablon | opisany | pusty | brak | brak AGENTS.md.
set -u
root=$(git rev-parse --show-toplevel) || exit 2
cd "$root" || exit 2
if [[ ! -f AGENTS.md ]]; then echo 'brak AGENTS.md'; exit 1; fi
if [[ $(git config --local --bool --get starterpack.szablon) == true ]]; then echo szablon; exit 0; fi
if ! grep -qsF 'PROJEKT-NIEOPISANY' AGENTS.md; then echo opisany; exit 0; fi
wlasne=$(git ls-files -co --exclude-standard | grep -vxE 'README\.md|LICENSE|\.gitignore|\.starter-pack/sumy\.json' \
  | grep -vxFf <(awk '!/^#/ && NF==2 {print $2}' .starter-pack/pliki.txt) | head -n 1)
if [[ -z $wlasne ]]; then echo pusty; exit 0; fi
echo brak
exit 1
