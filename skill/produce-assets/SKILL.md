---
name: produce-assets
description: |
  为 Dreambook 生成艺术方向概念板，或根据冻结的 `book-spec` 生产、加工、归档和验收全部媒体资产，并输出权威 `asset-manifest`。覆盖 GPT Image 2.5 生图、纸艺主角包、场景背景/cutout、封面、Pin、词卡、中英日旁白与 Quiz 语音、本地 Whisper 时间对齐，以及音乐/环境音 Prompt 和可选最终音频。第一版默认不生成 GLB；TTS 优先本地 Fun-CosyVoice3-0.5B，本地不可用时 OpenAI 兜底。
---

# produce-assets

阶段放行只按 [生产门禁](../verify-book/references/stage-gates.md) 执行；状态与证据规则不在本阶段重复定义。

制书前按 [检视执行指南](../verify-book/references/inspection-playbook.md) 第 1–2 节确定参考与阶段出口；本阶段自检使用第 3–4 节的对应案例及证据规则。维护本 Skill 时执行第 5 节反例演练。

开始前读取 `../CONTRACTS.md`。

先读取/建立 `.dreambook/production-brief.yaml`，确认本书有效的 `maxRuntimeBytes`、`acceptanceScope`、实际参考文件和本轮硬要求。素材类别、生命周期、候选 handoff、透明结构、去重预算和返工次数以共享合同第 0 节为准；本文件只描述素材生产责任，不另设第二套默认。

同系列高还原任务须读取 [三本设计基因](../design-book/references/reference-design-genes.md)，按本阶段对应章节实施；进度书签（主题布带）与收藏 Pin（珐琅徽章）分别验收。

`asset-manifest` 字段可参考 [references/asset-manifest-template.yaml](references/asset-manifest-template.yaml)。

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

素材规划或实现遇到明确的媒介、纹理、空间效果或移动性能难题时，可以按共享合同选择性读取当前已安装或已可访问、且匹配的专家 Skill。它只提供实现方法参考；优先使用 Dreambook 已有能力，当前不可访问或无匹配时静默继续自主生产，读取失败记录 warning 后继续。不得自动下载、镜像/fork、建立固定映射或运行时依赖外部 Skill；知识来源不进入 `asset-manifest`。

外部建议必须服从冻结 `book-spec`、GPT Image 2.5 的正式图像约束、V1 默认不进入 GLB 的边界、素材生命周期和有效运行时预算。外部 Skill 缺失不能把必需的高质量语义素材降级为 SVG、Canvas/CSS、primitive 或占位图，也不能豁免 TTS、媒体 provenance、文件哈希和真实验收要求。

### 生产状态与 handoff

每个结果必须区分 `candidate`、`generated`、`integrated`、`verified`。生成子 Agent 返回独立目录中的路径、revision、源/输出哈希、直接依赖、验收范围和未知项；协调 Agent 核对后才写入 manifest。即使文件名相同，迟到 handoff 也不能覆盖当前运行时；只有实际加载哈希与候选一致、缓存/版本已更新并有对应证据时才可进入 `integrated`。

`produce-assets` 支持两个边界清晰的模式：

- `preview`：输入 `art-direction-options`，每个候选只生成一张概念板，供用户选择；不生成正式整书资产，不把概念板写成正式 `asset-manifest` 的 required/ready 资产。
- `final` / `repair`：只接受已冻结的 `book-spec`，生成或局部返工正式资产。

## 输入

必需：

- `final` / `repair`：已冻结的 `book-spec`；已存在的 legacy 书籍可沿用原有冻结方向。
- `preview`：`design-book explore` 输出的 `art-direction-options`。
- Dreambook 运行时底座约束。
- 目标书籍资源目录。

可选：

- 已有合法参考图。
- 本地模型位置/启动方式。
- OpenAI 凭证或已连接运行时能力。
- repair findings。

## 输出目录建议

