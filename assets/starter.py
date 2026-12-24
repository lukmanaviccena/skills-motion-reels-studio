import math
from PIL import ImageDraw
from visual import K, R, W, bg, box, card, dot, label, layer, put, txt

phone, draw = layer(300, 470)
box(draw, 0, 0, 300, 470, K, 44)
box(draw, 14, 14, 272, 442, W, 34)
box(draw, 101, 28, 98, 18, K)
phones = [phone.copy()]
for i in range(3):
    box(draw, 29, 90+i*105, 242, 84, '#eeeae3')
    dot(draw, 73, 132+i*105, 22, R)
    box(draw, 114, 124+i*105, 125, 16, K)
    phones.append(phone.copy())

lines = []
for i, word in enumerate(['Matikan', 'notifikasi.']):
    image, draw = layer(850, 150)
    txt(draw, 425, 75, word, 117, R if i else K)
    lines.append(image)


def scene(t):
    im = bg.copy()
    put(im, label('FOKUS|KEBIASAAN'), 557, 420)
    if t < 2:
        txt(ImageDraw.Draw(im), 540, 608, 'SUSAH FOKUS?', 87)
        count = sum(t > .3*i for i in range(3))
        put(im, phones[count], 540, 944, t, 5*math.sin(t*22))
    else:
        put(im, card(860,448), 540, 828, t-2)
        for i, line in enumerate(lines):
            put(im, line, 540, 740+159*i, t-2-i*.35)
    return im
