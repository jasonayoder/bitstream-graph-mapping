#!/usr/bin/env bash
# Download the third-party reference files this work reads (kept out of git in ctrnn/refs/) and verify checksums.
# Source: Randall D. Beer, "Evolutionary Agents" v1.2, https://rdbeer.pages.iu.edu/ (link given by the user 2026-12-10).
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dst="$here/refs/beer/EvolutionaryAgents"
base="https://rdbeer.pages.iu.edu/Software/EvolutionaryAgents"
mkdir -p "$dst"
while read -r sum name; do
    [ -z "$sum" ] && continue
    if [ ! -f "$dst/$name" ]; then
        curl -sS -L -m 120 -o "$dst/$name" "$base/$name"
    fi
    echo "$sum  $dst/$name" | sha256sum -c --quiet - || { echo "checksum mismatch: $name" >&2; exit 1; }
done < "$here/tools/refs.sha256"
echo "reference files present and verified in $dst"