书籍私有素材路径位于目标书籍目录内；书架 Hover 墙面属于平台公共资源，必须明确写入 `app/public/textures/walls/`，不能因为“不在书籍目录”而漏产：

```text
books/<id>/
├── source/
│   ├── book-spec.yaml
│   ├── art-direction/
│   │   ├── options.yaml
│   │   └── preview/
│   ├── references/
│   ├── prompts/
│   └── generation/
├── art/
├── audio/
│   ├── music-prompt.json
│   ├── ambience-prompt.json
│   ├── music.mp3              # 可选；只有正式生成并验收后才引用
│   └── ambience.mp3           # 可选；只有正式生成并验收后才引用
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

另有平台公共资源：

```text
app/public/textures/walls/<book-id>.jpg
app/public/textures/walls/<book-id>-normal.jpg
```

英文作为默认语言可继续使用根目录 `voice/` 和 `quiz/`。

## `preview` 模式：概念板

只为 `art-direction-options` 中的每个候选生成一张概念板。概念板必须同时展示主角、代表场景、色彩关系、材质感觉和标题排版示意；它是方向选择证据，不是可直接进入整书运行时的页面资产。

预览模式同时输出工作区或外部 Artifact 中的 `source/art-direction/preview/manifest.yaml`，记录候选 ID、概念板 URI、生成参数、自检结果、修复次数和证据；该预览 manifest 不进入 Git。

生成后立即自检：候选 ID 是否正确、视觉差异是否真实、故事理由是否可解释、画面是否包含全部五类信息、是否无乱码/水印/明显角色漂移。失败时只返工该概念板，复检通过后才交给 `create-book`；所有候选通过前不得进入正式生产。

`preview` 模式不得生成或标记正式 `hero`、`background`、`cutout`、`cover`、`voice`、`quiz-voice` 或 `ready` 资产。

## 阶段 1：创建素材生产计划

`preview` 模式不执行本阶段的整书资产计划，只根据 `art-direction-options` 创建概念板计划；`final` / `repair` 模式才从冻结 `book-spec` 解析全部 `assetNeeds`。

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

计划必须显式包含四类容易漏掉的外壳资产：封面与书架派生、标题 Logo、专属墙面及 normal、风格化 Pin 主图/strip；若运行时显示词卡，还必须包含核心词卡和源 sheet。计划不能只统计页面背景和角色图。

每项生产记录同时记录 `referenceAssets`、`visualSystem`、`plotUse`、对应页码/状态和验收证据。紧凑 manifest 只收录最终运行时文件、尺寸/哈希和生命周期；完整记录留在工作区或外部 Artifact。只在 manifest 中声明存在而没有实际文件、尺寸、哈希和检查结果，不算完成。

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
                      单资产加工 + 自检 + generated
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
- `preview` 模式只消费对应候选方向；`final` / `repair` 只消费冻结 `book-spec` 中的单一方向（legacy 书籍沿用其原有方向），不能让生成任务重新猜画风。

### 对象素材硬约束

- 关键角色、背景、封面、Pin、书签、词卡、Quiz 选项图和需要绘本质感的静态对象，都必须由 GPT Image 2.5 生成高质量图像/纹理，再按运行时需要做去背、alpha trim、裁切或尺寸派生。
- 不能因为对象简单就用 SVG、Canvas/CSS 图形或 Three.js 几何体替代正式美术；房子、勺子、铃铛、云船、毯子、车票等语义对象必须有 `sceneAssets`/`art/manifest.json` 中的高质量 PNG/JPG/WebP。Three.js 只负责已存在栅格素材上的光照、阴影、粒子、路径和其他动态效果。
- 程序化对象必须记录用途、可见剧情意义、目标锚点和质量检查；它不是缺图时的 fallback。声明为图像资产的对象仍必须有实际 `provider/model`、生成提示词或 `promptRef` 和高质量自检证据。

角色参考图必须明确：

- 完整轮廓。
- 色彩和材质。
- 纸艺/水粉绘本质感。
- 无无关文字和水印。
- 便于后续 cutout 和一致性生成。

### 角色视觉组与纸艺主角包

先按 `book-spec.characters[*].visualGroups` 锁定每个角色的视觉组。视觉组数量按剧情需要决定，不设人为上限；每组必须写明 `plotUse`、页码、姿态/表情、道具和不可跨越的状态边界。生成时先做一张稳定的角色标准参考，再从同一参考派生各组，禁止让不同生图任务各自重新猜角色。

`scene.characterVisualFit` 是必填绑定：每个出场角色必须指定 `characterId + visualGroup + pose + props`。例如“张开双臂等待”和“已经抱住主角”不能共用一个没有说明的原图；如果程序化变换足以表达，就保留同组并在构建中实现；只有程序化表达不足时才新增派生组，并记录不可替代的剧情状态原因。角色需要多少组由剧情决定，不以固定数量限制。

从最小核心图片集开始。只有当 Three.js、程序化变换或已有素材组合无法表达一个真实剧情状态时，才增加角色图片，并在 manifest 中记录不可替代表达原因；不设固定数量上限。

优先生产：

```text
hero-body.png
```

再根据 `heroIntent.storyBeats` 的剧情意图和实际运行时需求决定：

```text
hero-eye-closed.png
hero-arm.png
hero-tail.png
hero-body-alt.png
```

禁止为每个动作都生一张状态图。

所有派生资产必须使用角色参考作为一致性锚点；同一组资产不得出现物种、关键颜色、脸部特征、服饰或比例漂移。

角色参考未锁定时，只阻塞依赖角色视觉的任务；无主角背景、语音、词卡计划和声音 Prompt 可以继续并行。

## 阶段 3：场景美术

### 背景卡

- 每个场景生成独立绘本背景。
- 通常输出约 1600px 宽、接近 `4:3`（约 `1.30–1.38`）的优化 JPG/WebP，与前三本书的背景卡比例对齐。
- 背景只承担空间、光线、远景和不可变装饰；不在背景中烘焙角色、按钮、可点击/移动/拿取/打开/改变状态的前景对象。
- 按 `book-spec` 记录主角和正文安全区，保留可放置纸片角色的留白；若背景已经画入会由运行时创建的星星、灯笼、船或道具，必须删除其中一份并在 manifest 备注。
- 背景生成后逐张检查宽高比、留白、可分层性和重复对象，不能只检查文件存在。
- 背景、角色和前景必须体现冻结方向的媒材、边缘、光影、色彩阶段和空间语言；不符合时局部返工。
- 同一故事中跨页重复出现的候选地点、房子、天体或关键道具必须从同一母版/参考资产派生，或记录稳定的身份锚点；不能每页独立生图造成形象、数量和逻辑漂移。若背景直接呈现多个候选，应让数量和差异一眼可数、可比较。
- 页面 1、关键选择页和展开书籍实际视口属于高质量抽检页：禁止用低清、扁平几何或临时占位资产交付。即使文件已存在，只要层次、材质、主体清晰度或剧情匹配不达前三本基准，就应允许重新生成并更新所有派生物。
- 每个关键页面按 `richnessPlan` 生产角色覆盖完整的资产角色：空间背景、当前主焦点、主角、至少一个剧情支撑对象/配角或有语义的深度层。不能用同一张主角图加空背景覆盖所有剧情状态；缺少某一角色必须记录设计理由和替代的可见变化。

### Cutout

- 对可交互物、前景人物、树木、道具等生成透明 PNG。
- 这些 cutout 必须来自 GPT Image 2.5 生成的高质量对象图，再执行去背和 alpha bounds 裁切。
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

封面沿用前三本的系列外壳：约 `3:4` 竖构图、一个清晰主角、一个核心意象、一个故事世界瞬间，并保留系列 Logo/页脚层。标题必须真实出现在 `logo.png` 或等价标题层中，不能只存在于 `story.json`。

标题默认放在顶部安全区并放大到封面和书架尺寸都清晰可读；必须使用当前语言的真实标题，不得出现无标题、文件名、英文兜底或过小英文标题。标题不能遮挡主角，`cover-shelf` 和 `logo-strip` 也必须保持同一标题层级。

`cover-shelf.webp` 是书架展示派生，不是简单省略或任意裁剪；必须检查在书架卡片中主体、标题和系列标识仍可识别。`logo-strip.webp` 要与 `logo.png` 属于同一标题系统。

本地化封面尽量保持同一主视觉，只改变文字层/标题图形，避免每种语言重新生成整张封面导致角色和构图漂移。若支持本地化标题，必须为实际展示语言提供对应 Logo/标题，不得静默回退成无标题封面。

标题、正文和语言切换文字由运行时或独立文字层渲染；生图只提供排版示意或无文字主视觉，不能把最终正文烘焙进图片。

支持文本语言：en/zh/ja/fr/es。

## 阶段 5：Pin

另行生产进度书签 `app/public/bookmarks/<book-id>.png`：主题细长布带、收尖/流苏、上方进度标签留白；使用三本书签参考。它不属于 `pins/`，不能由 Pin 缩小代替。分别记录来源、尺寸、哈希并检查展开/书架进度显示。

- 从 `book-spec.collectibles.pins` 读取。
- 收藏 Pin沿用前三本的纸艺/珐琅徽章视觉系统：透明背景、紧凑轮廓、统一边框/高光/阴影和收藏板可读尺寸。
- 必须生成独立的 Pin 主图与 strip 派生；禁止把 `character.png` 或场景 cutout 原图直接改名、缩小后当 Pin。
- 每个 Pin 的生产记录必须引用 `referenceAssets`、`visualSystem`、`plotUse`、获取页和所表现的角色视觉组/状态；若角色带道具，画面必须与该页剧情一致。这些追溯字段留在 asset-result 或外部 Artifact，紧凑 manifest 只保留最终 Pin 文件、路径、哈希和生命周期。
- 不硬编码数量。

## 阶段 6：词汇卡

从正文、Quiz 和学习目标中选取真正需要的核心词，不是所有语义 token 都必须有卡片。

先列核心词清单，再生成卡片和源 sheet。只要产品界面或验收场景显示“点一点词语/卡片”，核心词卡就属于 required；`words/manifest.json` 不能以空 `cards` 通过。每张卡需能追溯到正文页、学习目标或 Quiz，并检查文字、图示和点击路径一致。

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

旁白指令来自 `book-spec.narration`，应保留儿童绘本叙事感；中文默认普通话，日文默认清晰通用标准日语，英文默认清晰通用英语；发音清晰标准、声音轻柔稳定，避免过度表演。

生成前把目标正文、参考音频真实转写、风格指令和速度参数分开。CosyVoice 零样本接口的 `prompt_text` 只能传入参考 WAV 实际说出的文本；“温柔、清楚、慢一点”等风格要求放在独立字段，不能混进参考转写，也不能让任何提示词、控制前缀或标记进入目标正文。

速度必须显式传入并以前三本同语言音频为基准校准；书籍目标默认落在基准中位数 ±15%，单页不能成为明显快/慢离群值。生成少量样本后先测时长/字词速率，再批量生产，禁止使用“模型默认语速”作为验收结论。

按共享合同第 11 节与编排失效规则比较朗读输入/声音配置哈希：朗读内容变化重新生成受影响语音；只改 target/action 不强制重生声音，但必须重验映射。中文先抽检标准普通话、轻柔稳定和自然停顿，排除英文腔、方言化、含混及提示词朗读。

每页生成后必须把 ASR/人工复听结果与清理后的目标正文逐句核对：不得漏读、增读、错读、夹带提示词或其他语言；检查标准发音、吐字清晰、重音自然、声音轻柔稳定。每种语言至少抽检一个页面的完整听读质量；任一项失败，只重生成该页并重新对齐、复检，不能把文件存在视为通过。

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
- 通过 ASR 或等价语言检查确认音频和目标正文相符；无其他语言、提示词/控制前缀泄漏或严重口音误读。
- 检查发音清晰、标准、重音自然和声音轻柔稳定；不符合目标语言儿童听读要求即 `failed`。
- 每种语言保留人工听读或可靠声音质量检查证据；缺少证据时标记 `DEGRADED`，不得当作完整 PASS。
- 校验单页和全书速率、首尾静音、截断、爆音和响度；无法运行 Whisper 时必须在 manifest 标明降级，不能伪装成完整对齐。

## 阶段 9：Quiz 语音

每个 Quiz 问题生成：

```text
qN.mp3  # 问题
rN.mp3  # 正确反馈
wN.mp3  # 错误/解释
```

只生成 en/zh/ja。

Quiz 语音同样必须只朗读对应问题/反馈正文，发音清晰标准、声音轻柔稳定；生成后按同一套正文一致性和听读质量规则自检，失败只返工对应 q/r/w 文件。

Quiz 的 q/r/w 文本必须与最终渲染的字符串逐条比对；不能把对象、数组或内部字段直接送入 TTS，也不能让音频对应另一道题、另一种语言或旧版本文案。

Quiz 视觉优先复用：

- portrait
- art
- word cards

除非 `book-spec` 明确需要，不额外生成 Quiz 专用图片。

## 阶段 10：音乐和环境音

先生成可复用的 Prompt 规格。若冻结的 `book-spec` 或产品目标需要最终音乐/环境音，可继续生成正式音频；最终文件必须作为 `music` / `ambience` 资产写入 manifest，并完成解析、循环、响度、语音泄漏和剧情使用范围检查。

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

若生成并接入最终音乐/环境音，必须做页面情绪和剧情对应的听感抽检；“能播放”不等于合格，错误配乐应返工或回退到明确 fallback。

若生成最终音频，除 Prompt 外还必须记录：实际 provider/model、输出格式与时长、循环边界、响度/峰值检查、是否含语音，以及对应页面或场景。运行时只注册存在且 `lifecycle: generated` 或后续状态且已通过 generated 门禁的文件；否则使用明确 fallback。

## 阶段 11：格式加工与优化

按运行时需要执行：

- JPG/WebP resize/compress。
- PNG 背景移除和 alpha trim。
- 音频格式转换。
- 派生缩略图。
- sha256。

保留可追溯的生成结果，但原始母版、候选图、验证截图和机器报告默认写入工作区或外部 Artifact，不进入 Git；用 URI/运行 ID、SHA256、模型/版本和 revision 关联它们。压缩前后的运行时依赖要按 production brief 的有效 `maxRuntimeBytes` 和去重后的实际文件计算，包含全部支持语言、Quiz 和书籍专属 `app/public` 资源；没有用户覆盖时默认 `10,000,000` bytes。预算不能通过删除这些非运行时产物来换取通过。

对带窗洞、孔洞、帘幕/镂空或叠层的 cutout，不能以 alpha extrema、alpha bounds 或 perimeter 单项通过代替结构检查。必须把最终输出与未修改母版对照，并在深色、浅色、中间色三种纯色底上检查内部透明/不透明关系；残留棋盘格/黑底、误填封闭窗洞、误删帘幕/边框或主体结构变化，均需返工。将三底色 contrast sheet、母版路径和检查结论写入验证证据。

## 生成后自检闭环

每个资产完成生成和加工后立即自检，不等整批完成。自检至少覆盖：

- 是否来自正确的候选方向或冻结 `book-spec`。
- 是否符合页码、剧情用途、角色视觉组、姿态、道具和色彩阶段。
- 背景是否可分层，透明边缘是否干净，文字是否未被烘焙。
- 关键场景是否达到前三本的主体尺寸、细节密度和纸艺层次；亲子/配角比例是否自然、没有重叠；路径/金线/光束是否真正连到对应对象锚点。
- `visual.changes` 的每个关键变化是否有可见素材或已批准的程序化表现；不能只在 manifest 中声明“有动效”。旧书的 `textBeatMap`/`environmentEffects` 继续按原格式复核。
- 视觉变化的光照、阴影、材质、色调、粒子、空气层、深度、镜头或路径是否有明确的屏幕结果；效果缺少承载它的高质量对象/背景时，先补资产，不用发光覆盖空场景。
- 关键页面是否同时有背景、主焦点、主角和剧情支撑/深度层；素材不足时先补齐高质量角色/道具/前景层，再考虑粒子和发光。
- 语音是否与清理后的正文逐页一致，发音标准清晰，声音轻柔稳定，时间轴可用。
- 当前语言的封面标题、收藏 Pin、对象点击词和 Quiz 文案是否没有英文或内部对象名泄漏。

失败时只返工失败资产及其直接派生物，完成后再次自检。自检与 generated 门禁通过后返回 `asset-result.status: generated`，由构建接入后再核验 integrated/verified；相同根因做两次机械修复仍失败或生成能力不可用时，改变方法或返回 `failed`/`DEGRADED` 和证据，不得伪装为 ready。

## 阶段 12：素材验收

每个素材至少检查：

- 文件存在且可解析。
- 格式和尺寸合理。
- 艺术媒材、边缘、光影、色彩阶段和动效所需视觉提示与冻结方向一致。
- 角色身份一致。
- 角色视觉组按需派生，且每个页面的 `characterVisualFit` 与实际姿态/道具一致；新增视觉组必须有不可由 Three.js 或已有素材表达的剧情理由。
- 主角每个剧情页至少有一个与文字或 beat 对应的可见动作；配角只在承担剧情职责时要求动作。
- 背景/cutout 分层正确。
- 背景比例、safe zone 和不可烘焙对象规则通过；没有与运行时重复的交互物。
- 封面约 3:4 且有真实标题/Logo；书架封面、Logo strip、墙面 JPG/normal 均存在并与系列视觉统一。
- Pin 主图和 strip 是风格化徽章资产，不是原始角色 cutout 的直接缩略图。
- 核心词卡、卡片 manifest 和源 sheet 闭合，不能出现空卡片集。
- 透明边缘正确。
- 不包含明显乱码/水印/错误文字。
- 语音语言正确，逐页对应清理后的正文，发音标准清晰、声音轻柔稳定，无明显截断、提示词泄漏，并达到基准语速容差。
- timings 可用；Whisper 不可用时明确记录降级方式和风险。

任何 required 素材失败都不能把整个 manifest 标为 ready；缺少实际运行时或听读证据时保持 `NOT VERIFIED`/`DEGRADED`，不把静态生成结果当作 PASS。

## `asset-manifest`

只有 `produce-assets` 协调 Agent 可以写 `asset-manifest`。子 Agent 必须返回结构化 `asset-result`，至少包含 `id/status/output/provider/processing/validation/hash`，由协调 Agent 原子合并，避免并行写冲突；协调 Agent 只把最终运行时条目压缩写入 manifest，完整 asset-result 归档到工作区或外部 Artifact。

必须记录：

- provider/model。
- prompt 或 promptRef。
- referenceAssets。
- visualSystem（本书方向 ID/修订、基准书、系列样式和派生关系）。
- plotUse（使用页、剧情状态、姿态/表情和道具）。
- processing。
- usedBy。
- output path + hash。
- output 尺寸/比例。
- validation status + 可复查的证据路径或检查结果。

## repair mode

收到 finding 时：

- 只重生成失败素材。
- 如果素材有派生物，只重做其下游派生。
- 不改变 `book-spec` 语义。
- 如果发现设计本身不可实现，返回 `ownerStage: design`，不要自行改设计。
