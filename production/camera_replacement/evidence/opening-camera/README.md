# Opening camera candidate, F1–26

The one-line patch changes only the opening camera. Eye moves 98mm rearward; lens
widens from34.1 to26mm and aim turns toward the front controls. The local framing
stays constant throughF25; existing hero/queue movement supplies the changing world.

Source F5 andF25 were inspected with video_view; the actual baseline F5/F25 images
were inspected directly. Projection used the cached E06 native geometry, with the
opening neutral gear pose. No scene rebuild, renderer or environment edits occurred.

The complete wheel now projects inside x838..951, y779..1158. Before this change
its projected horizontal bounds were approximately999..1184, mostly outside frame.
Mirror width falls279→173px and gear-base width407→329px. Their height decreases
214→179px and306→253px respectively. Nearest opaque geometry is32.2mm away;
mirror/gear rays reach the intended objects and the wheel ray first meets its rim.

This is a modest compromise: mirror, headrest and gear positions remain about50–80px
from manually identified source landmarks. The native wheel is still more edge-on;
the climate console remains outside the right edge. Camera solutions that recover
the console make the mirror edge-on or displace the driver seat substantially.
Those limits are recorded without moving interior geometry or contact anchors.

Apply only `opening_camera_repair.patch`; it contains no other camera/motion change.
Actual scoped rendering must decide visual acceptance.
