"""
Bringt eine bestehende Szene (.blend) auf den neuesten Stand, OHNE eigene Aenderungen zu ueberschreiben:
  - linker Monitor: Tabelle mit Hinweisleiste „Alle genehmigen“ + Mauszeiger
  - rechter Monitor: Postfach mit drei neuen KI-Mails, die erste geoeffnet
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


# 1) Bilder beider Monitore austauschen (linke Tabelle mit Button, rechtes Postfach mit KI-Mails)
def replace_image(name):
    old = bpy.data.images.get(name)
    new = load_packed(os.path.join(TEX, name), name + "_neu")
    for m in bpy.data.materials:
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image == old:
                    n.image = new
    if old and old.users == 0:
        bpy.data.images.remove(old)
    new.name = name


replace_image("screen_left.png")
replace_image("screen_right.png")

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

# 3) Nahaufnahme der Bildschirme: von links, so weit aussen, dass die Sichtlinien zu beiden
#    Monitoren komplett am Kopf vorbeigehen (nachgerechnet: ab ca. 0,9 m links der Mitte)
from mathutils import Vector

cam = bpy.data.objects.get("Kamera_Bildschirme")
if cam is None:
    cd = bpy.data.cameras.new("Kamera_Bildschirme")
    cam = bpy.data.objects.new("Kamera_Bildschirme", cd)
    bpy.context.scene.collection.objects.link(cam)
cd = cam.data
cd.lens = 40
cd.sensor_width = 36
cd.dof.use_dof = True
cd.dof.aperture_fstop = 8.0
loc = Vector((-0.9, 3.05, 1.5))
target = Vector((-0.149, 4.172, 1.188))
cam.location = loc
cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
cd.dof.focus_distance = (Vector((0.0, 4.12, 1.07)) - loc).length

bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=True)
print("gespeichert:", dst)
