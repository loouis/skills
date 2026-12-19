"""Load a trusted neutral study into a disposable Blender process."""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from face_controls import basis_coords


def load(source):
    if not bpy.app.background or bpy.data.filepath or bpy.context.preferences.filepaths.use_scripts_auto_execute:
        raise RuntimeError('Use an empty Blender background process with --disable-autoexec')
    source=Path(source).resolve(strict=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ext=source.suffix.lower()
    if ext=='.blend':
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    elif ext in ('.glb','.gltf'):
        bpy.ops.import_scene.gltf(filepath=str(source),merge_vertices=True)
    elif ext=='.obj':
        bpy.ops.wm.obj_import(filepath=str(source))
    else:
        raise ValueError("Choose a neutral .blend, .glb, .gltf or .obj")
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    if bpy.data.libraries or any(o.type=='ARMATURE' for o in scene.objects):
        raise ValueError('Isolate an unrigged local head or use the existing-rig workflow')
    if scene.animation_data or (scene.sequence_editor and len(scene.sequence_editor.strips)) or getattr(scene,'compositing_node_group',None):
        raise ValueError('Use a neutral copy without a timeline, compositor or sequencer')
    parts={}
    for o in sorted(scene.objects,key=lambda ob:ob.name):
        if o.type in ('CAMERA','LIGHT'):
            continue
        if (o.type not in ('EMPTY','MESH') or o.animation_data or o.constraints or o.modifiers
                or o.instance_type!='NONE' or o.parent_type!='OBJECT' or o.library
                or (o.type=='MESH' and (o.data.users!=1 or o.data.shape_keys or o.data.animation_data))):
            raise ValueError('Use static single-user meshes. Separate existing rigs, curves and instances first.')
        if o.type=='MESH' and not o.hide_render:
            if not o.visible_get():
                raise ValueError("Resolve hidden view-layer geometry before fitting")
            coords=basis_coords(o).astype(float)
            mat=np.asarray(o.matrix_world)
            if not len(o.data.polygons) or not np.isfinite(coords).all() or not np.isfinite(mat).all():
                raise ValueError("Empty mesh or invalid transform")
            if np.linalg.det(mat[:3,:3])<=0 or np.linalg.cond(mat[:3,:3])>1e5:
                raise ValueError("Apply mirrored or extreme scales to a clean copy first")
            parts["m%03d"%len(parts)]=Part(o,coords @ mat[:3,:3].T+mat[:3,3])
    if not parts:
        raise ValueError("No visible meshes")
    return parts


class Part:
    def __init__(self,obj,world):
        self.obj=obj
        self.world=world
        self._tree=None
        self.norm(np.zeros(3),1.)
    def norm(self,center,scale):
        self.p=(self.world-center)/scale
        self.hi=self.p.max(axis=0)
        self.lo=self.p.min(axis=0)
        self.c=(self.hi+self.lo)/2
        self.size=self.hi-self.lo
        self._tree=None
    def triangles(self):
        tri=np.empty(len(self.obj.data.loop_triangles)*3,'i')
        self.obj.data.loop_triangles.foreach_get('vertices',tri)
        return tri.reshape(-1,3)
    @property
    def tree(self):
        if self._tree is None:
            self._tree=BVHTree.FromPolygons(self.p.tolist(),self.triangles().tolist(),all_triangles=True)
        return self._tree
    def front(self,x,z):
        v=self.tree.ray_cast((x,float(self.lo[1]-1.),z),(0,1,0))[0]
        if v is None:
            raise ValueError('Surface miss. Inspect the chosen mesh and the front projection.')
        return np.array(v)
    def nearest(self,p):
        return np.asarray(self.tree.find_nearest(p)[0])
    def local_delta(self,dp,radius):
        matrix=np.asarray(self.obj.matrix_world)[:3,:3]
        return dp @ np.linalg.inv(matrix).T*radius


def signature(parts):
    """Refuse stale landmark files after vertex, object or topology edits."""
    state=hashlib.sha256()
    for label,part in parts.items():
        state.update(json.dumps([label,part.obj.name,len(part.p)],ensure_ascii=True).encode())
        state.update(np.ascontiguousarray(part.world,dtype='<f4').tobytes())
        state.update(part.triangles().astype('<i4').tobytes())
    return state.hexdigest()


def normalize(parts, choice=None):
    if choice is None:
        choice=max(parts,key=lambda key:np.prod(parts[key].size))
    if choice not in parts:
        raise ValueError('Unknown head identifier')
    center=parts[choice].c.copy()
    scale=float(parts[choice].size[0]*.5)
    if scale<1e-5 or scale>1e5:
        raise ValueError("Bring the model into a usable range of Blender units")
    for part in parts.values():
        part.norm(center,scale)
    return choice,center,scale
