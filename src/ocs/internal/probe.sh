#!/bin/sh
# The archive runs on the host. Containers have their own memory limit.
if [ -n "$OCS_ADDRESS_SPACE_KB" ]; then
    ulimit -v "$OCS_ADDRESS_SPACE_KB"
fi

# Only MiniZinc and its descendants inherit the marker, even if a solver
# starts a new process group. Keep every solver argument separate.
start=$(date +%s.%N)
env OCS_MARK="$OCS_ID" "${OCS_MINIZINC:-minizinc}" "$@" &
minizinc_pid=$!

# The watchdog kills MiniZinc if it ignores all limits. Wait on a background
# sleep so that TERM can interrupt the wait and cancel the timer promptly.
(
    trap 'kill "$timer_pid"; exit' TERM
    sleep "$OCS_DEADLINE" &
    timer_pid=$!
    wait "$timer_pid"
    kill -KILL "$minizinc_pid"
) >/dev/null 2>&1 &
watchdog_pid=$!

# Termination tests signal MiniZinc alone so we can detect surviving solvers.
if [ -n "$OCS_TERM_AFTER" ]; then
    sleep "$OCS_TERM_AFTER"
    kill -TERM "$minizinc_pid"
fi
wait "$minizinc_pid"
code=$?
end=$(date +%s.%N)
kill -TERM "$watchdog_pid" 2>/dev/null
wait "$watchdog_pid"

# Allow up to ten 100 ms pauses for descendants to exit. One scan can miss
# a parent that exits just after forking, so require two empty scans in a row.
pauses=0
empty=0
while :; do
    files=$(grep -lzx "OCS_MARK=$OCS_ID" /proc/[0-9]*/environ 2>/dev/null)
    if [ -z "$files" ]; then
        empty=$((empty + 1))
    else
        empty=0
    fi
    if [ "$empty" -eq 2 ] || [ "$pauses" -eq 10 ]; then
        break
    fi
    sleep 0.1
    pauses=$((pauses + 1))
done

# Count and kill survivors from the last scan. They can hold the output pipes open.
leftover=0
for file in $files; do
    pid=${file#/proc/}
    leftover=$((leftover + 1))
    kill -KILL "${pid%/environ}"
done

# Start a fresh stderr line even if MiniZinc omitted its final newline.
# Keep stdout for JSON and exclude the cleanup time from the reported interval.
printf '\nocs-probe %s %s %s %s\n' "$code" "$leftover" "$start" "$end" >&2
