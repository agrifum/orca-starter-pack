#!/usr/bin/env bash
# Kontrola lokalna. Gitleaks sprawdza pliki worktree. Obrazy nie są pobierane.
set -u

quick=0
shellcheck=0
strict=0
for option in "$@"; do
  case $option in
    --szybko) quick=1 ;;
    --shellcheck) shellcheck=1 ;;
    --wymagaj-wszystkich) strict=1 ;;
    *) echo "Użycie: $0 [--szybko | --shellcheck] [--wymagaj-wszystkich]" >&2; exit 2 ;;
  esac
done
if ((quick && shellcheck)); then
  echo 'Wybierz jedną opcję: --szybko lub --shellcheck.' >&2
  exit 2
fi

root=$(git rev-parse --show-toplevel) || exit 1
cd "$root" || exit 1
passed=0
failed=0
skipped=()

pass() {
  printf '%s: PASS\n' "$1"
  ((passed+=1))
}

fail() {
  printf '%s: FAIL\n' "$1" >&2
  ((failed+=1))
}

skip() {
  printf '%s: NOT_RUN (%s)\n' "$1" "$2"
  skipped+=("$1 ($2)")
}

run_check() {
  local name=$1
  shift
  printf '\n== %s ==\n' "$name"
  if "$@"; then pass "$name"; else fail "$name"; fi
}

run_docker() {
  local name=$1 image=$2 mount=$3
  shift 3
  if ! command -v docker >/dev/null; then
    skip "$name" 'brak Dockera'
  elif ! docker image inspect "$image" >/dev/null 2>&1; then
    skip "$name" 'obraz niedostępny lokalnie'
  else
    run_check "$name" docker run --rm --pull never --network none \
      -v "$root:$mount:ro" -w "$mount" "$image" "$@"
  fi
}

run_check 'git diff --check' git -c core.fsmonitor=false diff --check
run_check 'git diff --cached --check' git -c core.fsmonitor=false diff --cached --check

printf '\n== opis projektu (AGENTS.md) ==\n'
if opis=$(scripts/opis-projektu.sh); then
  echo "$opis"
  pass 'opis projektu (AGENTS.md)'
else
  echo "$opis"
  fail 'opis projektu (AGENTS.md)'
fi

printf '\n== testy projektu ==\n'
test_command=(scripts/testy.sh)
if [[ $opis == szablon ]]; then
  test_command=(python3 -B -m unittest discover -s tests/starter)
fi
test_status=0
if ! command -v "${test_command[0]}" >/dev/null; then
  skip 'testy projektu' "brak ${test_command[0]}"
elif ((quick)) && ! command -v python3 >/dev/null; then
  skip 'testy projektu' 'brak python3 do uruchomienia testów z limitem'
else
  if ((quick)); then
    python3 -c '
import os
import signal
import subprocess
import sys

testy = subprocess.Popen(sys.argv[1:], start_new_session=True)
try:
    status = testy.wait(timeout=60)
except subprocess.TimeoutExpired:
    try:
        os.killpg(testy.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    testy.wait()
    sys.exit(124)
sys.exit(status if status in (0, 3) else 1)
    ' "${test_command[@]}" || test_status=$?
  else
    "${test_command[@]}" || test_status=$?
  fi
  case $test_status in
    0) pass 'testy projektu' ;;
    3) skip 'testy projektu' 'brak polecenia testów' ;;
    124)
      if ((quick)); then
        skip 'testy projektu' 'limit 60 s'
      else
        fail 'testy projektu'
      fi ;;
    *) fail 'testy projektu' ;;
  esac
fi

if ((quick)); then
  skip 'lychee offline' 'tryb szybki'
else
  mapfile -d '' -t docs < <(git ls-files -z -co --exclude-standard -- README.md AGENTS.md .github/pull_request_template.md 'docs/*.md')
  if ((${#docs[@]})); then
    run_docker 'lychee offline' \
      'lycheeverse/lychee@sha256:eaff3e0a13603c9a701accfcc84f44158bb77bf36ecfa4622b626056c3463892' /work \
      --offline --no-progress --mode plain --verbose --include-fragments "${docs[@]}"
  else
    skip 'lychee offline' 'brak dokumentów'
  fi
fi
if command -v gitleaks >/dev/null; then
  run_check 'gitleaks working tree (not history)' env -u GITLEAKS_LICENSE \
    gitleaks dir "$root" --no-banner --redact --exit-code 1
else
  skip 'gitleaks working tree (not history)' 'brak gitleaks'
fi

if ((shellcheck)); then
  shopt -s nullglob
  shell_scripts=(scripts/*.sh .claude/hooks/*.sh)
  run_docker 'ShellCheck' koalaman/shellcheck:stable /mnt "${shell_scripts[@]/#/\/mnt\/}"
fi

printf '\nPodsumowanie: PASS=%s, FAIL=%s, NOT_RUN=%s\n' "$passed" "$failed" "${#skipped[@]}"
if ((${#skipped[@]})); then
  printf 'Pominięte kontrole:\n'
  printf -- '- %s\n' "${skipped[@]}"
else
  echo 'Pominięte kontrole: brak'
fi
if ((failed || (strict && ${#skipped[@]}))); then exit 1; fi
