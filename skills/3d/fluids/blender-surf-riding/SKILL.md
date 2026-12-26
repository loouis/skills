---
name: blender-surf-riding
description: Use for a Blender surfer or character riding a board across a wave. Fit the hull to the face, plant feet, load a turn, shorten a ride and give a tube exit visible travel. Measure foot slip and projected board size in a saved or animated shot.
---

# Blender Surf Riding

A board can travel metres in the scene while barely moving in the picture. Start by watching the last clear second with the mist turned off. Mark both ends of the board, the back foot and the leading shoulder. Follow them until the spray takes over.

## Diagnose the motion

| What you see | First check |
| --- | --- |
| The wave turns on the spot | Hold a second camera still in sea coordinates. Check the timed curl and the landing with **Blender Barrel Wave**. |
| The rider gets small in place | Plot the centre of the hull and its width in pixels before the mist. Try a diagonal exit with less camera follow. |
| The shoes seem to float | Ray-test the soles against the evaluated deck. Repeat the view without lens wash. |
| The whole stance leans as a block | Hold the feet. Move the pelvis over the loaded leg first and turn the upper body ahead of the board. |
| The rider teleports at the cut | Check the new path in clear air, then return the foreground mist at the same times. Check neighbouring frames across the edit. |

## Build the ride

1. **Choose a line in metres.** Start below any overhang and find the face supporting the board. Fit the underside across the stance. Pass the board's velocity relative to the water to `ride.seat`, or convert each `ride_path.py` record with `ride.from_track`. Check both rails and the nose. Keep a little rocker clear of the water.
2. **Set contact.** Use a back foot over the tail and a front foot across the stringer. Hold both in deck coordinates. Direct the back knee in and forward. Drive knees with the rig's IK or `ride.knee`. Move the pelvis if either leg goes straight or the pole switches sides.
3. **Press, turn, release.** Compress through the back leg, let the gaze find the opening, then bank the board. Transfer weight through the front foot and extend as the board reaches the open face. Recheck the changing rail load against the line. A soft character can lag at the top while its foot contacts stay fixed.
4. **Let the rider leave.** Keep some width on the board. Test how much travel comes from the line and how much comes from the lens. Ease off the follow through the release. Let mist cross part of the rider while a rail or foot remains readable. Reset the camera only once cover is sufficient.
5. **Shorten the quiet part if necessary.** First remove unneeded hold time. For a continuous ride use `ride.pose_time` on the performance, refit contact to the timed water and regenerate releases. Leave the water advancing throughout. See the [timing and transfer guide](references/ride.md).
6. **Review at speed and by half frames.** Use `scripts/inspect_ride.py` for the full projected hull and selected sole vertices. Compare those readings with the visible silhouette. Restore refraction, contact foam, spray and camera wash one layer at a time. Report any remaining slip, horizon shift or loss of direction.

## Try the rig

Open [the study](demo/index.html) and play the 37 poses. [Rebuild it in Blender](demo/PROMPT.md) for editable keys, contact tests and a known camera move. Run `python3 -B scripts/test_ride.py` for the NumPy checks. This is a staged rig and a support model. For detailed fin releases use **Blender Surfboard Wake**. For the pulse of air leaving the tube use **Blender Wave Spray**.
