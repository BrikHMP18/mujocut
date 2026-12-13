# Finish and delivery

## Edit

Work in integer frames. The total is the sum of shot lengths minus the overlap at each cut. At 30 fps the eight shots in the example sum to 2,028 frames. Seven 24-frame overlaps leave 1,860 frames, or 62 seconds. Use a smooth easing curve such as u²(3−2u) for a camera settling into a close view. Apply it to normalized animation time. Leave robot motion on its own clock.

Keep the image full bleed. Set titles over the picture with brief fades, restrained tracking and a local soft shadow or gradient. Avoid permanent black bands. Space Grotesk was used for the example. Retain the font license if distributing a font. Keep arm names readable and avoid repeating a task title for every angle. Verify solver claims against the project documentation, including experimental limitations.

Pillow can draw anti-aliased text and masks over RGB frames. Feed RGB24 directly to FFmpeg at the declared frame rate, convert to BT.709 and encode H.264 with yuv420p. For large scenes keep the number of buffered frames bounded. Render blocks separately, log their durations and check encoder exit codes before reusing a clip. A missing MP4 moov atom often means a writer has not finished or was interrupted.

## Music

Choose a phrase and mark the first strong beat. For beat i use round(fps × (anchor + i × 60 / BPM)). Compute every frame from the anchor to avoid rounding drift. The example used an authorized local recording, 115 BPM, and 17 changes starting at 51.2 seconds. A short crossfade just ahead of the attack preserved the transient. Keep time for the natural ending. A shorter edit needs a new phrase edit rather than speeding up the music.

After checking both sources have the intended length, mux the clean picture and an already encoded AAC mix. Preserve the original sources.

```sh
ffmpeg -n -i picture.mp4 -i mix.m4a -map 0:v:0 -map 1:a:0 -c copy -movflags +faststart master.mp4
ffmpeg -hide_banner -i master.mp4 -vn -af ebur128=peak=true -f null -
python scripts/inspect_video.py master.mp4 frames.jpg --times 1 2 3
```

Check the decoded AAC true peak for clipping. Compare video and audio durations, inspect first and last frames, and confirm audio continues through the last transition. The example measured about −16 LUFS integrated. Treat this as an example, not a delivery specification.

## Review and handoff

- Look for black borders, frozen or duplicate frames, hard exposure jumps and obscured text. Check the decoded streams. A static shot can legitimately contain repeated frames.
- Include the decisive contact, release and motion away from the workpiece on the review sheet. Look at the same interval from all three sensors. Do not certify physics or task success from a montage.
- Save the frame list, camera IDs, pose cache schema and rates, model and code revisions, exact font, encoder flags, hashes of all input files and version information. Separate the shot renderer from the editor. Regenerate a candidate in a clean directory and verify it before replacing the master.
- For a repository preview, choose a few complete gestures and a short finale. Render a silent GIF with a generated palette. Keep the full MP4, original music and raw poses private unless the owner authorizes release. Check the final file size and the actual loop.
- If the user requests parallel work, assign separate owners for capture, edit, audio and verification. Agree on resolution, cadence, shot boundaries and directory ownership. Only one owner assembles and replaces the final output. Limit GPU concurrency.
