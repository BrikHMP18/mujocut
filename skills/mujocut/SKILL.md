---
name: mujocut
license: MIT
description: Direct, render, edit and verify cinematic videos of MuJoCo robotics simulations. Use for automated camera scouting and cuts around logged manipulation events, benchmark trailers, timed on-screen text over an existing cut, synchronized wrist and context camera views, replay-based demonstrations, and silent GIF previews. Preserve physical timing and distinguish measured runs from presentation effects.
---

# MuJoCut

Start with what the viewer must see happen. Identify the object, the constraint, the moment of contact, and the evidence left after the hand moves away. Cut any repeated motion that contributes no new information.

## When the footage already exists

For a trailer script or a title revision, start with the [scriptwriter brief, timing and typography](references/titles.md). Reuse the clean master and the approved mix. When delegation is requested and available, have one scriptwriter subagent return a timed cue sheet while the lead prepares the overlay. Apply approved copy directly. Stop at the script for discussion requests. For audio alone, use [stream copy](references/finish.md#music).

Skip scene inspection and rendering for these edits. If the user takes visual review, perform technical verification only and say so.

For README animations, choose a [titled excerpt](references/finish.md#make-a-silent-readme-loop) for a short story or a [gallery of clean loops](references/finish.md#make-a-readme-gallery) for several tasks.

## Direct a new cut

1. Inspect the actual scene, episode logs, camera names, existing media and intended audience. Record requested limits, titles, credits, music permissions, runtime and aspect ratio. Treat a request for a plan as a stopping point before editing.
2. For a two-finger rigid replay with recorded contact flags or trusted event times, use the [automatic cut workflow](references/capture.md#automatic-cut) to scout views before encoding. Distinguish a bilateral contact candidate from a verified grasp. For other scenes, write a shot list in seconds and integer frames. Give each shot one job. Open with an intelligible wide shot, move toward an interaction, and let the final result occupy the frame. Include the release and withdrawal when they prove success. Use [direction notes](references/direction.md) for task choice, continuity, overlays and pacing.
3. Review stills at approach, contact, release and after release. Check which arm appears on each side of the frame. Confirm contact against events or simulation state. Keep the reference controller, seeds, step size, geometry and scoring intact. If the workpiece shakes, inspect motion relative to the gripper at the physics rate before blaming the video. Report dynamics defects separately. Get approval for benchmark changes.
4. Render clean shots and synchronized sensors. Use the project's verified replay adapter when available. For standalone MJCF and rigid pose tracks see [capture and replay](references/capture.md). Keep one state sample per source timestamp for every camera. Save a clean master. Add [timed titles](references/titles.md), camera insets and audio later so edits do not require another rollout.
5. Assemble to a separate file. Use [finishing and delivery](references/finish.md) for crossfades, audio sync, review and packaging. Check the encoded movie at playback size and frame by frame around the decisive actions. A valid container alone cannot demonstrate a successful task.

## Tools shipped here

Resolve paths relative to this skill folder. Python 3.11+, MuJoCo, NumPy, Pillow, FFmpeg with libx264, and ffprobe are sufficient. See [setup](references/capture.md#setup) when using a standalone copy.

- `scripts/render.py` renders an MJCF scene or a time-indexed rigid pose cache. It never runs a project controller. Use a fresh output name.
- `scripts/inspect_video.py` decodes the streams and makes a timestamped review sheet. Use named timestamps at contacts and cuts. Inspect the sheet visually.
- `scripts/direct.py` scores camera visibility on replayed states and writes a shot plan, preview sheet and optional clean cut. Inspect the selected views for continuity and occlusion. Check the exported movie against the event log.

## Handoff

Return the actual local movie, timestamps worth reviewing, tests run and any limitations. Keep rendered masters, personal music and private trajectories outside public source control. A request to render does not authorize publication. For a public example use an approved [silent README loop](references/finish.md#make-a-silent-readme-loop) or explicitly cleared media. Keep a private rebuild kit separate from the reusable skill.
