#!/usr/bin/env bash
# Run the optional DrakonHub Desktop check on a non-empty folder of diagrams.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd -P)"
dir="${1:-DRAKON/schemes_ns}"
checker="${DRAKONHUB_TRY:-$here/../../drakonhub/scripts/drakon_try.py}"
[[ -f "$checker" ]] || { echo "Missing DrakonHub checker: $checker" >&2; exit 2; }
shopt -s nullglob
files=("$dir"/*.drakon)
(( ${#files[@]} )) || { echo "No .drakon files in $dir" >&2; exit 2; }
failed=0
for file in "${files[@]}"; do
    if result=$(python3 "$checker" render "$file" 2>&1) && [[ "$result" == OK* ]]; then
        printf 'OK %s\n' "$file"
    else
        printf 'FAIL %s\n%s\n' "$file" "$result" >&2
        failed=1
    fi
done
exit "$failed"
