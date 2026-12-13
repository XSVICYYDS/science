# 中考复习 · GitHub Pages 站点

这是从单文件 `index.html` 拆分优化而来的静态站点，可直接部署到 GitHub Pages。

## 部署方式

1. 将本文件夹内**全部内容**上传到 GitHub 仓库（例如 `your-repo`）
2. 在仓库 Settings → Pages 中选择 `Deploy from a branch` → `main` / `/(root)`
3. 访问 `https://<用户名>.github.io/<仓库名>/`

> `.nojekyll` 文件已包含，可避免 Jekyll 忽略带下划线的资源。

## 目录结构

```
.
├── index.html              页面骨架（12 KB）
├── .nojekyll               GitHub Pages 配置
├── site.webmanifest        PWA 清单（图标 / 主题色 / 启动页）
├── assets/
│   ├── css/style.css       全部样式（41 KB）
│   ├── js/app.js           页面逻辑与知识点数据
│   ├── data/questions.js   题库（2061 题，按需加载）
│   ├── data/materials.js   资料清单（自动生成）
│   ├── icons/              站点图标（ico / png / apple-touch / PWA）
│   └── images/
│       ├── questions/      题目配图（WebP，去重）
│       ├── content/        知识点配图（WebP）
│       ├── notes/          手写笔记图片（WebP）
│       └── web/            网络配图（预留）
```

## 优化说明

- 代码与图片资源约 15 MB
- 1375 处 base64 图片提取为独立 WebP 文件（去重 13 个重复图片）
- 所有图片使用 `loading="lazy"` 懒加载
- CSS / JS 独立文件，浏览器可长期缓存
- 页面内容与交互功能与原单文件版本完全一致
- 含 405 份可下载资料后站点总计约 1.6 GB（含 67 个教学课件、48 段听力音频）
  - ⚠️ 已超过 GitHub Pages「发布站点 1 GB」的限制，部署前请先看 `DEPLOYMENT.md` 的「体积超限处理」
  - 单个文件最大 74.8 MB（`作业本听力.zip`），低于 GitHub 100 MB 单文件上限

## 资料与题库更新

资料源目录更新后，在项目根目录依次运行：

```bash
D:\python\python.exe tools/sync_materials.py --clean-duplicates
D:\python\python.exe tools/import_extra.py
D:\python\python.exe tools/build_materials_manifest.py
D:\python\python.exe tools/update_question_images.py --old-dir "<旧版本备份目录>" --new-dir "C:\Users\XS\Desktop\中考复习资料"
```

- `sync_materials.py` 只同步资料源**顶层**的 `.docx/.pdf`，自动备份被覆盖的旧版本，跳过与原件相同的「副本」。
- `import_extra.py` 导入 `中考复习资料\新建文件夹` 下的**嵌套**资料（英语试卷/听力/课件、科学课件/图片），保留目录层级并映射到 `static/download/英语|科学|其他` 下，按 MD5 自动跳过重复文件。
- `build_materials_manifest.py` 递归扫描 `static/download/`（含子目录），重建 `assets/data/materials.js`，资料页分类与数量自动更新。
- `update_question_images.py` 仅在文档正文未变、插图更新时使用；按原图 MD5 覆盖 WebP，不改题库编码。

## 独立白板模块

导航栏的「🎨 白板」按钮进入 `whiteboard.html`，顶部「← 返回复习」或 `Esc` 退出。

白板与文章批注在三个维度完全隔离：

| 维度 | 文章批注 | 独立白板 |
|---|---|---|
| 入口 | 底部「临时标注」工具栏 | 导航栏「白板」→ 独立页面 |
| 界面 | `annotation-*` DOM / 画布 | `wb-*` DOM / 独立画布与工具栏 |
| 数据 | 内存会话（刷新即清空） | 独立 localStorage 键 `zk_whiteboard_v1` |

功能：画笔绘制（压感/贝塞尔平滑）、文字批注、擦除、撤销、清空、颜色与粗细调节。

底层绘图算法抽取为 `assets/js/ink-core.js`（无 DOM、无状态、无存储的纯能力层），白板通过它复用与批注同源的压感曲线与平滑算法；白板自身状态封装在 `assets/js/whiteboard.js` 的 `WB` 对象中，不引用批注模块的任何变量或 DOM。
