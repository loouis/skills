"""Small timed action library for neutral head studies. Frames are at the recipe rate."""
import bpy
from face_controls import slider, path, _curves

PAIRS = {
    'Blink': 'Close this eye. The lids travel on an arc.',
    'BrowUp': 'Raise the brow and pull the skin beneath it.',
    'BrowIn': 'Lower and draw this brow towards the bridge.',
    'Forehead': 'Lift the soft forehead above this eye.',
    'Cheek': 'Lift the cheek into the lower lid.',
    'Flare': 'Widen one side of the nose and lift the adjacent skin.',
    'Smile': 'Lift this mouth corner.',
    'Drop': 'Relax the smile into a downturned mouth corner.',
}
ONE = {
    'Jaw': 'Open the mouth around a soft jaw pivot.',
    'Purse': 'Round and project the lips.',
    'LipRaise': 'Lift the centre of the upper lip.',
    'LipPress': 'Bring the two rims towards one another.',
    'NoseUp': 'Tip the nose up.',
    'Bridge': 'Gather skin above the bridge.',
    'LookLeft': 'Turn both eyes towards screen left.',
    'LookRight': 'Turn both eyes towards screen right.',
    'LookUp': 'Aim both eyes up.',
    'LookDown': 'Aim both eyes down.',
}

def add_controls(obj, has_tongue):
    for side in ('L','R'):
        for name,tooltip in PAIRS.items():
            slider(obj,name+'.'+side,description=tooltip)
    for name,tooltip in ONE.items():
        slider(obj,name,description=tooltip)
    if has_tongue:
        slider(obj,'Tongue',description='Bring the tongue forward and curl its tip.')


def library():
    # start, peak, last held frame, end, regional weights
    smile=[(16,32,41,57,{'Smile.L':.93,'Smile.R':.77,'Cheek.L':.85}),
           (26,33,41,56,{'Forehead.R':.32}),
           (18,35,43,57,{'Cheek.R':.8,'Jaw':.85,'LipRaise':.63,'Flare.L':.52,'Flare.R':.44}),
           (23,33,40,54,{'NoseUp':.36,'BrowUp.L':.56})]
    blink=[(28,32,34,39,{'Blink.L':1}), (29,32,34,40,{'Blink.R':1})]
    stories={
        'curious': [(3,7,16,22,{'LookRight':.73,'LookUp':.14}),
                    (5,12,16,25,{'BrowUp.R':.86,'BrowIn.L':.39,'Forehead.R':.53,'Purse':.62}),
                    (8,13,16,21,{'Drop.L':.17,'Bridge':.4,'LipPress':.48}),
                    *smile,*blink,(44,48,50,57,{'LookLeft':.38})],
        'delight': [(3,7,10,15,{'LookUp':.46,'BrowUp.L':.81,'BrowUp.R':.97,'Forehead.L':.73,'Forehead.R':.87}),
                    (8,12,14,22,{'NoseUp':.42,'Purse':.33}),
                    *smile,*blink,(39,44,48,58,{'LookRight':.28})],
        'doubt': [(2,5,8,15,{'LookDown':.65}),
                  (5,13,20,29,{'BrowIn.R':.84,'BrowIn.L':.46,'Bridge':.89,'Drop.L':.71,'Drop.R':.57,'LipPress':.47}),
                  (19,22,23,27,{'Blink.L':1,'Blink.R':1}),
                  (21,27,42,53,{'LookLeft':.82,'Flare.R':.37,'Purse':.8}),
                  (26,32,41,57,{'BrowUp.L':.94,'Forehead.L':.92,'Cheek.R':.52,'Smile.R':.54})]}
    return stories


def compile_tracks(obj, name, custom=None):
    if custom is None:
        if name not in library():
            raise ValueError('Unknown movement recipe.')
        actions=library()[name]
        if 'Tongue' in obj and name in ('curious','delight'):
            actions.append((25,35,38,47,{'Tongue':.73}))
        source={'fps':24,'frames':60,'actions':actions}
    else:
        source=custom
    if not isinstance(source,dict) or set(source)!={'fps','frames','actions'}:
        raise ValueError("Specify fps, frames and actions.")
    end,rate=source['frames'],source['fps']
    if type(end)!=int or not 4<=end<=2400 or type(rate)!=int or not 1<=rate<=120:
        raise ValueError('Check frame rate and loop length.')
    if not isinstance(source['actions'],list):
        raise ValueError('Use a list of action pulses.')
    tracks={k:{} for k in obj.keys()}
    intervals={k:[] for k in tracks}
    for start,peak,last,release,channels in source['actions']:
        if not all(type(v)==int for v in (start,peak,last,release)) or not 0<=start<peak<=last<release<=end:
            raise ValueError('Expected start < peak <= last < release within loop.')
        if not isinstance(channels,dict) or not channels:
            raise ValueError('Specify a non-empty action map')
        for channel,amount in channels.items():
            if channel not in tracks or type(amount) not in (float,int) or not 0<amount<=1:
                raise ValueError(f"Unknown channel or invalid weight for {channel}")
            frames=tracks[channel]
            if any(max(start,a)<min(release,b) for a,b in intervals[channel]):
                raise ValueError(f"Unresolved overlap on {channel}")
            intervals[channel].append((start,release))
            frames.update({start:0.,peak:float(amount),last:float(amount),release:0.})
    if not any(tracks.values()):
        raise ValueError('Choose a movement.')
    return rate,end,tracks


def animate(obj, name, custom=None):
    if obj.animation_data:
        raise ValueError("Use a new controller for the movement study.")
    rate,end,tracks=compile_tracks(obj,name,custom)
    scene=bpy.context.scene
    scene.render.fps=rate
    scene.render.fps_base=1.
    scene.frame_start=0
    scene.frame_end=end-1
    for key,values in tracks.items():
        if not values:
            continue
        values.update({0:0.,end:0.})
        for frame,value in sorted(values.items()):
            obj[key]=float(value)
            if not obj.keyframe_insert(data_path=path(key), frame=frame, group=key.partition('.')[0]):
                raise RuntimeError('Key insertion failed.')
    for fc in _curves(obj.animation_data):
        for point in fc.keyframe_points:
            point.interpolation='BEZIER'
            point.handle_left_type='AUTO_CLAMPED'
            point.handle_right_type='AUTO_CLAMPED'
        fc.update()
        if not all(0<=fc.evaluate(i*.5)<=1.000001 for i in range(end*2+1)):
            raise ValueError('Unbounded interpolation.')
    scene.frame_set(0)
