"""
geometry/parking_chunk.py — Convert ring segments 0-4 into a parking garage.

Design:
  - Same outer envelope as the ring
  - Each floor: asphalt-coloured parking stalls + drive aisle
  - Switchback ramp connecting each level on the short end of the arc
  - Open outer railing (metal bars) instead of solid wall
  - 5 levels total (matching the rest of the ring height)
"""

import bpy
import bmesh
import math
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C
from utils.mesh_ops import (
    arc_verts_2d, get_or_create_collection, new_object, add_box
)
from mathutils import Vector


TWO_PI = 2 * math.pi

STALL_WIDTH  = 2.7    # meters — standard car stall
STALL_DEPTH  = 5.5    # meters
AISLE_WIDTH  = 6.5    # meters — two-way drive aisle
RAILING_H    = 1.1    # height of guard rail
RAILING_T    = 0.1    # thickness


def _parking_shell(collection, seg_idx, floor_idx, z_bottom, floor_height, arc_subdivs=6):
    """Build the outer concrete shell for one parking floor segment."""
    step    = TWO_PI / C.RING_SEGMENTS
    a_start = seg_idx * step
    a_end   = (seg_idx + 1) * step

    bm = bmesh.new()
    outer = arc_verts_2d(C.RING_OUTER_RADIUS, a_start, a_end, arc_subdivs)
    inner = arc_verts_2d(C.RING_INNER_RADIUS, a_start, a_end, arc_subdivs)

    verts = []
    for x, y in outer:
        verts.append(bm.verts.new(Vector((x, y, z_bottom))))
    for x, y in reversed(inner):
        verts.append(bm.verts.new(Vector((x, y, z_bottom))))
    face = bm.faces.new(verts)

    result   = bmesh.ops.extrude_face_region(bm, geom=[face])
    new_verts = [g for g in result['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, 0, floor_height)), verts=new_verts)
    bm.normal_update()

    mesh = bpy.data.meshes.new(f"ring_parking_shell_seg{seg_idx:02d}_fl{floor_idx}")
    bm.to_mesh(mesh)
    bm.free()
    return new_object(mesh.name, mesh, collection)


def _parking_stalls(collection, seg_idx, floor_idx, z_bottom):
    """Add parking stall floor markings (thin boxes) in this segment."""
    step     = TWO_PI / C.RING_SEGMENTS
    mid_a    = (seg_idx + 0.5) * step
    mid_r    = (C.RING_INNER_RADIUS + C.RING_OUTER_RADIUS) / 2
    mid_x    = mid_r * math.cos(mid_a)
    mid_y    = mid_r * math.sin(mid_a)

    arc_len  = 2 * math.pi * mid_r / C.RING_SEGMENTS
    n_stalls = max(1, int(arc_len / STALL_WIDTH))
    depth    = C.RING_OUTER_RADIUS - C.RING_INNER_RADIUS - AISLE_WIDTH

    for i in range(n_stalls):
        # offset each stall along the arc
        offset_angle = mid_a + (i - n_stalls / 2 + 0.5) * (STALL_WIDTH / mid_r)
        sx = mid_r * math.cos(offset_angle)
        sy = mid_r * math.sin(offset_angle)

        stall = add_box(
            name       = f"parking_stall_seg{seg_idx:02d}_fl{floor_idx}_s{i}",
            location   = (sx, sy, z_bottom + 0.02),
            dimensions = (STALL_DEPTH, STALL_WIDTH - 0.1, 0.04),
            collection = collection,
        )
        stall.rotation_euler[2] = offset_angle


def _outer_railing(collection, seg_idx, floor_idx, z_top, arc_subdivs=6):
    """Add a metal railing strip along the outer edge (open parking façade)."""
    step    = TWO_PI / C.RING_SEGMENTS
    a_start = seg_idx * step
    a_end   = (seg_idx + 1) * step

    bm = bmesh.new()
    o_outer = arc_verts_2d(C.RING_OUTER_RADIUS,               a_start, a_end, arc_subdivs)
    o_inner = arc_verts_2d(C.RING_OUTER_RADIUS - RAILING_T,   a_start, a_end, arc_subdivs)

    verts = []
    for x, y in o_outer:
        verts.append(bm.verts.new(Vector((x, y, z_top))))
    for x, y in reversed(o_inner):
        verts.append(bm.verts.new(Vector((x, y, z_top))))
    face = bm.faces.new(verts)
    result    = bmesh.ops.extrude_face_region(bm, geom=[face])
    new_verts = [g for g in result['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, 0, RAILING_H)), verts=new_verts)
    bm.normal_update()

    mesh = bpy.data.meshes.new(f"parking_railing_seg{seg_idx:02d}_fl{floor_idx}")
    bm.to_mesh(mesh)
    bm.free()
    return new_object(mesh.name, mesh, collection)


def _switchback_ramp(collection, floor_idx, z_bottom, floor_height):
    """
    Add a simple switchback ramp at one end of the parking arc.
    Two ramp planes angled to rise from z_bottom to z_bottom+floor_height.
    """
    # Ramp sits at the low-angle end of the parking arc
    step    = TWO_PI / C.RING_SEGMENTS
    a_end   = (C.PARKING_CHUNK_END + 1) * step
    ramp_r  = (C.RING_INNER_RADIUS + C.RING_OUTER_RADIUS) / 2
    rx      = ramp_r * math.cos(a_end)
    ry      = ramp_r * math.sin(a_end)

    ramp_len   = 10.0
    ramp_w     = AISLE_WIDTH
    rise_angle = math.atan2(floor_height, ramp_len)

    ramp = add_box(
        name       = f"parking_ramp_fl{floor_idx}",
        location   = (rx, ry, z_bottom + floor_height / 2),
        dimensions = (ramp_len, ramp_w, 0.25),
        collection = collection,
    )
    ramp.rotation_euler = (rise_angle, 0, a_end)


def build_parking_chunk():
    """Build all 5 floors of the standard parking garage ring chunk."""
    col      = get_or_create_collection("ParkingChunk")
    seg_list = list(range(C.PARKING_CHUNK_START, C.PARKING_CHUNK_END + 1))

    for floor_idx in range(C.NUM_STORIES):
        if floor_idx == 0:
            z_bottom     = C.FLOOR_Z[0]
            floor_height = C.FLOOR_HEIGHT_COMMERCIAL
        else:
            z_bottom     = C.FLOOR_Z[floor_idx]
            floor_height = C.FLOOR_HEIGHT_RESIDENTIAL

        z_top = z_bottom + floor_height

        for seg_idx in seg_list:
            _parking_shell(col, seg_idx, floor_idx, z_bottom, floor_height)
            _parking_stalls(col, seg_idx, floor_idx, z_bottom)
            _outer_railing(col, seg_idx, floor_idx, z_top)

        _switchback_ramp(col, floor_idx, z_bottom, floor_height)

    print(f"[parking_chunk] Built {len(seg_list)} segments × {C.NUM_STORIES} floors.")
