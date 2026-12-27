"""Dice con qué dibuja Blender y falla si es un dibujo por software (saldría lentísimo y caro)."""
import bpy, os, sys, time, tempfile
sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x = sc.render.resolution_y = 256; sc.render.filepath = os.path.join(tempfile.mkdtemp(), "p.png"); t = time.time(); bpy.ops.render.render(write_still=True)
import gpu
nombre = " | ".join((gpu.platform.backend_type_get(), gpu.platform.vendor_get(), gpu.platform.renderer_get(), gpu.platform.version_get())); print("GPU:", nombre, "prueba", round(time.time() - t, 1), "s", flush=True)
if any(x in nombre.lower() for x in ("llvmpipe", "softpipe", "swrast", "swiftshader")) and os.getenv("SIN_GPU") != "1": sys.exit(4)
