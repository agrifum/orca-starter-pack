#!/usr/bin/env bash
# Odcisk plików projektu: zmienia się po commicie, edycji oraz dodaniu lub usunięciu pliku.
set -u
{
  git rev-parse HEAD 2>/dev/null
  git status --porcelain
  git diff HEAD 2>/dev/null
  # Dowiązanie może wskazywać folder (np. skill), więc liczy się jego cel, a nie treść.
  git ls-files -o --exclude-standard -z | while IFS= read -r -d '' plik; do
    if [[ -L $plik ]]; then readlink -- "$plik"; elif [[ -f $plik ]]; then cat -- "$plik"; fi
  done
} | sha256sum | cut -d' ' -f1
