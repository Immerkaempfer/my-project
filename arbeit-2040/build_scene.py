"""
Arbeit 4.0 - Zukunftsszene 2040: "Human in the Loop"
====================================================

Baut die komplette 3D-Szene prozedural in Blender (bpy) auf und rendert sie
fotorealistisch mit Cycles.

    python build_scene.py --res 1920 1080 --samples 256 --out render.png --blend szene.blend

Benoetigt: Blender 5.x als Python-Modul (pip install bpy) oder
           blender -b -P build_scene.py -- [optionen]
Vorher einmal:  python make_textures.py
"""
import argparse
import math
import os
import random
import sys

import bpy  # noqa: I001  (bpy muss vor bmesh importiert werden)
import bmesh
from mathutils import Euler, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
rng = random.Random(2040)

# ----------------------------------------------------------------------------
# Optionen
# ----------------------------------------------------------------------------
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--res", nargs=2, type=int, default=[1920, 1080])
ap.add_argument("--samples", type=int, default=256)
ap.add_argument("--out", default=os.path.join(HERE, "render.png"))
ap.add_argument("--blend", default="")
ap.add_argument("--norender", action="store_true")
ap.add_argument("--cam", default="main")
ap.add_argument("--novolume", action="store_true")
ap.add_argument("--nohair", action="store_true")
ap.add_argument("--nocomp", action="store_true")
ap.add_argument("--border", nargs=4, type=float, default=None)  # xmin xmax ymin ymax (0..1)
A = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Arbeit 2040"


def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c


C_ARCH = new_coll("Architektur")
C_DESKS = new_coll("Arbeitsplaetze")
C_AI = new_coll("KI")
C_HUMAN = new_coll("Mensch")
C_LIGHT = new_coll("Licht")
# Vorlagen fuer Instanzen (nicht direkt in der Szene)
PROTO_DESK = bpy.data.collections.new("Vorlage_Schreibtisch")
PROTO_CHAIR = bpy.data.collections.new("Vorlage_Stuhl")
PROTO_LUM = bpy.data.collections.new("Vorlage_Leuchte")

# ----------------------------------------------------------------------------
# Materialien
# ----------------------------------------------------------------------------


def _bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def mat(name, color, rough=0.5, metal=0.0, **inp):
    m = bpy.data.materials.new(name)
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in inp.items():
        b.inputs[k.replace("_", " ")].default_value = v
    m.diffuse_color = (*color, 1)
    return m


def mat_emit(name, color, strength):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    return m


def noise(N, scale, detail=6, rough=0.55, dims="3D"):
    n = N.new("ShaderNodeTexNoise")
    n.noise_dimensions = dims
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    return n


def ramp(N, a, ca, b, cb):
    r = N.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e[0].position, e[0].color = a, (*ca, 1)
    e[1].position, e[1].color = b, (*cb, 1)
    return r


def sk(coll, name):
    """Liefert den aktiven Socket mit diesem Namen (Mix-Nodes haben Duplikate)."""
    for so in coll:
        if so.name == name and so.enabled:
            return so
    return coll[name]


def maprange(N, fmin, fmax, tmin, tmax):
    m = N.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value = fmin
    m.inputs["From Max"].default_value = fmax
    m.inputs["To Min"].default_value = tmin
    m.inputs["To Max"].default_value = tmax
    return m


