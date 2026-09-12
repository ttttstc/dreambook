---
name: produce-assets
description: |
  根据冻结的 Dreambook `book-spec` 生产、加工、归档和验收全部媒体资产，并输出权威 `asset-manifest`。覆盖 GPT Image 2.5 生图、纸艺主角包、场景背景/cutout、封面、Pin、词卡、中英日旁白与 Quiz 语音、本地 Whisper 时间对齐，以及音乐/环境音 Prompt。第一版默认不生成 GLB，不生成背景音乐/环境音成品；TTS 优先本地 Fun-CosyVoice3-0.5B，本地不可用时 OpenAI 兜底。
---

# produce-assets

开始前读取 `../CONTRACTS.md`。

## 核心职责

把设计事实：

```text
book-spec
```

转换成生产事实：

```text
asset-manifest + 完整媒体资产
```

`build-book` 不应该临时补缺失素材。

## 输入

必需：

- 已冻结的 `book-spec`。
- Dreambook Base Style 约束。
- 目标书籍资源目录。

可选：

- 已有合法参考图。
- 本地模型位置/启动方式。
- OpenAI 凭证或已连接运行时能力。
- repair findings。

## 输出目录建议

所有路径都应位于目标书籍目录内，例如：

```text
books/<id>/
├── source/
│   ├── book-spec.yaml
│   ├── references/
│   ├── prompts/
│   └── generation/
├── art/
├── audio/
│   ├── music-prompt.json
│   └── ambience-prompt.json
├── voice/
├── words/
│   ├── cards/
│   └── sheets/
├── quiz/
├── pins/
├── lang/
│   ├── zh/
│   │   ├── voice/
│   │   └── quiz/
│   └── ja/
│       ├── voice/
│       └── quiz/
└── asset-manifest.yaml
```

英文作为默认语言可继续使用根目录 `voice/` 和 `quiz/`。

## 阶段 1：创建素材生产计划

从 `book-spec` 解析全部 `assetNeeds`，生成计划表：

```yaml
- id: hero-body
  type: hero
  required: true
  dependsOn: [hero-reference]
  usedBy: [page-1, page-2, page-3]
  status: pending
```

必须先去重，同一背景/物体不要因多页引用被重复生成。

计划必须形成显式依赖图，不能把后续 11 个阶段理解成必须全部串行。

## 并行执行策略

`produce-assets` 由一个协调 Agent 管理 `asset-manifest`，生成类子 Agent 只处理独立资产组并返回结果。

推荐任务图：

```text
素材计划
  ↓
  ├─ 主角参考 ─→ 主角派生图 ─────────┐
  ├─ 无主角场景背景 / cutout ────────┤
  ├─ 旁白 en ─→ 对齐 en ─────────────┤
  ├─ 旁白 zh ─→ 对齐 zh ─────────────┤
  ├─ 旁白 ja ─→ 对齐 ja ─────────────┤
  ├─ 词卡 ───────────────────────────┤
  └─ 音乐/环境音 Prompt ─────────────┤
                                        ↓
                      单资产加工 + 验收 + ready
                                        ↓
                      封面/Pin 等依赖复用资产派生
```

### 子 Agent 分组

推荐最多同时启动 4 个逻辑子 Agent：

- `visual-hero`：主角参考和主角派生图。
- `visual-scenes`：背景和 cutout；数量较多时按 2–4 页一组继续分片。
- `voice`：en/zh/ja 语音任务。
- `supporting-assets`：词卡、Prompt、封面/Pin 派生。

实际模型调用必须遵守资源槽位：本地 CosyVoice/Whisper 若共用一块 GPU，逻辑上可以有多个待执行子任务，但同一时刻只允许一个 `local-gpu` 推理任务。远程图片生成也应受并发上限保护。

### 流水处理

不要等“全部图片生成完”再统一加工。每个资产生成完成后立即：

```text
生成 → 格式加工 → 单资产 QA → 返回 asset-result → 协调 Agent 更新 manifest
```

旁白同理：

```text
page-N TTS 完成 → 立即进入 Whisper/时间对齐队列
```

这样能缩短尾部等待，并更早暴露局部失败。

## 阶段 2：角色视觉锁定

先生成角色标准参考图，再生成派生资产。

### 使用 GPT Image 2.5

- 使用运行时实际可用的 GPT Image 2.5 能力。
- 不臆造不存在的具体模型 ID 或模式。
- 保存实际返回的 provider/model 信息。

角色参考图必须明确：

- 完整轮廓。
- 色彩和材质。
- 纸艺/水粉绘本质感。
- 无无关文字和水印。
- 便于后续 cutout 和一致性生成。

### 纸艺主角包

遵守图片预算：原则上 2–4 个核心图片。

优先生产：

```text
hero-body.png
```

再根据 `heroBehavior` 真实需要决定：

```text
hero-eye-closed.png
hero-arm.png
hero-tail.png
hero-body-alt.png
```

禁止为每个动作都生一张状态图。

所有派生资产必须使用角色参考作为一致性锚点。

角色参考未锁定时，只阻塞依赖角色视觉的任务；无主角背景、语音、词卡计划和声音 Prompt 可以继续并行。

## 阶段 3：场景美术

### 背景卡

- 每个场景生成独立绘本背景。
- 通常输出约 1600px 宽的优化 JPG/WebP。
- 不在背景中烘焙后续需要点击/移动的前景对象。

