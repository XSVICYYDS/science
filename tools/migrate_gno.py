#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
题库编码迁移脚本：将 gno 从 1000 起始（1001-3061）迁移为四位编码 0000-2060。

用法（Windows，绝对路径）：
    D:\\python\\python.exe tools/migrate_gno.py            # 执行迁移
    D:\\python\\python.exe tools/migrate_gno.py --dry-run  # 仅校验，不写入

设计原则：
1. 零丢失：迁移前后题干、答案、解析、分类标签、图片引用逐字段比对。
2. 可逆映射：new_index = old_gno - 1001；old_gno = new_index + 1001。
3. 双字段兼容：新增 "gnoNum"（迁移后四位编码对应的数字，0-2060），保留 "gno" 为四位字符串；
   旧逻辑中依赖数字比较的地方同步改为 gnoNum，避免破坏查询。

输出：tools/migration_report.json（迁移前后对比、关联校验、异常项统计）
"""
import json
import os
import re
import sys
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_PATH = os.path.join(BASE, 'assets', 'js', 'app.js')
REPORT_PATH = os.path.join(BASE, 'tools', 'migration_report.json')
OLD_BASE = 1001
DRY_RUN = '--dry-run' in sys.argv


def extract_questions(src):
    """从 app.js 提取 QB_QUESTIONS 数组的原始文本片段与题目对象。"""
    m = re.search(r'const\s+QB_QUESTIONS\s*=\s*(\[.*?\]);\s*\n', src, re.S)
    if not m:
        raise RuntimeError('未找到 QB_QUESTIONS 定义')
    raw = m.group(1)
    # 题目对象为 JSON 兼容格式，直接解析
    questions = json.loads(raw)
    return m.start(1), m.end(1), raw, questions


def build_signature(q):
    """构建题目关联关系签名：题干/答案/解析/分类标签/图片。"""
    return {
        'st': q.get('st'), 'a': q.get('a'), 'an': q.get('an'), 'c': q.get('c'),
        'ty': q.get('ty'), 's': q.get('s'), 'd': q.get('d'), 'p': q.get('p'),
        'tn': q.get('tn'), 'im': q.get('im'), 'o': q.get('o'), 'src': q.get('src'),
        'id': q.get('id'), 'n': q.get('n'), 't': q.get('t'), 'tp': q.get('tp'),
    }


def main():
    with open(APP_PATH, encoding='utf-8') as f:
        src = f.read()

    start, end, raw, questions = extract_questions(src)
    before_count = len(questions)
    old_gnos = sorted(int(q['gno']) for q in questions)
    anomalies = []

    # 迁移前校验
    if len(set(old_gnos)) != before_count:
        anomalies.append('迁移前存在重复 gno')
    if old_gnos != list(range(OLD_BASE, OLD_BASE + before_count)):
        anomalies.append('迁移前 gno 非连续，映射可能存在空洞')

    before_signatures = {int(q['gno']): build_signature(q) for q in questions}

    # 执行映射
    for q in questions:
        old = int(q['gno'])
        new_idx = old - OLD_BASE
        if new_idx < 0 or new_idx > 9999:
            anomalies.append('gno=%s 映射后超出 0000-9999' % old)
            continue
        q['gnoNum'] = new_idx
        q['gno'] = str(new_idx).zfill(4)

    # 迁移后校验：逐题关联关系比对
    relation_issues = []
    for q in questions:
        new_idx = int(q['gnoNum'])
        old = new_idx + OLD_BASE
        if build_signature(q) != before_signatures.get(old):
            relation_issues.append('gno %s -> %s 关联字段不一致' % (old, q['gno']))

    after_gnos = sorted(int(q['gnoNum']) for q in questions)
    if after_gnos != list(range(0, before_count)):
        anomalies.append('迁移后 gnoNum 非连续')

    report = {
        'generatedAt': datetime.now().isoformat(timespec='seconds'),
        'dryRun': DRY_RUN,
        'mapping': 'new_gnoNum = old_gno - 1001; gno = four-digit zero-padded string',
        'before': {
            'count': before_count,
            'gnoMin': old_gnos[0], 'gnoMax': old_gnos[-1],
            'sample': [old_gnos[0], old_gnos[1], old_gnos[-1]],
        },
        'after': {
            'count': len(questions),
            'gnoMin': after_gnos[0], 'gnoMax': after_gnos[-1],
            'sample': [questions[0]['gno'], questions[1]['gno'], questions[-1]['gno']],
        },
        'relationCheck': {
            'checkedFields': sorted(before_signatures[old_gnos[0]].keys()),
            'issues': relation_issues,
            'passed': len(relation_issues) == 0,
        },
        'anomalies': anomalies,
        'result': 'PASS' if not anomalies and not relation_issues else 'FAIL',
    }

    if not DRY_RUN:
        new_raw = json.dumps(questions, ensure_ascii=False, separators=(',', ': '))
        new_src = src[:start] + new_raw + src[end:]
        with open(APP_PATH, 'w', encoding='utf-8') as f:
            f.write(new_src)
        with open(REPORT_PATH, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['result'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
