#!/usr/bin/env bash
# Run in an isolated working directory with adapted code, points and six packed views.
set -eu
cd "$(dirname "$0")"
for view in pair mid wide pitch high low; do
    test -f "app/assets/$view.png" || { echo "Missing app/assets/$view.png. Read README.md"; exit 1; }
done
python register.py
python residual.py
python elevation.py
python refine_pitch.py
cp app/assets/elev.bin elev32.bin
python build_surface.py
cp app/assets/elev.bin coarse_b.bin
python align_b.py
python smooth_b.py
cp app/assets/elev.bin b1.bin
python perspective.py
cp app/assets/elev.bin geometry.bin
python register_ink.py
python measure.py
