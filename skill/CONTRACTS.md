# Dreambook V1 Shared Contracts

本文件定义五个 Skill 共同遵守的核心合同。除非用户明确要求改变产品边界，否则各 Skill 不得自行重解释这些约束。

## 1. 权威产物

### `book-spec`

`design-book` 的唯一权威输出。它描述“做什么”和“为什么”，不描述 Three.js 坐标、压缩参数、弹簧常数、最终文件路径等构建细节。

最小结构：

```yaml
schemaVersion: dreambook/v1
book:
  id: string
  workingTitle: string
  defaultLanguage: en
  supportedTextLanguages: [en, zh, ja, fr, es]
  voiceLanguages: [en, zh, ja]
  ageRange: string
  readingLevel: string
  theme: string
  learningGoals: []
  pageTarget: 8-12

artDirection:
  baseStyle: dreambook-paper-pop-up
  mood: []
  palette: []
  illustration:
    medium: gouache-picture-book
    texture: tactile-paper
    detail: medium
    lighting: warm-soft
  composition:
    depthLayers: 2-4
    whitespace: balanced
  references: []

characters:
  - id: hero
    role: protagonist
    visualIdentity: string
    personality: []
    silhouette: string
    signatureFeatures: []
    motionProfile:
      energy: low|medium|high
      movementStyle: string
      signatureMotions: {}
    assetBudget:
      maxCoreImages: 4

story:
  premise: string
  arc:
    setup: string
    development: string
    climax: string
    resolution: string

pages:
  - number: 1
    sceneId: string
    beat: string
    emotion: string
    text:
      en: string
      zh: string
      ja: string
      fr: string
      es: string
    scene:
      background: string
      foregroundObjects: []
      heroPresence: true
      depthIntent: string
    heroBehavior:
      idle: []
      storySequence: []
      environmentResponses: []
      interactions: []
    semanticActions: []
    assetNeeds: []

quiz:
  enabled: true
  questions: []

collectibles:
  pins: []

narration:
  languages: [en, zh, ja]
  narratorDirection: string
  perLanguage: {}

soundDesign:
  musicPrompt: {}
  ambiencePrompt: {}

acceptance:
  requiredScenarios: []
```

### `asset-manifest`

`produce-assets` 的权威输出。记录“实际生成了什么、怎么生成、放在哪里、是否通过验收”。

```yaml
schemaVersion: dreambook-assets/v1
bookId: string
assets:
  - id: string
    type: hero|background|cutout|cover|logo|word-card|pin|voice|quiz-voice|prompt
    language: en|zh|ja|fr|es|null
    usedBy: []
    source:
      provider: string
      model: string|null
      promptRef: string|null
      referenceAssets: []
      jobId: string|null
    processing:
      removeBackground: false
      alphaTrim: false
      resize: null
      format: string
    output:
      path: string
      width: null
      height: null
      sha256: string|null
    validation:
      status: ready|failed|skipped
      checks: []
      notes: []
```

## 2. 纸艺角色合同

第一版默认不生成 GLB。角色运行时的表现力来自少量纸艺资产 + Three.js 动作原语。

### 图片预算

每个主角：

- `hero-body.png`：必选，完整主体。
- 眼睛/表情辅助图：0–1。
- 独立可动部件：0–2。
- 明显姿态替换图：0–1，仅当前三类方法明显不足时才允许生成。
- 原则上总核心图片资产 `<= 4`。

### 新增图片资产优先级

任何动作都必须按以下顺序尝试：

1. 使用现有图片做 `position / rotation / scale`。
2. 使用已有可动部件。
3. 使用程序化效果：spring、follow、glow、particle、wind、shake、squash 等。
4. 只有前三项无法清晰表达剧情语义时，才新增图片资产。

### 动作分层

- 生命层：呼吸、眨眼、轻微重心变化、特征部件轻摆、视线变化。
- 剧情层：按页面剧情执行的移动、躲避、追逐、伸手、庆祝、困倦等。
- 反馈层：点击、悬停、拖拽、环境变化引发的反馈。

主角只要出现在页面上，就不能长时间完全静止。

## 3. 媒体生成合同

### 图像

- 统一使用 GPT Image 2.5。
- 角色先锁定视觉参考，再生成同角色派生资产。
- 背景为绘本背景卡，通常输出 JPG/WebP；前景和可交互物为透明 PNG。
- 禁止默认生成“整页扁平插画”替代可分层场景。
- 切图必须做透明背景和 alpha bounds 裁切。

### 语音

只生成：`en / zh / ja`。

TTS 优先级：

1. 本地 `Fun-CosyVoice3-0.5B`。
2. OpenAI TTS。

本地模型必须通过健康检查后才算可用；模型文件存在不等于可用。

时间对齐优先级：

1. 本地 Whisper。
2. TTS Provider 的词级时间戳（若可靠）。
3. Dreambook 已有能量对齐兜底。

Whisper 只负责识别/对齐，不负责生成语音。

### 音乐和环境音

第一版不生成最终音乐或环境音文件，只生成：

- `music-prompt.json`
- `ambience-prompt.json`

Prompt 必须包含用途、时长/循环要求、情绪、节奏/声景、禁止项、与剧情的对应关系。

## 4. 运行时合同

`build-book` 应优先复用 Dreambook 现有共享能力，不任意发明新渲染框架：

- `Diorama` 对象注册
- `onTap / onHover / onDrag / onDragEnd`
- `action(name, verb, fn)`
- `updaters`
- pop-up `hinge / rise`
- 弹簧运动
- back card / paper-cut figure
- 程序化粒子、发光、风、水波、摇摆等

纸艺主角运行时应提供稳定 API，至少支持：

```text
idle
lookAt(target)
wave
jump / hop
moveTo(target)
run(direction|target)
hold(target)
react(type)
sleep / wake
kick(x,y,z)
```

底层如何组合图片和 Three.js 动效属于构建实现，不写回 `book-spec`。

## 5. 验收合同

验收只保留主场景和 PASS/FAIL，不重复写大量行为规格。

必须至少覆盖：

- 书籍可从书架进入、翻页、完成、返回。
- 所有页面设计和运行时一一对应。
- 必需素材无缺失。
- 主角视觉身份跨页面一致。
- 主角每页动作符合剧情、情绪和环境，不机械重复。
- 主角存在基础生命感，且不过度堆效果。
- 点击/拖拽/文本语义动作可以正确触发目标对象。
- 中文、英文、日文语音资产和时间轴完整可用。
- 法语、西班牙语不错误引用不存在的语音资产。
- Quiz 和 Pin 可完成。
- 音乐/环境音未生成时，运行时不得引用不存在的文件。

失败必须输出：`ownerStage / artifact / severity / evidence / repairInstruction`，以便 `create-book` 精确回路。
