#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成站点图标（favicon.ico / PNG / apple-touch-icon / PWA 图标）。

设计沿用站点原有的品牌标识：紫色圆角方块 + 白色「中」字（与 index.html 内联 SVG 一致）。
重新生成：D:\\python\\python.exe tools/make_icons.py
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'icons')

BRAND = (79, 70, 229)      # #4f46e5
BRAND_DARK = (67, 56, 202)  # #4338ca，底部微渐变
FONT_CANDIDATES = [
    r'C:\Windows\Fonts\msyhbd.ttc',
    r'C:\Windows\Fonts\msyh.ttc',
    r'C:\Windows\Fonts\simhei.ttf',
]


def load_font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def base_canvas(size=1024, radius_ratio=0.22, glyph_ratio=0.62, bleed=False):
    """bleed=True 时画满整块（供 iOS / maskable 使用，避免二次圆角留白）"""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if bleed:
        # 垂直渐变，顶部亮、底部深
        for y in range(size):
            t = y / max(1, size - 1)
            color = tuple(int(BRAND[i] + (BRAND_DARK[i] - BRAND[i]) * t) for i in range(3)) + (255,)
            draw.line([(0, y), (size, y)], fill=color)
    else:
        radius = int(size * radius_ratio)
        draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=BRAND)

    font = load_font(int(size * glyph_ratio))
    text = '中'
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    # 视觉居中：字形外框居中，再轻微上移 1.5%
    x = (size - tw) / 2 - box[0]
    y = (size - th) / 2 - box[1] - size * 0.015
    draw.text((x, y), text, font=font, fill=(255, 255, 255, 255))
    return img


def save(img, name, size):
    img.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, name), optimize=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    rounded = base_canvas(1024, radius_ratio=0.22, glyph_ratio=0.62)
    # 小尺寸单独用略小的字号，16/32 px 下留白更多、更容易辨认
    small = base_canvas(1024, radius_ratio=0.24, glyph_ratio=0.54)
    square = base_canvas(1024, glyph_ratio=0.56, bleed=True)

    save(small, 'favicon-16.png', 16)
    save(small, 'favicon-32.png', 32)
    save(small, 'favicon-48.png', 48)
    save(rounded, 'favicon-96.png', 96)
    save(square, 'apple-touch-icon.png', 180)
    save(square, 'icon-192.png', 192)
    save(square, 'icon-512.png', 512)

    ico_sizes = [(16, 16), (32, 32), (48, 48), (64, 64)]
    small.save(os.path.join(OUT, 'favicon.ico'), sizes=ico_sizes)

    for name in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, name)
        print('%-22s %6.1f KB' % (name, os.path.getsize(p) / 1024))
    print('输出目录:', OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
