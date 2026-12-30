#!/usr/bin/env bash
# Stop: jeśli w tej rozmowie zmieniły się pliki, kontrola musi przejść. Same pytania niczego nie uruchamiają.
cd "$CLAUDE_PROJECT_DIR" 2>/dev/null || exit 0
git rev-parse --git-dir >/dev/null 2>&1 || exit 0
read -r id ponownie < <(python3 -c 'import json,re,sys; d=json.load(sys.stdin); print(re.sub(r"[^\w-]", "", d.get("session_id", "")) or "brak", int(bool(d.get("stop_hook_active"))))' 2>/dev/null)
plik=$(git rev-parse --absolute-git-dir)/starter-pack/${id:-brak}
teraz=$(.claude/hooks/stan.sh)
[[ -e $plik && $(<"$plik") == "$teraz" ]] && exit 0
if wynik=$(scripts/check.sh --szybko 2>&1); then
  mkdir -p "${plik%/*}"
  .claude/hooks/stan.sh > "$plik"
  if [[ $wynik == *'testy projektu: NOT_RUN (limit 60 s)'* ]]; then
    echo '{"systemMessage":"testy projektu: NOT_RUN (limit 60 s)."}'
  fi
  exit 0
fi
# Druga nieudana próba z rzędu nie blokuje, żeby Claude nie utknął na błędzie, którego nie może naprawić.
if [[ ${ponownie:-0} == 1 ]]; then
  echo '{"systemMessage":"Kontrola scripts/check.sh --szybko nadal nie przechodzi."}'
  exit 0
fi
{
  echo 'Kontrola po zmianach nie przeszła. Napraw to w zakresie zadania. Czego nie możesz naprawić, opisz w raporcie.'
  printf '%s\n' "$wynik" | tail -n 40
} >&2
exit 2
