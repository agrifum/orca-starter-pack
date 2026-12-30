#!/usr/bin/env bash
# CO SPRAWDZA I PO CO. Hook działa z Twoimi uprawnieniami, więc ma być krótki.
# Wymaga Pythona 3. Po skopiowaniu ustaw chmod +x .claude/hooks/NAZWA.sh.
# Wpis w .claude/settings.json, w sekcji "hooks":
#   "PostToolUse": [{ "matcher": "Edit|Write", "hooks": [
#     { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/NAZWA.sh", "timeout": 30 }] }]
# Dane zdarzenia przychodzą jako JSON na wejściu. Kod 0: w porządku. Kod 2: treść z stderr trafia do Claude.
plik=$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input", {}).get("file_path", ""))')
[[ $plik == *.ROZSZERZENIE ]] || exit 0
POLECENIE "$plik" >&2 || exit 2
