"""Reopen the articulated demo, check stance, geometry and projected travel."""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ride_example as example
import inspect_ride
import ride


def run(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    probes=[dict(object=s+"Foot", vertex=i) for s in example.FEET for i in (0,8,16,24)]
    times=np.linspace(1,example.LAST,2*example.LAST-1)
    result=inspect_ride.inspect(sc,"Board",probes,times)
    info=result["summary"]
    print("Samples",len(times),"contacts",len(times)*len(probes))
    print(info)
    assert abs(info["max_gap_mm"])<.1 and abs(info["min_gap_mm"])<.1
    assert info["max_slip_mm"]<.1
    assert info["travel_in_boards"]>.19 and info["min_width_ratio"]>.74
    w,h=sc.render.resolution_x,sc.render.resolution_y
    worst=0.
    for row in result["frames"]:
        frame=row["frame"]
        sc.frame_set(int(frame),subframe=frame-int(frame))
        l,t,r,b=row["bounds_px"]
        assert l>0 and t>0 and r<w and b<h, (frame,[l,t,r,b])
        dg=bpy.context.evaluated_depsgraph_get()
        pos=lambda name: np.array(sc.objects[name].evaluated_get(dg).matrix_world.translation)
        for side in example.FEET:
            for first,last,length in (("Thigh","Knee",example.THIGH),("Knee","Ankle",example.SHIN)):
                error=abs(np.linalg.norm(pos(side+first)-pos(side+last))-length)
                worst=max(worst,error)
        board=sc.objects["Board"].evaluated_get(dg)
        M=np.asarray(board.matrix_world)
        p=example.footprint() @ M[:3,:3].T+M[:3,3]
        free=p[:,2]-example.bank(p[:,0],p[:,1])
        assert free.min()<0.<free.max() and abs(free).max()<.08, (frame, free.min(),free.max())
        if frame==int(frame):
            base,R,*_=example.solve((frame-1)/example.FPS)
            np.testing.assert_allclose(M[:3,3],base,atol=2e-6)
            np.testing.assert_allclose(M[:3,:3],R,atol=2e-6)
        if frame in example.TAKES.values():
            print("Frame",frame,"centre",np.round(row["centre_px"],1),"hull",round(row["width_px"],1))
    print("Worst link deviation, mm",round(worst*1000,4))
    assert worst<.001
    # Disturb a real shoe on the in-memory fixture. Check that a measured slip
    # and a persistent lift would be visible to the diagnostic.
    foot=sc.objects["BackFoot"]
    foot.location.z+=.004
    foot.keyframe_insert(data_path="location",frame=1)
    foot.location.x+=.007
    foot.keyframe_insert(data_path="location",frame=2)
    check=inspect_ride.inspect(sc,"Board",probes,[1,2])["summary"]
    assert 3.98<check["max_gap_mm"]<4.02 and 6.98<check["max_slip_mm"]<7.02
    print("Positive controls passed")


if __name__=="__main__":
    run(Path(sys.argv[sys.argv.index("--")+1]))
