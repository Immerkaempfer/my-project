"""
Bringt eine bestehende Szene (.blend) auf den neuesten Stand, OHNE eigene Aenderungen zu ueberschreiben:
  - linker Monitor: Tabelle mit Hinweisleiste „Alle genehmigen“ + Mauszeiger
  - EU-Anzeige („KI-Verordnung (EU) · Art. 14 – KONFORM“) mittig an der Serverwand
  - zusaetzliche Kamera „Kamera_Bildschirme“ fuer eine lesbare Nahaufnahme der Monitore

    python make_textures.py
    python update_blend.py eingabe.blend ausgabe.blend
"""
import math
import os
import sys

import bpy
import bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, dst = argv[0], argv[1]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src), load_ui=False, use_scripts=False)


def load_packed(path, name):
    img = bpy.data.images.load(path)
    img.pack()
    img.name = name
    return img


# 1) Bild des linken Monitors austauschen
old = bpy.data.images.get("screen_left.png")
new = load_packed(os.path.join(TEX, "screen_left.png"), "screen_left_v2.png")
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image == old:
                n.image = new
if old and old.users == 0:
    bpy.data.images.remove(old)
new.name = "screen_left.png"

# 2) EU-Anzeige: gleiches Material wie die vorhandenen Wandanzeigen, nur anderes Bild
if "Anzeige_EU" not in bpy.data.objects:
    ref = bpy.data.objects["Anzeige_Mitarbeiter"]
    mat = ref.active_material.copy()
    mat.name = "Anzeige_EU"
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE":
            n.image = load_packed(os.path.join(TEX, "sign_eu.png"), "sign_eu.png")
    me = bpy.data.meshes.new("Anzeige_EU")
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
    bmesh.ops.scale(bm, vec=(5.2, 1.3, 1), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new("Anzeige_EU", me)
    ob.location = (0.0, ref.location.y, 11.75)
    ob.rotation_euler = ref.rotation_euler
    for c in ref.users_collection:
        c.objects.link(ob)

# 3) Nahaufnahme der Bildschirme (ueber den Kopf hinweg)
if "Kamera_Bildschirme" not in bpy.data.objects:
    from mathutils import Vector
    cd = bpy.data.cameras.new("Kamera_Bildschirme")
    cd.lens = 35
    cd.sensor_width = 36
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 2.8
    cam = bpy.data.objects.new("Kamera_Bildschirme", cd)
    # ueber die linke Schulter: Tabelle mit „Alle genehmigen“ und Postfach lesbar, Kopf am Bildrand
    loc = Vector((-0.62, 3.05, 1.5))
    target = Vector((-0.22, 4.15, 1.17))
    cam.location = loc
    cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
    cd.dof.focus_distance = (Vector((-0.355, 4.12, 1.07)) - loc).length
    bpy.context.scene.collection.objects.link(cam)

bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=True)
print("gespeichert:", dst)
