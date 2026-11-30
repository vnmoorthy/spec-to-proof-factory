#!/bin/sh
# Scan a stage folder for nested repositories, symlinks and credential-shaped literals.
# usage: freeze-scan.sh <stage folder>
d="$1"
echo "nested repos / symlinks:"; find "$d" \( -name .git -o -type l \) -print
echo "credential-shaped literals:"
grep -rnEi '(api[_-]?key|secret|password|token)["'"'"' ]*[:=]["'"'"' ]*[A-Za-z0-9_\-]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN' "$d" --include='*' -I | grep -v '/node_modules/' | head -20
echo "done"
