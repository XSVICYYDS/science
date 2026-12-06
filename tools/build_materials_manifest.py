#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成资料清单 assets/data/materials.js

扫描 static/download 目录，按文件名归类，输出 window.ZK_MATERIALS。
新增资料文件后重新运行本脚本即可，无需手改 modules.js。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOAD_DIR = os.path.join(ROOT, 'static', 'download')
OUT = os.path.join(ROOT, 'assets', 'data', 'materials.js')

# 精细学科标签（仅同步讲义使用）
SUBJECT_RULES = [
    ('物理', ['功', '杠杆', '斜面', '滑轮', '轮轴', '机械效率', '动能', '势能', '电功', '电功率',
              '电热', '电热器', '内能', '比热容', '热量', '核能', '能源', '动力机械', '交通运输']),
    ('化学', ['酸', '碱', '盐', '硫酸', '盐酸', '氢氧化钠', '金属', '化合物', '有机物',
              '物质的分类', '材料', '化肥']),
    ('生物', ['人体', '传染', '生物', '生命', '生态', '种群', '群落', '遗传', '免疫', '激素',
              '内分泌', '植物', '动物', '非传染', '安全用药', '健康', '病原']),
    ('地理', ['人口', '资源', '可持续发展', '地球']),
]


def classify(name):
    """返回 (group, category)"""
    if any(k in name for k in ['必刷1000', '压轴题100', '模拟卷第', '2000题']):
        return '综合题库', '综合题库'
    if '专项突破' in name or '易错易混淆' in name:
        return '专项突破', '专项突破'
    if any(k in name for k in ['作文', '努力自有']):
        return '作文与励志', '作文与励志'
    if any(k in name for k in ['笔记整理', '期中复习', '电学综合题']):
        return '试卷与笔记', '试卷与笔记'
    if name.startswith('第') and '节' in name:
        for subject, keys in SUBJECT_RULES:
            if any(k in name for k in keys):
                return '同步讲义', '同步讲义 · ' + subject
        return '同步讲义', '同步讲义 · 综合'
    return '其他资料', '其他资料'


def main():
    if not os.path.isdir(DOWNLOAD_DIR):
        print('下载目录不存在:', DOWNLOAD_DIR)
        return 1
    items = []
    for name in sorted(os.listdir(DOWNLOAD_DIR)):
        path = os.path.join(DOWNLOAD_DIR, name)
        if not os.path.isfile(path) or name.startswith('.'):
            continue
        group, category = classify(name)
        items.append({
            'name': name,
            'group': group,
            'category': category,
            'size': os.path.getsize(path)
        })
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = [
        '/* 由 tools/build_materials_manifest.py 自动生成，请勿手工编辑 */',
        'window.ZK_MATERIALS = ' +
        '[\n' + ',\n'.join(
            '  {"name":%s,"group":%s,"category":%s,"size":%d}' %
            (__import__('json').dumps(i['name'], ensure_ascii=False),
             __import__('json').dumps(i['group'], ensure_ascii=False),
             __import__('json').dumps(i['category'], ensure_ascii=False),
             i['size'])
            for i in items
        ) + '\n];'
    ]
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')
    groups = {}
    for i in items:
        groups[i['group']] = groups.get(i['group'], 0) + 1
    print('资料总数:', len(items), ' 分类:', groups)
    print('总大小: %.1f MB' % (sum(i['size'] for i in items) / 1048576))
    print('输出:', OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
