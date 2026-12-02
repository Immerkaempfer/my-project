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

txt = bpy.data.texts.get("gpu_aktivieren.py") or bpy.data.texts.new("gpu_aktivieren.py")
txt.from_string(open(os.path.join(HERE, "gpu_aktivieren.py"), encoding="utf-8").read())

bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[1]), compress=True)
print("gespeichert:", argv[1])
