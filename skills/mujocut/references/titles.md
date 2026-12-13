# Titles over a clean master

Keep the master, approved audio mix, editable cue sheet and delivery file separate. For a text revision, change the cues and encode once from the clean master. Keep the existing cut, cadence and audio unless the brief changes them. Burned-in letters cannot be removed by adding a new layer. Look for the clean export or rebuild it from cached shots before considering a new simulation.

## Give the scriptwriter a small brief

Once the cut exists, delegate the writing to one scriptwriter subagent when the user requests delegation and the host permits it. The lead can check the media and prepare fonts in parallel. If working alone, use the same brief locally. Skip rewriting when the user already supplied final copy.

> Write the on-screen copy for this robotics trailer. Use the attached shot timings, visible actions, free areas, verified events, audience, language and locked wording. Return only a cue sheet in playback seconds. Give each line an in time, out time, exact text, role, screen anchor and the action that triggers it. Leave quiet intervals. Flag claims you cannot support. Do not edit files, render, or change the cut.

Send the shot list and relevant event times, plus selected frames only if needed. Keep simulation logs, raw trajectories and unrelated repository history out of the brief. If the film is retimed, convert the physical event times to the final playback clock before writing. Preserve the original timestamps for scientific claims.

The lead checks names, units, robot changes and reading time. When the user asks to discuss the script, stop at the cue sheet. Once wording is settled, the lead alone applies the overlays and exports the candidate.

## Write to the action

A 75 s SpaceBench cut used this structure. Adapt durations to the footage.

| Playback | Purpose | Editorial choice |
|---|---|---|
| 0–5 s | Identity | Centre the name above the orbital formation. |
| 5–23 s | Three mistakes | Reveal the consequence as the gripper touches or releases the object. Show “3.71 m/s²” on Mars. Document the slowed fall and its simulated duration in the accompanying notes. |
| 23–25 s | Question | Fade to black. Reveal “Can robots master manipulation” and then “beyond Earth?” |
| 25–27 s | Second card | Clear the question. Centre “We have six missions to test it.” and cut to the first demonstration. |
| 27–67 s | Six successful demonstrations | Let the action explain the solution. Show the mission name once and keep it steady across robot changes. Leave arm names in the technical gallery. |
| 67–75 s | Closing | Echo the opening composition. Stagger the name, research purpose and verified simulator support over the last musical phrase. |

Example cues for the **full cut**. The shorter README loop has its own clock.

| In | Out | Text | Role | Anchor | Trigger |
|---:|---:|---|---|---|---|
| 5.05 | 10.65 | In orbit, even the slightest touch | Setup | Top right | Approach |
| 7.30 | 10.65 | can send a spacecraft tumbling. | Emphasis | Below setup | Contact |
| 27.64 | 31.62 | Free-Drift Capture | Task | Top right | Expert approach |

## Compose around the motion

Choose the quiet area across the entire cue. Follow the paths of the fingers, object, landing site and sensor insets. Keep the anchor steady within a shot. Move it at a cut when the composition changes. In SpaceBench the sky held the orbital copy, the panel left room at lower left, and the falling shield left room at centre left. Leave contact, release and withdrawal legible.

Use one family and a few weights. These Space Grotesk settings are starting points at 1920 × 1080. Scale with the frame, measure the longest line and break it at a natural phrase before shrinking it.

| Role | Size in px | Weight |
|---|---:|---|
| Project name | 150 | Bold |
| Main question | 88–98 | Medium then Bold |
| Setup and consequence | 70–72 | Medium then Bold |
| Mission | 58 | Medium |
| Closing description | 48 | Medium |
| Physical quantities | 42 | Regular |
| Simulator support | 36 | Regular |

When a subtitle disappears, recompose the remaining line. In the final SpaceBench edit, each mission title sits 96 px from the top and 100 px from the clearer side at 1920 × 1080. Check the widest title at full opacity and sample both sides of any camera change during the cue. Keep the same anchor through the transition.

Start with 5% side margins, warm white `#FFFDFA` and a soft dark shadow. Keep the picture full bleed. Fade for 0.34–0.8 s and ease the text upward by about 12 px on entry. For normalized entry time `u`, use `y = target_y + 12 × (1 − u)²`. Let readable lines hold still. Leave some shots free of text.

## Apply the smallest edit

Use the project's title editor when available. Otherwise, this single-cue example uses FFmpeg with `drawtext`, a 1080p clean master and a local font. Use UTF-8 text files with literal expansion for punctuation. For multiple lines, chain the filters in one pass. If the master is silent and a separate matched AAC mix exists, add it as the second input and map `1:a:0` instead of `0:a?`.

```sh
printf '%s' 'In orbit, even the slightest touch' > setup.txt
ffmpeg -n -i clean.mp4 -map 0:v:0 -map '0:a?' \
  -vf "drawtext=fontfile=SpaceGrotesk-Medium.ttf:textfile=setup.txt:expansion=none:fontsize=70:fontcolor=0xFFFDFA:shadowcolor=black@0.75:shadowy=3:x=w-text_w-100:y='73+12*pow(1-clip((t-5.05)/0.5,0,1),2)':alpha='clip(min((t-5.05)/0.5,(10.65-t)/0.5),0,1)'" \
  -c:v libx264 -pix_fmt yuv420p -crf 19 -c:a copy -movflags +faststart candidate.mp4
```

For an audio-only change, [copy the video stream](finish.md#music). For a quick wording check, render only the affected timestamps, preserving the cue clock when seeking. Check duration, frame count, dimensions, audio and decoding before handoff. If the user will review the visuals, skip review sheets and state which technical checks passed. Save the cue sheet, font versions and export command beside the project so the next edit can start here.
