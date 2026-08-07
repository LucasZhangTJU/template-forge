# template-forge · 组件库参考

逐页重建/填充时，优先用下面的 HTML 组件（对应 shell/deck.css 里已定义好的样式类）。这样保证风格一致、无需重写 CSS。

> 📦 **Slot 填充**：在"模板缓存 + 内容填充"工作流里，先用 `template.json` 理解页面类型与 Slot（title/content/image/footer…），把内容按 Slot 填入；布局用下面的组件优化。颜色类（`.b-blue` 等）受 CSS 变量驱动，色值来自 template.css / theme.json。

> ⚠️ **主题来自输入 PPT**：`.b-blue`、`.b-blueL`、`.tag`、`.take` 等颜色类实际色值由 CSS 变量（`--c-primary / --c-accent-bg / --c-text` 等）决定，默认是中性蓝，会被 build_deck 注入的 `theme.json` 覆盖。**复刻输入时不要硬套蓝白**——按输入 PPT 的配色注入变量。

## 基础盒子 `.box`

```html
<div class="box b-blue">文字</div>       <!-- 主色实心（= --c-primary） -->
<div class="box b-blueL">文字</div>      <!-- 主色浅底（= --c-accent-bg） -->
<div class="box b-white">文字</div>      <!-- 白底+描边 -->
<div class="box b-gray">文字</div>       <!-- 灰底 -->
<div class="box b-redL">文字</div>       <!-- 淡红底 -->
<div class="box b-greenL">文字</div>     <!-- 淡绿底 -->
<div class="box b-tealL">文字</div>      <!-- 淡青底 -->
<div class="box b-amberL">文字</div>     <!-- 淡琥珀底 -->
<div class="box b-navy">文字</div>       <!-- 深色实心（= --c-deep） -->
<div class="box sm">…</div>              <!-- 更小内边距 -->
```

## 箭头

```html
<div class="arw-down"></div>   <!-- 向下箭头 -->
<div class="arw-right"></div>  <!-- 向右箭头 -->
<div class="arw-right red"></div> / <div class="arw-right green"></div>
```

## 布局容器

```html
<div class="row">…</div>    <!-- 横排居中 -->
<div class="col">…</div>    <!-- 竖排居中 -->
<div class="vflow">…</div>  <!-- 竖排（流程用） -->
<div class="note">说明文字</div>
<div class="take">结论胶囊</div>        <!-- 蓝色胶囊 -->
<div class="take green">…</div>
<div class="take red">…</div>
```

## 内容页骨架

```html
<section class="slide" data-notes="讲稿">
  <div class="bg"></div>
  <div class="topline"></div>
  <img class="logo-mark" src="<!-- theme.json 的 corner 背景图，可选 -->">
  <div class="head">
    <div class="titles"><h2>页标题</h2><p class="sub">副标题</p></div>
    <span class="tag"><i>01</i> 章节名</span>
  </div>
  <div class="body"><!-- 用下面组件填充 --></div>
  <div class="foot"><span class="pagenum">02</span></div>
</section>
```

## 图片放回原页（位置先不管）

解析成型 PPT 时，每页图片导出在 `content.json` 所在目录的 `images/`，`content.json` 里该页 `images:["img001.png"]`。

填充时把该页图片放回这一页，先用简单容器：
```html
<div class="row" style="gap:14px;flex-wrap:wrap;justify-content:center;margin-top:14px">
  <img src="data:image/png;base64,……" style="max-height:150px;max-width:220px;border-radius:8px;border:1px solid #d7e2f0">
</div>
```
- `build_deck.py` 已自动把图片 base64 内联放进对应页。
- 位置先不管；后续人机微调时再精排（布局、大小、对齐）。

## 常用组件

### 对比/双栏
```html
<div class="row" style="gap:80px">
  <div class="col"><div class="colh gray">左边标题</div>…</div>
  <div class="col"><div class="colh blue">右边标题</div>…</div>
</div>
```

### 垂直流程
```html
<div class="vflow" style="gap:6px">
  <div class="box b-blueL">步骤1</div><div class="arw-down"></div>
  <div class="box b-blueL">步骤2</div>
</div>
```

### 结论胶囊 `.take`
放在 `.body` 末尾：`<div class="take">总结句</div>`

