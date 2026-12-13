"""Blender authored original geometry, in metres, Z-up, front -Y."""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from landscape import build_landscape
from castle import build_castle
from courtyard import build_courtyard

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
def author(label, callback):
    before = set(bpy.data.objects)
    before_cols=set(bpy.data.collections)
    callback()
    collection = bpy.data.collections.new(label)
    scene.collection.children.link(collection)
    for obj in set(bpy.data.objects) - before:
        collection.objects.link(obj)
        for source in list(obj.users_collection):
            if source != collection:
                source.objects.unlink(obj)
    for temp in set(bpy.data.collections)-before_cols-{collection}:
        if not temp.objects and not temp.children:
            bpy.data.collections.remove(temp)

author("01 / Glacial gorge", build_landscape)
author("02 / Medieval keep and bridge", build_castle)
author("03 / Inlaid architectural ornament", build_courtyard)

# GLB contains artwork, not the Blender reference camera or lights;
# the browser owns its own camera, lighting and interaction.
out = ROOT / 'art'
out.mkdir(exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out / 'frostscale.glb'), export_format='GLB', export_cameras=False, export_lights=False, export_yup=True, export_animations=True)
def aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name, kind, p, toward, energy, color, size=1):
    data=bpy.data.lights.new(name,kind)
    data.color=color
    data.energy=energy
    if kind=='AREA': data.shape='DISK'; data.size=size
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj); obj.location=p; aim(obj,toward)
# Five editable framing references: Three.js uses (x,z,-y).
cams=bpy.data.collections.new('04 / Review camera presets')
scene.collection.children.link(cams)
axes=lambda p:(p[0],-p[2],p[1])
poses=[
 ('01 Fjord / overview',(18.35, 16.75, 46.85),(-0.8, 13.25, 0.5),41.0),
 ('02 Gate / crest',(0.0, 9.78, 21.5),(0.0, 13.84, 11.35),53.0),
 ('03 Wing vaults / roofs',(10.3, 22.5, 33.8),(0.0, 17.0, 8.75),39.0),
 ('04 Ridge / reverse',(25.5, 38.5, -33.0),(-0.6, 11.85, -0.8),45.0),
 ('05 East wall / court',(14.15, 15.1, -7.45),(4.55, 8.7, -5.05),56.0)]
for name,position,target,angle in poses:
    data=bpy.data.cameras.new(name); cam=bpy.data.objects.new(name,data);cams.objects.link(cam)
    cam.location=axes(position);aim(cam,axes(target));data.sensor_fit='VERTICAL'
    data.lens=data.sensor_height/(2*math.tan(math.radians(angle)/2))
    if name.startswith('01'):scene.camera=cam
light('Moon side light','SUN',(-35,-35,55),(5,3,8),2.1,(.63,.77,1))
light('Fill','AREA',(44,-34,38),(4,0,11),2200,(1,.76,.58),35)
if not scene.world: scene.world=bpy.data.worlds.new('Winter twilight')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.19,.23,.33,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.45
scene.render.resolution_x=1400; scene.render.resolution_y=875; scene.render.resolution_percentage=100
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out / 'Frostscale.blend'))
print('EXPORTED',[(p.name,p.stat().st_size) for p in out.iterdir() if p.is_file()])

