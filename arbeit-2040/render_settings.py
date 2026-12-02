"""Setzt die empfohlenen Render-Einstellungen in einer .blend und bettet gpu_aktivieren.py als Text ein.

    python render_settings.py eingabe.blend ausgabe.blend
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(argv[0]), load_ui=False, use_scripts=False)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
cy = sc.cycles
cy.device = "GPU"
cy.samples = 512
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.01
cy.time_limit = 0
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.denoising_use_gpu = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 3840, 2160, 100
sc.render.use_border = False
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "PNG"
sc.camera = bpy.data.objects["Kamera_Haupt"]

# --- Schaerfe ---------------------------------------------------------------
cy.filter_width = 1.0  # Pixelfilter etwas knackiger (Standard 1.5)

# Nahaufnahme: Blende f/5.6 und Fokus zwischen beide Monitore -> beide scharf
cam = bpy.data.objects.get("Kamera_Bildschirme")
if cam:
    from mathutils import Vector
    cam.data.dof.aperture_fstop = 5.6
    mid = Vector((0.0, 4.12, 1.07))
    cam.data.dof.focus_distance = (mid - cam.location).length

# Bildschirme: schwache Oberflaechenfarbe aus dem Bildinhalt, damit der Entrauscher
# (der sich an der Albedo orientiert) die Schrift als Detail erkennt und nicht wegglaettet
for mname in ("Bildschirm_links", "Bildschirm_rechts"):
    m = bpy.data.materials.get(mname)
    if not m or not m.node_tree:
        continue
    nt = m.node_tree
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if "Albedo_Hilfe" not in nt.nodes:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.name = "Albedo_Hilfe"
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        socks = [so for so in mix.inputs if so.enabled]
        fac = next(so for so in socks if so.name == "Factor")
        sa = next(so for so in socks if so.name == "A")
        sb = next(so for so in socks if so.name == "B")
        fac.default_value = 1.0
        sb.default_value = (0.12, 0.12, 0.12, 1.0)
        nt.links.new(tex.outputs["Color"], sa)
        res = next(so for so in mix.outputs if so.enabled and so.name == "Result")
        nt.links.new(res, bsdf.inputs["Base Color"])
    # Bildschirmtext ohne Interpolationsunschaerfe
    tex.interpolation = "Linear"

txt = bpy.data.texts.get("gpu_aktivieren.py") or bpy.data.texts.new("gpu_aktivieren.py")
txt.from_string(open(os.path.join(HERE, "gpu_aktivieren.py"), encoding="utf-8").read())

bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[1]), compress=True)
print("gespeichert:", argv[1])