def mat_concrete(name, dark=(0.16, 0.16, 0.155), light=(0.30, 0.295, 0.28), rough=0.82,
                 bump=0.25, scale=1.0, coords="Object"):
    m = bpy.data.materials.new(name)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = _bsdf(m)
    tc = N.new("ShaderNodeTexCoord")
    n1 = noise(N, 0.35 * scale, 12, 0.62)
    n3 = noise(N, 4.0 * scale, 8, 0.6)
    L.new(tc.outputs[coords], n1.inputs["Vector"])
    L.new(tc.outputs[coords], n3.inputs["Vector"])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.3
    L.new(n1.outputs["Fac"], mix.inputs["A"])
    L.new(n3.outputs["Fac"], mix.inputs["B"])
    r = ramp(N, 0.32, dark, 0.68, light)
    L.new(mix.outputs["Result"], r.inputs["Fac"])
    L.new(r.outputs["Color"], b.inputs["Base Color"])
    n2 = noise(N, 60 * scale, 4, 0.5)
    L.new(tc.outputs[coords], n2.inputs["Vector"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.004
    L.new(n2.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    rr = maprange(N, 0.3, 0.7, rough - 0.08, rough + 0.08)
    L.new(n3.outputs["Fac"], rr.inputs["Value"])
    L.new(rr.outputs["Result"], b.inputs["Roughness"])
    m.diffuse_color = (*light, 1)
    return m


def mat_floor():
    """Polierter Sichtbeton mit Fugenraster und ungleichmaessigem Glanz."""
    m = bpy.data.materials.new("Boden_Beton_poliert")
    N, L = m.node_tree.nodes, m.node_tree.links
    b = _bsdf(m)
    tc = N.new("ShaderNodeTexCoord")
    br = N.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 4.0
    br.inputs["Row Height"].default_value = 4.0
    br.inputs["Mortar Size"].default_value = 0.006
    br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Color1"].default_value = (1, 1, 1, 1)
    br.inputs["Color2"].default_value = (1, 1, 1, 1)
    br.inputs["Mortar"].default_value = (0, 0, 0, 1)
    L.new(tc.outputs["Object"], br.inputs["Vector"])
    big = noise(N, 0.12, 10, 0.65)
    mid = noise(N, 1.3, 8, 0.6)
    L.new(tc.outputs["Object"], big.inputs["Vector"])
    L.new(tc.outputs["Object"], mid.inputs["Vector"])
    mx = N.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs["Factor"].default_value = 0.35
    L.new(big.outputs["Fac"], mx.inputs["A"])
    L.new(mid.outputs["Fac"], mx.inputs["B"])
    col = ramp(N, 0.3, (0.085, 0.088, 0.09), 0.72, (0.20, 0.20, 0.195))
    L.new(mx.outputs["Result"], col.inputs["Fac"])
    joint = N.new("ShaderNodeMix")
    joint.data_type = "RGBA"
    joint.blend_type = "MULTIPLY"
    sk(joint.inputs, "Factor").default_value = 0.75
    L.new(col.outputs["Color"], sk(joint.inputs, "A"))
    L.new(br.outputs["Color"], sk(joint.inputs, "B"))
    L.new(sk(joint.outputs, "Result"), b.inputs["Base Color"])
    # Glanz: wolkig zwischen 0.06 und 0.32, Fugen matt
    smudge = noise(N, 0.6, 6, 0.7)
    L.new(tc.outputs["Object"], smudge.inputs["Vector"])
    rr = maprange(N, 0.35, 0.68, 0.06, 0.34)
    L.new(smudge.outputs["Fac"], rr.inputs["Value"])
    inv = N.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    L.new(br.outputs["Fac"], inv.inputs[1])
    addm = N.new("ShaderNodeMath")
    addm.operation = "MULTIPLY_ADD"
    addm.inputs[1].default_value = 0.0
    L.new(rr.outputs["Result"], addm.inputs[0])
    # roughness = rr + (1-brick)*0.5
    jr = N.new("ShaderNodeMath")
    jr.operation = "MULTIPLY_ADD"
    L.new(inv.outputs[0], jr.inputs[0])
    jr.inputs[1].default_value = 0.5
    L.new(rr.outputs["Result"], jr.inputs[2])
    L.new(jr.outputs[0], b.inputs["Roughness"])
    bump_n = noise(N, 80, 3, 0.5)
    L.new(tc.outputs["Object"], bump_n.inputs["Vector"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.03
    L.new(bump_n.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_image(name, path, strength=2.0, rough=0.12):
    """Bildschirm: emittierendes Bild unter glaenzendem Glas."""
    m = bpy.data.materials.new(name)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = _bsdf(m)
    img = bpy.data.images.load(path)
    t = N.new("ShaderNodeTexImage")
    t.image = img
    b.inputs["Base Color"].default_value = (0.004, 0.005, 0.007, 1)
    b.inputs["Roughness"].default_value = rough
    L.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    return m


def mat_fabric(name, color, sheen=0.6, bump=0.25, wrinkle_scale=7.0):
    m = bpy.data.materials.new(name)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.88
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Sheen Roughness"].default_value = 0.45
    b.inputs["Sheen Tint"].default_value = (0.75, 0.8, 0.85, 1)
    tc = N.new("ShaderNodeTexCoord")
    w = noise(N, wrinkle_scale, 4, 0.5)
    w.inputs["Distortion"].default_value = 1.5
    L.new(tc.outputs["Object"], w.inputs["Vector"])
    fine = noise(N, 900, 2, 0.5)
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    add = N.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.04
    L.new(fine.outputs["Fac"], add.inputs[0])
    L.new(w.outputs["Fac"], add.inputs[2])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.02
    L.new(add.outputs[0], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    m.diffuse_color = (*color, 1)
    return m


M = {}
M["floor"] = mat_floor()
M["concrete"] = mat_concrete("Sichtbeton")
M["concrete_dark"] = mat_concrete("Sichtbeton_dunkel", (0.07, 0.07, 0.07), (0.14, 0.14, 0.135), scale=1.3)
M["steel"] = mat("Stahl_dunkel", (0.035, 0.037, 0.04), 0.38, 1.0)
M["window_frame"] = mat("Fensterrahmen", (0.02, 0.021, 0.023), 0.45, 0.6)
M["desk_top"] = mat("Tischplatte", (0.62, 0.62, 0.6), 0.32, 0.0, Coat_Weight=0.15)
M["desk_metal"] = mat("Tischgestell", (0.06, 0.062, 0.066), 0.35, 0.9)
M["felt"] = mat_fabric("Sichtschutz_Filz", (0.11, 0.125, 0.135), sheen=0.3, bump=0.15, wrinkle_scale=40)
M["plastic_black"] = mat("Kunststoff_schwarz", (0.012, 0.012, 0.013), 0.42)
M["screen_off"] = mat("Bildschirm_aus", (0.002, 0.002, 0.0025), 0.035, Specular_IOR_Level=0.6)
M["chrome"] = mat("Chrom", (0.75, 0.75, 0.75), 0.12, 1.0)
M["chair_fabric"] = mat_fabric("Stuhl_Stoff", (0.018, 0.019, 0.021), sheen=0.5, bump=0.1, wrinkle_scale=30)
M["led_amber"] = mat_emit("LED_Standby", (1.0, 0.42, 0.06), 40)
M["led_red"] = mat_emit("LED_rot", (1.0, 0.04, 0.02), 60)
M["lum_body"] = mat("Leuchte_Gehaeuse", (0.18, 0.185, 0.19), 0.35, 0.9)
M["lum_diff"] = mat("Leuchte_Diffusor_aus", (0.55, 0.56, 0.57), 0.6)
M["ai_shell"] = mat("KI_Gehaeuse", (0.16, 0.165, 0.175), 0.3, 1.0)
M["ai_light"] = mat_emit("KI_Licht", (0.62, 0.9, 1.0), 55)
M["ai_core"] = mat_emit("KI_Kern", (0.85, 0.96, 1.0), 90)
M["ai_band"] = mat_emit("KI_Lichtband", (0.6, 0.88, 1.0), 14)
M["ai_faint"] = mat_emit("KI_Linie_schwach", (0.55, 0.85, 1.0), 6)
M["floor_line"] = mat_emit("Bodenlinie_Licht", (0.45, 0.82, 1.0), 5)
M["mesh_back"] = None
M["dais"] = mat("Podest_Spiegel", (0.004, 0.0045, 0.005), 0.05, 0.0, Specular_IOR_Level=0.7)
M["mug"] = mat("Tasse_Keramik", (0.75, 0.74, 0.72), 0.22, Coat_Weight=0.3)
M["pot"] = mat("Topf", (0.12, 0.11, 0.1), 0.6)
M["leaf"] = mat("Blatt_welk", (0.12, 0.13, 0.035), 0.55, Subsurface_Weight=0.15)
M["leaf_dead"] = mat("Blatt_tot", (0.16, 0.09, 0.03), 0.6)
M["skin"] = mat("Haut", (0.42, 0.25, 0.17), 0.45, Subsurface_Weight=0.35, Subsurface_Scale=0.008)
M["hoodie"] = mat_fabric("Pullover", (0.028, 0.03, 0.034), sheen=0.7, bump=0.45, wrinkle_scale=9)
M["headset"] = mat("Neuroband", (0.025, 0.026, 0.028), 0.45, 0.0, Coat_Weight=0.3)
M["headset_led"] = mat_emit("Neuroband_LED", (0.3, 0.85, 1.0), 4)
M["screen_l"] = mat_image("Bildschirm_links", os.path.join(TEX, "screen_left.png"), 0.85)
M["screen_r"] = mat_image("Bildschirm_rechts", os.path.join(TEX, "screen_right.png"), 0.85)
M["exit"] = mat_image("Notausgang", os.path.join(TEX, "exit.png"), 6.0, 0.3)
M["sign_h"] = mat_image("Anzeige_Mitarbeiter", os.path.join(TEX, "sign_humans.png"), 4.0, 0.25)
M["sign_a"] = mat_image("Anzeige_Automatisierung", os.path.join(TEX, "sign_auto.png"), 4.0, 0.25)

# ----------------------------------------------------------------------------
# Geometrie-Helfer
# ----------------------------------------------------------------------------


def link(ob, coll):
    coll.objects.link(ob)
    return ob


def smooth(me):
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))


def add_bevel(ob, width, segs=3):
    md = ob.modifiers.new("Fase", "BEVEL")
    md.width = width
    md.segments = segs
    md.limit_method = "ANGLE"
    md.harden_normals = True
    smooth(ob.data)
    return md


def box(name, size, loc, material, coll, rot=(0, 0, 0), bevel=0.0, segs=3):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    link(ob, coll)
    if bevel:
        add_bevel(ob, bevel, segs)
    return ob


def cyl(name, r, h, loc, material, coll, rot=(0, 0, 0), segs=32, r2=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r, radius2=r if r2 is None else r2, depth=h)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    smooth(me)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    link(ob, coll)
    return ob


def sphere(name, r, loc, material, coll, scale=(1, 1, 1), segs=48, rings=32):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r, calc_uvs=True)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    smooth(me)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.scale = scale
    link(ob, coll)
    return ob


def plane(name, w, h, loc, material, coll, rot=(math.pi / 2, 0, 0)):
    """Ebene w x h, standardmaessig senkrecht stehend mit Normale -Y."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
    bmesh.ops.scale(bm, vec=(w, h, 1), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    link(ob, coll)
    return ob


def ring_mesh(name, R, profile, material_ids=None, segs=256):
    """Dreht ein 2D-Profil [(dr, dz), ...] (geschlossen) um die Z-Achse."""
    bm = bmesh.new()
    n = len(profile)
    rows = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rows.append([bm.verts.new(((R + dr) * ca, (R + dr) * sa, dz)) for dr, dz in profile])
    for i in range(segs):
        for j in range(n):
            f = bm.faces.new((rows[i][j], rows[(i + 1) % segs][j],
                              rows[(i + 1) % segs][(j + 1) % n], rows[i][(j + 1) % n]))
            if material_ids:
                f.material_index = material_ids[j]
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    smooth(me)
    return me


def rounded_rect_profile(w, d, rad, steps=6):
    """Abgerundetes Rechteck (w radial, d axial), gegen den Uhrzeigersinn."""
    pts = []
    corners = [(w / 2 - rad, d / 2 - rad, 0), (-w / 2 + rad, d / 2 - rad, 90),
               (-w / 2 + rad, -d / 2 + rad, 180), (w / 2 - rad, -d / 2 + rad, 270)]
    for cx, cy, a0 in corners:
        for s in range(steps + 1):
            a = math.radians(a0 + 90 * s / steps)
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


def circle_profile(r, steps=16):
    return [(r * math.cos(2 * math.pi * i / steps), r * math.sin(2 * math.pi * i / steps)) for i in range(steps)]


def ring_obj(name, R, profile, mat_, coll, loc, rot, segs=256):
    me = ring_mesh(name, R, profile, segs=segs)
    me.materials.append(mat_)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    link(ob, coll)
    return ob


def instance(name, proto, loc, rot_z=0.0, coll=C_DESKS):
    e = bpy.data.objects.new(name, None)
    e.instance_type = "COLLECTION"
    e.instance_collection = proto
    e.location = loc
    e.rotation_euler = (0, 0, rot_z)
    link(e, coll)
    return e


# ----------------------------------------------------------------------------
# Masse der Halle
# ----------------------------------------------------------------------------
HX = 19.5          # halbe Hallenbreite
Y0, Y1 = -16.0, 56.0
HZ = 13.5          # Deckenhoehe
COL_X = 9.9
COL_YS = [-8.0, 2.0, 12.0, 22.0, 32.0, 42.0]
RING_Y, RING_Z, RING_R = 45.0, 7.0, 5.3
WORKER = Vector((0.0, 4.0, 0.0))   # Mitte des letzten besetzten Tisches

# ----------------------------------------------------------------------------
# Architektur
# ----------------------------------------------------------------------------
floor = plane("Boden", 2 * HX, Y1 - Y0, (0, (Y0 + Y1) / 2, 0), M["floor"], C_ARCH, rot=(0, 0, 0))
ceil = box("Decke", (2 * HX + 1, Y1 - Y0 + 1, 0.6), (0, (Y0 + Y1) / 2, HZ + 0.3), M["concrete_dark"], C_ARCH)
box("Rueckwand", (2 * HX + 1, 0.6, HZ), (0, Y0 - 0.3, HZ / 2), M["concrete"], C_ARCH)

# Unterzuege (Deckenraster)
for y in COL_YS + [52.0]:
    box(f"Unterzug_Y{y:+.0f}", (2 * HX, 0.8, 1.3), (0, y, HZ - 0.65), M["concrete_dark"], C_ARCH)
for x in (-COL_X, COL_X):
    box(f"Unterzug_X{x:+.0f}", (0.8, Y1 - Y0, 1.0), (x, (Y0 + Y1) / 2, HZ - 0.5), M["concrete_dark"], C_ARCH)

# Stuetzen
for x in (-COL_X, COL_X):
    for y in COL_YS:
        box(f"Stuetze_{x:+.0f}_{y:+.0f}", (0.9, 0.9, HZ), (x, y, HZ / 2), M["concrete"], C_ARCH, bevel=0.015, segs=2)


def side_wall(sign):
    """Seitenwand mit hohen Fensterbaendern (Pfeiler + Sprossen)."""
    x = sign * (HX + 0.3)
    xin = sign * HX
    pier_w, pitch = 1.6, 5.0
    win_z0, win_z1 = 5.0, 11.2
    box(f"Bruestung_{sign}", (0.6, Y1 - Y0, win_z0), (x, (Y0 + Y1) / 2, win_z0 / 2), M["concrete"], C_ARCH)
    box(f"Sturz_{sign}", (0.6, Y1 - Y0, HZ - win_z1), (x, (Y0 + Y1) / 2, (HZ + win_z1) / 2), M["concrete"], C_ARCH)
    y = Y0
    k = 0
    while y < Y1:
        box(f"Pfeiler_{sign}_{k}", (0.6, pier_w, win_z1 - win_z0), (x, y + pier_w / 2, (win_z0 + win_z1) / 2),
            M["concrete"], C_ARCH)
        y0w, y1w = y + pier_w, min(y + pitch, Y1)
        if y1w - y0w > 0.3:
            cy, wy = (y0w + y1w) / 2, y1w - y0w
            # Kaempfer und Sprossen
            for z in [win_z0 + i * (win_z1 - win_z0) / 4 for i in range(1, 4)]:
                box(f"Kaempfer_{sign}_{k}_{z:.1f}", (0.12, wy, 0.1), (xin + sign * 0.15, cy, z), M["window_frame"], C_ARCH)
            box(f"Sprosse_{sign}_{k}", (0.12, 0.08, win_z1 - win_z0), (xin + sign * 0.15, cy, (win_z0 + win_z1) / 2),
                M["window_frame"], C_ARCH)
            for yy in (y0w + 0.04, y1w - 0.04):
                box(f"Rahmen_{sign}_{k}_{yy:.1f}", (0.14, 0.08, win_z1 - win_z0), (xin + sign * 0.15, yy, (win_z0 + win_z1) / 2),
                    M["window_frame"], C_ARCH)
        y += pitch
        k += 1


side_wall(-1)
side_wall(+1)

# ----------------------------------------------------------------------------
# Server-Wand (Stirnwand): tausende kleine Status-LEDs
# ----------------------------------------------------------------------------


def mat_server_wall():
    m = bpy.data.materials.new("Serverwand")
    N, L = m.node_tree.nodes, m.node_tree.links
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = (0.008, 0.009, 0.011, 1)
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Metallic"].default_value = 0.8
    tc = N.new("ShaderNodeTexCoord")
    # Objektkoordinaten: x = Breite, y = Hoehe (Ebene vor der Drehung)
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])
    vor = N.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "2D"
    vor.inputs["Scale"].default_value = 9.0
    vor.inputs["Randomness"].default_value = 0.0
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    sc = N.new("ShaderNodeSeparateColor")
    L.new(vor.outputs["Color"], sc.inputs[0])
    on = N.new("ShaderNodeMath")
    on.operation = "GREATER_THAN"
    on.inputs[1].default_value = 0.78
    L.new(sc.outputs[0], on.inputs[0])
    dot = N.new("ShaderNodeMath")
    dot.operation = "LESS_THAN"
    dot.inputs[1].default_value = 0.2
    L.new(vor.outputs["Distance"], dot.inputs[0])
    # Rack-Raster: dunkle Stege zwischen den Schraenken und Ebenen
    colm = N.new("ShaderNodeMath")
    colm.operation = "PINGPONG"
    colm.inputs[1].default_value = 0.4
    L.new(sep.outputs["X"], colm.inputs[0])
    colg = N.new("ShaderNodeMath")
    colg.operation = "GREATER_THAN"
    colg.inputs[1].default_value = 0.05
    L.new(colm.outputs[0], colg.inputs[0])
    rowm = N.new("ShaderNodeMath")
    rowm.operation = "PINGPONG"
    rowm.inputs[1].default_value = 1.1
    L.new(sep.outputs["Y"], rowm.inputs[0])
    rowg = N.new("ShaderNodeMath")
    rowg.operation = "GREATER_THAN"
    rowg.inputs[1].default_value = 0.1
    L.new(rowm.outputs[0], rowg.inputs[0])
    prod = N.new("ShaderNodeMath")
    prod.operation = "MULTIPLY"
    L.new(on.outputs[0], prod.inputs[0])
    L.new(dot.outputs[0], prod.inputs[1])
    prod2 = N.new("ShaderNodeMath")
    prod2.operation = "MULTIPLY"
    L.new(prod.outputs[0], prod2.inputs[0])
    L.new(colg.outputs[0], prod2.inputs[1])
    prod3 = N.new("ShaderNodeMath")
    prod3.operation = "MULTIPLY"
    L.new(prod2.outputs[0], prod3.inputs[0])
    L.new(rowg.outputs[0], prod3.inputs[1])
    # Farbe: meist kaltweiss/cyan, wenige bernsteinfarben
    amber = N.new("ShaderNodeMath")
    amber.operation = "GREATER_THAN"
    amber.inputs[1].default_value = 0.93
    L.new(sc.outputs[1], amber.inputs[0])
    cmix = N.new("ShaderNodeMix")
    cmix.data_type = "RGBA"
    sk(cmix.inputs, "A").default_value = (0.45, 0.85, 1.0, 1)
    sk(cmix.inputs, "B").default_value = (1.0, 0.5, 0.12, 1)
    L.new(amber.outputs[0], sk(cmix.inputs, "Factor"))
    L.new(sk(cmix.outputs, "Result"), b.inputs["Emission Color"])
    strength = N.new("ShaderNodeMath")
    strength.operation = "MULTIPLY"
    L.new(prod3.outputs[0], strength.inputs[0])
    strength.inputs[1].default_value = 9.0
    # Helligkeit variiert pro LED
    var = maprange(N, 0.0, 1.0, 0.25, 1.4)
    L.new(sc.outputs[2], var.inputs["Value"])
    s2 = N.new("ShaderNodeMath")
    s2.operation = "MULTIPLY"
    L.new(strength.outputs[0], s2.inputs[0])
    L.new(var.outputs["Result"], s2.inputs[1])
    L.new(s2.outputs[0], b.inputs["Emission Strength"])
    return m


M["server"] = mat_image("Serverwand", os.path.join(TEX, "server_wall.png"), 5.0, 0.4)
M["server"].node_tree.nodes["Image Texture"].image.colorspace_settings.name = "sRGB"
plane("Serverwand", 2 * HX, HZ, (0, Y1 - 0.05, HZ / 2), M["server"], C_ARCH)
box("Stirnwand", (2 * HX + 1, 0.4, HZ), (0, Y1 + 0.2, HZ / 2), M["concrete_dark"], C_ARCH)
# Wandanzeigen links/rechts des Rings
plane("Anzeige_Automatisierung", 5.2, 1.3, (-9.45, Y1 - 0.15, 10.6), M["sign_a"], C_ARCH)
plane("Anzeige_Mitarbeiter", 5.2, 1.3, (9.45, Y1 - 0.15, 10.6), M["sign_h"], C_ARCH)

# ----------------------------------------------------------------------------
# Vorlage: Schreibtisch (Mitte = Ursprung, Arbeitsseite -Y)
# ----------------------------------------------------------------------------
P = PROTO_DESK
box("Platte", (1.6, 0.8, 0.03), (0, 0, 0.735), M["desk_top"], P, bevel=0.008)
for sx in (-0.76, 0.76):
    for sy in (-0.33, 0.33):
        box("Bein", (0.05, 0.05, 0.72), (sx, sy, 0.36), M["desk_metal"], P, bevel=0.006, segs=2)
    box("Fussholm", (0.05, 0.74, 0.04), (sx, 0, 0.02), M["desk_metal"], P, bevel=0.006, segs=2)
    box("Zarge", (0.04, 0.70, 0.05), (sx, 0, 0.695), M["desk_metal"], P)
box("Sichtschutz", (1.6, 0.03, 0.42), (0, 0.415, 0.96), M["felt"], P, bevel=0.012)
box("Monitor", (0.62, 0.028, 0.37), (0, 0.17, 1.075), M["plastic_black"], P, bevel=0.005, segs=2)
plane("Monitor_Glas", 0.605, 0.355, (0, 0.1555, 1.077), M["screen_off"], P)
box("Monitor_Hals", (0.05, 0.02, 0.2), (0, 0.2, 0.86), M["desk_metal"], P, bevel=0.004, segs=2)
box("Monitor_Fuss", (0.22, 0.16, 0.012), (0, 0.19, 0.756), M["desk_metal"], P, bevel=0.004, segs=2)
box("Standby_LED", (0.008, 0.004, 0.004), (0.28, 0.154, 0.898), M["led_amber"], P)
box("Tastatur", (0.44, 0.14, 0.018), (0, -0.16, 0.759), M["plastic_black"], P, bevel=0.004, segs=2)
box("Maus", (0.06, 0.1, 0.03), (0.32, -0.15, 0.765), M["plastic_black"], P, bevel=0.012, segs=3)

# ----------------------------------------------------------------------------
# Vorlage: Buerostuhl (Sitzmitte = Ursprung, schaut nach +Y)
# ----------------------------------------------------------------------------


def mat_mesh_fabric():
    m = bpy.data.materials.new("Netzgewebe")
    N, L = m.node_tree.nodes, m.node_tree.links
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = (0.012, 0.012, 0.014, 1)
    b.inputs["Roughness"].default_value = 0.6
    tc = N.new("ShaderNodeTexCoord")
    ch = N.new("ShaderNodeTexChecker")
    ch.inputs["Scale"].default_value = 260
    ch.inputs["Color1"].default_value = (1, 1, 1, 1)
    ch.inputs["Color2"].default_value = (0.45, 0.45, 0.45, 1)
    L.new(tc.outputs["Object"], ch.inputs["Vector"])
    L.new(ch.outputs["Fac"], b.inputs["Alpha"])
    return m


M["mesh_back"] = mat_mesh_fabric()


def build_chair(coll, prefix=""):
    o = []
    o.append(box(prefix + "Sitz", (0.5, 0.48, 0.085), (0, 0.0, 0.48), M["chair_fabric"], coll, bevel=0.035, segs=4))
    o.append(box(prefix + "Sitzschale", (0.44, 0.42, 0.03), (0, 0.0, 0.43), M["plastic_black"], coll, bevel=0.01))
    tilt = (math.radians(10), 0, 0)
    o.append(box(prefix + "Lehne_Netz", (0.43, 0.006, 0.52), (0, -0.27, 0.87), M["mesh_back"], coll, rot=tilt))
    for (sx, sz, w, hgt) in ((0, 0.27, 0.47, 0.035), (0, -0.27, 0.47, 0.035), (-0.22, 0, 0.035, 0.56), (0.22, 0, 0.035, 0.56)):
        off = Vector((sx, 0, sz))
        off.rotate(Euler(tilt))
        o.append(box(prefix + "Lehne_Rahmen", (w, 0.03, hgt), Vector((0, -0.27, 0.87)) + off, M["plastic_black"], coll,
                     rot=tilt, bevel=0.012))
    o.append(box(prefix + "Lehnentraeger", (0.07, 0.035, 0.36), (0, -0.25, 0.58), M["plastic_black"], coll,
                 rot=(math.radians(8), 0, 0), bevel=0.01))
    o.append(box(prefix + "Traeger_unten", (0.07, 0.24, 0.035), (0, -0.14, 0.415), M["plastic_black"], coll, bevel=0.01))
    for sx in (-0.27, 0.27):
        o.append(box(prefix + "Armstuetze", (0.035, 0.05, 0.2), (sx, -0.04, 0.56), M["plastic_black"], coll, bevel=0.01))
        o.append(box(prefix + "Armauflage", (0.065, 0.25, 0.03), (sx, -0.01, 0.67), M["plastic_black"], coll, bevel=0.012))
        o.append(box(prefix + "Armtraeger", (0.035, 0.05, 0.03), (sx * 0.9, -0.04, 0.45), M["plastic_black"], coll))
    o.append(cyl(prefix + "Gasfeder", 0.026, 0.3, (0, 0, 0.27), M["chrome"], coll))
    o.append(cyl(prefix + "Federhuelle", 0.04, 0.13, (0, 0, 0.17), M["plastic_black"], coll))
    o.append(cyl(prefix + "Nabe", 0.055, 0.06, (0, 0, 0.1), M["plastic_black"], coll))
    for i in range(5):
        a = 2 * math.pi * i / 5 + math.pi / 2
        o.append(box(prefix + "Fussarm", (0.32, 0.045, 0.035), (0.17 * math.cos(a), 0.17 * math.sin(a), 0.095),
                     M["plastic_black"], coll, rot=(0, math.radians(6), a), bevel=0.01))
        o.append(sphere(prefix + "Rolle", 0.028, (0.33 * math.cos(a), 0.33 * math.sin(a), 0.03), M["plastic_black"],
                        coll, segs=16, rings=10))
    return o


build_chair(PROTO_CHAIR)

# ----------------------------------------------------------------------------
# Leere Arbeitsplatzreihen
# ----------------------------------------------------------------------------
desk_xs = [3.4, 5.0, 6.6, 8.2, 11.6, 13.2, 14.8, 16.4]
row_ys = [-10.0 + 3.0 * i for i in range(17)]          # -10 .. 38
for y in row_ys:
    for sx in (-1, 1):
        for x in desk_xs:
            X = sx * x
            instance(f"Tisch_{X:+.1f}_{y:+.1f}", PROTO_DESK, (X, y, 0))
            r = rng.random()
            dy, dx, rz = -0.62, 0.0, rng.uniform(-0.06, 0.06)
            if r < 0.18:      # Stuhl zurueckgeschoben / verdreht
                dy = rng.uniform(-0.95, -0.8)
                dx = rng.uniform(-0.15, 0.15)
                rz = rng.uniform(-0.55, 0.55)
            instance(f"Stuhl_{X:+.1f}_{y:+.1f}", PROTO_CHAIR, (X + dx, y + dy, 0), rz)

# ----------------------------------------------------------------------------
# Deckenleuchten (ausgeschaltet) mit Abhaengungen
# ----------------------------------------------------------------------------
LUM_Z = 4.3
box("Profil", (0.1, 4.2, 0.07), (0, 0, 0), M["lum_body"], PROTO_LUM, bevel=0.006, segs=2)
box("Diffusor", (0.08, 4.16, 0.01), (0, 0, -0.036), M["lum_diff"], PROTO_LUM)
for sy in (-1.8, 1.8):
    cyl("Seil", 0.0035, HZ - 1.3 - LUM_Z, (0, sy, (HZ - 1.3 - LUM_Z) / 2 + 0.035), M["steel"], PROTO_LUM, segs=6)
for lx in (5.8, 14.0):
    for sx in (-1, 1):
        for ly in [-8.5 + 5.0 * i for i in range(10)]:
            instance(f"Leuchte_{sx * lx:+.1f}_{ly:+.1f}", PROTO_LUM, (sx * lx, ly, LUM_Z), coll=C_ARCH)

# Notausgang-Schilder und Kameras an den Stuetzen
for x in (-COL_X, COL_X):
    for y in COL_YS:
        face = -1 if x < 0 else 1
        if y in (2.0, 22.0, 42.0):
            box(f"Notausgang_Gehaeuse_{x:+.0f}_{y:+.0f}", (0.42, 0.05, 0.21), (x, y - 0.48, 2.7), M["plastic_black"], C_ARCH)
            plane(f"Notausgang_{x:+.0f}_{y:+.0f}", 0.4, 0.2, (x, y - 0.506, 2.7), M["exit"], C_ARCH)
        cx = x - face * 0.47
        sphere(f"Kamera_{x:+.0f}_{y:+.0f}", 0.07, (cx, y - 0.3, 4.6), M["plastic_black"], C_ARCH,
               scale=(1, 1, 0.8), segs=24, rings=12)
        box(f"Kamera_Halter_{x:+.0f}_{y:+.0f}", (0.04, 0.04, 0.12), (cx, y - 0.3, 4.7), M["plastic_black"], C_ARCH)
        sphere(f"Kamera_LED_{x:+.0f}_{y:+.0f}", 0.008, (cx - face * 0.035, y - 0.36, 4.57), M["led_red"], C_ARCH,
               segs=8, rings=6)

# ----------------------------------------------------------------------------
# Die KI: schwebender Ring mit Kardanringen und leuchtendem Kern
# ----------------------------------------------------------------------------
AI_LOC = Vector((0, RING_Y, RING_Z))
UPRIGHT = Euler((math.pi / 2, 0, math.radians(14)))
ring_obj("KI_Ring", RING_R, rounded_rect_profile(0.8, 1.15, 0.16), M["ai_shell"], C_AI, AI_LOC, UPRIGHT)
# breites Lichtband auf der Innenseite
ring_obj("KI_Ring_Lichtband", RING_R - 0.405, [(-0.006, -0.3), (0.006, -0.3), (0.006, 0.3), (-0.006, 0.3)],
         M["ai_band"], C_AI, AI_LOC, UPRIGHT)
# feine Lichtfuge auf der Vorderseite
_front = Vector((0, -0.58, 0))
_front.rotate(Euler((0, 0, math.radians(14))))
ring_obj("KI_Ring_Linie_v", RING_R + 0.08, rounded_rect_profile(0.025, 0.03, 0.01, 2), M["ai_light"], C_AI,
         AI_LOC + _front, UPRIGHT)
for i, (R, rot) in enumerate([(3.7, (math.radians(90), math.radians(26), math.radians(34))),
                               (2.6, (math.radians(30), math.radians(-38), math.radians(12)))]):
    ring_obj(f"KI_Kardanring_{i}", R, rounded_rect_profile(0.16, 0.3, 0.05), M["ai_shell"], C_AI, AI_LOC, rot)
    ring_obj(f"KI_Kardanring_Licht_{i}", R - 0.085, circle_profile(0.012, 8), M["ai_faint"], C_AI, AI_LOC, rot)
sphere("KI_Kern", 0.62, AI_LOC, M["ai_core"], C_AI, segs=64, rings=32)
# Abhaengung des Rings an der Decke
for a in (55, 125):
    ar = math.radians(a)
    p = AI_LOC + Vector((math.cos(ar) * (RING_R + 0.1), 0, math.sin(ar) * (RING_R + 0.1)))
    h = HZ - 1.3 - p.z
    cyl(f"KI_Seil_{a}", 0.025, h, (p.x, p.y, p.z + h / 2), M["steel"], C_AI, segs=12)
# Kabelstraenge vom Ring zur Serverwand (am Boden)
for k, x in enumerate((-0.5, -0.2, 0.15, 0.45)):
    cyl(f"Kabel_{k}", 0.07, Y1 - RING_Y - 6.4, (x, (RING_Y + 6.4 + Y1) / 2, 0.07), M["plastic_black"], C_AI,
        rot=(math.pi / 2, 0, 0), segs=16)
# Spiegelndes Podest unter dem Ring
cyl("KI_Podest", 6.6, 0.12, (0, RING_Y, 0.06), M["dais"], C_AI, segs=128)
ring_obj("KI_Podest_Linie", 6.6, circle_profile(0.025, 8), M["ai_light"], C_AI, (0, RING_Y, 0.12), (0, 0, 0))

# Leitlinien im Boden: vom Arbeitsplatz zur KI
for sx in (-1, 1):
    L0, L1 = WORKER.y + 1.2, RING_Y - 6.7
    box(f"Bodenlinie_{sx}", (0.025, L1 - L0, 0.004), (sx * 1.2, (L0 + L1) / 2, 0.002), M["floor_line"], C_AI)

# ----------------------------------------------------------------------------
# Der letzte Arbeitsplatz
# ----------------------------------------------------------------------------
W = WORKER
box("Arbeitsplatz_Platte", (1.9, 0.85, 0.035), (W.x, W.y, 0.7325), M["desk_top"], C_HUMAN, bevel=0.008)
for sx in (-0.91, 0.91):
    for sy in (-0.35, 0.35):
        box("Arbeitsplatz_Bein", (0.05, 0.05, 0.715), (W.x + sx, W.y + sy, 0.3575), M["desk_metal"], C_HUMAN, bevel=0.006, segs=2)
    box("Arbeitsplatz_Fussholm", (0.05, 0.78, 0.04), (W.x + sx, W.y, 0.02), M["desk_metal"], C_HUMAN, bevel=0.006, segs=2)
for side, mt in ((-1, M["screen_l"]), (1, M["screen_r"])):
    ang = -side * math.radians(16)
    c = Vector((W.x + side * 0.355, W.y + 0.14, 1.07))
    rz = Euler((0, 0, ang))
    box("Monitor_aktiv", (0.64, 0.03, 0.39), c, M["plastic_black"], C_HUMAN, rot=rz, bevel=0.005, segs=2)
    off = Vector((0, -0.0162, 0))
    off.rotate(rz)
    plane("Monitor_aktiv_Bild", 0.625, 0.375, c + off, mt, C_HUMAN, rot=(math.pi / 2, 0, ang))
    nk = c + Vector((0, 0.04, 0))
    nk.rotate(Euler((0, 0, 0)))
    box("Monitor_aktiv_Hals", (0.05, 0.02, 0.2), (c.x, c.y + 0.04, 0.85), M["desk_metal"], C_HUMAN, rot=rz)
    box("Monitor_aktiv_Fuss", (0.22, 0.16, 0.012), (c.x, c.y + 0.03, 0.756), M["desk_metal"], C_HUMAN, rot=rz, bevel=0.004)
box("Tastatur_aktiv", (0.44, 0.14, 0.018), (W.x, W.y - 0.17, 0.759), M["plastic_black"], C_HUMAN, bevel=0.004, segs=2)
box("Maus_aktiv", (0.06, 0.1, 0.03), (W.x + 0.33, W.y - 0.16, 0.765), M["plastic_black"], C_HUMAN, bevel=0.012)
# Kaffeetasse
cyl("Tasse", 0.042, 0.095, (W.x - 0.62, W.y - 0.12, 0.75 + 0.0475), M["mug"], C_HUMAN, segs=40)
cyl("Tasse_Inhalt", 0.037, 0.002, (W.x - 0.62, W.y - 0.12, 0.83), M["plastic_black"], C_HUMAN, segs=40)
ring_obj("Tasse_Henkel", 0.028, circle_profile(0.007, 10), M["mug"], C_HUMAN,
         (W.x - 0.62 - 0.048, W.y - 0.12, 0.8), (math.pi / 2, 0, 0), segs=32)
# Zimmerpflanze - das einzige Lebendige, halb vertrocknet
pot = cyl("Topf", 0.075, 0.13, (W.x + 0.72, W.y + 0.12, 0.75 + 0.065), M["pot"], C_HUMAN, segs=40, r2=0.062)
for i in range(22):
    a = rng.uniform(0, 2 * math.pi)
    tilt = rng.uniform(0.15, 0.95)
    ln = rng.uniform(0.09, 0.2)
    dead = rng.random() < 0.45
    leaf = sphere("Blatt", 1.0, (0, 0, 0), M["leaf_dead"] if dead else M["leaf"], C_HUMAN,
                  scale=(0.012, ln / 2, 0.004), segs=12, rings=8)
    q = Euler((tilt if not dead else tilt + 0.6, 0, a)).to_quaternion()
    leaf.rotation_mode = "QUATERNION"
    leaf.rotation_quaternion = q @ Euler((-math.pi / 2 + 0.3, 0, 0)).to_quaternion()
    tip = Vector((0, 0, ln / 2))
    tip.rotate(q)
    leaf.location = Vector((W.x + 0.72, W.y + 0.12, 0.88)) + tip

# Stuhl des Menschen
chair_objs = build_chair(C_HUMAN, "Arbeitsplatz_")
for o in chair_objs:
    o.location += Vector((W.x, W.y - 0.66, 0))

# ----------------------------------------------------------------------------
# Der Mensch (von hinten): Koerper als Metaball-Skulptur, Kopf + Haar
# ----------------------------------------------------------------------------
PB = Vector((W.x, W.y - 0.62, 0))   # Personenbasis = Sitzmitte am Boden


def mb_ellipsoid(mb, co, surf, stiff=2.0, rot=None):
    e = mb.elements.new(type="ELLIPSOID")
    e.co = co
    e.radius = 2.0
    e.size_x, e.size_y, e.size_z = surf
    e.stiffness = stiff
    if rot:
        e.rotation = rot
    return e


def mb_capsule(mb, a, b, r, stiff=2.0):
    a, b = Vector(a), Vector(b)
    d = b - a
    e = mb.elements.new(type="CAPSULE")
    e.co = (a + b) / 2
    e.radius = 2.0 * r
    e.size_x = d.length / 2
    e.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized())
    e.stiffness = stiff
    return e


mball = bpy.data.metaballs.new("Koerper")
mball.resolution = 0.02
mball.render_resolution = 0.006
mball.threshold = 0.6
# Becken, Bauch, Brustkorb (leicht nach vorn geneigt)
mb_ellipsoid(mball, (0, 0.0, 0.62), (0.165, 0.115, 0.1))
mb_ellipsoid(mball, (0, 0.03, 0.79), (0.15, 0.105, 0.12))
mb_ellipsoid(mball, (0, 0.06, 0.95), (0.165, 0.11, 0.12))
# Schulterguertel und Kapuzenwulst
mb_capsule(mball, (-0.16, 0.07, 1.05), (0.16, 0.07, 1.05), 0.064)
mb_ellipsoid(mball, (0, 0.075, 1.095), (0.12, 0.055, 0.04), stiff=1.8)           # Trapez
mb_ellipsoid(mball, (0, 0.0, 1.12), (0.09, 0.045, 0.04), stiff=1.6)              # Kapuzenwulst
mb_capsule(mball, (0, 0.085, 1.08), (0, 0.11, 1.2), 0.052, stiff=2.2)            # Nacken (Kragen)
# Arme: Oberarm haengend, Unterarm auf der Tischkante
for s in (-1, 1):
    mb_capsule(mball, (s * 0.205, 0.07, 1.03), (s * 0.25, 0.17, 0.82), 0.056)
    mb_capsule(mball, (s * 0.25, 0.17, 0.82), (s * 0.15, 0.46, 0.79), 0.045)
body = bpy.data.objects.new("Mensch_Koerper", mball)
body.location = PB
mball.materials.append(M["hoodie"])
link(body, C_HUMAN)

# Haende (nur angedeutet, liegen auf der Tastatur)
for s in (-1, 1):
    sphere("Hand", 1.0, PB + Vector((s * 0.13, 0.53, 0.785)), M["skin"], C_HUMAN, scale=(0.042, 0.06, 0.02),
           segs=24, rings=12)

# Kopf
HEAD_C = PB + Vector((0, 0.125, 1.315))
head = sphere("Mensch_Kopf", 1.0, HEAD_C, M["skin"], C_HUMAN, scale=(0.079, 0.1, 0.115), segs=64, rings=48)
head.rotation_euler = (math.radians(-9), 0, 0)   # Blick leicht nach unten auf die Bildschirme
# Hinterkopf etwas voller formen
for v in head.data.vertices:
    if v.co.y < 0:
        v.co.y *= 1.0 + 0.08 * max(0.0, 1 - abs(v.co.z) * 1.3)
    if v.co.z < -0.55 and v.co.y > -0.2:   # Kiefer/Kinn schmaler
        v.co.x *= 0.85
neck = cyl("Mensch_Hals", 0.047, 0.13, PB + Vector((0, 0.115, 1.2)), M["skin"], C_HUMAN,
           rot=(math.radians(-12), 0, 0), segs=32)
for s in (-1, 1):
    ear = sphere("Ohr", 1.0, HEAD_C + Vector((s * 0.077, -0.004, -0.015)), M["skin"], C_HUMAN,
                 scale=(0.011, 0.026, 0.033), segs=24, rings=12)
    ear.rotation_euler = (0, 0, s * math.radians(18))

# Haar: kurze Partikelhaare auf dem Schaedel
hair_mat = bpy.data.materials.new("Haar")
hn = hair_mat.node_tree.nodes
hn.clear()
hb = hn.new("ShaderNodeBsdfHairPrincipled")
try:
    hb.parametrization = "MELANIN"
except Exception:
    pass
hb.inputs["Melanin"].default_value = 0.88
hb.inputs["Roughness"].default_value = 0.35
hout = hn.new("ShaderNodeOutputMaterial")
hair_mat.node_tree.links.new(hb.outputs[0], hout.inputs["Surface"])
head.data.materials.append(hair_mat)
# Kopfhaut unter dem Haar dunkler
scalp_mat = mat("Kopfhaut", (0.02, 0.014, 0.01), 0.5)
head.data.materials.append(scalp_mat)
vg = head.vertex_groups.new(name="Haar")
for v in head.data.vertices:
    n = v.co.normalized()
    back = -n.y
    # Haaransatz: oben und hinten, ueber den Ohren, Nacken ausgespart
    w = 1.0 if (n.z > 0.05 - 0.45 * max(0.0, back)) and (n.z > -0.42) else 0.0
    if n.y > 0.55 and n.z < 0.45:   # Stirn/Gesicht frei
        w = 0.0
    if w:
        vg.add([v.index], 1.0, "REPLACE")
for p in head.data.polygons:
    if all(head.vertex_groups[0].index in [g.group for g in head.data.vertices[i].groups] for i in p.vertices):
        p.material_index = 2

# Haarkappe: Haarvolumen als Schale ueber dem Schaedel + feiner Flaum aus Partikelhaaren
hair_surf = bpy.data.materials.new("Haar_Oberflaeche")
hs_n, hs_l = hair_surf.node_tree.nodes, hair_surf.node_tree.links
hsb = _bsdf(hair_surf)
hsb.inputs["Base Color"].default_value = (0.012, 0.008, 0.006, 1)
hsb.inputs["Roughness"].default_value = 0.38
hsb.inputs["Sheen Weight"].default_value = 0.15
hsb.inputs["Sheen Tint"].default_value = (0.4, 0.35, 0.32, 1)
hs_tc = hs_n.new("ShaderNodeTexCoord")
hs_map = hs_n.new("ShaderNodeMapping")
hs_map.inputs["Scale"].default_value = (140, 140, 12)
hs_l.new(hs_tc.outputs["Object"], hs_map.inputs["Vector"])
hs_nz = noise(hs_n, 1.0, 4, 0.6)
hs_l.new(hs_map.outputs["Vector"], hs_nz.inputs["Vector"])
hs_bp = hs_n.new("ShaderNodeBump")
hs_bp.inputs["Strength"].default_value = 0.6
hs_l.new(hs_nz.outputs["Fac"], hs_bp.inputs["Height"])
hs_l.new(hs_bp.outputs["Normal"], hsb.inputs["Normal"])

cap_bm = bmesh.new()
cap_bm.from_mesh(head.data)
dl = cap_bm.verts.layers.deform.verify()
gi = vg.index
kill = [f for f in cap_bm.faces if not all(gi in v[dl] for v in f.verts)]
bmesh.ops.delete(cap_bm, geom=kill, context="FACES")
for v in cap_bm.verts:
    v.co += v.normal * 0.055
cap_me = bpy.data.meshes.new("Haarkappe")
cap_bm.to_mesh(cap_me)
cap_bm.free()
cap_me.materials.clear()
cap_me.materials.append(hair_surf)
cap_me.materials.append(hair_mat)
smooth(cap_me)
cap = bpy.data.objects.new("Mensch_Haarkappe", cap_me)
cap.location, cap.rotation_euler, cap.scale = head.location, head.rotation_euler, head.scale
link(cap, C_HUMAN)
sol = cap.modifiers.new("Dicke", "SOLIDIFY")
sol.thickness = 0.05
sol.offset = -1

if not A.nohair:
    psm = cap.modifiers.new("Flaum", "PARTICLE_SYSTEM")
    cap.modifiers.move(len(cap.modifiers) - 1, 0)
    ps = psm.particle_system
    st = ps.settings
    st.type = "HAIR"
    st.count = 6000
    st.hair_length = 0.009
    st.emit_from = "FACE"
    st.material_slot = "Haar"
    st.child_type = "INTERPOLATED"
    st.child_percent = 10
    st.rendered_child_count = 30
    st.roughness_1 = 0.002
    st.roughness_endpoint = 0.002
    st.root_radius = 1.0
    st.tip_radius = 0.1
    st.radius_scale = 0.0006
    st.use_close_tip = True
    st.render_step = 3
    ps.seed = 7

# Neuro-Headset: Band um den Hinterkopf mit Lichtlinie
band_rot = (math.radians(-12), 0, 0)
band = ring_obj("Neuroband", 1.085, rounded_rect_profile(0.06, 0.085, 0.02, 3), M["headset"], C_HUMAN,
                HEAD_C + Vector((0, 0.0, 0.01)), band_rot, segs=96)
band.scale = (0.083, 0.112, 0.11)
band_led = ring_obj("Neuroband_LED", 1.117, circle_profile(0.012, 8), M["headset_led"], C_HUMAN,
                    HEAD_C + Vector((0, 0.0, 0.01)), band_rot, segs=96)
band_led.scale = (0.083, 0.112, 0.11)
for s in (-1, 1):
    cyl("Headset_Ohrstueck", 0.024, 0.018, HEAD_C + Vector((s * 0.092, -0.004, -0.008)), M["headset"], C_HUMAN,
        rot=(0, math.pi / 2, s * math.radians(18)), segs=32)

# ----------------------------------------------------------------------------
# Licht, Welt, Nebel
# ----------------------------------------------------------------------------
sun_d = bpy.data.lights.new("Abendsonne", "SUN")
sun_d.energy = 16.0
sun_d.color = (1.0, 0.56, 0.3)
sun_d.angle = math.radians(0.6)
sun = bpy.data.objects.new("Abendsonne", sun_d)
# Licht faellt von links (-X) schraeg nach unten und leicht Richtung Kamera
direction = Vector((math.cos(math.radians(-16)), math.sin(math.radians(-16)), 0))
direction.z = -math.tan(math.radians(29))
sun.rotation_euler = direction.normalized().to_track_quat("-Z", "Y").to_euler()
link(sun, C_LIGHT)

# Kuehles Kernlicht der KI (zusaetzlich zur Eigenleuchtkraft)
kl = bpy.data.lights.new("KI_Licht", "POINT")
kl.energy = 9000
kl.color = (0.6, 0.88, 1.0)
kl.shadow_soft_size = 0.6
link(bpy.data.objects.new("KI_Licht", kl), C_LIGHT).location = AI_LOC

# Schwaches Raumfuelllicht (Notbeleuchtung)
fl = bpy.data.lights.new("Grundlicht", "AREA")
fl.shape = "RECTANGLE"
fl.size, fl.size_y = 30, 60
fl.energy = 420
fl.color = (0.45, 0.62, 0.9)
fo = bpy.data.objects.new("Grundlicht", fl)
fo.location = (0, 20, HZ - 1.5)
link(fo, C_LIGHT)
fo.visible_camera = False
fo.visible_glossy = False

# Monitorlicht auf das Gesicht/den Koerper verstaerken (unsichtbar fuer Kamera)
ml = bpy.data.lights.new("Monitorlicht", "AREA")
ml.size, ml.size_y, ml.shape = 1.2, 0.4, "RECTANGLE"
ml.energy = 16
ml.color = (0.55, 0.85, 1.0)
mo = bpy.data.objects.new("Monitorlicht", ml)
mo.location = W + Vector((0, 0.05, 1.08))
mo.rotation_euler = (math.radians(-90), 0, 0)
link(mo, C_LIGHT)
mo.visible_camera = False
mo.visible_glossy = False

# Welt: diesiger, smogfarbener Abendhimmel hinter den Fenstern
world = bpy.data.worlds.new("Smoghimmel")
scene.world = world
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
tc = wn.new("ShaderNodeTexCoord")
sepw = wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sepw.inputs[0])
sky = ramp(wn, 0.45, (0.95, 0.5, 0.25), 0.75, (0.18, 0.26, 0.36))
wl.new(sepw.outputs["Z"], sky.inputs["Fac"])
bg = wn.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 0.3
wl.new(sky.outputs["Color"], bg.inputs["Color"])
wo = wn.new("ShaderNodeOutputWorld")
wl.new(bg.outputs[0], wo.inputs["Surface"])

# Dunst in der Halle
if not A.novolume:
    vm = bpy.data.materials.new("Hallendunst")
    vn, vl = vm.node_tree.nodes, vm.node_tree.links
    vn.clear()
    pv = vn.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.92, 0.94, 0.96, 1)
    pv.inputs["Anisotropy"].default_value = 0.45
    tcv = vn.new("ShaderNodeTexCoord")
    nz = noise(vn, 0.06, 3, 0.5)
    vl.new(tcv.outputs["Object"], nz.inputs["Vector"])
    dens = maprange(vn, 0.3, 0.7, 0.006, 0.015)
    vl.new(nz.outputs["Fac"], dens.inputs["Value"])
    vl.new(dens.outputs["Result"], pv.inputs["Density"])
    vo = vn.new("ShaderNodeOutputMaterial")
    vl.new(pv.outputs[0], vo.inputs["Volume"])
    fog = box("Hallendunst", (2 * HX - 0.05, Y1 - Y0 - 0.5, HZ - 0.05), (0, (Y0 + Y1) / 2, HZ / 2), vm, C_LIGHT)
    fog.visible_shadow = False

    # Schwebender Staub im Gegenlicht (nur nahe der Kamera sichtbar)
    dust_src = sphere("Staubkorn", 0.0012, (0, 0, -50), mat("Staub", (0.85, 0.82, 0.78), 0.6), C_LIGHT, segs=6, rings=4)
    dust_box = box("Staubvolumen", (14, 22, 7), (0, 13, 3.8), M["plastic_black"], C_LIGHT)
    dust_box.hide_render = False
    dps = dust_box.modifiers.new("Staub", "PARTICLE_SYSTEM").particle_system
    dst = dps.settings
    dst.type = "HAIR"
    dst.emit_from = "VOLUME"
    dst.distribution = "RAND"
    dst.count = 26000
    dst.hair_length = 0.001
    dst.render_type = "OBJECT"
    dst.instance_object = dust_src
    dst.particle_size = 1.0
    dst.size_random = 0.7
    dst.use_rotation_instance = False
    dps.seed = 11
    dust_box.show_instancer_for_render = False

# ----------------------------------------------------------------------------
# Kameras
# ----------------------------------------------------------------------------


def camera(name, loc, target, lens, fstop=None, focus=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_end = 300
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.aperture_blades = 7
        cd.dof.aperture_rotation = math.radians(10)
        cd.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    link(ob, scene.collection)
    return ob


cams = {
    "main": camera("Kamera_Haupt", (0.0, -0.15, 1.78), (0.0, 30.0, 2.6), 30, fstop=5.6,
                   focus=(HEAD_C - Vector((0.0, -0.15, 1.78))).length),
    "person": camera("Kamera_Detail_Person", (0.55, 1.2, 1.55), HEAD_C + Vector((0, 0, -0.1)), 50),
    "wide": camera("Kamera_Totale", (0, -14.5, 6.5), (0, 30, 5), 24),
}
scene.camera = cams[A.cam]

# ----------------------------------------------------------------------------
# Render-Einstellungen
# ----------------------------------------------------------------------------
r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y = A.res
r.resolution_percentage = 100
r.film_transparent = False
r.image_settings.file_format = "PNG"
r.image_settings.color_depth = "16"
if A.border:
    r.use_border = True
    r.use_crop_to_border = False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = A.border
cy = scene.cycles
cy.device = "CPU"
cy.samples = A.samples
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.012
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.use_light_tree = True
cy.max_bounces = 8
cy.diffuse_bounces = 3
cy.glossy_bounces = 4
cy.transmission_bounces = 4
cy.volume_bounces = 1
cy.transparent_max_bounces = 8
cy.caustics_reflective = False
cy.caustics_refractive = False
cy.blur_glossy = 1.0
cy.sample_clamp_indirect = 6.0
cy.filter_width = 1.5
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0

# Compositing: dezenter Bloom fuer Lichtquellen
ng = bpy.data.node_groups.new("Nachbearbeitung", "CompositorNodeTree")
scene.compositing_node_group = ng
ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl = ng.nodes.new("CompositorNodeRLayers")
gl = ng.nodes.new("CompositorNodeGlare")
gl.inputs["Type"].default_value = "Bloom"
gl.inputs["Quality"].default_value = "High"
gl.inputs["Threshold"].default_value = 1.2
gl.inputs["Strength"].default_value = 0.35
gl.inputs["Size"].default_value = 0.85
go = ng.nodes.new("NodeGroupOutput")
ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
ng.links.new(gl.outputs["Image"], go.inputs[0])
r.use_compositing = not A.nocomp
r.compositor_device = "CPU"

if A.blend:
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.blend), compress=True)
    print("blend gespeichert:", A.blend)

if not A.norender:
    r.filepath = os.path.abspath(A.out)
    bpy.ops.render.render(write_still=True)
    print("gerendert:", A.out)
