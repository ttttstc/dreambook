---
name: design-book
description: |
  把 Dreambook 创作意图设计成唯一权威 `book-spec`。负责故事结构、逐页脚本、纸艺场景分层、主角视觉与行为、互动、语义动作、Quiz、Pin、本地化、旁白方向、音乐/环境音 Prompt 规格和验收标准。适用于新书设计、现有书设计修订、把主题转成可生产制书规格。第一版必须按纸艺主角 + Three.js 动效设计，不默认规划 GLB。
---

# design-book

开始前读取 `../CONTRACTS.md`。

## 核心原则

`book-spec` 是设计事实源。所有下游只能实现它，不能重新设计它。

设计只回答：

- 这本书讲什么。
- 每页发生什么。
- 主角为什么这样行动。
- 页面需要哪些视觉对象。
- 用户可以怎么互动。
- 哪些词和对象形成语义联动。
- 需要生成哪些素材。
- 什么算完成。

不要在此决定：

- Three.js 精确坐标。
- 弹簧常数。
- 网格层级。
- 图片压缩质量。
- 最终代码组织。

## 输入

- 创作意图或主题。
- 可选的人物、教育目标、风格参考、年龄、页数、语言要求。
- repair mode 时输入当前 `book-spec` + findings。

## 默认产品范围

- 8–12 页。
- 单一清晰主线。
- 1 个主要主角，少量配角。
- 每页 1–2 个主要剧情动作。
- 每页 1–2 个主动互动点。
- 视觉保持 Dreambook 纸艺立体绘本基调。
- 不为了“丰富”堆叠无关动画和图片。

## 阶段 1：锁定故事意图

形成：

- 目标年龄与阅读复杂度。
- 一个清晰 premise。
- 一个主要情绪/成长弧线。
- 1–3 个学习或认知目标。
- 主角人格和视觉识别点。

故事必须适合互动绘本，不要写成只能靠长段文字成立的故事。

## 阶段 2：角色设计

每个主角至少定义：

```yaml
id: hero
visualIdentity: string
personality: []
signatureFeatures: []
silhouette: string
motionProfile:
  energy: medium
  movementStyle: soft-and-bouncy
  signatureMotions:
    curious: head-tilt
    nervous: small-step-back
    happy: two-step-hop
assetBudget:
  maxCoreImages: 4
```

### 主角动作设计规则

动作不是固定模板随机拼接，必须服务剧情。

同一个角色在故事中的动作语言应随角色弧线变化。例如害羞角色可从：

```text
小幅后缩 → 探头靠近 → 主动移动 → 大幅庆祝
```

不要让所有角色都用相同的 `wave/jump/look` 组合表达所有情绪。

## 设计阶段的并行策略

故事核心、角色弧线和逐页 `beat` 大纲必须先由父 Agent 串行锁定；这是后续并行设计的共同事实。

锁定后可启动 3 个子 Agent 并行补全不同关注面：

```text
A：页面正文 + 语义词候选
B：场景分层 + 主角行为 + 互动
C：学习目标落点 + Quiz + Pin
```

三个子 Agent 只返回结构化章节，不直接写最终 `book-spec`。父 Agent 合并时必须检查：

- 页面 beat、正文、场景和动作是否表达同一件事。
- 语义 token 是否能映射到真实对象/动作。
- 互动是否需要新增素材。
- Quiz/Pin 是否复用已有视觉。

英文正文冻结后，`zh/ja/fr/es` 可按语言并行本地化；每个语言子 Agent 必须基于同一冻结正文和语义映射，最终仍由父 Agent 统一写回 `book-spec`。

不要在故事大纲尚未稳定时按页并行自由创作，否则会加剧角色弧线、伏笔和节奏漂移。

## 阶段 3：逐页剧情与场景设计

每一页必须同时设计：

1. `beat`：这一页推动什么故事。
2. `emotion`：主角当前情绪。
3. `text`：页面正文。
4. `scene`：背景、纸片前景、主角、深度关系。
5. `heroBehavior`：生命层、剧情层、反馈层。
6. `semanticActions`：文本词语和对象/动作的映射。
7. `assetNeeds`：真正需要生产的素材。

