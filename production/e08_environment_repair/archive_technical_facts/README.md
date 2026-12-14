# Actual E08 archive: technical recovery facts

Recovered artifact **16750763637**, `uphill-49277233998-environment-20-1`, from **run 49277233998**, attempt 1. Its source is **ded5aa7f4ed2be0068571355abf961dcfb0b6ff0** on `pip-uphill-environment-20261214`. This is the E08 `environment-20` worker archive, not a combined E06/E07 recovery and not the assembled full film.

Recovered files are in `/workspace/scratch/96cf9fbbbff1/results/production_e08/environment-20`. `TECHNICAL_FACTS.json` contains the inventories, checks and original file hashes; `ARTIFACT_SOURCE.json` records the connector-returned artifact metadata.

## Identity and byte pairing

| Item | Observed result |
|---|---|
| ZIP | 58,016,972 bytes; 25 unique members; CRC check found no corrupt member |
| ZIP SHA-256 | `4deaf20834b0aaf6263606a4c72246375b702eedab1f814bf17f409bc6eac84e` |
| Blend SHA-256 | `0c1dcde934eafc8bb6dc99c43d58ec919cd512d68013c353f9fed02ec89a6c6a` |
| Timeline SHA-256 | `e8287d0e40934dcbfe965c96d168d257e1de7d10faaee27322dc7ec13e2426e1` |
| Source binding | Artifact run head, worker receipt and timeline all identify the exact E08 source above. All **30** receipt source-file hashes match that Git commit; timeline source hashes equal receipt source hashes. |
| Pairing | Actual blend hash matches both receipt and timeline; actual timeline hash matches receipt. |
| Preservation | All **25 extracted files** have identical hashes before and after inspection. |

## Native archive and interaction data

The actual blend loaded successfully in **Blender 4.3.2**, with script auto-execution disabled. It records `actor_free=true`, **F1–454**, **24 fps**, **1080×1920 at 100%**, Cycles and 32 samples. Film duration is **18.916667 seconds**; F454's start time is 18.875 seconds.

The timeline contains exactly **454 ordered frame records**, each with **38 targets**, **40 dynamic objects** and its camera data, covering **24 shots**. No missing frame/target/object keys, incorrect frame times or non-finite values were found. Its declared authoritative transform owner remains `uphill.scene.evaluate`; no owner was invoked during this inspection.

The scene has **3,999 objects**: 3,080 meshes, 615 curves, 206 empties, 96 font objects, one light and one camera. All names, types, parents, data names and material assignments match the timeline inventory. There are 120 materials and 40 actions. The single camera, **`Uphill.Camera`**, has baked object and camera-data actions spanning F1–454.

The **20 vehicle roots** include `Mercedes190E.HERO`, `Gray pickup.SPEAKER_BED` and `Pink Skyline.R34`. The 38 targets comprise **30 Empty targets plus 8 explicit samples on existing window meshes**; all declared parents and owners are present. Dynamic roles are 20 vehicle roots, 3 steering controls, 1 gear control, 3 pedals, 4 road wheels and 9 smoke objects. Detailed target names and coordinate samples are in the JSON.

At the **saved F1 playhead**, the loaded camera, every dynamic world transform/visibility value and all target world positions agree with the paired timeline; measured maximum numeric difference is zero. No frame replay, source reconstruction or future context binder was used. This is not a claim that every frame's geometry has been independently evaluated or visually reviewed.

## Resources and obvious contamination flags

All **7 image resources are packed**, and the remaining font is Blender's builtin font. No unavailable resource or linked external library was found. No obvious actor/character/Cel names, armature/Grease Pencil objects, image empties, camera background images, movie/reference-named resources, compositor media inputs, sequence strips or embedded text blocks were found. This scan covers inventory and references; it does not perform semantic classification of packed texture pixels.

The worker includes finished and retained-native images for **F20, 40, 60, 80, 100, 120, 375, 395, 415 and 435**. Their bytes match the receipt hashes. These ten outputs do not constitute the complete 454-frame film.

## Status and limits

This report records technical facts only. Receipt and timeline visual status remain **`NOT_REVIEWED`**. Source-observed versus inferred gear/pedal conditions remain unchanged in the timeline; target positions do not assert actor contact. No render, scene save/rebuild, actor integration, frozen-context binding, environment freeze or approval was performed. Full-film assembly was neither inspected nor claimed complete.
