#!/bin/bash
# Run a long job from a frozen copy of this folder, so that editing pulse_decay/ meanwhile cannot break it.
#   pulse_decay/snapshot_run.sh <snapshot name> <command …>
# Why: long runs (the searches of evolve_res.py) start helper processes and further stages that import these files
# again, hours later; twice a queued run broke because a file was edited under it. This makes
# runs/snapshots/<name>/ — a copy of pulse_decay/, an own build/ folder, and links to everything else in the
# repository (so that tools/, timing/, lab/, runs/, the virtual environment … are the real ones) — and runs the
# command with that folder as the working directory. Paths in the command are as from the repository root
# (runs/… is the real runs folder).
root=$(cd "$(dirname "$0")/.." && pwd)
snap=$root/runs/snapshots/${1:?usage: snapshot_run.sh <snapshot name> <command …>}
shift
mkdir -p "$snap/build"
for e in "$root"/* "$root"/.venv312; do
    b=$(basename "$e")
    case $b in pulse_decay | build | __pycache__ | site) ;; *) ln -sfn "$e" "$snap/$b" ;; esac
done
rm -rf "$snap/pulse_decay"
cp -r "$root/pulse_decay" "$snap/pulse_decay"
rm -rf "$snap/pulse_decay/__pycache__"
cd "$snap" && exec "$@"
