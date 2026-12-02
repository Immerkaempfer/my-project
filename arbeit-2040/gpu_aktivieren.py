# GPU fuer Cycles aktivieren (OptiX bevorzugt, sonst CUDA/HIP/oneAPI/Metal) und dauerhaft speichern.
# In Blender: oben Reiter "Scripting" -> im Texteditor "gpu_aktivieren.py" waehlen -> Run Script (Alt+P).
import bpy

prefs = bpy.context.preferences
cp = prefs.addons["cycles"].preferences
cp.refresh_devices()
chosen = None
for typ in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
    try:
        gpus = [d for d in cp.get_devices_for_type(typ) if d.type == typ]
    except Exception:
        continue
    if gpus:
        cp.compute_device_type = typ
        for d in cp.devices:
            d.use = d.type == typ
        chosen = typ
        break
for sc in bpy.data.scenes:
    sc.cycles.device = "GPU" if chosen else "CPU"
bpy.ops.wm.save_userpref()

if chosen:
    msg = "Grafikkarte aktiv (%s): %s" % (chosen, ", ".join(d.name for d in cp.devices if d.use))
else:
    msg = "Keine Grafikkarte gefunden - bitte NVIDIA-Treiber aktualisieren und Blender neu starten."
print(msg)
if bpy.context.window is not None:
    bpy.context.window_manager.popup_menu(lambda self, ctx: self.layout.label(text=msg), title="GPU", icon="INFO")
