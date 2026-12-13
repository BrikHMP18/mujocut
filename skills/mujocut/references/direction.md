# Direction notes from an industrial robotics trailer

These are choices that worked on a specific film. Adjust them for the brief.

## What earns screen time

- A slow approach across several operating cells communicates scale. A single continuous move toward the first workpiece also establishes where the robot sits. A second shot of the same approach can cost more attention than it adds.
- Show a complete action once. In the rotary peeler, hold the close view as the jaws open, the hand clears and the artichoke remains inside a moving pocket. An earlier cut stopped just before the release. Adding the release mattered more than reaching a one-minute target.
- When a second embodiment does the same job, change the information. Show the Panda carrying the shaft from the right. Cut to the last three seconds of a left KUKA placement. Choose the physical arm and confirm its screen direction. Never mirror a recording to imply a different arm.
- Prefer a visible mechanism. On the roller jig, show the blank arriving flat and then the walls rising under pressure. Preserve the distinction between assisted and bare-bench runs. Label the assisted setup.
- Put the most visually legible operations first. Save repetitive packing for a late comparison between two robots. End with a wide pullback that shows the variety the viewer now recognizes.

## A concrete edit decision list

The 62-second DeployBench cut used 30 fps. Each entry starts at the beginning of its dissolve. The first shot includes the opening title. Each incoming clip overlaps by 24 frames.

| Start | Frames used | What changes |
|---|---:|---|
| 0.0 s | 387 | 13 × 8 floor, brief light and finish changes, then one YAM placement |
| 12.1 s | 369 | Panda pair, right-arm transfer |
| 23.6 s | 114 | Left KUKA release and withdrawal |
| 26.6 s | 204 | ALOHA roller jig, two real-time excerpts |
| 32.6 s | 204 | Screw sorting with alternating hands |
| 38.6 s | 189 | UR5e packing |
| 44.1 s | 204 | FR3 Duo packing, skip the first 16 source frames |
| 50.1 s | 357 | 9 × 13 rooms, 17 finish changes, final title |

Preview the in and out frames. Early versions accelerated every action to shorten the trailer. The final edit recovered real-time movement by trimming repeated travel. An edited comparison must not imply continuity between different robots.

## Cameras and light

- Keep a consistent world axis and place the working surface below the centre of frame. Review silhouettes against both dark machinery and bright tables. Observe the actual output at thumbnail scale.
- For a brief sensor reveal, retain the full main view. Put left wrist at top left, context in the middle and right wrist at top right. Preserve sensor aspect ratios. Label the actual views, fade them together for about 0.35 seconds, and clear them before the next transition. If a housing hides the top view, change shots or tasks.
- A 1920 × 1080 example uses three 243 px tall views at x = 64, 798, 1424 and y = 44. Wrist widths are 432 px, overhead width 324 px. Use a small lower-edge shadow for readable labels. Check the layout on a phone. Keep gripper contacts visible in the main image.
- Use one coherent lighting state across the frame. A change from a plain floor to a coloured room at the same apparent camera position looks like an accidental cut. Introduce a few changes early, return to neutral before close contact, and leave the strongest variation for the last shot.
- For variant dissolves render both materials at the same time, pose and camera, then blend. Use the simulator's actual material and light controls. Keep labels, warnings and robot identity intact. Identify any styling that exists only in the renderer.
- For a wide montage, replay independently recorded cells under one moving camera. Stagger starts, reuse geometry, cull distant cells and disable contact solving in this display scene only. Never present duplicated actors or a montage as a measurement of parallel training throughput.
