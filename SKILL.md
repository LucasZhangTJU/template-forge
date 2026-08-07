---
name: template-forge
description: Convert a PPT template into a faithfully hand-replicated HTML template (cover/contents/section/content/ending), then parse content (PPT outline or finished PPT) into text + images (images remember their original page), and fill content + images back into the template HTML. Use for "固定模板 + 内容填充" workflows where the template's real page designs must be reproduced in HTML.
---

# template-forge

工作流 = **模板复刻成 HTML + 内容（文字/图片）填充进去 + 人机迭代**。

最终目标：**固定模板 + AI 自动填充内容 + 人工微调**。

## 核心流程（按用户输入顺序）

```
① 用户上传 PPT 模板
② 解析模板 → 只把模板转成 HTML（复刻每类页）
③ 用户上传 PPT 大纲 或 成型 PPT
④ 解析内容：文字 + 图片分开存，图片记住原属页
⑤ 基于做好的 HTML 模板，把内容填进去；图片填入原所在页（位置先不管）
⑥ 人机逐页微调
```

## A. 建立模板（模板 → HTML 复刻）

用户上传模板 PPT 后：

```bash
python scripts/build_template.py <模板.pptx> templates [模板名]
```
自动提取资产 + 渲染每页预览图 + 自动初判页面类型（写 `classification_review.md`）。

**核心：AI 手工复刻模板每类页面** —— 不是生成通用骨架，而是：
- 看每页预览图 + 模板结构（背景、字体、版式）
- 把 **封面 / 目录 / 章节 / 正文 / 结尾** 每类页面**用 HTML + 真文字复刻**出来（保留模板背景、配色、大致版式）
- 存入模板库 `templates/<名>/`：
  - `template.html` —— 复刻好的真实页面模板
  - `template.css` —— 主题样式
  - `template.json` —— 页面类型 + Slot（title/content/image/footer）+ backgrounds
  - `assets/`、`previews/`、`classification_review.md`
- AI 复核分类（`classification_review.md` 里 ⚠️ 的页重点看），把修正写回 template.json

### 模板复刻技术要点（2026-08 迭代）
- **模板 html 通常极大**（数 MB，内联 base64），不要用 Read 整读；用 python 正则提取 `<style>` / `<section>` / `<script>`，或先落盘 skeleton（把 data URI 替换为占位符）再逐段看。
- **提取内联 data URI 的正则陷阱**：`url\(.data:([^)]+)\)` 因贪婪匹配会把结尾引号吃进 base64，导致 data URI 损坏、浏览器不渲染背景/图片。正确写法：`url\(['\"]?data:([A-Za-z0-9+/;=,:._-]+)`，再拼 `'data:'+分组`；提取后务必 `base64.b64decode` + PIL 打开验证是有效 PNG（尾部不应残留 `'` 或截断）。
- **精确定位模板元素**：有模板源 `.pptx` 时用 `python-pptx` 遍历 `slide.shapes`（`shape_type=13` 图片、`17` 文本框），`Emu→px`（1in=96px，13.33in=1280px）换算坐标，拿到每类元素精确 top/尺寸；previews 预览图只作辅助（二值化 + 连通域 BFS 找白色元素 bounding box），**不要凭猜测补/删元素**。
- **结尾页三要素**：按模板源核对 谢谢 / 联系方式 / 二维码 / logo——有就放且坐标精确，**模板没有的不凭空加**（曾误加 logo、二维码放偏，均已修正）。

## B. 上传内容（大纲 或 成型 PPT）

用户提供**二选一**：
- **PPT 大纲**：`.md` / `.txt` / `.pptx`（只有文字骨架）
- **成型 PPT**：`.pptx`（要提取文字 + 图片）

```bash
python scripts/parse_content.py <输入> <tmp_out>
```
生成 `content.json`：
```json
{"slide":1, "title":"...", "contents":["..."], "images":["img001.png"], "notes":"..."}
```
- **文字**：每页标题/正文文本块 → `title` / `contents`
- **图片**：把每页的图片**导出保存**（`<tmp_out>/images/`），并在该页 `images` 里记录文件名 —— **图片记住它属于哪一页**
- **wmf/emf 图片**：浏览器不支持，解析后需先转 png（`Image.open(f).convert('RGBA').save('x.png')`，PIL 可读 wmf）
- 大纲模式：图片按文档里的路径记录

## C. 填充（AI 逐页设计 —— 核心步骤）

```bash
python scripts/build_deck.py <template_dir> <tmp_out>/content.json <out.html>
```
`build_deck.py` 只生成**空壳**：把每页文字/图片放进对应页、封面/目录/章节/结尾沿用模板复刻页。**它不是成品。**

