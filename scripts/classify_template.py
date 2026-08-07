#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
classify_template.py — 改进版：按「布局几何 + 版式名 + 多信号加权」初判模板页面类型。

改进要点（相对纯文字密度启发式）：
  1. 布局几何：把形状按位置划分到 上/中/下 区域，看分布形态。
  2. 版式名：slide_layout.name 常自带类型线索（标题幻灯片 / 标题和内容 / 仅标题…）。
  3. 正文区检测：内容页中部常有大面积占位框。
  4. 多信号加权打分：不再靠单一阈值，按加权分取最高类型。
  5. 低置信度页输出「候选 + 证据」，供 AI 复核查证。

用法:
    python scripts/classify_template.py <template.pptx> <template_dir>
"""
import json
import os
import sys


def _region(shape, slide_w, slide_h):
    """返回形状主要落在哪个区域: top / middle / bottom / full。"""
    try:
        top = shape.top or 0
        height = shape.height or 0
        cy = top + height / 2.0
    except Exception:
        return "middle"
    h = float(slide_h)
    # 覆盖整页 => 背景
    if height >= h * 0.85:
        return "full"
    if cy < h * 0.32:
        return "top"
    if cy > h * 0.70:
        return "bottom"
    return "middle"


def analyze_slide(slide, idx, total, slide_w, slide_h):
    """提取一页的特征信号（含布局几何）。"""
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    texts, blocks, total_chars, max_font, num_shapes, has_pic = [], 0, 0, 0, 0, False
    has_group = False
    regions = {"top": 0, "middle": 0, "bottom": 0, "full": 0}
    # 中部大面积占位框（正文区）
    body_area_candidates = 0
    layout_name = ""
    try:
        layout_name = slide.slide_layout.name or ""
    except Exception:
        pass

    for sh in slide.shapes:
        num_shapes += 1
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            has_group = True
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
            has_pic = True
        # 区域分布（跳过可能为背景的全页形状）
        r = _region(sh, slide_w, slide_h)
        regions[r] += 1
        if r == "middle":
            try:
                w, h = sh.width or 0, sh.height or 0
                if w and h and (w * h) > 0.10 * slide_w * slide_h:
                    body_area_candidates += 1
            except Exception:
                pass
        if sh.has_text_frame:
            t = sh.text_frame.text.strip()
            if t:
                blocks += 1
                total_chars += len(t)
                texts.append(t)
                for p in sh.text_frame.paragraphs:
                    for run in p.runs:
                        if run.font.size:
                            pt = run.font.size.pt
                            if pt > max_font:
                                max_font = pt
    all_text = "".join(texts)
    # 是否跨多个区域（内容页特征：标题在上、正文在中）
    spans = sum(1 for k in ("top", "middle", "bottom") if regions[k] > 0)
    return {
        "index": idx,
        "is_first": idx == 0,
        "is_last": idx == total - 1,
        "blocks": blocks,
        "total_chars": total_chars,
        "max_font": max_font,
        "num_shapes": num_shapes,
        "has_pic": has_pic,
        "has_group": has_group,
        "regions": regions,
        "spans": spans,
        "body_area": body_area_candidates > 0,
        "layout": layout_name,
        "all_text": all_text,
    }


def _score(f):
    """多信号加权打分，返回 {type: score, ...} 与证据。"""
    low = f["all_text"].lower()
    s = {"cover": 0.0, "contents": 0.0, "content": 0.0, "section": 0.0, "ending": 0.0}
    evidence = []

    layout = f.get("layout", "") or ""

    # ---- 关键词强信号 ----
    if any(k in f["all_text"] for k in ("谢谢", "感谢", "致谢")):
        s["ending"] += 3.0; evidence.append("含道谢关键词")
    if "thank" in low:
        s["ending"] += 3.0
    if "目录" in f["all_text"] or "contents" in low:
        s["contents"] += 3.0; evidence.append("含目录关键词")

    # ---- 版式名线索 ----
    if "标题幻灯片" in layout or "标题页" in layout:
        s["cover"] += 1.5; evidence.append("版式名=标题幻灯片")
    if "仅标题" in layout:
        s["section"] += 1.2; evidence.append("版式名=仅标题")
    if "标题和内容" in layout or "两栏" in layout or "内容" in layout:
        s["content"] += 1.5; evidence.append("版式名=%s" % layout)

    # ---- 首尾页 ----
    if f["is_first"]:
        s["cover"] += 2.5; evidence.append("首页")
    if f["is_last"]:
        # 末页强信号：结尾页通常稀疏居中，但更可能是 ending
        s["ending"] += 3.0; evidence.append("末页")
        # 末页削弱 section 的"居中稀疏"倾向
        s["section"] -= 1.5

    # ---- 大标题 ----
    if f["max_font"] >= 40:
        s["section"] += 1.0; s["cover"] += 0.5; evidence.append("大号字>=40pt")
    elif f["max_font"] >= 28:
        s["cover"] += 0.5

    # ---- 布局几何：区域分布 ----
    reg = f["regions"]
    # 章节过渡：元素集中在中部（低spans、中部主导、形状少）
    if f["spans"] <= 1 and reg.get("middle", 0) >= 1 and f["num_shapes"] <= 8:
        s["section"] += 2.5; evidence.append("元素集中于中部(稀疏)")
    # 内容页：跨多区域（标题上 + 正文中）
    if f["spans"] >= 2:
        s["content"] += 1.5; evidence.append("元素跨%d个区域" % f["spans"])
    # 内容页：有中部大面积正文区
    if f["body_area"]:
        s["content"] += 2.0; evidence.append("检测到中部正文区")
    # 内容页：有图片
    if f["has_pic"]:
        s["content"] += 1.0; evidence.append("含图片")

    # ---- 文字密度（弱信号） ----
    if f["total_chars"] >= 60 and f["blocks"] >= 3:
        s["content"] += 1.0; evidence.append("文字较多(%d字)" % f["total_chars"])
    elif f["total_chars"] < 60 and f["blocks"] <= 2:
        s["section"] += 0.8; evidence.append("文字稀疏")

    return s, evidence


def classify_slide(f):
    """加权打分后取最高类型，返回 (type, confidence, candidates)。"""
    scores, evidence = _score(f)
    total = sum(scores.values())
    best = max(scores, key=scores.get)
    best_score = scores[best]
    conf = min(0.97, round(best_score / (best_score + (total - best_score) * 0.5 + 0.1), 2)) if total > 0 else 0.5
    # 候选：按分从高到低，保留 top3
    candidates = sorted(scores.items(), key=lambda x: -x[1])
    cand_list = [{"type": t, "score": round(sc, 2)} for t, sc in candidates[:3] if sc > 0]
    return best, conf, "；".join(evidence), cand_list


def classify_pptx(pptx_path):
    from pptx import Presentation
    prs = Presentation(pptx_path)
    sw, sh = prs.slide_width, prs.slide_height
    total = len(prs.slides._sldIdLst)
    results = []
    for idx, slide in enumerate(prs.slides):
        feat = analyze_slide(slide, idx, total, sw, sh)
        t, conf, sig, cand = classify_slide(feat)
        results.append({
            "slide": idx + 1, "type": t, "confidence": conf,
            "signals": sig, "candidates": cand,
            "features": {
                "blocks": feat["blocks"], "chars": feat["total_chars"],
                "max_font": feat["max_font"], "shapes": feat["num_shapes"],
                "regions": feat["regions"], "spans": feat["spans"],
                "layout": feat["layout"],
            },
        })
    # 汇总 pageTypes：按首次出现顺序，收集示例页
    order = []
    for r in results:
        if r["type"] not in [x["id"] for x in order]:
            order.append({"id": r["type"], "exampleSlides": []})
        for x in order:
            if x["id"] == r["type"]:
                x["exampleSlides"].append(r["slide"])
    return {"slideTypes": results, "pageTypes": order}


def write_review(tdir, results, page_types):
    lines = ["# 模板页面类型初判（需 AI 复核）", "",
             "| 页 | 初判 | 置信度 | 布局特征 | 候选 |", "|---|---|---|---|---|"]
    for r in results:
        mark = "⚠️" if r["confidence"] < 0.7 else ""
        feat = r.get("features", {})
        layout = feat.get("layout") or "-"
        reg = feat.get("regions", {})
        geom = "区块%s 跨%s区 版式[%s]" % (
            "上%d/中%d/下%d" % (reg.get("top", 0), reg.get("middle", 0), reg.get("bottom", 0)),
            feat.get("spans", 0), layout)
        cand = " ".join("%s(%.2f)" % (c["type"], c["score"]) for c in r.get("candidates", []))
        lines.append("| %d | %s %s | %.2f | %s | %s |" % (r["slide"], r["type"], mark, r["confidence"], geom, cand))
    lines += ["", "## 复核重点",
              "- 置信度 < 0.7（标 ⚠️）的页，看「布局特征」与「候选」判断是否分错。",
              "- 模板内容页因占位符文字少，可能被初判为 section —— 重点看：是否跨多区域、是否有中部正文区、版式名是否含『内容』。",
              "- 检查是否缺少某类页（封面/目录/章节/正文/结尾）或某类页过多。",
              "- 确认后，把修正写回 template.json 的 pageTypes（含 exampleSlides 与各 Slot）。"]
    return "\n".join(lines)


def main():
    if len(sys.argv) < 3:
        print("用法: python classify_template.py <template.pptx> <template_dir>")
        sys.exit(1)
    pptx, tdir = sys.argv[1], sys.argv[2]
    os.makedirs(tdir, exist_ok=True)
    res = classify_pptx(pptx)

    tj_path = os.path.join(tdir, "template.json")
    tj = {}
    if os.path.exists(tj_path):
        tj = json.load(open(tj_path, encoding="utf-8"))
    tj["slideTypes"] = res["slideTypes"]
    tj["pageTypes"] = res["pageTypes"]
    with open(tj_path, "w", encoding="utf-8") as f:
        json.dump(tj, f, ensure_ascii=False, indent=2)

    with open(os.path.join(tdir, "classification_review.md"), "w", encoding="utf-8") as f:
        f.write(write_review(tdir, res["slideTypes"], res["pageTypes"]))

    print("已初判页面类型 ->", tj_path)
    for r in res["slideTypes"]:
        mark = "[!]" if r["confidence"] < 0.7 else "   "
        print("  第%d页 %s %s (%.2f, %s)" % (r["slide"], mark, r["type"], r["confidence"], r["signals"]))
    print("复核文件:", os.path.join(tdir, "classification_review.md"))


if __name__ == "__main__":
    main()
