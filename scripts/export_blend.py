"""Rerun on manually edited art/Frostscale.blend without regenerating models."""
import bpy
from pathlib import Path
out=Path(bpy.data.filepath).with_name('frostscale.glb')
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_cameras=False,export_lights=False,export_yup=True,export_animations=True)
print(out.name,out.stat().st_size)

