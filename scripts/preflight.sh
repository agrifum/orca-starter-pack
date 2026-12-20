#!/usr/bin/env bash
# Read-only host and runtime configuration report.
set -u
strict=0
json=0
while (($#)); do
  case $1 in
    --strict) strict=1 ;;
    --json) json=1 ;;
    *) echo 'Usage: preflight.sh [--strict] [--json]' >&2; exit 1 ;;
  esac
  shift
done
if ((json)); then
  args=()
  ((strict)) && args+=(--strict)
  report=$("$0" "${args[@]}")
  report_status=$?
  printf '%s\n' "$report" | python3 -c 'import json,sys; lines=sys.stdin.read().splitlines(); checks={}; metadata={}; statuses=("PASS","WARN","NOT_RUN","DRIFT_CRITICAL","DRIFT","INFO"); [(checks.update({k:v}) if v.startswith(statuses) else metadata.update({k:v})) for k,v in (line.split(": ",1) if ": " in line else (line.split(" ",1)[0],line.split(" ",1)[1]) for line in lines)]; print(json.dumps({"exit_code":int(sys.argv[1]),"checks":checks,"metadata":metadata},ensure_ascii=False,separators=(",",":")))' "$report_status"
  exit "$report_status"
fi
branch=$(git branch --show-current) || exit 1
head=$(git rev-parse --short HEAD 2>/dev/null) || head=unborn
status=$(git status --porcelain) || exit 1
[[ -z $status ]] && state=clean || state=dirty
worktrees=$(git worktree list --porcelain | awk '/^worktree / {n++} END {print n+0}')
printf 'git: %s %s %s worktrees=%s\n' "$branch" "$head" "$state" "$worktrees"
if ports=$(ss -tlnp 2>/dev/null); then
  ports=$(printf '%s\n' "$ports" | awk 'NR>1 {sub(/^.*:/,"",$4); if ($4 ~ /^[0-9]+$/ && $4 < 32768) print $4}' | sort -nu | paste -sd, -)
  printf 'ports: %s (%s)\n' "$ports" "${ORCA_PORT_LABELS:-unlabelled}"
else echo 'ports: NOT_RUN'; fi
ram=$(awk '/MemAvailable:/ {printf "%.1f GiB", $2/1048576}' /proc/meminfo)
disk=$(df -Pk . | awk 'NR==2 {printf "%.1f GiB", $4/1048576}')
printf 'available: RAM=%s disk=%s\n' "$ram" "$disk"
image='lycheeverse/lychee@sha256:eaff3e0a13603c9a701accfcc84f44158bb77bf36ecfa4622b626056c3463892'
missing=0
if docker image inspect "$image" >/dev/null 2>&1; then echo 'lychee: PASS'; else echo 'lychee: NOT_RUN (image unavailable)'; missing=1; fi
echo 'runtime settings: NOT_RUN (configure environment-specific verification)'
if (( strict && missing )); then exit 2; fi
exit 0
