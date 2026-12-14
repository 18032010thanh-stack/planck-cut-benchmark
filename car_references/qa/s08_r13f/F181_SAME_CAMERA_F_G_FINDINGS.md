# Actual F181 and the same-camera G comparison

**F181 remains open; the G whole-upper sky field is rejected.**

The F native frame is from GitHub run49226258338, source9071eb2e8446868e9f75761c3f078b081e809a13, exact zero-based181 (7.541667s). Artifact ZIP SHA/CRC, PNG and immutable job/frame bindings pass. The720×1280,32sample camera matrix agrees with the frozen21.5009096mm candidate within4.77e−7. All15 packed image payloads and decoded hashes are exact after reopen, with no unpacked external resource. Full receipt identifiers and hashes are in ACTUAL_F181_REVIEW.json.

F and G have byte-equal camera receipts, identical vehicle transform, paint parameters, source vehicle hash, SUN direction, and recorded static-context/motion-blur profiles; each has267 objects. Their material-slot/camera-branch sentinels contain process pointers, so those sentinel hash differences are not treated as material/graph changes. G has native components, while F does not; complete cross-run scene fingerprint equality is therefore not claimed.

At the same unobscured road patch, x200:420/y1000:1180 in720×1280 coordinates, the exact source averagesRGB139/84/53 and display luma93.52. F averages48/38/28 and39.18; G averages31/13/1 and15.81. G is59.65% lower than F in this display-coded luma measure. This is neither a similarity percentage nor a linear irradiance measurement. The upper sky patch differs by only0.00985 mean8bit channel units, with97.116% exact RGB pixels, while ground and facade lighting change strongly.

F's new camera/context retains the intended car composition more closely than D, but the hood stays broadly pale, the road is too dark/cool, the skyline is sparse and blocky, and cloud morphology differs. D→F is a joint camera/road/context change, so it is not an isolated sky comparison. G removes much of the pale hood but produces severe ground/facade darkening and a yellow cast. These same-camera images confirm the earlier G rejection.

K must be judged against this F baseline and the exact source. Retaining F brightness is insufficient because F is already too dark. K181's native components should separate world transport from the unchanged dark road material before another material change. Connected144–185 motion remains required. Actor absence and actor-hidden surfaces are excluded from ENV scoring. No visual pass, motion pass or similarity percentage is claimed.

Private exact-frame boards remain in scratch: evidence/r13f/PRIVATE_SOURCE_F_G_TRIPLE_F000181.jpg and PRIVATE_SOURCE_D_F_TRIPLE_F000181.jpg. No original-reference raster derivative is published with this report.
