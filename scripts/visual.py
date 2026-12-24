import math
import os
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R, K, W, Y, G = '#cd3024', '#181818', '#fffefd', '#ffda15', '#69645e'
root = Path(os.getenv('P', Path.home() / 'workspace/production-video'))
fonts = sorted((root / 'fonts').rglob('*.ttf'))
A = os.getenv('REELS_FONT') or next((str(p) for weight in ('poppins-extrabold', 'poppins-bold', 'poppins-black')
                                     for p in fonts if p.stem.lower() == weight), 'DejaVuSans-Bold.ttf')
J = os.getenv('REELS_CJK')


@lru_cache(64)
def font(size, face=A):
    try:
        return ImageFont.truetype(face, size)
    except OSError as exc:
        raise ValueError(f'Font tidak tersedia: {face}. Tentukan REELS_FONT atau REELS_CJK.') from exc


def txt(draw, x, y, text, size, color=K, face=A):
    face = font(size, face)
    left, top, right, bottom = draw.textbbox((0, 0), text, font=face)
    draw.text((round(x-(left+right)/2), round(y-(top+bottom)/2)), text, color, face)


def layer(w, h):
    image = Image.new('RGBA', (w, h))
    return image, ImageDraw.Draw(image)


def box(d, x, y, w, h, color, radius=14):
    d.rounded_rectangle((x, y, x+w-1, y+h-1), radius, color)


def dot(d, x, y, radius, color):
    d.ellipse((x-radius, y-radius, x+radius, y+radius), color)


@lru_cache(6)
def card(w, h):
    image, draw = layer(w+160, h+160)
    box(draw, 80, 103, w, h, (70, 42, 18, 32), 32)
    image = image.filter(ImageFilter.GaussianBlur(23))
    box(ImageDraw.Draw(image), 80, 80, w, h, W, 32)
    return image


def clamp(x):
    return max(0, min(x, 1))


def ease(x):
    return 1 - (1-clamp(x))**3


def put(im, a, x, y, t=1, ang=0):
    if t < 0:
        return
    q = clamp(t/.36)
    y += round((1-q)**3*115)
    if q < 1:
        k = 1 + 2.4*(q-1)**3 + 1.4*(q-1)**2
        k = .79 + .21*k + .07*math.sin(q*math.pi)
        a = a.resize((int(a.width*k), int(a.height*k)), Image.Resampling.BILINEAR)
    if ang:
        a = a.rotate(ang, Image.Resampling.BICUBIC, expand=True)
    im.paste(a, (round(x-a.width/2), round(y-a.height/2)), a)


def paper():
    image = Image.new('RGB', (1080, 1920))
    rng = np.random.default_rng(21)
    x = np.arange(1080, dtype='f')
    for top in range(0, 1920, 96):
        y = np.arange(top, top+96, dtype='f')[:, None]
        grain = rng.normal(0, 1.25, (96, 1080)).astype('f')
        for i, j in [(810, 1150), (40, 1490), (150, 460)]:
            grain -= 9*np.exp(-((x-i)**2 + (y-j)**2)/42000)
        rgb = grain[:, :, None] + np.array([244, 241, 235], dtype='f')
        image.paste(Image.fromarray(rgb.clip(0, 255).astype('uint8')), (0, top))
    return image


bg = paper()


@lru_cache(16)
def label(z):
    image, draw = layer(900, 66)
    left, right = z.split('|')
    w = int(font(29).getlength(left)) + 39
    width = font(28).getlength(right)
    if w + 17 + width > image.width:
        raise ValueError(f'Label terlalu panjang: {z}')
    box(draw, 0, 9, w, 46, R, 9)
    txt(draw, w/2, 32, left, 29, W)
    txt(draw, w+17+width/2, 32, right, 28, G)
    return image


@lru_cache(6)
def tile(z, name, sub):
    image = card(428, 305).copy()
    draw = ImageDraw.Draw(image)
    if J:
        txt(draw, 294, 188, z, 123, K, J)
        txt(draw, 294, 286, name, 34, R)
    else:
        txt(draw, 294, 216, name.replace(' ', ''), 100, R)
    txt(draw, 294, 330, sub, 31)
    return image


@lru_cache(128)
def layout(text):
    words = text.split()
    for size in range(53, 27, -1):
        widths = [round(font(size).getlength(w))+29 for w in words]
        width = sum(widths) + 9*(len(words)-1)
        if width <= 926:
            return size, widths, (1080-width)//2
    raise ValueError(f'Pecah caption: {text}')


def caption(im, t, cues, starts):
    index = bisect_right(starts, t)-1
    if index < 0:
        return
    text, times = cues[index]
    active = bisect_right(times, t)-1
    size, widths, x = layout(text)
    draw = ImageDraw.Draw(im)
    for k, (word, w) in enumerate(zip(text.split(), widths)):
        if k > active:
            break
        y = 1310 + int(20*(1-ease((t-times[k])/.15)))
        box(draw, x, y, w, 80, Y if k == active else '#333132', 13)
        txt(draw, x+w/2, y+40, word, size, K if k == active else W)
        x += w+9
