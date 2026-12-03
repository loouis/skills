# Reading an ordinary air from a moving camera

## Separate motion from viewpoint

1. Identify the takeoff, landing and rider's direction of travel. Mark cuts and note which side of the rider the camera can see. Use stationary features at similar depth, such as two trunks beyond a lip, to judge pan, tilt or camera roll. Near trees may shift against the background because of parallax. Avoid treating that shift as rider motion.
2. Compare landmarks **within** each frame. Follow the shoulder line against the grip line, hips against the bottom bracket, helmet against the chest and front wheel against the frame. Translation of the image cancels in these comparisons. Changing perspective still affects them.
3. Use several cues for a bank. One hand dropping under the shoulder, the opposite elbow folding and both wheels swinging to the same side of the pelvis are stronger evidence together than an edge-on wheel alone. A side-to-rear camera move can make a straight bike look as though it turned.
4. Test the competing explanation. Could pan or orbit alone account for the changing arm lengths, bar tilt relative to the shoulders and rear wheel relative to the hip? Compare the order in a second view. Keep the shots separate unless the same take and synchronisation can be established.
5. Recreate only the supported relationships. Compare the animation from a fixed front view, fixed rear view and gameplay camera. A second view can rule out an interpretation even if it cannot determine the exact angle.

## Example from Anthem II

[Mike Aitken, 0:18–0:21](https://www.youtube.com/watch?v=z7Fzx1yRQpk&t=18s). The times below are approximate playback times. The edit just before 0:20 starts a new view at the lip.

| View | What to look for |
| --- | --- |
| Side to rear, 0:18.3–0:19.1 | A compact approach opens into a front-high rise. A tree and the top crop interrupt the view of the body. |
| Rear, 0:19.2–0:19.8 | The bike banks beneath the hips. The front moves down while the rear wheel stays out to the rider's right. The trailing knee folds as the rear tyre rises toward the hips. |
| Front, 0:20.1–0:20.7 | The right elbow folds toward the ribs while the left arm reaches low. Both wheels move to the rider's right beneath a much steadier head and shoulder line. |
| Front, 0:20.7–0:21.3 | The grips return toward level. The chest stays low and both elbows open as the front wheel points down the landing. A slight backward shift of the hips is plausible. The crest hides first contact. |

Do not deduce a spin, release, exact steering angle, spinal curvature or foot pressure from these views. A known lead foot is an independent input. The key timing is that the bank peaks before the rear wheel finishes its sweep.

## Verify an unscored style

Use a visual layer when the request is for ordinary riding. Scale it with the available airtime or jump strength. Taper it when deliberate trick input arrives. Keep heading, velocity, collision, landing forecast and points in the underlying simulation. Keep the head and torso partially independent of the frame.

Run identical input sequences with the layer on and off. Compare the landing, exit speed, rewards, trick name and score. Test a small air, a full pop and late overrides in both directions. Check grip and pedal contact, limb stretch, relative lean and timing of the peaks. Use the [landing checks](landing.md) through roll-out and replay at full speed. Report the observations you matched and the details you estimated.
