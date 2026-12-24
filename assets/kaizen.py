import math
from PIL import ImageDraw
from visual import G, K, R, W, bg, box, card, clamp, dot, ease, label, layer, put, tile, txt

car, d = layer(920, 370)
d.ellipse((30, 296, 895, 338), '#ded7cc')
p = d.polygon
p([(44, 228), (69, 116), (143, 105), (206, 42), (255, 29), (548, 29), (610, 46), (729, 131), (841, 161), (881, 194), (892, 267), (851, 284), (61, 284)], '#a49f97')
p([(44, 210), (61, 110), (155, 91), (211, 38), (254, 24), (546, 24), (612, 41), (730, 126), (850, 152), (882, 191), (871, 255), (53, 255)], W)
p([(150, 128), (232, 50), (262, 44), (548, 44), (600, 57), (699, 131)], K)
for pts in [[(184, 116), (245, 57), (292, 57), (283, 118)], [(311, 57), (438, 57), (438, 120), (299, 118)], [(467, 57), (548, 57), (592, 70), (669, 120), (470, 120)]]:
    p(pts, '#54636a')
p([(478, 57), (527, 57), (586, 120), (538, 120)], '#74868d')
p([(55, 195), (755, 177), (864, 189), (810, 212), (85, 248)], '#e6e3dc')
p([(56, 125), (132, 128), (157, 164), (53, 157)], R)
p([(744, 153), (852, 164), (872, 185), (785, 180)], K)
box(d, 807, 211, 78, 43, K)
box(d, 622, 117, 56, 25, K)
for i in [328, 494]:
    box(d, i, 154, 48, 9, G)
for i in [212, 704]:
    for r, c in [(87, K), (60, '#444445'), (52, '#c7c8c5'), (39, G), (17, W)]:
        dot(d, i, 254, r, c)
    for n in range(6):
        q = n * math.pi / 3
        d.line((i, 254, i + 47 * math.cos(q), 254 + 47 * math.sin(q)), '#dadbd9', 10)
    dot(d, i, 254, 10, K)

key, d = layer(200, 340)
d.ellipse((42, 10, 158, 126), outline=G, width=13)
box(d, 21, 103, 158, 222, K, 49)
box(d, 34, 116, 132, 195, '#49494b', 40)
for yy in (170, 252):
    box(d, 47, yy - 35, 106, 70, '#27272a', 20)
    d.arc((85, yy - 19, 115, yy + 11), 180, 360, W, 5)
    box(d, 80, yy - 5, 40, 26, W, 6)
    dot(d, 100, yy + 7, 4, K)

door, d = layer(390, 540)
box(d, 17, 0, 354, 530, '#272421', 9)
box(d, 36, 19, 316, 511, '#cf8753', 4)
for yy in [46, 274]:
    box(d, 66, yy, 251, 204, '#af653b', 6)
    box(d, 75, yy + 8, 234, 188, '#da9662', 6)
dot(d, 301, 270, 21, K)
box(d, 237, 261, 73, 16, K)
box(d, 0, 523, 390, 13, K)

closing = []
for i, line in enumerate(['Apa yang mau', 'kamu perbaiki', 'hari ini?']):
    image, draw = layer(850, 152)
    txt(draw, 425, 76, line, 88 if i < 2 else 119, K if i < 2 else R)
    closing.append(image)


def scene(t):
    im = bg.copy()
    draw = ImageDraw.Draw(im)

    def title(text):
        put(im, label(text), 557, 420)

    if t < 5.2:
        title('FAKTA|OTOMOTIF')
        txt(draw, 540, 584, 'KOK BISA', 80)
        txt(draw, 540, 738, 'AWET?', 185, R)
        put(im, car, 540-980*(1-ease(t/.82)), 1030+4*math.sin(4*t))
    elif t < 10.6:
        title('SATU|KATA JEPANG')
        q = t-5.2
        put(im, tile('改','K A I',''), 540-223*ease(q/.55), 795, q)
        put(im, tile('善','Z E N',''), 763, 795, q-.46)
        if q > 1.1:
            txt(draw, 540, 1090, 'KAIZEN' if t >= 9.1 else '•  •  •', int(88+44*ease((t-9.1)/.3)), R)
    elif t < 15:
        title('ARTI|KAIZEN')
        put(im, tile('改','K A I','perubahan'), 317, 810, t-10.6)
        put(im, tile('善','Z E N','baik'), 763, 810, t-12.8)
    elif t < 20:
        title('ARTI|KAIZEN')
        put(im, card(880,520), 540, 850)
        txt(draw, 540, 690, 'PERBAIKAN', 83)
        txt(draw, 540, 789, 'TERUS-MENERUS', 65, R)
        for i in range(9):
            h = int((34+i*21)*ease((t-15-i*.34)/.6))
            box(draw, 165+i*85, 1054-h, 68, h+1, R if i==8 else K, 8)
    elif t < 25:
        title('CONTOH|SETIAP PAGI')
        txt(draw, 540, 602, 'KUNCIKU DI MANA?', 67)
        put(im, key, 540+65*math.sin(t*3), 912, t-20, 17*math.sin(t*3))
        for i, (x,y) in enumerate([(249,826), (805,754), (746,1050)]):
            txt(draw, x, int(y+22*math.sin(t*5+i)), '?', 110+i*17, R)
    elif t < 33.7:
        title('SOLUSI|DEKAT PINTU')
        put(im, door, 340, 876, t-25)
        put(im, card(241,108), 752, 724, t-25.55)
        if t > 25.8:
            dot(draw, 752, 725, 25, R)
        hang = ease((t-28.45)/1.5)
        offset = 1-hang+ease((t-33)/.68)
        swing = 6*math.sin(13*t)*(1-ease((t-30)/1.5))*hang
        put(im, key, 752+445*offset, 880+165*offset, t-28.45, 18*offset+swing)
        if hang > .7:
            dot(draw, 752, 725, 25, R)
    elif t < 35.65:
        title('PAGI|BERIKUTNYA')
        txt(draw, 540, 680, 'BERANGKAT!', 96, R)
        put(im, car, 540+1100*clamp((t-34.58)/1.1)**2, 979, t-33.7)
    else:
        title('GILIRAN|KAMU')
        put(im, card(868,544), 540, 846, t-35.65)
        for i, line in enumerate(closing):
            put(im, line, 540, 716+133*i, t-35.65-i*.44)
    return im
