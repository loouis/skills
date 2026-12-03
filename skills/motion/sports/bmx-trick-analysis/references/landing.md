# Follow a landing through contact

Start with a wide view of the obstacle. Use a rear view centred on the landing line for wheel alignment, then a side view for the tuck, tyre contact and compression. In a replay keep both views on the same timeline. If the ramp hides a wheel, a labelled cutaway can show axle positions. Use the solid ramp view to judge contact.

## Distinguish three kinds of alignment

| Track | Reference |
| --- | --- |
| Front tyre | Its rolling direction relative to the rider's path along the landing |
| Frame | Its heading and bank relative to the path and slope |
| Rear axle | Its distance left or right of the line through the front wheel parallel to the path |

A turned fork can keep the front tyre straight while the rear is still to one side. A centred fork can point across the landing with the frame. The bar angle alone cannot tell these cases apart. Look for tension and release in the wrists, shoulders and hips while the rear comes into line. Follow both wheels through the first stable roll-out. Leave the exact contact time open if a lip hides it.

## Read the timing

1. Mark the last clear approach to the landing, first visible tyre contact, deepest compression and settled exit. Report which tyre touches first only when visible. A still shows a pose. Use adjacent frames to tell whether the offset is growing or shrinking.
2. Compare front direction, frame heading and signed rear offset before, at and after contact. Check if the turn finishes early, continues in the same direction on the ramp or briefly reverses. Watch the helmet and shoulders relative to the turning frame.
3. For a tuck, compare hip-to-rear-axle separation with hip position relative to the saddle and pedals. A falling nose can raise the rear in the image even if the knees never fold. Cross-check the trailing knee, low chest and the extension of each elbow. A rearward hip shift can coexist with a low chest.
4. Test the same timing on a modest air and a full pop. Scaling the bank and tuck together can shorten the reach on a small jump. Check for an elbow that bends and opens again on final approach. Preserve a second movement when it is evident in the reference.

## Check an animation

- Use the local landing tangent and surface normal to define right across the path. Project the rear-minus-front axle vector onto that right axis for signed offset. Obtain the front tyre's rolling direction from its axle and the surface normal, choosing the sign that matches travel. Account for pitch, bank and the steering axis. Use the actual exported axle origins.
- For a late finish, carry a small signed frame angle through contact. Countersteer around the head tube so the front tracks the intended line. Keep the rear attached to the frame. Recheck grip and pedal contact, knee clearance and tyre height. Preserve deliberate steering and scope the change to the intended trick, landing and direction.
- Sample the final approach and first part of the ramp on one continuous clock. Compare unwrapped yaw, quaternion angular speed and world positions. A change of pivot can jump the rear axle sideways even with smooth rotation. Compare successive lateral velocities. Use actual time intervals when the contact step is shorter.
- Check that a deliberately unfinished spin keeps its direction through contact and the remaining offset diminishes smoothly. Zero angular speed at contact is only appropriate when the reference settles there. Test a deliberately straight landing as a separate case.
- Measure each interior elbow angle through recovery. After the intended reach, compare each angle with the smallest preceding angle in that window to catch an unintended second extension. Inspect the animation at normal speed before deciding whether a change matters.
- Keep replay and gameplay on the same rig. Compare scores, collision outcomes and exit speeds with identical inputs. Separate the rendered frame angle from the scored trick. Label game measurements, artist choices and uncertain source observations.

Rider-specific direction, distance and time to settle belong in the receiving project's record. An obscured landing does not establish a universal offset or prove tyre slip.
