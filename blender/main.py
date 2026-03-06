"""
main.py — DarianVille City Model Entry Point

Run from terminal (headless):
    blender --background --python DarianVille/blender/main.py

Run inside Blender's Script editor:
    Open this file, click Run Script.

Generation order:
  1. Clear scene
  2. Setup world / lighting / camera
  3. Build ring shell (all non-parking segments × 5 floors)
  4. Build floor interior layouts (commercial + residential cells)
  5. Build parking chunk (ring segments 0-4)
  6. Build RV garage (standalone structure)
  7. Build farm (greenhouse, beds, orchard, paths)
  8. Apply materials
  9. Save .blend + export .glb
"""

import sys
import os

# ── Path bootstrap ─────────────────────────────────────────────────────────────
# When run as  blender --python main.py  the CWD may not be the script dir.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

# ── Imports ───────────────────────────────────────────────────────────────────
import bpy           # noqa — available inside Blender only

import config as C
from utils.scene        import setup_scene
from geometry.ring_building import build_ring
from geometry.floor_layout  import build_floor_layouts
from geometry.parking_chunk import build_parking_chunk
from geometry.rv_garage     import build_rv_garage
from geometry.farm          import build_farm
from materials.assign       import apply_all_materials
from export.exporter        import save_blend, export_glb


def main():
    print("=" * 60)
    print("  DarianVille — City Model Generator")
    print("=" * 60)

    # 1 — Scene init
    print("\n[1/9] Setting up scene...")
    setup_scene()

    # 2 — Ring shell
    print("\n[2/9] Building ring structure...")
    build_ring()

    # 3 — Floor layouts
    print("\n[3/9] Adding floor interior layouts...")
    build_floor_layouts()

    # 4 — Parking chunk
    print("\n[4/9] Building ring parking garage chunk...")
    build_parking_chunk()

    # 5 — RV garage
    print("\n[5/9] Building RV parking garage...")
    build_rv_garage()

    # 6 — Farm
    print("\n[6/9] Building central farm...")
    build_farm()

    # 7 — Materials
    print("\n[7/9] Applying materials...")
    apply_all_materials()

    # 8 — Save .blend
    print("\n[8/9] Saving .blend file...")
    save_blend()

    # 9 — Export GLB
    print("\n[9/9] Exporting .glb...")
    export_glb()

    print("\n" + "=" * 60)
    print(f"  Done! Files written to:")
    print(f"    {C.BLEND_FILE}")
    print(f"    {C.EXPORT_FILE}")
    print("=" * 60)


if __name__ == "__main__":
    main()
