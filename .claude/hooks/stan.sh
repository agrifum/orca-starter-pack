#!/usr/bin/env bash
# Odcisk plików projektu: zmienia się po commicie, edycji oraz dodaniu lub usunięciu pliku.
set -u
{
  git rev-parse HEAD 2>/dev/null
  git status --porcelain
  git diff HEAD 2>/dev/null
  git ls-files -o --exclude-standard -z | xargs -0 -r git hash-object --
} | sha256sum | cut -d' ' -f1
