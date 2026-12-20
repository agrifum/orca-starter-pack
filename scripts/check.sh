#!/usr/bin/env bash
# Local, offline quality gate. Gitleaks scans the working tree, not Git history.
set -u

if [[ $# -gt 1 || ( $# -eq 1 && $1 != --shellcheck ) ]]; then
  echo "Usage: $0 [--shellcheck]" >&2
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
run_check 'lychee offline' docker run --rm --pull never --network none \
  -v "$root:/work:ro" -w /work \
  lycheeverse/lychee@sha256:eaff3e0a13603c9a701accfcc84f44158bb77bf36ecfa4622b626056c3463892 \
  --offline --no-progress --mode plain --verbose --include-fragments \
  README.md AGENTS.md .github/pull_request_template.md 'docs/**/*.md'
run_check 'gitleaks working tree (not history)' env -u GITLEAKS_LICENSE \
  gitleaks dir "$root" --no-banner --redact --exit-code 1

if [[ ${1:-} == --shellcheck ]]; then
  shell_scripts=(scripts/*.sh)
  shell_scripts=("${shell_scripts[@]/#/\/mnt\/}")
  run_check 'ShellCheck' docker run --rm --pull never --network none \
    -v "$root:/mnt:ro" koalaman/shellcheck:stable "${shell_scripts[@]}"
fi
exit "$status"