**真正的设计必须由 AI 的判断完成** —— 逐页处理，像做 `组内培训.html` 那样：

1. **读这一页内容**，理解这一页想讲什么。
2. **判断表达结构**：适合"左右对比"？"流程"？"卡片"？"要点列表"？"图文混排"？
3. **用模板风格 + 组件库**（`references/component-library.md`）把版式做出来，而不是机械地把文字塞进 box。
4. **图片放回原页**并合理摆放（位置、大小）。
5. **写讲稿**（`data-notes`）、填章节徽标（`window.DECK_CONFIG.SEC`）。
6. **防溢出验证**：每页不超 1280×720，内容多就拆页。

**禁止**：把 `build_deck.py` 生成的通用骨架当成品交付；禁止"文字一股脑倒进 box"了事。

### 无视觉环境下的程序化验证（2026-08 迭代）
当前模型读图片返回 "Unsupported Image"，**不能靠看截图验收**，改用 Playwright + PIL 程序化验证：
- **加载**：`p.chromium.launch(executable_path='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')`（Playwright 默认 chromium 未装）。
- **无溢出检测**：逐页 `keyboard.press('ArrowRight')` 翻页，JS 遍历 `.slide.active` 内所有元素 `getBoundingClientRect()`，检查是否超出 slide（1280×720），跳过 `.bg`/`.banner` 背景类元素。
- **资源加载检查**：监听 `page.on('requestfailed')` 捕获失败请求（data URI 缺 `data:` 前缀会报 `ERR_FILE_NOT_FOUND`）；检查 `.end-qr` 等 `<img>` 的 `naturalWidth>0`。
- **渲染确认**：`page.screenshot()` 后用 PIL 采样像素（封面应深蓝、正文顶应有 topline 蓝线、二维码区应有黑白点、文字区应出现亮像素）。
- **内容检查**：用 JS 断言每页无空占位框（`textContent` 为空的 `.box`）、无"谢谢"横幅残留、`SEC` 长度 = 页数。

## 设计原则（AI 逐页判断，来自组内培训.html 的实践）

- 每页一个主题，信息有层级：标题 → 副标题 → 内容 → 结论。
- 按内容选结构：对比用双栏、流程用 `vflow`+箭头、要点用卡片、结论用 `.take` 胶囊。
- 善用组件：`.box / .panel / .ptabs / .wflow / .pr / .tree / .fit / .step`。
- 文字是 HTML 真文字；图片放回原属页。
- 讲稿 `data-notes` 用平实、内部培训语气。
- 无溢出：内容多了拆页或缩小，不硬塞。
- **填充时按内容裁剪模板占位**：目录有几章就放几项，正文按实际内容删减；**必须删除未使用的空占位框**（如多余的 `toc-item`、`{{placeholder}}`、空 `box`），不要把模板的"最多 N 个槽位"当固定数量。
- **字体与背景必须可读、有对比**：深色背景（封面/结尾常是深蓝）用**白/浅色字**；浅色背景（正文/章节常是白底）用**深色字**。复刻或填充后要检查对比度——看不清就调字色，不要"蓝字配蓝底"。

## D. 迭代（人机微调）

用户与 AI 一起逐页调整：位置、样式、讲稿、图片摆放。**每一步改完验证无溢出。**

## 不可违反的规则

1. **AI 逐页设计（核心）**：填充阶段必须由 AI 动用设计判断逐页做版式，**禁止**把 build_deck 的通用骨架当成品；脚本只做提取/脚手架。
2. **模板复刻**：模板库里的 template.html 必须是"复刻模板真实页面"，不是通用占位骨架。
3. **核验模板资源，别凭文件名猜**：复刻模板时，逐张检查 assets 里的图片内容（Logo / 二维码 / 背景 / 装饰横幅 / 是否含"谢谢"等字样）。**正文页不要误用"谢谢/结尾"横幅**。**结尾页按模板实际内容复刻**：模板有二维码/联系方式就放，没有就不要凭空加（可从 previews 预览图核对原页布局）。
   - **具体案例（宝信模板20220211）**：
     - `assets/image11.png`（1949×137，半透明、内容集中在右侧，含浅色"谢谢"二字）是**结尾横幅**，曾因被当作正文页顶部装饰而误用在正文页 → 必须排除。正文页顶部装饰改用壳自带的 `.topline`（deck.css 渐变顶线）。
     - `assets/image10.png`（258×258，方形黑白点阵，即 `template.json` 里 `backgrounds.qr`）是**结尾页二维码**，复刻时曾漏放 → 结尾页必须补上。
     - **结尾页元素曾被"想当然"放错**：曾误加 `.end-logo`（image6 深蓝 logo）到结尾页、二维码也放偏。真实布局应**以模板源 PPT 为准**——用 python-pptx 解析结尾页 shapes 拿到精确坐标（宝信模板结尾页实际只有三要素：`谢谢`文字 y≈150 居中、`联系方式`（地址/电话/网址）y≈282 全宽居中、`二维码` y≈426 宽170 高158 居中，**无独立 logo**）。
   - **判别方法**：
     - 对细长（宽高比 > 8）、半透明（alpha 均值低）、内容偏向一侧的图片要警惕是文字横幅；用 PIL 量化非透明像素的 bounding box + 主色，或比对 previews 预览图确认它的原页位置。
     - **结尾页布局务必用模板源 PPT 核对**：有模板源 `.pptx` 时用 `python-pptx` 遍历 `slide.shapes`（shape_type=13 是图片、TEXT_BOX 是文字），按 `Emu→px（1 英寸=96px，13.33in=1280px）`换算坐标，精确还原每类元素的 top/尺寸。previews 预览图只作辅助，不要凭猜测补/删元素。
     - 对模板资源，**逐张核对 `template.json` 的 `backgrounds` 键**（cover/contents/section/ending/**qr**/logo），凡有声明 `qr` 就必须在结尾页渲染出来。
