#!/usr/bin/env bash
# Odcisk plików projektu: zmienia się po commicie, edycji oraz dodaniu lub usunięciu pliku.
set -u
{
  git rev-parse -q --verify HEAD || printf 'Brak HEAD\n'
  git status --porcelain -z
  git diff --binary --no-ext-diff --no-textconv --no-color
  git diff --cached --binary --no-ext-diff --no-textconv --no-color
  # Dowiązanie może wskazywać folder (np. skill), więc liczy się jego cel, a nie treść.
  git ls-files -o --exclude-standard -z | while IFS= read -r -d '' plik; do
    printf '%s\0' "$plik"
    if [[ -L $plik ]]; then
      readlink -- "$plik"
    elif [[ -f $plik ]]; then
      sha256sum < "$plik"
    fi
  done
} | sha256sum | cut -d' ' -f1
