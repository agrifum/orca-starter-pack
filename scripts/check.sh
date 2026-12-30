#!/usr/bin/env bash
# Local, offline quality gate. Gitleaks scans the working tree, not Git history.
# --szybko skips the Docker-based link check; the Claude Stop hook uses it.
set -u

if [[ $# -gt 1 || ( $# -eq 1 && $1 != --shellcheck && $1 != --szybko ) ]]; then
  echo "Usage: $0 [--shellcheck|--szybko]" >&2
  exit 2
fi

root=$(git rev-parse --show-toplevel) || exit 1
cd "$root" || exit 1
status=0

run_check() {
  local name=$1
  shift
  printf '\n== %s ==\n' "$name"
  if "$@"; then
    printf '%s: PASS\n' "$name"
  else
    printf '%s: FAIL\n' "$name" >&2
    status=1
  fi
}

run_check 'git diff --check' git -c core.fsmonitor=false diff --check
run_check 'git diff --cached --check' git -c core.fsmonitor=false diff --cached --check
run_check 'opis projektu (AGENTS.md)' scripts/opis-projektu.sh

printf '\n== testy projektu ==\n'
if [[ $(scripts/opis-projektu.sh) == szablon ]]; then
  python3 -B -m unittest discover -s tests/starter
else
  scripts/testy.sh
fi
case $? in
  0) echo 'testy projektu: PASS' ;;
  3) echo 'testy projektu: NOT_RUN' ;;
  *) echo 'testy projektu: FAIL' >&2; status=1 ;;
esac

if [[ ${1:-} != --szybko ]]; then
  mapfile -t docs < <(git ls-files -co --exclude-standard -- README.md AGENTS.md .github/pull_request_template.md 'docs/*.md')
  run_check 'lychee offline' docker run --rm --pull never --network none \
    -v "$root:/work:ro" -w /work \
    lycheeverse/lychee@sha256:eaff3e0a13603c9a701accfcc84f44158bb77bf36ecfa4622b626056c3463892 \
    --offline --no-progress --mode plain --verbose --include-fragments "${docs[@]}"
fi
if [[ ${1:-} == --szybko ]] && ! command -v gitleaks >/dev/null; then
  printf '\n== gitleaks ==\ngitleaks: NOT_RUN (brak programu)\n'
else
  run_check 'gitleaks working tree (not history)' env -u GITLEAKS_LICENSE \
    gitleaks dir "$root" --no-banner --redact --exit-code 1
fi

if [[ ${1:-} == --shellcheck ]]; then
  shell_scripts=(scripts/*.sh .claude/hooks/*.sh)
  shell_scripts=("${shell_scripts[@]/#/\/mnt\/}")
  run_check 'ShellCheck' docker run --rm --pull never --network none \
    -v "$root:/mnt:ro" koalaman/shellcheck:stable "${shell_scripts[@]}"
fi
exit "$status"
