#!/bin/bash
# h36_nas_archive.sh — move finished human_study/al_v2 sets to the personal NAS dir and leave symlinks in place
# (PI 2026-11-03: /raid is not needed for compute now, archive to NAS, NAS cap 3 TB; PI 2026-12-30: the 3 TB cap is cancelled, see below).
# Paths keep working through the symlinks
# (collect_split, h34, e04/e05 read through them; NFS read ~200 MB/s, so re-evaluation is slower but possible).
# usage: bash scripts/5_compute/h36_nas_archive.sh <set> [<set> ...]        log: human_study/nas_archive.log
# A set is skipped when a FEBio process mentions it on its command line, when the free space of the archive volume would fall below the
# floor, or when the
# verification rsync (dry run, itemized) still lists differences; the source is removed only after a clean verification.
# A set that holds a link into the archive (/mnt/jp/...) at any depth is skipped (2026-12-30; see the loop).
set -u
P=/raid/jupyter-alz.ee09/projects/claude-work/biocage_simulation_test_oct2026
SRC=$P/human_study/al_v2
DST=/mnt/jp/alz.ee09/biocage_simulation_test_oct2026/human_study/al_v2
LOG=$P/human_study/nas_archive.log
# PI 2026-12-30 (pending item 101; human_study/DECISIONS.md of that day): the fixed cap of 3000 GB is cancelled, no new number was given.
# What stays is a floor, this program's own number (the recommendation of item 101): the archive volume is shared with other users, so the
# move stops when it would leave less than FLOOR_GB free on that volume. The usage of the archive folder is no longer measured (du over it took minutes).
FLOOR_GB=1024
mkdir -p "$DST"
log() { echo "$(date '+%m-%d %H:%M:%S') $*" >> "$LOG"; }
for s in "$@"; do
  if [ -L "$SRC/$s" ]; then log "skip $s: already a symlink"; continue; fi
  if [ ! -d "$SRC/$s" ]; then log "skip $s: no such set"; continue; fi
  if pgrep -af febio | grep -q "/$s/"; then log "skip $s: a FEBio process is using it"; continue; fi
  # 2026-12-30: a set that holds a link into the archive is refused. Since 2026-12-29 another program moves single files of a set to the NAS and
  # leaves a link per file; rsync -a from such a set onto its own archive folder would put the links in place of the files there (links that
  # point to themselves): the only copy would be lost. Links are looked for at any depth; one hit is enough.
  inl=$(find "$SRC/$s" -type l -lname '/mnt/jp/*' -print -quit 2>/dev/null)
  if [ -n "$inl" ]; then log "skip $s: it holds a link into the archive (${inl#$SRC/}); not a set this program may move"; continue; fi
  size=$(du -s --block-size=1G "$SRC/$s" | cut -f1); free=$(df --output=avail -BG "$DST" 2>/dev/null | tail -1 | tr -dc '0-9')
  if [ -z "$free" ] || [ -z "$size" ]; then log "stop at $s: the free space of the archive volume or the size of the set could not be measured"; break; fi
  if [ $((free - size)) -lt $FLOOR_GB ]; then log "stop at $s: ${free} GB free on the archive volume - ${size} GB would fall below the floor of ${FLOOR_GB} GB"; break; fi
  log "copy $s (${size} GB) ..."
  if ! rsync -a --partial "$SRC/$s/" "$DST/$s/" >> "$LOG" 2>&1; then log "FAILED rsync $s (source kept)"; continue; fi
  diff=$(rsync -a --dry-run --itemize-changes "$SRC/$s/" "$DST/$s/" | grep -v '^\.d' | head -5)
  if [ -n "$diff" ]; then log "VERIFY FAILED $s (source kept): $diff"; continue; fi
  mv "$SRC/$s" "$SRC/.$s.moved" && ln -s "$DST/$s" "$SRC/$s" && rm -rf "$SRC/.$s.moved" && log "moved $s -> $DST/$s (symlink left)"
done
log "done; archive volume free $(df --output=avail -BG "$DST" | tail -1 | tr -dc '0-9') GB; /raid free $(df --output=avail -BG /raid | tail -1)"
