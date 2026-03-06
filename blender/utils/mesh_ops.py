"""
utils/mesh_ops.py — Reusable bmesh / modifier helpers.
"""

import bpy
import bmesh
import math
from mathutils import Vector


def new_object(name, mesh_data, collection=None):
    """Create a Blender object from mesh data and link to the scene."""
    obj = bpy.data.objects.new(name, mesh_data)
    col = collection or bpy.context.scene.collection
    col.objects.link(obj)
    return obj


def apply_modifier(obj, mod_type, **kwargs):
    """Add and apply a modifier to obj. Returns the modifier before apply."""
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(name=mod_type, type=mod_type)
    for k, v in kwargs.items():
        setattr(mod, k, v)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return mod


def extrude_face_up(bm, face, height):
    """Extrude a bmesh face upward by `height` meters. Returns new top face."""
    result = bmesh.ops.extrude_face_region(bm, geom=[face])
    new_geom = result['geom']
    top_verts = [g for g in new_geom if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Vector((0, 0, height)), verts=top_verts)
    top_faces = [g for g in new_geom if isinstance(g, bmesh.types.BMFace)]
    return top_faces[0] if top_faces else None


def arc_verts_2d(radius, angle_start, angle_end, segments):
    """
    Return a list of 2D (x, y) points along an arc from angle_start to angle_end,
    using `segments` divisions.
    """
    pts = []
    for i in range(segments + 1):
        t = i / segments
        a = angle_start + t * (angle_end - angle_start)
        pts.append((radius * math.cos(a), radius * math.sin(a)))
    return pts


def make_ring_segment_mesh(
    inner_r, outer_r,
    angle_start, angle_end,
    z_bottom, z_top,
    arc_subdivisions=4,
):
    """
    Build a single hollow arc-segment prism (one story of one ring chunk).

    Returns a new bpy.data.Mesh.
    """
    bm = bmesh.new()

    inner_pts = arc_verts_2d(inner_r, angle_start, angle_end, arc_subdivisions)
    outer_pts = arc_verts_2d(outer_r, angle_start, angle_end, arc_subdivisions)

    # Bottom face vertices
    bottom_verts = []
    for x, y in outer_pts:
        bottom_verts.append(bm.verts.new(Vector((x, y, z_bottom))))
    for x, y in reversed(inner_pts):
        bottom_verts.append(bm.verts.new(Vector((x, y, z_bottom))))

    bm.faces.new(bottom_verts)

    # Extrude upward
    bm.faces.ensure_lookup_table()
    extrude_face_up(bm, bm.faces[-1], z_top - z_bottom)

    bm.normal_update()
    mesh = bpy.data.meshes.new("RingSegmentMesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def add_box(name, location, dimensions, collection=None):
    """
    Add a simple box primitive at `location` with given `dimensions` (x,y,z).
    Returns the created object.
    """
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(scale=True)
    if collection:
        for col in obj.users_collection:
            col.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def add_cylinder(name, location, radius, depth, vertices=32, collection=None):
    """Add a cylinder primitive. Returns the created object."""
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    if collection:
        for col in obj.users_collection:
            col.objects.unlink(obj)
        collection.objects.link(obj)
    return obj


def assign_material(obj, mat):
    """Assign a single material to an object (replaces all existing slots)."""
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def get_or_create_collection(name, parent=None):
    """Get or create a collection by name, optionally under parent."""
    existing = bpy.data.collections.get(name)
    if existing:
        return existing
    col = bpy.data.collections.new(name)
    parent = parent or bpy.context.scene.collection
    parent.children.link(col)
    return col
