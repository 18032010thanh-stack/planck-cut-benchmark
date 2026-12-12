"""Five authored UV repaints of the existing licensed character head.

This edits an existing model's texture. No reference pixels, generated images or
new model geometry are used. Facial poses: reject, delight, smile, shock, grimace.
"""
from PIL import Image, ImageDraw
from pathlib import Path

P = Path(__file__).parent / 'assets'
for who, skin in [('hero', (232, 165, 141)), ('friend', (195, 137, 85))]:
    image = Image.new('RGB', (5120, 1024), skin)
    for j in range(5):
        d = ImageDraw.Draw(image)
        ox = j * 1024

        def polygon(points, color):
            d.polygon([(ox+x, y) for x, y in points], fill=color)

        def line(points, color=(12, 8, 5), width=22):
            d.line([(ox+x, y) for x, y in points], fill=color, width=width, joint='curve')

        def ellipse(box, color):
            d.ellipse((ox+box[0], box[1], ox+box[2], box[3]), fill=color)

        def arc(box, start, end, width=24):
            d.arc((ox+box[0], box[1], ox+box[2], box[3]), start, end, fill=(10, 6, 4), width=width)

        polygon([(805, 0), (1024, 0), (1024, 1024), (775, 1024)], tuple(int(x*.93) for x in skin))
        polygon([(0, 0), (1024, 0), (1024, 112), (690, 96), (514, 165), (360, 104), (0, 124)], (45, 24, 16))
        if j == 4:
            polygon([(165, 280), (204, 246), (362, 355), (350, 398), (304, 374)], (12, 8, 5))
            polygon([(638, 355), (802, 246), (841, 280), (704, 374), (650, 398)], (12, 8, 5))
            line([(182, 445), (270, 403), (364, 447)], width=34)
            line([(638, 447), (728, 403), (818, 445)], width=34)
        elif j == 0:
            arc((178, 240, 365, 350), 188, 337, 33)
            arc((640, 240, 827, 350), 202, 352, 33)
            arc((172, 320, 376, 463), 0, 180, 27)
            arc((630, 320, 834, 463), 0, 180, 27)
        else:
            arc((178, 240, 365, 350), 188, 337, 33)
            arc((640, 240, 827, 350), 202, 352, 33)
            if j == 2:
                arc((172, 320, 376, 463), 0, 180, 27)
                arc((630, 320, 834, 463), 0, 180, 27)
            else:
                ellipse((205, 345, 367, 515), (12, 8, 5))
                ellipse((638, 345, 800, 515), (12, 8, 5))
                ellipse((248, 363, 306, 422), (255, 255, 250))
                ellipse((676, 363, 734, 422), (255, 255, 250))
        line([(480, 459), (466, 535), (513, 548)], tuple(int(x*.55) for x in skin), width=11)
        if j == 0:
            d.rounded_rectangle((ox+280, 603, ox+752, 785), radius=65, fill=(12, 7, 4))
            d.rounded_rectangle((ox+305, 626, ox+727, 757), radius=42, fill=(255, 255, 246))
            arc((312, 639, 718, 744), 0, 180, 12)
        elif j == 3:
            ellipse((398, 608, 630, 832), (12, 7, 4))
            ellipse((449, 745, 591, 809), (139, 57, 52))
        else:
            d.rounded_rectangle((ox+280, 603, ox+752, 785), radius=65, fill=(12, 7, 4))
            d.rounded_rectangle((ox+305, 626, ox+727, 757), radius=42, fill=(255, 255, 246))
            arc((312, 639, 718, 744), 0, 180, 12)
            if j == 4:
                line([(315, 680), (427, 702), (604, 702), (718, 677)], width=13)
                arc((387, 787, 640, 854), 202, 337, 10)
    image.save(P / (who+'_face_paint_r07.png'))

# R08: an additional independently authored repaint, selected only for S16.
# The original two five-expression atlases above are unchanged.
im = Image.new('RGB', (1024, 1024), (232, 165, 141))
d = ImageDraw.Draw(im)
skin=(232,165,141); ink=(12,8,5)
d.polygon([(805,0),(1024,0),(1024,1024),(775,1024)],fill=tuple(int(x*.93) for x in skin))
d.polygon([(0,0),(1024,0),(1024,112),(690,96),(514,165),(360,104),(0,124)],fill=(45,24,16))
d.line([(183,296),(268,311),(371,328)],fill=ink,width=30)
d.line([(632,320),(730,301),(827,294)],fill=ink,width=30)
for x in [0,458]:
 d.ellipse((218+x,351,357+x,474),fill=ink)
 d.rectangle((190+x,335,386+x,402),fill=skin)
 d.line([(188+x,399),(374+x,406)],fill=ink,width=24)
d.line([(480,459),(466,535),(513,548)],fill=tuple(int(x*.55)for x in skin),width=11)
d.arc((316,583,735,730),0,180,fill=ink,width=22)
d.line([(719,669),(749,643)],fill=ink,width=16)
d.ellipse((741,631,759,649),fill=ink)
im.save(P/'hero_face_confident_r08.png')
