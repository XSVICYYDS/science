#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把「中考复习资料/新建文件夹」里的嵌套资料导入站点 static/download。

特性：
- 保留原始目录层级，统一改写成站点内的语义目录（英语/试题、英语/听力、科学/课件 ...）
- 按 MD5 去重：站点已有同一份文件、或源目录内重复的副本，一律跳过
- 支持 Windows 长路径（>260 字符）
- 只复制，不删除；可重复执行（幂等）

用法：
    python tools/import_extra.py                 # 正式复制
    python tools/import_extra.py --dry-run       # 只打印计划，不写文件
"""
import argparse
import hashlib
import os
import shutil
import sys
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(BASE, 'static', 'download')
DEFAULT_SOURCE = os.path.join(os.path.dirname(BASE), '中考复习资料', '新建文件夹', '新建文件夹')

# 明显不是学习资料的杂项
SKIP_EXT = {'.tmp', '.ini', '.bat', '.exe', '.lnk', '.db'}
SKIP_NAMES = {'desktop.ini', 'thumbs.db'}


def wp(path):
    """Windows 长路径前缀"""
    if os.name != 'nt':
        return path
    p = os.path.abspath(path)
    if p.startswith('\\\\?\\'):
        return p
    if p.startswith('\\\\'):
        return '\\\\?\\UNC\\' + p[2:]
    return '\\\\?\\' + p


def md5(path):
    h = hashlib.md5()
    with open(wp(path), 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def map_target(rel):
    """源相对路径 -> 站点相对路径（相对 static/download），无法归类返回 None"""
    parts = rel.split(os.sep)
    top = parts[0]

    if top == '科学':
        if len(parts) < 3:
            return None
        sub = parts[1]
        if sub == '九上第四单元':
            return os.path.join('科学', '课件', '九上第四单元', *parts[2:])
        if sub == '图片':
            return os.path.join('科学', '图片', *parts[2:])
        if sub == '知识小测':
            return os.path.join('科学', '知识小测', *parts[2:])
        return None

    if top == '英语':
        if len(parts) < 3:
            return None
        sub = parts[1]
        if sub.startswith('2026秋'):
            if len(parts) < 4:
                return None
            kind = parts[2]
            if kind == '1.教用ppt课件':
                return os.path.join('英语', '课件', '教用PPT', *parts[3:])
            if kind == '2.教用Word':
                return os.path.join('英语', '课件', '教用Word', *parts[3:])
            if kind.startswith('3.'):
                return os.path.join('英语', '试题', *parts[3:])
            if kind == '试卷听力音频':
                return os.path.join('英语', '听力', '试卷音频', *parts[3:])
            if kind == '特殊字体包':
                return os.path.join('其他', '字体包', *parts[3:])
            return None
        if sub == '单词':
            return os.path.join('英语', '听力', '单词音频', *parts[2:])
        if sub == '听力':
            return os.path.join('英语', '听力', '作业本', *parts[2:])
        if sub.startswith('精彩三年'):
            return os.path.join('英语', '听力', '试卷音频', *parts[2:])
        return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', default=DEFAULT_SOURCE, help='嵌套资料源目录')
    ap.add_argument('--dry-run', action='store_true', help='只打印计划')
    args = ap.parse_args()

    src = args.source
    if not os.path.isdir(src):
        print('源目录不存在:', src)
        return 1

    # 站点已有文件的哈希
    known = {}
    for name in os.listdir(DEST):
        p = os.path.join(DEST, name)
        if os.path.isfile(p):
            known[md5(p)] = 'static/download/' + name

    plan, skipped, unmapped = [], [], []
    for dp, dirs, files in os.walk(src):
        dirs.sort()
        for f in sorted(files):
            sp = os.path.join(dp, f)
            ext = os.path.splitext(f)[1].lower()
            if f.startswith('~$') or f.lower() in SKIP_NAMES or ext in SKIP_EXT:
                skipped.append((os.path.relpath(sp, src), '杂项文件'))
                continue
            rel = os.path.relpath(sp, src)
            target = map_target(rel)
            if not target:
                unmapped.append(rel)
                continue
            h = md5(sp)
            if h in known:
                skipped.append((rel, '重复：' + known[h]))
                continue
            known[h] = 'static/download/' + target.replace(os.sep, '/')
            plan.append((sp, target, os.path.getsize(sp)))

    total = sum(p[2] for p in plan)
    print('源目录:', src)
    print('待导入 %d 个文件，共 %.1f MB；跳过 %d 个' %
          (len(plan), total / 1048576.0, len(skipped)))
    if unmapped:
        print('未归类 %d 个（已忽略）:' % len(unmapped))
        for r in unmapped[:10]:
            print('   ?', r)

    if args.dry_run:
        for sp, t, s in plan[:40]:
            print('   + %s  (%.1f MB)' % (t, s / 1048576.0))
        if len(plan) > 40:
            print('   ... 其余 %d 个' % (len(plan) - 40))
        return 0

    t0 = time.time()
    done = 0
    for sp, t, s in plan:
        dp = os.path.join(DEST, t)
        os.makedirs(wp(os.path.dirname(dp)), exist_ok=True)
        if os.path.exists(wp(dp)):
            base, ext = os.path.splitext(dp)
            n = 2
            while os.path.exists(wp('%s_%d%s' % (base, n, ext))):
                n += 1
            dp = '%s_%d%s' % (base, n, ext)
        shutil.copy2(wp(sp), wp(dp))
        done += 1
        if done % 25 == 0 or done == len(plan):
            print('  已复制 %d/%d  %.0fs' % (done, len(plan), time.time() - t0), flush=True)

    print('\n完成：复制 %d 个文件，%.1f MB，耗时 %.0fs' %
          (done, total / 1048576.0, time.time() - t0))
    if skipped:
        print('跳过明细（前 15 条）：')
        for r, why in skipped[:15]:
            print('   -', r, '|', why)
    return 0


if __name__ == '__main__':
    sys.exit(main())
