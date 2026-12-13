#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把更新后 docx 中变更的插图同步到 assets/images/questions。

题库的 QB_IMAGES 以「原图 MD5 -> webp 文件名」建立映射。本脚本按 docx 内部
partname 对比新旧文档，找到内容变化的图片，用旧图 MD5 定位站点文件并覆盖，
从而在不改题库编码、不动题干答案的前提下更新插图。

用法：
    D:\\python\\python.exe tools/update_question_images.py \
        --old-dir _backup_download/20261213_131802 \
        --new-dir "C:\\Users\\XS\\Desktop\\中考复习资料"

只处理同时存在于新旧文档、且 partname 相同的图片；新增/删除图片仅报告。
"""
import argparse
import hashlib
import io
import os
import sys

from docx import Document
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(BASE, 'assets', 'images', 'questions')
MAX_W = 1400
QUALITY = 85


def image_map(path):
    doc = Document(path)
    out = {}
    for rel in doc.part.rels.values():
        if 'image' not in rel.reltype:
            continue
        try:
            blob = rel.target_part.blob
        except Exception:
            continue
        out[rel.target_part.partname] = (hashlib.md5(blob).hexdigest(), blob)
    return out


def to_webp(blob, dest):
    im = Image.open(io.BytesIO(blob))
    if im.mode not in ('RGB', 'RGBA'):
        im = im.convert('RGBA' if 'A' in im.getbands() else 'RGB')
    if im.width > MAX_W:
        h = max(1, round(im.height * MAX_W / im.width))
        im = im.resize((MAX_W, h), Image.LANCZOS)
    im.save(dest, 'WEBP', quality=QUALITY, method=6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old-dir', required=True, help='更新前 docx 所在目录（备份目录）')
    ap.add_argument('--new-dir', required=True, help='更新后资料目录')
    args = ap.parse_args()

    old_dir, new_dir = os.path.abspath(args.old_dir), os.path.abspath(args.new_dir)
    names = [n for n in sorted(os.listdir(new_dir))
             if n.lower().endswith('.docx') and os.path.exists(os.path.join(old_dir, n))]
    changed, missing, added, removed = [], [], [], []

    for name in names:
        old = image_map(os.path.join(old_dir, name))
        new = image_map(os.path.join(new_dir, name))
        for part, (old_hash, old_blob) in old.items():
            if part not in new:
                removed.append((name, part))
                continue
            new_hash, new_blob = new[part]
            if new_hash == old_hash:
                continue
            dest = os.path.join(IMG_DIR, old_hash + '.webp')
            if not os.path.exists(dest):
                missing.append((name, part, old_hash))
                continue
            to_webp(new_blob, dest)
            changed.append((name, part, old_hash, os.path.getsize(dest)))
        for part in new:
            if part not in old:
                added.append((name, part))

    print('检查文档 %d 个' % len(names))
    print('更新图片 %d 张:' % len(changed))
    for name, part, h, size in changed:
        print('  ~ %s %s -> %s.webp (%d KB)' % (name, part, h, size // 1024))
    if added:
        print('新增图片 %d 张（题库未引用，未处理）:' % len(added))
        for name, part in added:
            print('  +', name, part)
    if removed:
        print('删除图片 %d 张（保留站点文件）:' % len(removed))
        for name, part in removed:
            print('  -', name, part)
    if missing:
        print('站点未找到对应文件 %d 张:' % len(missing))
        for name, part, h in missing:
            print('  ?', name, part, h)
    return 0


if __name__ == '__main__':
    sys.exit(main())
