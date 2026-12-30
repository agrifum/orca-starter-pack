#!/usr/bin/env bash
# SessionStart: zapamiętuje stan plików i przypomina o brakującym opisie projektu.
cd "$CLAUDE_PROJECT_DIR" 2>/dev/null || exit 0
git rev-parse --git-dir >/dev/null 2>&1 || exit 0
id=$(python3 -c 'import json,re,sys; print(re.sub(r"[^\w-]", "", json.load(sys.stdin).get("session_id", "")))' 2>/dev/null)
stany=$(git rev-parse --absolute-git-dir)/starter-pack
mkdir -p "$stany"
find "$stany" -type f -mtime +30 -delete
[[ -n $id && ! -e $stany/$id ]] && .claude/hooks/stan.sh > "$stany/$id"
case $(scripts/opis-projektu.sh) in
  'brak AGENTS.md') echo 'Brakuje AGENTS.md. Przed zmianami uzgodnij wspólne zasady projektu, korzystając z istniejących instrukcji i kodu.' ;;
  brak) echo 'Projekt ma kod, ale AGENTS.md nie ma jeszcze jego opisu. Jeśli zadanie zmienia pliki, zacznij od wykonania kroków z początku AGENTS.md. Przy samych pytaniach je pomiń.' ;;
  pusty) echo 'Nowy, pusty projekt. Gdy powstanie pierwszy kod, przed końcem zadania wykonaj kroki z początku AGENTS.md.' ;;
esac
exit 0
