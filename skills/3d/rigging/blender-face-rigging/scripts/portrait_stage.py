"""Calibrated orthographic surveys. Use a disposable scene or an isolated study."""
import math
import bpy
from mathutils import Vector
from study_mesh import clay, mesh, light


def setup(stage, origin, radius, width, samples, metal=False, sky=None):
    """Keep the head's actual world units. Scale lens and luminous area together."""
    center = Vector(origin)
    stage.world = bpy.data.worlds.new("Soft ambient")
    stage.world.color = (.52, .5, .55)
    for ob in list(stage.objects):
        if ob.type in {'CAMERA','LIGHT'}:
            ob.hide_render = True

    lens=bpy.data.cameras.new("Inspection")
    lens.type = 'ORTHO'
    lens.ortho_scale = radius*3.16
    lens.clip_start, lens.clip_end = max(.000001,radius*.015), radius*50
    cam=bpy.data.objects.new("Inspection",lens)
    stage.collection.objects.link(cam)
    stage.camera=cam
    if sky:
        wall=[center+Vector(pt)*radius for pt in
              ((-14,4,-14),(14,4,-14),(14,4,14),(-14,4,14))]
        mesh("Sweep",None,clay("Paper",sky,relief=0,glow=.56),[p[:] for p in wall],[(0,1,2,3)])
    for name,point,width_ratio,power,tint in [
        ("Window",(-3.6,-4.1,4.2),3.75,435,(1.,.86,.73)),
        ("Card",(3.,-2.85,1.1),4.1,188,(.84,.86,1.)),
        ("Rim",(1.,2.6,3.65),3.6,475,(1.,.86,.62))]:
        light(name,center+Vector(point)*radius,width_ratio*radius,power*radius**2,tint,center)
    stage.render.engine = 'CYCLES'
    stage.cycles.samples=samples
    stage.cycles.max_bounces=4
    stage.cycles.use_denoising=True
    stage.cycles.use_animated_seed=False
    stage.cycles.use_adaptive_sampling=False
    stage.render.resolution_x=stage.render.resolution_y=width
    stage.render.resolution_percentage=100
    stage.render.pixel_aspect_x=stage.render.pixel_aspect_y=1
    stage.render.image_settings.file_format="PNG"
    stage.render.image_settings.color_mode="RGB"
    stage.render.use_persistent_data=True
    stage.render.use_motion_blur=False
    stage.render.film_transparent=False
    stage.render.use_border=False
    stage.render.use_sequencer=False
    if hasattr(stage.render,"use_compositing"):
        stage.render.use_compositing=False
    stage.view_settings.view_transform='AgX'
    stage.view_settings.look='AgX - Medium High Contrast'
    stage.view_settings.exposure=0
    stage.view_settings.gamma=1
    stage.cycles.device='CPU'
    if metal:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='METAL'
        devices=prefs.get_devices_for_type('METAL')
        if not any(d.type=='METAL' for d in devices):
            raise RuntimeError('No Metal device found')
        for dev in devices:
            dev.use=(dev.type=='METAL')
        stage.cycles.device='GPU'
    return cam


def aim(cam, origin, radius, yaw):
    theta=math.radians(yaw)
    ray=Vector((math.sin(theta),-math.cos(theta),0))
    cam.location=Vector(origin)+8*radius*ray
    cam.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()


def shot(stage, path):
    if path.exists():
        raise FileExistsError(path)
    stage.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


def projection(cam):
    """World point to UV in the square frame, top left origin."""
    mat=cam.matrix_world.inverted()
    return [[*(sign*v/cam.data.ortho_scale for v in mat[i][:3]),
             .5+sign*mat[i][3]/cam.data.ortho_scale] for i,sign in ((0,1),(1,-1))]