推荐结构：

```yaml
- number: 3
  sceneId: windy-meadow
  beat: 主角第一次决定追上飞走的风筝
  emotion: hesitant-to-determined
  text:
    en: "..."
    zh: "..."
    ja: "..."
    fr: "..."
    es: "..."
  scene:
    background: meadow-sky
    foregroundObjects: [grass, fence, kite]
    heroPresence: true
    depthIntent: "hero front; grass mid; sky back"
  heroBehavior:
    idle: [soft-breath, blink, tail-sway]
    storySequence:
      - look-at:kite
      - lean-forward
      - small-step
    environmentResponses:
      - wind:body-lean
      - wind:tail-follow
    interactions:
      - tap:small-hop
      - tap:look-at-kite
  semanticActions:
    - word: wind
      target: wind
      action: gust
    - word: chase
      target: hero
      action: run
  assetNeeds:
    - meadow-sky
    - grass
    - fence
    - kite
```

## 阶段 4：纸艺主角资产计划

先尝试用 `hero-body.png` + Three.js 表达全部动作。

只有动作确实需要，才新增：

- 眼睛/表情辅助图。
- 1–2 个可动部件。
- 0–1 个替代姿态。

禁止一动作一张图。

### 资产预算检查

若主角核心图片计划超过 4：

1. 先重新设计动作组合。
2. 尝试 transform / spring / follow / programmatic effects。
3. 仍无法表达时才保留额外图片，并在设计中写明原因。

## 阶段 5：互动设计

互动必须满足至少一项：

- 推进或呼应剧情。
- 加强角色反应。
- 揭示场景细节。
- 强化词语理解。
- 产生有意义的收藏反馈。

不要为了“页面看起来热闹”添加无关热点。

优先复用 Dreambook 现有交互原语：

- tap
- hover
- drag
- story verb action
- spring kick
- moveTo / target
- glow / burst / wind / bounce

## 阶段 6：Quiz 与 Pin

### Quiz

- 通常 3–5 题。
- 优先复用已有 `portrait / art / word-card` 作为选项图。
- 不默认生成 Quiz 专用视觉素材。
- q/r/w 语音仅 en/zh/ja。

### Pin

- 从故事的重要角色、物体或概念中选取。
- 数量由书本设计决定，不硬编码固定数字。
- Pin 必须能自然落到具体页面或互动对象。

## 阶段 7：本地化

正文默认支持：

```text
en / zh / ja / fr / es
```

语音只支持：

```text
en / zh / ja
```

翻译必须保持儿童可读性、页内长度和语义动作可映射性，不逐字硬译。

## 阶段 8：旁白与声音设计

为 en/zh/ja 分别定义旁白方向，但保持同一叙事人格。

音乐和环境音只定义生成 Prompt 规格，不产生音频文件。

## 阶段 9：验收定义

只列必须覆盖的主场景。例如：

```yaml
acceptance:
  requiredScenarios:
    - id: story-complete
      expected: PASS
    - id: hero-alive-on-every-hero-page
      expected: PASS
    - id: semantic-actions-resolve
      expected: PASS
    - id: voice-en-zh-ja-complete
      expected: PASS
```

不要重复逐页行为规格。

## 输出

输出一个完整 `book-spec.yaml` 或 `book-spec.json`。

同时给出一份简短设计摘要，包括：

- 故事一句话。
- 主角和成长弧线。
- 页数。
- 主角核心图片资产预算。
- 场景背景/cutout 规模。
- Quiz / Pin 数量。
- 语音语言。
- 任何需要人工注意的高风险点。

## repair mode

只修改 finding 涉及的设计字段和明确依赖字段。

任何设计变化都必须输出：

```yaml
changed:
  - path: pages[3].heroBehavior
    reason: ...
invalidates:
  - asset: ...
  - build: scene:...
```

不要默默让整本书全部失效。
