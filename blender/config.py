"""
config.py — DarianVille City Model Configuration
All tunable parameters in one place. Edit here, re-run main.py.
"""

import os

# ─── Output ───────────────────────────────────────────────────────────────────
OUTPUT_DIR   = os.path.join(os.path.dirname(__file__))
BLEND_FILE   = os.path.join(OUTPUT_DIR, "darianville.blend")
EXPORT_FILE  = os.path.join(OUTPUT_DIR, "darianville.glb")

# ─── Ring Geometry ────────────────────────────────────────────────────────────
RING_OUTER_RADIUS   = 80.0   # meters — outer wall of ring building
RING_INNER_RADIUS   = 55.0   # meters — inner wall / farm boundary
RING_SEGMENTS       = 32     # number of angular segments around the ring
RING_WALL_THICKNESS = RING_OUTER_RADIUS - RING_INNER_RADIUS  # 25m

# ─── Parking Chunk (within ring) ─────────────────────────────────────────────
# A contiguous arc of segments replaced by a standard parking garage
PARKING_CHUNK_START = 0      # first segment index (inclusive)
PARKING_CHUNK_END   = 4      # last segment index (inclusive) — ~56° arc

# ─── Floor Heights ────────────────────────────────────────────────────────────
FLOOR_HEIGHT_COMMERCIAL  = 5.0    # meters — ground floor shops/offices
FLOOR_HEIGHT_RESIDENTIAL = 3.2    # meters — upper residential floors
NUM_STORIES              = 5      # total floors (1 commercial + 4 residential)

# Total ring building height
RING_TOTAL_HEIGHT = FLOOR_HEIGHT_COMMERCIAL + (NUM_STORIES - 1) * FLOOR_HEIGHT_RESIDENTIAL

# Z positions of each floor slab bottom
FLOOR_Z = [0.0]
for i in range(1, NUM_STORIES + 1):
    if i == 1:
        FLOOR_Z.append(FLOOR_HEIGHT_COMMERCIAL)
    else:
        FLOOR_Z.append(FLOOR_Z[-1] + FLOOR_HEIGHT_RESIDENTIAL)

# ─── RV Parking Garage ────────────────────────────────────────────────────────
RV_GARAGE_POSITION  = (RING_OUTER_RADIUS + 25.0, 0.0, 0.0)  # outside ring
RV_GARAGE_WIDTH     = 40.0   # meters (along X)
RV_GARAGE_DEPTH     = 60.0   # meters (along Y)
RV_GARAGE_FLOORS    = 2
RV_FLOOR_HEIGHT     = 4.8    # meters — tall enough for RVs (~14 ft)
RV_LANE_WIDTH       = 7.5    # meters — wide drive lanes
RV_STALL_DEPTH      = 12.0   # meters — deep stalls for RVs
RV_STALL_WIDTH      = 4.5    # meters

# ─── Farm Layout ─────────────────────────────────────────────────────────────
FARM_RADIUS          = RING_INNER_RADIUS - 2.0  # small buffer from inner wall
GREENHOUSE_RADIUS    = 10.0   # central dome radius
RAISED_BED_WIDTH     = 1.2    # meters
RAISED_BED_LENGTH    = 4.0    # meters
RAISED_BED_HEIGHT    = 0.4    # meters
RAISED_BED_SPACING   = 1.0    # gap between beds
ORCHARD_INNER_RADIUS = FARM_RADIUS - 8.0
ORCHARD_OUTER_RADIUS = FARM_RADIUS - 1.0
NUM_ORCHARD_TREES    = 24

# ─── Materials ────────────────────────────────────────────────────────────────
MAT_CONCRETE    = "mat_concrete"
MAT_GLASS       = "mat_glass"
MAT_BRICK       = "mat_brick"
MAT_ASPHALT     = "mat_asphalt"
MAT_METAL       = "mat_metal"
MAT_SOIL        = "mat_soil"
MAT_GREENERY    = "mat_greenery"
MAT_GREENHOUSE  = "mat_greenhouse_glass"
MAT_WOOD        = "mat_wood"

# ─── Scene ────────────────────────────────────────────────────────────────────
SUN_ENERGY      = 3.0
SUN_ANGLE_DEG   = 45.0       # degrees from zenith
CAMERA_DIST     = 250.0      # distance from origin for overview shot
CAMERA_HEIGHT   = 120.0
RENDER_ENGINE   = "CYCLES"   # "CYCLES" or "BLENDER_EEVEE_NEXT"
RENDER_SAMPLES  = 64
