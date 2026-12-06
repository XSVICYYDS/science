#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 app.js 内联的 QB_QUESTIONS 数据外置为独立脚本，降低首屏阻塞。

用法: D:\\python\\python.exe tools/extract_questions.py
生成: assets/data/questions.js  (window.QB_QUESTIONS_DATA = [...])
"""
import json
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(BASE, 'assets', 'js', 'app.js')
OUT_DIR = os.path.join(BASE, 'assets', 'data')
OUT = os.path.join(OUT_DIR, 'questions.js')

src = open(APP, encoding='utf-8').read()
m = re.search(r'const\s+QB_QUESTIONS\s*=\s*(\[.*?\]);\s*\n', src, re.S)
if not m:
    raise SystemExit('未找到 QB_QUESTIONS')
raw = m.group(1)
questions = json.loads(raw)

os.makedirs(OUT_DIR, exist_ok=True)
# 使用紧凑 JSON，减少体积
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('window.QB_QUESTIONS_DATA = ')
    json.dump(questions, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\n')

# 替换 app.js 中的内联数组为引用
new_raw = 'window.QB_QUESTIONS_DATA || []'
new_src = src[:m.start(1)] + new_raw + src[m.end(1):]
with open(APP, 'w', encoding='utf-8') as f:
    f.write(new_src)

print('外置题目数:', len(questions))
print('原内联字符:', len(raw), '-> app.js 字符:', len(new_src))
print('输出:', OUT, os.path.getsize(OUT), 'bytes')
