# 06 · QA plan

*Tóm tắt (VI): danh sách kiểm tra chạy được trên khung hình thật — bố cục từng cảnh, tính liên tục của số liệu, chữ và phụ đề, tính trung thực khoa học, và thông số kỹ thuật của file cuối.*

Run against extracted frames, not against intentions. Tick only what you actually looked at.

## A. Framing, per shot (S01–S13)

- [ ] S01 whole fruit: entire 32 cm fruit inside frame with margin on both sides; no knife blade crossing the face of the fruit.
- [ ] S02 cut and face: the cut face is fully inside frame at the end of the shot; the near half leaves frame without covering the kept half.
- [ ] S03 cube sequence: the current piece is 40–60 % of frame width at the start of each cut; the blade is visible (broad face, not edge-on) and its edge is at the cut plane.
- [ ] S04 montage: the piece visibly gets smaller while the camera only partly follows; the scale readout changes with it.
- [ ] S05–S09 micro worlds: no clipping of the hero object, no camera inside geometry, depth of field focuses the hero.
- [ ] S10–S12 quantum: labels do not sit on top of the subject; the caveat text is legible at 1080×1920.
- [ ] S13 ending: the last card is readable for at least 1.5 s before the final frame.
- [ ] No shot has the camera inside a mesh (check for full-frame flat colour or back-face artefacts).

## B. Continuity

- [ ] HUD scale = 0.32 m / 2^k for the piece actually on screen (+/- one halving).
- [ ] HUD cuts = 3 × k, and the counter never goes backwards.
- [ ] The narration's spoken number matches the HUD at that moment (16 cm, 8 cm, 5 mm, Planck).
- [ ] Colour arc is monotonic: warm kitchen → teal cells → gold cellulose → blue molecules → violet quantum.

## C. Text and captions

- [ ] Captions never overlap the hero subject; they sit in the lower safe area.
- [ ] Every caption is legible at 100 % zoom on a 1080×1920 frame.
- [ ] Caption text matches the narration word for word (no paraphrase drift).
- [ ] Captions are synced within 100 ms of the spoken word.
- [ ] No caption line exceeds two lines.

## D. Science

- [ ] S10/S11 carry `HYPOTHETICAL ILLUSTRATION`.
- [ ] S12 carries `NOT A PROVEN SMALLEST LENGTH`.
- [ ] No claim that a knife can cut an atom, a nucleus or a quark.
- [ ] The 342-cut number is presented as arithmetic, not as a physical process.

## E. Technical

- [ ] Resolution 1080×1920, square pixels.
- [ ] 30.000 fps constant, duration 50–55 s.
- [ ] H.264 High profile, yuv420p, faststart.
- [ ] Audio 48 kHz stereo, integrated loudness ≈ -14 LUFS, true peak ≤ -1 dBTP.
- [ ] No black frames or duplicated frames at shot transitions.
- [ ] File plays end-to-end in a clean player with no seek errors.

## F. Evidence to keep

- [ ] Contact sheet of one frame per shot.
- [ ] Full-resolution keyframes (PNG) for S01, S02, S05, S07, S09, S12, S13.
- [ ] Render log with per-frame timing and total wall time.
- [ ] ffprobe output for the final file.
