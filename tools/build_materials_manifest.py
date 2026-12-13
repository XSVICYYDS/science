#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成资料清单 assets/data/materials.js

递归扫描 static/download（含子目录），按目录 + 文件名归类，输出 window.ZK_MATERIALS。
新增资料文件后重新运行本脚本即可，无需手改 modules.js。

每条记录字段：
    path     相对 static/download 的路径（正斜杠）
    name     文件名
    dir      所在子目录（顶层资料为空字符串）
    group    资料页一级分类（决定标签页）
    category 资料页二级分组（列表小标题）
    size     字节数
"""
import json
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

# 目录前缀 -> (group, category)，按顺序匹配
DIR_RULES = [
    ('英语/试题/', ('英语试卷', '英语 · 浙江试题')),
    ('英语/听力/试卷音频/', ('英语听力', '英语 · 试卷听力音频')),
    ('英语/听力/单词音频/', ('英语听力', '英语 · 单词音频')),
    ('英语/听力/作业本/', ('英语听力', '英语 · 作业本听力')),
    ('英语/词汇/', ('英语专项', '英语 · 必背单词')),
    ('英语/课件/教用PPT/', ('英语课件', '英语 · 教用PPT')),
    ('英语/课件/教用Word/', ('英语课件', '英语 · 教用Word')),
    ('语文/', ('语文资料', '语文 · 必背古诗文')),
    ('科学/课件/', ('科学资源', '科学 · 教学课件')),
    ('科学/图片/', ('科学资源', '科学 · 图片素材')),
    ('其他/字体包/', ('其他资料', '其他 · 字体包')),
]


def classify(name):
    """按文件名归类（顶层老资料）"""
    if '英语' in name:
        for cat, keys in [
            ('英语 · 单项选择', ['单项选择']),
            ('英语 · 完形填空', ['完形填空']),
            ('英语 · 词汇语法', ['词汇语法']),
            ('英语 · 阅读理解', ['阅读理解']),
            ('英语 · 综合', ['英语总复习', '2000题']),
        ]:
            if any(k in name for k in keys):
                return '英语专项', cat
        return '英语专项', '英语专项'
    if any(k in name for k in ['必刷1000', '压轴题100', '模拟卷第', '2000题']):
        return '综合题库', '综合题库'
    if '专项突破' in name or '易错易混淆' in name:
        return '专项突破', '专项突破'
    if any(k in name for k in ['作文', '努力自有']):
        return '作文与励志', '作文与励志'
    if any(k in name for k in ['笔记整理', '期中复习', '电学综合题']):
        return '试卷与笔记', '试卷与笔记'
    if name.startswith('第') and '节' in name:
        return '同步讲义', '同步讲义 · ' + subject_of(name)
    return '其他资料', '其他资料'


def subject_of(name):
    for subject, keys in SUBJECT_RULES:
        if any(k in name for k in keys):
            return subject
    return '综合'


def classify_path(rel, name):
    rel = rel.replace(os.sep, '/')
    for prefix, pair in DIR_RULES:
        if rel.startswith(prefix):
            return pair
    if rel.startswith('科学/知识小测/'):
        return '同步讲义', '同步讲义 · ' + subject_of(name)
    return classify(name)


def main():
    if not os.path.isdir(DOWNLOAD_DIR):
        print('下载目录不存在:', DOWNLOAD_DIR)
        return 1
    items = []
    for dirpath, dirnames, filenames in os.walk(DOWNLOAD_DIR):
        dirnames.sort()
        for name in sorted(filenames):
            if name.startswith('.'):
                continue
            full = os.path.join(dirpath, name)
            if not os.path.isfile(full):
                continue
            rel = os.path.relpath(full, DOWNLOAD_DIR).replace(os.sep, '/')
            group, category = classify_path(rel, name)
            items.append({
                'path': rel,
                'name': name,
                'dir': rel.rsplit('/', 1)[0] if '/' in rel else '',
                'group': group,
                'category': category,
                'size': os.path.getsize(full),
            })
    items.sort(key=lambda i: (i['path']))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    body = ',\n'.join(
        '  {"path":%s,"name":%s,"dir":%s,"group":%s,"category":%s,"size":%d}' % (
            json.dumps(i['path'], ensure_ascii=False),
            json.dumps(i['name'], ensure_ascii=False),
            json.dumps(i['dir'], ensure_ascii=False),
            json.dumps(i['group'], ensure_ascii=False),
            json.dumps(i['category'], ensure_ascii=False),
            i['size'])
        for i in items
    )
    with open(OUT, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('/* 由 tools/build_materials_manifest.py 自动生成，请勿手工编辑 */\n')
        fh.write('window.ZK_MATERIALS = [\n' + body + '\n];\n')

    groups = {}
    for i in items:
        groups[i['group']] = groups.get(i['group'], 0) + 1
    print('资料总数:', len(items))
    for g, c in sorted(groups.items(), key=lambda kv: -kv[1]):
        print('  %-8s %d' % (g, c))
    print('总大小: %.1f MB' % (sum(i['size'] for i in items) / 1048576))
    print('输出:', OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