### Cutout

- 对可交互物、前景人物、树木、道具等生成透明 PNG。
- 去除背景。
- 裁切到 alpha bounds。
- 保留足够透明边缘避免显示切边。

### 分层规则

任何对象只在以下情况独立成 cutout：

- 需要点击/拖拽。
- 需要程序化运动。
- 需要明显前后景深度。
- 会在剧情中改变状态。

不要把每个装饰物都拆成独立图片。

## 阶段 4：封面体系

优先生成一个稳定的主视觉母版，再派生：

- `cover.jpg`
- `cover-shelf.webp`
- `logo.png`
- `logo-strip.webp`

本地化封面尽量保持同一主视觉，只改变文字层/标题图形，避免每种语言重新生成整张封面导致角色和构图漂移。

支持文本语言：en/zh/ja/fr/es。

## 阶段 5：Pin

- 从 `book-spec.collectibles.pins` 读取。
- 优先复用已经存在的场景对象视觉。
- 必要时生成 Pin 主图和 strip/紧凑派生。
- 不硬编码数量。

## 阶段 6：词汇卡

从正文、Quiz 和学习目标中选取真正需要的核心词，不是所有语义 token 都必须有卡片。

优先批量生成：

```text
3x3 sheets
  ↓
按白色 gutter 稳定切分
  ↓
words/cards/<word>.jpg
```

保留源 sheet 以便复查和重切。

## 阶段 7：语音生产

只生成：

```text
en / zh / ja
```

法语和西班牙语不生成语音资产。

### 7.1 本地 CosyVoice 健康检查

不能只判断模型目录是否存在。必须至少验证：

1. 运行环境可加载。
2. `Fun-CosyVoice3-0.5B` 可以成功初始化。
3. 用一条短句做推理健康检查。
4. 输出音频可解析且非空。

成功后才标记：

```yaml
provider: local-cosyvoice3
```

### 7.2 OpenAI 兜底

如果本地 CosyVoice 不可用：

- 使用 OpenAI TTS。
- 使用现有授权/环境配置，不索取或打印敏感凭证。
- 记录实际使用的模型、voice、instructions。

不要因为某一页本地 TTS 失败而让其他已经成功的页面重新生成。

### 7.3 逐页旁白

每种语音语言按页输出：

```text
page-1.mp3
page-2.mp3
...
```

旁白指令来自 `book-spec.narration`，应保留儿童绘本叙事感，避免过度表演。

## 阶段 8：时间对齐

对每个已生成旁白文件：

1. 优先本地 Whisper。
2. 若本地 Whisper 不可用，尝试 Provider 可靠词级时间戳。
3. 最后才允许使用现有能量对齐。

输出：

```text
timings.json
```

必须校验：

- 词序不倒退。
- 时间区间单调。
- 最后一个词不明显超出音频时长。
- 正文清理了 `{word:target/action}` 等非朗读标记后再匹配。

## 阶段 9：Quiz 语音

每个 Quiz 问题生成：

```text
qN.mp3  # 问题
rN.mp3  # 正确反馈
wN.mp3  # 错误/解释
```

只生成 en/zh/ja。

Quiz 视觉优先复用：

- portrait
- art
- word cards

除非 `book-spec` 明确需要，不额外生成 Quiz 专用图片。

## 阶段 10：音乐和环境音 Prompt

第一版不调用音乐/音频生成模型。

输出：

```text
audio/music-prompt.json
audio/ambience-prompt.json
```

最小结构：

```json
{
  "purpose": "background-music",
  "duration": "60s loopable",
  "mood": ["gentle", "curious", "warm"],
  "tempo": "slow",
  "sound": ["celesta", "soft strings"],
  "constraints": [
    "no vocals",
    "no sudden loud transitions",
    "child-friendly",
    "seamless looping"
  ],
  "storyUsage": ["pages 1-4: quiet curiosity", "pages 5-8: gentle lift"],
  "prompt": "..."
}
```

环境音 Prompt 同理，重点描述空间、自然声音、动态层次和循环要求。

## 阶段 11：格式加工与优化

按运行时需要执行：

- JPG/WebP resize/compress。
- PNG 背景移除和 alpha trim。
- 音频格式转换。
- 派生缩略图。
- sha256。

保留原始或可追溯的生成结果，不要只保留最终压缩图。

## 阶段 12：素材验收

每个素材至少检查：

- 文件存在且可解析。
- 格式和尺寸合理。
- 角色身份一致。
- 背景/cutout 分层正确。
- 透明边缘正确。
- 不包含明显乱码/水印/错误文字。
- 语音语言正确、无明显截断。
- timings 可用。

任何 required 素材失败都不能把整个 manifest 标为 ready。

## `asset-manifest`

只有 `produce-assets` 协调 Agent 可以写 `asset-manifest`。子 Agent 必须返回结构化 `asset-result`，至少包含 `id/status/output/provider/processing/validation/hash`，由协调 Agent 原子合并，避免并行写冲突。

必须记录：

- provider/model。
- prompt 或 promptRef。
- referenceAssets。
- processing。
- usedBy。
- output path + hash。
- validation status。

## repair mode

收到 finding 时：

- 只重生成失败素材。
- 如果素材有派生物，只重做其下游派生。
- 不改变 `book-spec` 语义。
- 如果发现设计本身不可实现，返回 `ownerStage: design`，不要自行改设计。
