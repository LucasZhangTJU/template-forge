#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_template.py — 第一次建立模板：解析模板 PPT，生成可长期复用的模板库。

用法:
    python scripts/build_template.py <template.pptx> <templates_dir> [模板名]

输出（到 <templates_dir>/<模板名>/）:
    template.html   自包含骨架（壳 + 主题 + 各类页面占位）
    template.css    主题样式（配色/字体，单独可编辑）
    template.json   模板语义描述（页面类型 + Slot，AI 需复核完善）
    assets/         提取的图片资源
    preview.png     第 1 页预览图（用 PowerPoint 渲染）

说明:
    template.json 是本模板的"核心描述"，AI 生成后要人工/复核完善：
    明确 pageTypes（cover/content/section/ending）、各 Slot 用途、
    最大文字量、图片比例等。后续内容填充都优先读它。
"""
import base64
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHELL = os.path.normpath(os.path.join(HERE, "..", "shell"))


def b64(path):
    with open(path, "rb") as f:
        ext = os.path.splitext(path)[1].lstrip(".").lower()
        mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(ext, "image/png")
        return "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode())


def dominant_colors(path, n=5):
    try:
        im = Image.open(path).convert("RGB")
        im.thumbnail((140, 140))
        c = Counter(im.getdata())
        return ["#%02X%02X%02X" % (p[0], p[1], p[2]) for p, _ in c.most_common(n)]
    except Exception:
        return []


def make_previews(pptx, tdir):
    """用 PowerPoint 渲染每页预览图（供 AI 手工复刻模板页时参考）。"""
    try:
        import win32com.client
        app = win32com.client.Dispatch("PowerPoint.Application")
        pres = app.Presentations.Open(pptx, WithWindow=False)
        n = len(pres.Slides)
        prev_dir = os.path.join(tdir, "previews")
        os.makedirs(prev_dir, exist_ok=True)
        for i in range(1, n + 1):
            pres.Slides(i).Export(os.path.join(prev_dir, "slide_%02d.png" % i), "PNG", 1280, 720)
        pres.Slides(1).Export(os.path.join(tdir, "preview.png"), "PNG", 1280, 720)
        pres.Close()
        app.Quit()
        print("  已渲染", n, "页预览 -> previews/")
        return True
    except Exception as e:
        try:
            app.Quit()
        except Exception:
            pass
        print("  [warn] 预览图生成失败（跳过）:", e)
        return False


def slug(name):
    s = re.sub(r"[^\w\u4e00-\u9fff-]", "_", name).strip("_")
    return s or "template"


def main():
    if len(sys.argv) < 3:
        print("用法: python build_template.py <template.pptx> <templates_dir> [模板名]")
        sys.exit(1)
    pptx = sys.argv[1]
    lib = sys.argv[2]
    name = sys.argv[3] if len(sys.argv) > 3 else slug(os.path.splitext(os.path.basename(pptx))[0])
    tdir = os.path.join(lib, name)
    os.makedirs(os.path.join(tdir, "assets"), exist_ok=True)

    # ---- 1) 提取媒体 ----
    assets_dir = os.path.join(tdir, "assets")
    media = []
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(pptx) as z:
            z.extractall(tmp)
        md = os.path.join(tmp, "ppt", "media")
        if os.path.isdir(md):
            for f in sorted(os.listdir(md)):
                shutil.copy2(os.path.join(md, f), os.path.join(assets_dir, f))
                media.append(f)

    # ---- 2) 尺寸与主色 ----
    dims = {"width": 1280, "height": 720}
    try:
        from pptx import Presentation
        prs = Presentation(pptx)
        dims = {"width": round(prs.slide_width / 914400 * 96), "height": round(prs.slide_height / 914400 * 96)}
    except Exception:
        pass

    palette = []
    for f in media[:8]:
        palette += dominant_colors(os.path.join(assets_dir, f))
    palette = palette or ["#00429A"]

    # ---- 3) template.json（骨架，AI 复核完善） ----
    template_json = {
        "name": name,
        "slide": dims,
        "colors": {
            "primary": palette[0],
            "deep": palette[1] if len(palette) > 1 else palette[0],
            "accent_bg": "#F0F4FA",
            "text": "#1A2B3C",
            "heading": "#00316E",
            "muted": "#6B7A8F",
        },
        "fonts": {"title": "'微软雅黑','黑体',sans-serif", "body": "'微软雅黑',sans-serif"},
        "logo": "",
        "backgrounds": {},
        "assets": media,
        "pageTypes": [
            {"id": "cover", "name": "封面",
             "slots": [{"id": "title", "type": "text", "maxLines": 2, "desc": "主标题"},
                       {"id": "subtitle", "type": "text", "maxLines": 1, "desc": "副标题"},
                       {"id": "author", "type": "text", "maxLines": 3, "desc": "单位/作者/日期"}]},
            {"id": "contents", "name": "目录",
             "slots": [{"id": "items", "type": "list", "maxItems": 6, "desc": "章节列表"}]},
            {"id": "content", "name": "内容页",
             "slots": [{"id": "title", "type": "text", "maxLines": 2, "desc": "页标题"},
                       {"id": "content", "type": "text", "desc": "正文/要点"},
                       {"id": "image", "type": "image", "ratio": "1.6", "optional": True, "desc": "配图"}]},
            {"id": "section", "name": "章节过渡",
             "slots": [{"id": "title", "type": "text", "maxLines": 2, "desc": "章节标题"}]},
            {"id": "ending", "name": "结尾",
             "slots": [{"id": "title", "type": "text", "maxLines": 2, "desc": "结束语"},
                       {"id": "author", "type": "text", "maxLines": 3, "desc": "落款"}]},
        ],
    }
    with open(os.path.join(tdir, "template.json"), "w", encoding="utf-8") as f:
        json.dump(template_json, f, ensure_ascii=False, indent=2)

    # ---- 3.5) 脚本自动初判页面类型（封面/目录/章节/正文/结尾）----
    try:
        sys.path.insert(0, HERE)
        from classify_template import classify_pptx, write_review
        cls = classify_pptx(pptx)
        template_json["slideTypes"] = cls["slideTypes"]
        template_json["pageTypes"] = cls["pageTypes"]
        with open(os.path.join(tdir, "template.json"), "w", encoding="utf-8") as f:
            json.dump(template_json, f, ensure_ascii=False, indent=2)
        with open(os.path.join(tdir, "classification_review.md"), "w", encoding="utf-8") as f:
            f.write(write_review(tdir, cls["slideTypes"], cls["pageTypes"]))
        print("  页面类型初判完成 -> classification_review.md（AI 需复核）")
    except Exception as e:
        print("  [warn] 页面类型初判失败（跳过）:", e)

    # ---- 4) template.css（主题） ----
    c = template_json["colors"]
    font = template_json["fonts"]
    theme_css = ":root{%s}\n" % ";".join([
        "--c-primary:%s" % c["primary"], "--c-deep:%s" % c["deep"],
        "--c-accent-bg:%s" % c["accent_bg"], "--c-text:%s" % c["text"],
        "--c-heading:%s" % c["heading"], "--c-muted:%s" % c["muted"],
    ])
    theme_css += "body{font-family:%s}\n" % font["body"]
    theme_css += ".titles h2,.cover-mid h1,.end-head h2{font-family:%s}\n" % font["title"]
    with open(os.path.join(tdir, "template.css"), "w", encoding="utf-8") as f:
        f.write(theme_css)

    # ---- 5) template.html（自包含骨架） ----
    css = open(os.path.join(SHELL, "deck.css"), encoding="utf-8").read()
    js = open(os.path.join(SHELL, "deck.js"), encoding="utf-8").read()
    cover_bg = b64(os.path.join(assets_dir, media[0])) if media else ""
    logo = b64(os.path.join(assets_dir, media[-1])) if media else ""

    slides = []
    slides.append(f'''<section class="slide cover active" data-notes="封面讲稿">
  <div class="bg" style="background-image:url('{cover_bg}')"></div>
  <div class="cover-top"><span>标题区</span></div>
  <div class="cover-mid"><h1>{{title}}</h1><div class="cover-sub">{{subtitle}}</div></div>
  <div class="cover-author"><div>{{author}}</div></div>
</section>''')
    slides.append('''<section class="slide" data-notes="目录讲稿">
  <div class="toc-title">目 录</div>
  <div class="toc-grid"><div class="toc-item"><span class="toc-num">01</span><div><div class="toc-t">{{items}}</div></div></div></div>
</section>''')
    # 章节过渡页：参考模板 P3 —— 中部横条 + 大号章节数字 + 分隔线
    slides.append('''<section class="slide section-slide" data-notes="章节过渡讲稿">
  <div class="bg" style="background-image:url('{{section_bg}}')"></div>
  <div class="sec-num">{{num}}</div>
  <div class="sec-band"></div>
  <div class="sec-line"></div>
  <div class="sec-title">{{title}}</div>
</section>''')
    slides.append('''<section class="slide" data-notes="内容页讲稿">
  <div class="topline"></div>
  <div class="head">
    <div class="titles"><h2>{{title}}</h2><p class="sub">{{subtitle}}</p></div>
    <span class="tag"><i>01</i> 章节</span>
  </div>
  <div class="body">{{content}}</div>
  <div class="foot"><span class="pagenum">00</span></div>
</section>''')
    slides.append('''<section class="slide" data-notes="结尾讲稿">
  <div class="end-head"><h2>{{title}}</h2><p>{{author}}</p></div>
  <div class="end-body"><div class="end-quote">{{content}}</div></div>
</section>''')

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{name} · 模板</title>
<style>
{css}
</style>
</head>
<body>
<script>window.DECK_CONFIG = {{SEC: []}};</script>
<div id="hint">← → 翻页 · ? 帮助</div>
<div id="stage"><div id="deck">
{chr(10).join(slides)}
</div></div>
<div id="notes"><div id="notesTxt"></div></div>
<div id="progress"></div><div id="pageInfo"></div><div id="secInfo"></div>
<div id="microbar"><button id="mbNotes">讲稿</button><button id="mbFs">全屏</button></div>
<div id="overview"><div id="ovTitle">总览</div><div id="ovGrid"></div></div>
<div id="help"><div id="helpBox"><h3>快捷键</h3><div class="k"><b>← / → / 空格</b><span>翻页</span></div></div></div>
<div id="demo"><div class="term"><div class="term-bar"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span><span class="t">Demo</span></div><div id="termBody" class="term-body"></div></div></div>
<script>
{js}
</script>
</body>
</html>'''
    with open(os.path.join(tdir, "template.html"), "w", encoding="utf-8") as f:
        f.write(html)

    # ---- 6) 每页预览图 ----
    make_previews(pptx, tdir)

    print("模板已建立:", tdir)
    print("  资产图:", len(media), "张")
    print("  下一步：AI 复核 template.json —— 明确 backgrounds 角色、页面类型、Slot 用途、最大文字量、图片比例。")


if __name__ == "__main__":
    main()
