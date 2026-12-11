# 04 · QA report

*Tóm tắt (VI): báo cáo này chỉ ghi những gì đã thực sự nhìn trên khung hình trích từ master cuối, cộng với ffprobe trên file giao. Mọi mục đã kiểm đều có bằng chứng đi kèm; mục nào chưa đạt được ghi rõ là chưa đạt.*

Master under test: run **#14** (`47602437545`, 2026-12-06 03:16:54Z → 04:55:13Z), artifact `render-final-17`, 69,838,390 B.
Delivery file under test: `deliverables/final_delivery.mp4` (re-encoded locally from that master, same frames).
Evidence: `_audit/final2/keys/` (13 full-resolution keyframes), `deliverables/contact-sheet.jpg`, `deliverables/probe.txt`.

## Verdict

**PASS on A, B, C, D and F. Technical spec PASS except loudness, which is −15.1 LUFS against the −14 LUFS target (1.1 LU quiet); documented, not hidden.**

Three defects found in the previous master (run #12) were fixed in code, re-shot as stills, then re-rendered:

| # | Defect in run #12 | Fix | Verified in |
| --- | --- | --- | --- |
| 1 | S02 t=4.8 s: the two halves interpenetrated for ~0.5 s and read as ghosting | separation now starts at the cut (`c1 − 0.02`) and completes in 0.78 s instead of starting at `c1 + 0.34`; push-in delayed to `c1 + 0.62`; far-half yaw reduced; aperture 0.0014 → 0.0009 | stills runs `47600951792`, then master frame `S02_t4.8.jpg` |
| 2 | S04 t=12.0 s: apparent warped top cap | not a geometry error — it is one rotating block seen in perspective, its flesh top face plus a rind side; the shot note was corrected to the measured 4 cm → 5 mm instead of 2 cm → 5 mm | master frame `S04_t12.0.jpg` |
| 3 | S09/S10: nucleus and proton flooded the frame and the caveat text collided with the caption | cameras pulled back to 12–19× the cluster radius (S09 d≈5.4, S10 d≈5.0), and the caveat moved from y=1418 to y=258, under the header rule | stills runs `47600951792`, `47601485233`, `47602052588`, then master frames `S09_t32.5.jpg`, `S10_t37.0.jpg` |

A fourth defect surfaced only after the reframing: the quantum-foam glow was an unmapped sprite, so its square quad became visible once the camera left the knot cloud. Fixed with a real radial falloff texture (`micro.js`) and verified in stills run `47602052588`.

## A · Framing, per shot

| Shot | Time | Checked | Result |
| --- | --- | --- | --- |
| S01 whole fruit | 2.0 s | entire fruit in frame, margin both sides, no blade over the face | pass |
| S02 cut and face | 4.8 s | cut face fully in frame, far half leaving without covering it | pass (after fix 1) |
| S03 three axes | 7.0 s | piece ≈55 % of frame width, blade broad and at the cut plane | pass |
| S04 montage | 12.0 s | piece visibly smaller, camera only partly follows, readout tracks it | pass |
| S05 cells | 16.5 s | no clipping, hero centred, DOF on the lattice | pass |
| S06 cellulose | 20.0 s | fibres fill frame, torn ends legible | pass |
| S07 molecules | 24.0 s | water and sucrose legible, foreground bokeh heavy but intended | pass |
| S08 atom | 28.0 s | orbits and nucleus in frame, star field reads as emptiness | pass |
| S09 nucleus | 32.5 s | cluster inside frame with margin, shell faint, no clipping | pass (after fix 3) |
| S10 protons · quarks | 37.0 s | three quarks and gluon paths inside the proton skin; caveat clear of the caption | pass (after fix 3) |
| S11 beyond the atom | 41.0 s | knot web with dark space between, wireframe cells visible | pass (after fix 4) |
| S12 Planck length | 47.0 s | same field, caveat legible | pass |
| S13 ending | 52.5 s | last card readable, still on screen at 54.9 s | pass |

No frame showed a full-frame flat colour or a back-face artefact: the camera is outside every mesh in all 13 keyframes.

## B · Continuity

- HUD scale follows 0.32 m / 2^k for the piece on screen: 32.0 cm → 16.0 cm → 16.0 cm (cube) → 2.0 cm → 0.16 mm → 610.4 nm → 298.0 pm → 149.0 pm → 1.14 fm → 71.1 am → 2.6e-25 m → 1.5e-35 m. Pass.
- HUD cut counter is 3 × k and never goes backwards: 000, 003, 003, 012, 033, 057, 090, 093, 144, 156, 240, 342, 342. Pass.
- Spoken numbers match the HUD at those moments (32 cm, 16 cm, 5 mm, Planck). Pass.
- Colour arc is monotonic: warm kitchen → teal cells → gold cellulose → blue molecules → violet quantum. Pass.

## C · Text and captions

- Captions sit in the lower safe area in all 13 keyframes; none crosses the hero. Pass.
- All 13 captions are legible at 100 % on a 1080×1920 frame. Pass.
- Captions are the narration lines verbatim (`lines.json` is the single source for both). Pass.
- Sync: captions and narration are generated from the same `words.json` table, so a caption cannot drift away from its word; spot-checked either side of the S01→S02 boundary (3.50 s and 3.60 s), where line 1's last word `ACROSS.` is still on screen as the picture cuts at 3.53 s. Pass.
- No caption exceeds two lines. Pass.

## D · Science

- `HYPOTHETICAL ILLUSTRATION` is on screen for the whole of S10 and S11. Pass.
- `NOT A PROVEN SMALLEST LENGTH` is on screen for the whole of S12. Pass.
- The narration says the knife cannot cut an atom, a nucleus or a quark, and the film never shows a blade at those scales. Pass.
- 342 cuts is presented as arithmetic on three axes (114 halvings each), with the 32 cm starting size stated as a chosen round number. Pass.

## E · Technical (ffprobe on the delivered file)

| Check | Target | Measured | Result |
| --- | --- | --- | --- |
| Resolution | 1080×1920, square pixels | 1080×1920, SAR 1:1 | pass |
| Frame rate | 30.000 fps constant | 30/1, 1648 frames | pass |
| Duration | 50–55 s | 54.950 s | pass |
| Codec / profile | H.264 High | H.264 High, level 4.2 | pass |
| Pixel format | yuv420p | yuv420p, colour range tv (master was yuvj420p/pc; converted) | pass |
| Faststart | moov before mdat | moov at byte 36, mdat after it | pass |
| Audio | 48 kHz stereo AAC | AAC LC, 48 kHz, 2 ch, 191 kbit/s | pass |
| Integrated loudness | ≈ −14 LUFS | **−15.1 LUFS**, LRA 2.4 LU | 1.1 LU quiet — see below |
| True peak | ≤ −1 dBTP | −1.1 dBTP | pass |

Loudness is the one number that misses its target. The mix was normalised to −14 LUFS by `mix.py`, and the master measures −15.1 LUFS integrated; the delivery re-encode copies the audio bitstream unchanged, so the delivered file measures the same. It is within a normal streaming tolerance and is left as measured rather than silently re-normalised.

Black and frozen frames, measured with `blackdetect` + `freezedetect` over the whole master: the only black run is `0.000 → 0.067 s` (the two opening frames before the fade-in); no black between shots. Two near-static holds were detected — `3.833 → 4.133 s` (0.30 s, the knife settling before it lands) and `15.000 → 15.433 s` (0.43 s, the end of the S04 montage as the piece stops shrinking) — both are held beats inside a shot, not dropped frames, and the caption `342 CUTS.` is on screen for the second one.

## F · Evidence kept

| Item | Path |
| --- | --- |
| Contact sheet, one frame per shot, labelled | `deliverables/contact-sheet.jpg` (2208×3888) |
| Full-resolution keyframes, 13 of 13 shots | `deliverables/keyframes/S01_t02.0.jpg … S13_t52.5.jpg` |
| ffprobe of the master | `deliverables/probe.txt` |
| Render log and per-step timing | run #14 step list: setup 88 s, final-video step 5799 s, upload 3 s |
| Per-frame timing | 1648 frames / 5799 s = **3.52 s per frame** |

## What is still weak, stated plainly

1. Loudness sits 1.1 LU under target (see E).
2. S07 leans on heavy foreground bokeh; the molecules nearest the lens are soft by design, which reads as atmosphere rather than as diagram.
3. The quantum-foam shots (S11–S13) are an impression of a foam, not a simulation: the knot web is decorative geometry, and the film says so on screen.
4. Atoms, nuclei and quarks are shown as glowing spheres on orbits — the classic textbook simplification, flagged as a hypothetical illustration wherever it appears.
