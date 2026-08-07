#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
parse_content.py — 解析内容（PPT大纲 / 成型PPT / Markdown / 纯文本）。

成型 PPT（.pptx）：文字 + 图片分离存储。
  文字 -> title / contents
  图片 -> 导出到 <out>/images/，并在该页 images 里记录文件名（记住原属页）。

用法:
    python scripts/parse_content.py <input> <out_dir>

输出:
    out_dir/content.json
    [{"slide":1,"title":"...","contents":["..."],"images":["img001.png"],"notes":"..."}]
"""
import json
import os
import re
import sys


def parse_pptx(path, out_dir):
    from pptx import Presentation
    prs = Presentation(path)
    img_dir = os.path.join(out_dir, "images")
    os.makedirs(img_dir, exist_ok=True)
    slides = []
    for i, slide in enumerate(prs.slides, 1):
        title, contents, images, notes = "", [], [], ""
        for shape in slide.shapes:
            # 文字
            try:
                if shape.has_text_frame:
                    t = shape.text_frame.text.strip()
                    if not t:
                        continue
                    if shape == slide.shapes.title and not title:
                        title = t
                    else:
                        contents.append(t)
            except Exception:
                pass
            # 图片：导出并记录
            try:
                if shape.shape_type == 13:  # Picture
                    img = shape.image
                    name = "slide%d_img%d.%s" % (i, len(images) + 1, img.ext)
                    with open(os.path.join(img_dir, name), "wb") as f:
                        f.write(img.blob)
                    images.append(name)
            except Exception:
                pass
        try:
            if slide.has_notes_slide:
                notes = slide.notes_slide.notes_text_frame.text.strip()
        except Exception:
            pass
        slides.append({"slide": i, "title": title, "contents": contents,
                       "images": images, "notes": notes})
    return slides


def parse_markdown(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    slides, cur = [], None
    for ln in lines:
        if re.match(r"^#{1,6}\s", ln):
            if cur is not None:
                slides.append(cur)
            cur = {"slide": len(slides) + 1, "title": re.sub(r"^#{1,6}\s*", "", ln).strip(),
                   "contents": [], "images": [], "notes": ""}
        elif cur is not None:
            ln = ln.rstrip()
            if not ln.strip():
                continue
            m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", ln.strip())
            if m:
                cur["images"].append(m.group(2))
            elif re.match(r"^[-*]\s", ln):
                cur["contents"].append(re.sub(r"^[-*]\s*", "", ln))
            else:
                cur["contents"].append(ln.strip())
    if cur is not None:
        slides.append(cur)
    return slides


def parse_txt(path):
    text = open(path, encoding="utf-8").read()
    parts = re.split(r"\n\s*={3,}\s*\n", text)
    slides = []
    for i, part in enumerate(parts, 1):
        lines = [l.strip() for l in part.strip().splitlines() if l.strip()]
        title = lines[0] if lines else ""
        slides.append({"slide": i, "title": title, "contents": lines[1:],
                       "images": [], "notes": ""})
    return slides


def main():
    if len(sys.argv) < 3:
        print("用法: python parse_content.py <input> <out_dir>")
        sys.exit(1)
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    ext = os.path.splitext(src)[1].lower()
    if ext == ".pptx":
        slides = parse_pptx(src, out)
    elif ext == ".md":
        slides = parse_markdown(src)
    else:
        slides = parse_txt(src)

    out_path = os.path.join(out, "content.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(slides, f, ensure_ascii=False, indent=2)
    img_count = sum(len(s["images"]) for s in slides)
    print("已解析", len(slides), "页 ->", out_path, "（导出图片", img_count, "张）")
    for s in slides:
        print("  第%d页: %s (%d 文本, %d 图) %s" % (
            s["slide"], s["title"] or "(无标题)", len(s["contents"]), len(s["images"]), s["images"]))


if __name__ == "__main__":
    main()
