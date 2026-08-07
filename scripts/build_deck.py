#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_deck.py — 基于模板 + content.json，生成"填充起始" HTML。

用法:
    python scripts/build_deck.py <template_dir> <content.json> <out.html>

行为:
    - 封面/目录/章节/结尾 沿用模板的复刻页面
    - 每页正文：把文字放入 body；把该页 images（content.json 里记录的、相对 content.json 所在目录 images/）
      的图片放回这一页（先不管精确位置，简单放进图片区）
    - 之后由 Agent 继续精排（位置/样式/讲稿）。
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHELL = os.path.normpath(os.path.join(HERE, "..", "shell"))


def b64(path):
    with open(path, "rb") as f:
        ext = os.path.splitext(path)[1].lstrip(".").lower()
        mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                "webp": "image/webp", "gif": "image/gif", "svg": "image/svg+xml"}.get(ext, "image/png")
        return "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode())


def main():
    if len(sys.argv) < 4:
        print("用法: python build_deck.py <template_dir> <content.json> <out.html>")
        sys.exit(1)
    tdir, content_path, out_html = sys.argv[1], sys.argv[2], sys.argv[3]
    cbase = os.path.dirname(os.path.abspath(content_path))

    tj = json.load(open(os.path.join(tdir, "template.json"), encoding="utf-8")) if os.path.exists(os.path.join(tdir, "template.json")) else {}
    content = json.load(open(content_path, encoding="utf-8"))

    css = open(os.path.join(SHELL, "deck.css"), encoding="utf-8").read()
    js = open(os.path.join(SHELL, "deck.js"), encoding="utf-8").read()
    tcss = ""
    tcss_path = os.path.join(tdir, "template.css")
    if os.path.exists(tcss_path):
        tcss = open(tcss_path, encoding="utf-8").read()

    def img_rel(rel):
        p = os.path.join(cbase, rel)
        return b64(p) if os.path.exists(p) else ""

    # 封面背景：模板 backgrounds.cover，否则第一张资产
    bg = (tj.get("backgrounds") or {}).get("cover", "")
    assets = os.path.join(tdir, "assets")
    cover_bg = img_rel(bg) if bg else (b64(os.path.join(assets, sorted(os.listdir(assets))[0])) if os.path.isdir(assets) and os.listdir(assets) else "")
    title = tj.get("name", "") or (content[0].get("title") if content else "演示文稿")

    slides = []
    slides.append(f'''<section class="slide cover active" data-notes="封面讲稿：AI 填写。">
  <div class="bg" style="background-image:url('{cover_bg}')"></div>
  <div class="cover-top"><span>研发效能 · 技术分享</span></div>
  <div class="cover-mid"><h1>{title}</h1><div class="cover-sub">副标题</div></div>
  <div class="cover-author"><div>单位</div><div>作者</div><div>日期</div></div>
</section>''')
    slides.append('''<section class="slide" data-notes="目录页讲稿。">
  <div class="toc-title">目 录</div>
  <div class="toc-grid"><div class="toc-item"><span class="toc-num">01</span><div><div class="toc-t">章节一</div></div></div></div>
</section>''')

    for i, s in enumerate(content, start=1):
        notes = s.get("notes", "")
        t = s.get("title") or (s["contents"][0] if s.get("contents") else "")
        if not t:
            t = "第 %d 页" % i
        if len(t) > 40:
            t = t[:40] + "…"

        # 文字块 -> 简单放进 body
        txt_html = "".join(
            '<div class="box b-white" style="margin:6px auto;max-width:820px">%s</div>' % c.replace("<", "&lt;")
            for c in s.get("contents", [])[:8])
        # 图片 -> 放回这一页（简单图片区，位置暂不管）
        imgs_html = ""
        imgs = s.get("images", [])
        if imgs:
            row = []
            for name in imgs[:6]:
                data = img_rel(os.path.join("images", name)) if not os.path.isabs(name) else img_rel(name)
                row.append('<img src="%s" style="max-height:150px;max-width:220px;border-radius:8px;border:1px solid #d7e2f0">' % data)
            imgs_html = '<div class="row" style="gap:14px;flex-wrap:wrap;justify-content:center;margin-top:14px">' + "".join(row) + '</div>'

        slides.append(f'''<section class="slide" data-notes="{notes.replace(chr(34), '&quot;')}">
  <div class="topline"></div>
  <div class="head">
    <div class="titles"><h2>{t}</h2><p class="sub"></p></div>
    <span class="tag"><i>01</i> 章节</span>
  </div>
  <div class="body">
    <div class="vflow" style="gap:10px;width:100%">{txt_html}</div>
    {imgs_html}
  </div>
  <div class="foot"><span class="pagenum">{i + 1:02d}</span></div>
</section>''')

    slides.append(f'''<section class="slide" data-notes="总结页讲稿。">
  <div class="end-head"><h2>总结</h2><p></p></div>
  <div class="end-body"><div class="end-quote">总结语</div></div>
  <div class="foot" style="color:#4a6b8f"><span class="pagenum">{len(content) + 2:02d}</span></div>
</section>''')
    slides.append('''<section class="slide" data-notes="感谢聆听。">
  <div class="thanks">谢谢</div>
</section>''')

    sec = ["封面", "目录"] + [""] * len(content) + ["总结", "结束"]

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
{tcss}
{css}
</style>
</head>
<body>
<script>window.DECK_CONFIG = {{SEC: {json.dumps(sec, ensure_ascii=False)}}};</script>
<div id="hint">← → 翻页 · D Demo · G 总览 · ? 帮助</div>
<div id="stage"><div id="deck">
{chr(10).join(slides)}
</div></div>
<div id="notes"><div id="notesTxt"></div></div>
<div id="progress"></div><div id="pageInfo"></div><div id="secInfo"></div>
<div id="microbar"><button id="mbDemo">Demo</button><span class="sep"></span><button id="mbNotes">讲稿</button><button id="mbFs">全屏</button></div>
<div id="overview"><div id="ovTitle">总览</div><div id="ovGrid"></div></div>
<div id="help"><div id="helpBox"><h3>快捷键</h3><div class="k"><b>← / → / 空格</b><span>翻页</span></div><div class="k"><b>D</b><span>Demo</span></div><div class="k"><b>G</b><span>总览</span></div><div class="k"><b>N</b><span>讲稿</span></div></div></div>
<div id="demo"><div class="term"><div class="term-bar"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span><span class="t">Coding Agent · 伪终端 Demo</span><button id="demoReplay" class="term-btn">▶ 重放</button></div><div id="termBody" class="term-body"></div><div class="term-foot">Esc 关闭 · D 重开</div></div></div>
<script>
{js}
</script>
</body>
</html>'''

    os.makedirs(os.path.dirname(os.path.abspath(out_html)), exist_ok=True)
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    print("已生成填充起始 HTML:", out_html, "（文字已填入，图片已放回原页，位置待精排）")


if __name__ == "__main__":
    main()