3. **文字/图片分离**：解析内容时文字与图片分开存；图片必须记住原属页。
4. **图片放回原页**：填充时该页图片回到该页（位置可暂不精确）。
4. **真文字**：内容是 HTML 文本，不是图片。
5. **固定 16:9 舞台**：`#deck` 1280×720，`--s` 等比缩放。
6. **无溢出**：超了就拆页/缩小。
7. **壳完整**：保留 `#progress/#pageInfo/#secInfo/#microbar/#overview/#help/#notes/#demo`。

## 壳说明

- `shell/deck.css`：全部样式，配色用 CSS 变量（`--c-primary/--c-accent-bg/--c-text` 等），主题由 template.css / 注入覆盖。
- `shell/deck.js`：交互；章节数组从 `window.DECK_CONFIG.SEC` 读取。

## 验收清单（交付前逐项检查）

- [ ] **无溢出**：每页元素不超出 1280×720。
- [ ] **无空占位框**：目录有几项就几项，没有 `{{placeholder}}`、空 `toc-item`、空 `box`。
- [ ] **字体与背景可读**：深色背景用浅字、浅色背景用深字，不出现"蓝字蓝底"。
- [ ] **图片回原页**：内容图片放回它原来的页；模板自带的元素（Logo / 二维码 / 联系方式）**有就放、没有就不加**，且位置与模板一致。
- [ ] **结尾页模板元素齐全且无多余**：按模板源 PPT（python-pptx 解析 shapes）逐项核对结尾页元素（谢谢 / 联系方式 / 二维码 / logo）——有就放、且位置坐标精确还原；**模板没有的元素不要凭空加**（例如宝信模板结尾页只有 谢谢+联系方式+二维码，无独立 logo）。
- [ ] **正文页无"谢谢/结尾"横幅**：`<img class="banner">` 只应出现在结尾页；正文页顶部装饰用 `.topline`，不残留任何含"谢谢"字样的横幅。
- [ ] **章节徽标**：每页右上角徽标与目录章节一致；`window.DECK_CONFIG.SEC` 长度与页数对上。
- [ ] **讲稿**：每页有 `data-notes`。
- [ ] **壳完整**：`#progress / #pageInfo / #secInfo / #microbar / #overview / #help / #notes / #demo` 都在。
- [ ] **真文字**：内容是 HTML 文本，不是图片。

## 故障排查

- **模板不像原 PPT**：说明模板页没被手工复刻好；检查 previews 预览图，把每类页按原版式精调。
- **图片没到原页**：确认 content.json 每页 `images` 正确，build_deck 按页内联。
- **JS 报错**：骨架缺了 shell 元素。
- **章节角标不显示**：`window.DECK_CONFIG.SEC` 长度没对上页数。
- **背景/图片不显示（浏览器报 ERR_FILE_NOT_FOUND）**：data URI 缺 `data:` 前缀，或 base64 被正则吃进结尾引号导致损坏；检查 `src`/`url()` 是否以 `data:` 开头，用 `base64.b64decode` + PIL 验证能打开。
- **结尾页元素位置不对**：不要凭预览图猜，用 `python-pptx` 解析模板源第 N 页 shapes 的 Emu 坐标换算（1in=96px），精确还原 top/尺寸。

## 参考文件

- `references/component-library.md` — 组件/布局模式 + 图片放回原页做法
- `scripts/build_template.py / classify_template.py / parse_content.py / build_deck.py`
- `templates/README.md` — 模板库机制