### 坏/好 Prompt 切换（交互 Tab）
```html
<div class="ptabs">
  <button class="ptab active" data-tab="bad">❌ 坏</button>
  <button class="ptab" data-tab="good">✓ 好</button>
</div>
<div class="p6stage" id="p6stage">
  <div class="panel bad active" data-panel="bad">…</div>
  <div class="panel good" data-panel="good">…</div>
</div>
```
（对应 JS 已内置切换 + 打字机，`#p6stage` 需要保留。）

### 代码框 + 问题/要求列表
```html
<div class="codebox">代码或 Prompt 文本</div>
<ul class="probs"><li>问题项</li></ul>   <!-- 红色 ✗ 列表 -->
<ul class="req"><li>要求项</li></ul>     <!-- 绿色 ✓ 列表 -->
```

### 10/80/10 原则卡片
```html
<div class="pr a"><div class="p-t">10% 需求描述</div><div class="p-w">Human · 人工</div><ul><li>…</li></ul></div>
<div class="pr b"><div class="p-t">80% AI 分阶段开发</div><div class="p-w">AI · 工具</div><ul><li>…</li></ul></div>
<div class="pr c"><div class="p-t">10% 最终把关</div><div class="p-w">Human · 人工</div><ul><li>…</li></ul></div>
```

### 人机工作流 `.wflow`
```html
<div class="wflow">
  <div class="wstep"><div class="wbadge agent">Agent</div><div class="wtext">动作</div></div><div class="arw-down"></div>
  <div class="wstep"><div class="wbadge human">Human</div><div class="wtext">把关</div></div>
</div>
```
徽标色：`none / human / agent / ci`。

### 步骤卡片（带数字圆标）
```html
<div class="step"><div class="n">1</div><div class="st">标题</div><div class="sd">说明</div></div>
```

### 适合/不适合 `.fit`
```html
<div class="fit good"><div class="fit-h">✅ 适合</div><ul><li>…</li></ul></div>
<div class="fit bad"><div class="fit-h">❌ 不适合</div><ul><li>…</li></ul></div>
```

### 文件树 `.tree`
```html
<div class="tree"><div class="box b-navy root">📁 项目根目录</div>
  <div class="titem"><div class="box b-white sm">README.md</div><span class="desc">说明</span></div>
</div>
```

## 封面/目录/总结页

- 封面：`.cover` 结构 + `cover.png` 背景 + `.cover-mid` + `.cover-author`
- 目录：`toc-title` + `toc-grid` + `toc-item` + `contents.png`
- 总结：`end-head` + `end-body` + `end-quote` + `section.png`

## 结尾页三要素（2026-08 迭代）

结尾页**必须以模板源 PPT 为准**（`python-pptx` 解析 shapes），通常三要素：`谢谢` 文字 + `联系方式` + `二维码`。**不要凭文件名或预览图猜**（曾误加 logo 占位、二维码放偏）。

```html
<section class="slide" data-notes="感谢聆听。">
  <div class="bg" style="background-image:url('{{ENDING_BG}}')"></div>
  <div class="thanks">谢谢</div>
  <div class="end-contact">中国上海市宝山区友谊路515号<br>86-21-20378899 / 20379999<br>www.baosight.com</div>
  <img class="end-qr" src="{{QR}}">
</section>
```
```css
.thanks{top:150px;font-size:74px;letter-spacing:10px}                     /* 按模板源 */
.end-contact{position:absolute;top:282px;left:0;right:0;text-align:center;color:#D6E4FF;font-size:15px;line-height:1.95}  /* 深蓝底用浅字 */
.end-qr{position:absolute;top:426px;left:50%;transform:translateX(-50%);width:170px;height:158px;border-radius:8px;background:#fff;padding:5px;box-shadow:0 6px 18px rgba(0,0,0,.25)}
```
- 深蓝背景 → `thanks`/`end-contact` 用白/浅字；二维码 `.end-qr` 白底圆角突出。
- 具体 top/尺寸以模板源坐标换算为准（Emu→px：1in=96px）。

## 章节徽标映射

内容页右上角 `span.tag` 里 `<i>NN</i>` 是章节编号。同时在生成的 HTML 里给 `window.DECK_CONFIG.SEC` 按页填好章节名（供左下角角标）。

## 每页设计检查清单

- [ ] 16:9 不溢出（无元素超出 1280×720）
- [ ] 文字可选中（是 HTML 文本，不是图片）
- [ ] 右上角有章节徽标
- [ ] `.body` 内有讲稿对应的内容
- [ ] 每页最多 1 个 `data-notes`
