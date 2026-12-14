#!/bin/bash
# Kill only this user's FEBio processes of one case directory.
# usage: scripts/kill_febio.sh <case dir, relative to the project (e.g. human_study/al_v2/pilot_x/p001/w_flexion) or a suffix of it>
# 2026-12-14: -x (process name) so restart runs ("febio4 -r") are found too. 2026-12-14 (audit D-20261214-38): when the argument names an
# existing directory under the project, the process working directory must EQUAL its physical path (pwd -P), so sets moved to the NAS
# behind a symbolic link are matched too; otherwise the old rule (physical cwd inside the project and ending with /<fragment>).
set -u
PROJ="$(cd "$(dirname "$0")/../.." && pwd -P)"; FRAG="${1:?case dir fragment required}"; FRAG="${FRAG%/}"
T=""; [ -d "$PROJ/$FRAG" ] && T="$(cd "$PROJ/$FRAG" && pwd -P)"
for p in $(pgrep -u "$(id -u)" -x febio4); do
  cwd=$(readlink /proc/$p/cwd) || continue
  if [ -n "$T" ]; then [ "$cwd" = "$T" ] || continue
  else [[ "$cwd" == "$PROJ"/* && "$cwd" == *"/$FRAG" ]] || continue; fi
  echo "kill $p $cwd"; kill "$p"
done
