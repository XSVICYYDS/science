#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把「中考复习资料」同步到站点 static/download。

用法：
    D:\\python\\python.exe tools/sync_materials.py
    D:\\python\\python.exe tools/sync_materials.py --source "D:\\path\\to\\资料"

规则：
- 只同步 .docx / .pdf，跳过 index.html、*.tmp、~$ 临时文件与子目录。
- 同名文件按大小/修改时间判断，内容不同才覆盖。
- 覆盖前把旧文件备份到 _backup_download/<时间戳>/，不删除任何文件。
- 同步完成后可继续运行 tools/build_materials_manifest.py 重建清单。
"""
import argparse
import hashlib
import os
import shutil
import sys
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SOURCE = os.path.join(os.path.dirname(BASE), '中考复习资料')
DEST = os.path.join(BASE, 'static', 'download')
# 备份放在站点目录之外，避免被一起部署到 GitHub Pages
BACKUP_ROOT = os.path.join(os.path.dirname(BASE), '中考复习资料_旧版本备份')
ALLOWED_EXT = ('.docx', '.pdf')


def is_material(name):
    low = name.lower()
    if low.startswith('~$') or low.endswith('.tmp'):
        return False
    return low.endswith(ALLOWED_EXT)


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def is_identical_copy(name, src):
    """「xxx的副本.docx」与 xxx.docx 内容完全一致时视为重复文件。"""
    if not name.endswith('的副本' + os.path.splitext(name)[1]):
        return False
    base = name.replace('的副本' + os.path.splitext(name)[1], os.path.splitext(name)[1])
    bp = os.path.join(src, base)
    if not os.path.exists(bp):
        return False
    return os.path.getsize(bp) == os.path.getsize(os.path.join(src, name)) and md5(bp) == md5(os.path.join(src, name))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', default=DEFAULT_SOURCE, help='资料源目录')
    ap.add_argument('--clean-duplicates', action='store_true',
                    help='把站点中已存在的重复副本移到备份目录')
    args = ap.parse_args()
    src = os.path.abspath(args.source)
    if not os.path.isdir(src):
        print('源目录不存在:', src)
        return 1
    os.makedirs(DEST, exist_ok=True)

    added, updated, same, skipped = [], [], [], []
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = os.path.join(BACKUP_ROOT, stamp)

    for name in sorted(os.listdir(src)):
        sp = os.path.join(src, name)
        if not os.path.isfile(sp):
            skipped.append((name, '非文件'))
            continue
        if not is_material(name):
            skipped.append((name, '非资料文件'))
            continue
        if is_identical_copy(name, src):
            skipped.append((name, '与原件相同的副本'))
            continue
        dp = os.path.join(DEST, name)
        if not os.path.exists(dp):
            shutil.copy2(sp, dp)
            added.append(name)
            continue
        if os.path.getsize(sp) == os.path.getsize(dp):
            same.append(name)
            continue
        os.makedirs(backup_dir, exist_ok=True)
        shutil.copy2(dp, os.path.join(backup_dir, name))
        shutil.copy2(sp, dp)
        updated.append(name)

    cleaned = []
    if args.clean_duplicates:
        for name in sorted(os.listdir(DEST)):
            dp = os.path.join(DEST, name)
            if os.path.isfile(dp) and is_material(name) and is_identical_copy(name, DEST):
                os.makedirs(backup_dir, exist_ok=True)
                shutil.move(dp, os.path.join(backup_dir, name))
                cleaned.append(name)

    print('源目录:', src)
    print('站点目录:', DEST)
    print('新增 %d 份:' % len(added))
    for n in added:
        print('  +', n)
    print('更新 %d 份:' % len(updated))
    for n in updated:
        print('  ~', n)
    print('未变化 %d 份，跳过 %d 项' % (len(same), len(skipped)))
    if cleaned:
        print('移出重复副本 %d 份:' % len(cleaned))
        for n in cleaned:
            print('  -', n)
    if updated or cleaned:
        print('备份目录:', backup_dir)
    print('站点资料总数:', len([n for n in os.listdir(DEST) if is_material(n)]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
