# R03 native character archive

This is a reusable Blender character library checkpoint, not a final-film approval. It was built without rendering from the complete current source identity `c00a000c0608cb7785fe958409a285f58659e25b10d4fcaff531a9f76dd827c9`.

## Contents and provenance

`qa/r03/archive_character_library.py` constructs each of the 23 actual production shot contexts with `build_v3.build_shot`, then saves the character collections, native actions, shot camera and all embedded source snapshots. The resulting ZIP contains 18 compact `.blend` archives plus a complete manifest. Shots with no main-beauty character are explicitly recorded; hero auxiliary plates are saved separately with their real production auxiliary context.

The snapshots include the Character Bible, pose support data, view/hand/expression systems and `highfive_final_step.py`. This closes the earlier `save_art_library` snapshot omission without modifying frozen production source or replacing the historical `film_library_e` assets.

Each archive carries native baked frame states and a context text block identifying its frame interval, camera and external support bindings. The full manifest records the 51 dependency hashes, quality identity, per-file sizes and SHA256 hashes. Native library header readback and final ZIP CRC checks passed. No beauty render was made for this preservation task.

## Loading and reuse

Append or link the relevant shot character collection and its camera from the corresponding `.blend`. Keep the original frame interval and native actions when replaying that authored shot. The archive is deliberately compact: its character curves, materials, actions, hidden B support data and camera are retained; the full car/architecture environment is rebuilt from the recorded production entry point when needed.

The bound pushing arms use the actual original `Object_4` car outer surface. A blank scene or another car cannot automatically provide the same contact. For changed surroundings, rebuild the actual shot context or independently author a new contact drawing and support guide; do not treat the old camera-facing arm cards as volumetric limbs or retarget them by arbitrary deformation.

## Checkpoint artifact

- File: `DREAM_HOUSE_V2_R03_CHARACTER_LIBRARIES.zip`
- Size: 10,585,930 bytes
- SHA256: `4d754c33d3538c6ba861358bdbf63d0f8475328af48f3a35947700c67842f027`
- Manifest SHA256: `49cc4c3e88ea9bc53b3e4a70b73ba842d9a9542bf9a43f83b29cbc2ff72e1403`
- Current scratch directory: `/workspace/scratch/231011631f2a/r03_character_library/`

Root will publish the compact binary checkpoint after the final production source is frozen. If the collected terminal-gesture corrections change S01/S04, rebuild the affected archive from that final source identity and retain this c00 checkpoint as historical evidence.
