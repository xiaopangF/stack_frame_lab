#!/usr/bin/env bash
set -u

depth="${1:-100000}"
stack_kb="${2:-1024}"

if [[ ! -x bin/dfs_overflow64 ]]; then
  echo "bin/dfs_overflow64 not found. Run: make exp2-64" >&2
  exit 1
fi

echo "stack limit: ${stack_kb} KB"
echo "depth: ${depth}"

ulimit -s "${stack_kb}"

echo
echo "[recursive DFS]"
/usr/bin/time -f "elapsed=%E maxrss=%MKB" ./bin/dfs_overflow64 rec "${depth}"
rec_status=$?
echo "recursive exit status: ${rec_status}"

echo
echo "[iterative DFS]"
/usr/bin/time -f "elapsed=%E maxrss=%MKB" ./bin/dfs_overflow64 iter "${depth}"
iter_status=$?
echo "iterative exit status: ${iter_status}"

exit 0
