# 模板库（本地缓存）

本目录存放**已建立的模板**，每个模板一个子目录：

```
templates/
└── <模板名>/
    ├── template.html    # HTML 结构（自包含骨架）
    ├── template.css     # 主题样式（配色/字体）
    ├── template.json    # 模板语义描述（核心！）
    ├── assets/          # 模板资源（背景图/Logo 等）
    └── preview.png      # 预览图（第 1 页渲染）
```

## 机制

- **首次**：用户上传模板 PPT → 跑 `build_template.py` → 生成上述文件 → 存这里，之后不再重新解析。
- **之后**：只读 `template.json` + `template.html` + `template.css` + `assets`，不重新解析 PPT。
- **新增/更新模板**：才重新跑 `build_template.py`。

## 使用

- 做新演示：`parse_content.py` 解析内容 → `build_deck.py` 用这里某个模板生成起始 HTML → Agent 按 `template.json` 的 Slot 填充。
