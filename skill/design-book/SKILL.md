---
name: design-book
description: |
  把 Dreambook 创作意图先转成故事视觉分析与 2–3 套艺术方向候选，再在用户选定后冻结唯一权威 `book-spec`。负责故事结构、逐页脚本、每本书独立的艺术语言、纸艺场景分层、主角视觉与行为、互动、语义动作、Quiz、Pin、本地化、旁白方向、音乐/环境音 Prompt 规格和验收标准。适用于新书设计、现有书设计修订、把主题转成可生产制书规格。第一版运行时仍采用二维分层 + 纸艺主角 + Three.js，不默认规划 GLB。
---

# design-book

开始前读取 `../CONTRACTS.md`。

先读取/建立 `.dreambook/production-brief.yaml`：把用户硬要求、可调整偏好、实际参考文件及用途、语言、有效 `maxRuntimeBytes` 和 `acceptanceScope` 固定下来。默认值与生命周期/候选 handoff 规则统一按共享合同第 0 节执行，本文件不另设预算或状态枚举。

要求前三本同系列还原时，先读 [设计基因](references/reference-design-genes.md)，选择同用途原图并记录继承项和本书变化，再冻结设计。先复用已确认的系列方向；用户已确认方向时不用重走候选选择。

支持三种模式：

- `explore`：完成故事视觉分析，输出 2–3 套艺术方向候选和概念板生产请求；不冻结 `book-spec`。
- `lock`：接收用户选定或微调后的单一候选，补全整书设计并冻结 `book-spec`。
- `repair`：只修复已冻结规范中被 finding 指出的字段及其直接依赖。

候选方案的结构见 [references/art-direction-options-template.yaml](references/art-direction-options-template.yaml)。
已有已冻结书籍默认按 legacy 方向进入 `repair`，除非用户明确要求重新进行艺术方向探索。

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
- 运行时默认保持 Dreambook 二维分层、纸艺主角和 Three.js 底座；具体媒材、纹理、色彩、排版和动效语言按本书艺术方向决定。
- 不为了“丰富”堆叠无关动画和图片。

## 阶段 1：锁定故事意图

形成：

- 目标年龄与阅读复杂度。
- 一个清晰 premise。
- 一个主要情绪/成长弧线。
- 1–3 个学习或认知目标。
- 主角人格和视觉识别点。

故事必须适合互动绘本，不要写成只能靠长段文字成立的故事。

### 内容质量门禁

冻结前先做一次“儿童复述测试”。不看设计说明，只根据逐页正文，必须能回答：主角是谁、想要什么、遇到什么问题、做了什么、结果怎样改变下一页。

故事主线必须形成可复述的因果链：

```text
明确目标 → 可理解阻碍 → 主角行动 → 可观察结果 → 下一步动机 → 结局兑现
```

每页只能有一个主要推进点，并且在 `continuity` 中写清楚：从上一页接住什么、这一页想完成什么、画面上发生了什么变化、下一页为什么必须发生。旅行、听见、准备等过渡页不能只提供氛围，必须改变主角的问题状态。

涉及“选择”时，设计必须给出候选差异、选择依据和选择后的可验证结果。不能让主角只因为作者宣布“该选择了”或听到抽象声音就完成选择。

对于寻找/选择类故事，还要安排节奏变化：线索、一次行动、阻碍或误导、帮助者/关系变化、揭示或选择、结果回收。连续页面不能只是换地点重复“看/听/等待”；每页新增信息必须改变主角目标、位置、关系或下一页问题。

设计冻结前增加一次“儿童视线复述”：只看实际页面草图/候选对象和听清理后的正文，儿童应能指出候选是什么、为什么选中、选择后谁去哪里。候选地点、房子、天体等跨页重复对象必须在设计中声明稳定的身份锚点和复用母版，不能让每页各自生成互相矛盾的形象。

## 阶段 2：故事视觉分析与艺术方向探索

在进入角色和逐页设计前，先把故事转换成视觉决策输入：

- 核心主题和希望孩子感受到的情绪。
- 情绪曲线、叙事速度和关键转折。
- 世界性质、文化背景、主角性质和目标年龄。
- 触感、光线、空间、色彩等感官关键词。
- 适合二维分层运行时的视觉机会和风险。

基于这份分析提出 2–3 套方向，默认 3 套，固定为：

1. 稳健匹配：与故事最自然的艺术解法。
2. 情绪强化：最突出故事核心情绪的艺术解法。
3. 探索方案：更大胆，但仍能由故事分析解释。

每套方向必须给出：

- `id`、短名称、选择理由和主要取舍。
- 媒材、材质、边缘、光影、空间、色彩、排版和动效语言。
- 代表性的角色处理、场景处理、标题排版方式。
- 主要风险、运行时映射方式和禁止项。
- 一张概念板的结构化生产请求：主角 + 代表场景 + 色彩关系 + 材质感觉 + 标题排版示意。

候选至少在三个独立视觉维度上有真实差异，差异必须来自故事，不得只是同一图像换滤镜。`explore` 模式到此暂停，等待用户选择；不生成正式整书资产。

## 阶段 3：用户选择与艺术方向冻结

用户可选择一个候选，也可用自然语言微调一个候选。微调生成同一候选的新修订，例如 `paper-moonlight-v2`；不支持从多个候选拼接方向。

只有明确选择后才进入完整设计。冻结后的 `artDirection` 必须包含：

- `id`、`rationale` 和 `selection.optionId/revision/decision`。
- 每本书自己的 `colorNarrative`，并为每页提供 `visual.colorPhase`。
- `motionLanguage`，说明角色、环境、转场和交互如何组合通用 Three.js 原语。
- `typography`，说明字体、字重、字号、字距、位置和装饰层；正文不能烘焙进图片。
- `culturalDirection`；非文化题材明确写明不适用。
- `runtime`，声明二维分层底座、保守层数和允许的通用原语。

正式 `book-spec` 只保留被选方向。候选方案和概念板留在工作区或外部 Artifact，不进入下游正式资产依赖或 Git 版本边界。

## 阶段 4：角色设计

每个主角至少定义：

```yaml
id: hero
displayName: string
species: string
relation: null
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
      startingCoreImages: 1
      expansionRationale: string
```

### 主角动作设计规则

动作不是固定模板随机拼接，必须服务剧情。

同一个角色在故事中的动作语言应随角色弧线变化。例如害羞角色可从：

```text
小幅后缩 → 探头靠近 → 主动移动 → 大幅庆祝
```

不要让所有角色都用相同的 `wave/jump/look` 组合表达所有情绪。

每个承担剧情职责的角色都必须有短名字和 `species`；亲属角色可使用“妈妈、爸爸”等称谓，但必须记录 `relation`，并默认与子女保持同物种。只有明确的收养、继亲或幻想变形设定才能例外。

视觉组数量不设人为上限，但必须按剧情状态和生动性按需派生。每组必须标出 `plotUse`、姿态/表情、携带道具和对应页码；同一组不能无解释地跨越相反剧情状态。优先用程序化移动、Three.js 部件、弹簧和状态变换表达小幅变化，不为能由运行时表达的动作单独生图。

“1–2 个可动部件、0–1 个替代姿态”只是优先从小集合起步的建议，不是角色视觉组或素材数量上限。若为了生动地表达关键剧情确实需要重新生成原有素材，允许返工；前提是写明剧情状态、参考母版和不可替代原因，并重新做跨页身份一致性检查。

主角是每页动效的硬门槛：只要主角出场，必须在 `storySequence` 或正文语义动作中安排至少一个与本页 beat 对应的可见动作，并写清 `visualChange`。配角不要求全员动作；只有参与剧情推进、被正文标记或承担环境响应的配角才需要少量且有意义的动作。

设计摘要还必须锁定书籍外壳：`coverConcept`、布纹/书脊颜色、内页色和图案、专属书架墙面概念。封面要能用一个主角、一个核心意象和一个世界瞬间说明主题，不把十页剧情堆成海报。

封面排版默认锁定顶部标题安全区：标题必须是当前语言的真实字符串/文字层，字号在书架和展开书籍尺寸都清晰可读，不遮挡主角；除非 `book-spec` 明确记录特殊构图理由，不允许用过小标题或无标题封面。标题可由真实字体渲染或经核对的栅格文字层提供，但必须记录是哪一种，不能把生成图里的不可读字样当作正式标题。

同时锁定可供素材验收使用的系列基线（实际参考文件和用途写入 production brief；以下仅为结构示例，不是固定书名/字体/尺寸）：

```yaml
bookAppearance:
  assetStyle:
    referenceBookIds: [otto-shy-moon, nia-runaway-kite, fin-glowing-sea]
    coverAspectRatio: 0.75
    backgroundAspectRatio: 1.34
    pinVisualSystem: paper-enamel-badge
```

没有特殊艺术方向时，封面按约 `3:4` 竖构图、背景按约 `4:3` 横构图设计。若需要偏离，必须写明原因和验收替代标准；不能把生图模型的默认画幅当成设计决定。

### 封面与标题的复原锁定

生成前先查看真实基准书的封面、Logo/标题层、书架派生和运行时加载结果，记录可见标题的宽高、留白、材质/字形特征和主角安全区；不能只从文件名或旧报告推断。封面全尺寸与书架/加载卡是两个验收视图，必须分别确认标题可读、主角不被遮挡、透明层 alpha 边界紧凑。多语言优先复用同一主视觉，只替换经过核对的标题层。

正式整合前比较候选与当前运行时的 revision、源/输出哈希和缓存版本，并在实际加载中确认；同名或迟到 handoff 只记录为候选，不自动替换已可看的版本。以上是设计输入与验收事实，不把某一本书的具体标题、固定字体尺寸或页面剧情写成全局规则。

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

## 阶段 5：逐页剧情与场景设计

每一页必须同时设计：

1. `beat`：这一页推动什么故事。
2. `emotion`：主角当前情绪。
3. `text`：页面正文。
4. `scene`：背景、纸片前景、主角、深度关系。
5. `heroBehavior`：生命层、剧情层、反馈层。
6. `semanticActions`：文本词语和对象/动作的映射。
7. `assetNeeds`：真正需要生产的素材。
8. `continuity`：上一页结果、本页目标、可观察变化、下一页动机。
9. `scene.characterVisualFit`：每个出场角色采用哪一组形象、姿态和道具。
10. `visual.textBeatMap`：正文主要节拍如何驱动文字高亮、镜头焦点、对象动作和前后状态。
11. `visual.environmentEffects`：光照、阴影、色调、材质、粒子、空气、景深、镜头或路径如何响应剧情节拍。
12. `scene.richnessPlan`：本页的背景细节、主焦点、支撑对象和深度层如何共同承载剧情。

最后一页必须设计有意义的、符合当前语言的收束标题或句子，不能只写单独的“完”；结尾同样要经过语义标记清理、旁白和浏览器可见文本检查。

推荐结构：

```yaml
- number: 3
  sceneId: windy-meadow
  beat: 主角第一次决定追上飞走的风筝
  emotion: hesitant-to-determined
  visual:
    colorPhase: uncertainty-to-courage
    motionIntent: wind-led paper sway, then one clear forward move
    primaryFocus: kite
    textBeatMap:
      - cue: "风筝"
        target: kite
        focus: object-and-camera
        action: away
        visualChange: "风筝从手边拉到右上方，主角转身追看"
        before: "风筝还在主角手里"
        after: "风筝飞向草地，下一页需要追踪落点"
    environmentEffects:
      - cue: "风吹起来"
        channel: atmosphere
        target: wind
        before: "草叶静止，天空明亮"
        peak: "草叶同向倾斜，纸屑掠过前景，风筝线拉紧"
        after: "风势减弱，但风筝的新位置留下线索"
        visualChange: "环境风向从静止过渡到右上方"
  continuity:
    startsFrom: 风筝刚刚被风吹走
    immediateGoal: 找到风筝下一次落点
    observableChange: 主角从原地转身跑向草地
    leadsTo: 草地倾斜方向提供下一条线索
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
    richnessPlan:
      backgroundDetail: "草地、远山、风向留下大面积可活动天空"
      focalObject: kite
      supportingObjects: [grass, fence]
      depthLayers: [background, grass-mid, hero-front, kite-far]
    backgroundConstraints:
      aspectRatio: 1.34
      safeZones: [hero-left, text-right]
      bakedInteractiveObjects: []
    characterVisualFit:
      - characterId: hero
        visualGroup: base-running
        pose: leaning-forward
        props: []
  heroBehavior:
    idle: [soft-breath, blink, tail-sway]
    storySequence:
      - id: look-at-kite
        action: lookAt
        target: kite
        trigger: on-enter
        durationMs: 700
      - id: lean-forward
        action: lean
        target: null
        trigger: after-narration
        durationMs: 500
      - id: small-step
        action: moveTo
        target: grass
        trigger: after-narration
        durationMs: 900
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

## 阶段 6：纸艺主角资产计划

先尝试用 `hero-body.png` + Three.js 表达全部动作。

只有动作确实需要，才新增：

- 眼睛/表情辅助图。
- 1–2 个可动部件。
- 0–1 个替代姿态。

禁止一动作一张图。

### 资产预算检查

若需要增加角色核心图片：

1. 先重新设计动作组合。
2. 尝试 transform / spring / follow / programmatic effects。
3. 仍无法表达时才保留额外图片，并在设计中写明具体剧情状态和不可替代表达原因。

视觉组不是动作帧清单，而是同一角色在不同剧情状态下的可复用资产集合。每组都要有唯一 ID、姿态/表情、道具、剧情用途和页码；数量由剧情和可表达性决定。页面的 `characterVisualFit` 必须引用其中一组，不能只写“使用主角图”。如果 Three.js、程序化变换或已有素材组合已经能表达状态，不得新增素材；如果不能，必须在资产计划中记录新增的不可替代表达原因。

## 阶段 7：互动设计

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

## 阶段 8：Quiz 与 Pin

### Quiz

- 通常 3–5 题。
- 优先复用已有 `portrait / art / word-card` 作为选项图。
- 不默认生成 Quiz 专用视觉素材。
- q/r/w 语音仅 en/zh/ja。
- 每道题必须从已发生的剧情事实、画面证据或学习目标推导；选项、正确答案、反馈、图片和 q/r/w 文案必须一一对应，不能为了凑数量写出故事中没有的题。
- Quiz 数据必须在设计层明确是字符串和选项数组，禁止把嵌套对象直接当作可见文案；末端渲染出现 `[object Object]` 即设计/构建 blocker。

### Pin

- 从故事的重要角色、物体或概念中选取。
- 数量由书本设计决定，不硬编码固定数字。
- Pin 必须能自然落到具体页面或互动对象。
- 收藏 Pin必须声明 `visualSystem`，沿用前三本的纸艺徽章、主图和 strip 缩略图层级；不能直接复用一张未加工的角色原图。
- 每个 Pin 必须记录获取页、靠近对象、构图焦点和剧情意义，生成时据此匹配角色状态/道具。
- Pin 计划必须同时声明 `mainAsset` 与 `stripAsset`；主图是收藏板可识别的徽章式构图，strip 是同一主图的紧凑派生，不是把 `character.png` 直接缩小。若 Pin 表现角色，必须指定所用视觉组和剧情状态。

### 场景资产边界

- 会改变状态的对象声明独立图像层或已批准的程序化实现。图像/纹理保证绘本质感；Three.js 可承担能清楚表达剧情的道具、光线、路径和动态效果，按实际质量验收。仅需点击的静态背景细节可使用隐形热点，不必重复绘制。
- 每页必须标出主角和正文的 `safeZones`，并检查背景中没有重复绘制运行时对象。背景里已经存在的装饰元素若仍保留，必须从构建对象注册表中删除或声明为纯装饰。
- 页面 1、封面、关键选择页和展开阅读视口必须在设计阶段锁定与前三本相当的主体尺寸、层次和细节目标；不能用“先放一个简陋占位，后面再说”作为正式设计。
- 设计必须记录角色的相对比例和不重叠安全区；如果有金线、道路、光束等关系线，必须指定起点/终点的真实对象锚点，而不是只描述一条装饰线。
- 每个关键页面必须写 `richnessPlan`：空间背景、当前主焦点、主角、剧情支撑对象/配角和深度层。它是素材生产的最低角色覆盖，不是让页面无目的堆满图片。

## 阶段 9：本地化

正文默认支持：

```text
en / zh / ja / fr / es
```

语音只支持：

```text
en / zh / ja
```

翻译必须保持儿童可读性、页内长度和语义动作可映射性，不逐字硬译。

当前语言还必须覆盖封面标题、页面标题、对象点击词、收藏 Pin、Quiz 和结束页；点击词不能从英文 `objectId` 或默认英文标签兜底。每个可点击角色/物体都要为支持的界面语言记录显示词，显示词与点击发音必须来自同一字段。

## 阶段 10：旁白与声音设计

为 en/zh/ja 分别定义旁白方向，但保持同一叙事人格。

旁白设计必须同时写出：

- 目标节奏和停顿原则。
- 参照书籍（默认前三本）以及每种语言的计量单位。
- 参考音频路径和实际转写文本。
- 与参考音频转写分离的风格/情绪指令。

CosyVoice 的 `prompt_text` 只能描述参考音频实际说出的文字；“温柔地朗读”“慢一点”等要求不能直接冒充参考音频转写。书稿设计不得只写“使用默认语速”。

旁白设计还必须明确：

- 每页目标正文是唯一朗读源；语义标记、控制前缀和提示词说明不得进入语音。
- 发音目标为清晰、标准、适合目标语言儿童听读：中文默认普通话，日文默认清晰通用标准日语，英文默认清晰通用英语；除非用户指定，不采用明显方言化、含混或夸张口音。
- 声音保持轻柔、稳定、不过度表演，并写入 `narration.voiceQuality` 与 `styleInstruction` 或等价字段。

音乐和环境音必须定义生成 Prompt 规格；如果书籍目标需要最终音频，可在 `soundDesign.finalAssets` 中声明目标文件、格式、循环和验收约束，交由 `produce-assets` 生成并纳入 manifest。

## 阶段 11：验收定义

只列必须覆盖的主场景。例如：

```yaml
acceptance:
  requiredScenarios:
    - id: story-complete
      expected: PASS
    - id: art-direction-story-fit
      expected: PASS
    - id: art-direction-consistency
      expected: PASS
    - id: hero-alive-on-every-hero-page
      expected: PASS
    - id: semantic-actions-resolve
      expected: PASS
    - id: voice-en-zh-ja-complete
      expected: PASS
    - id: voice-language-pace-and-no-leakage
      expected: PASS
    - id: voice-text-pronunciation-and-softness
      expected: PASS
    - id: book-shell-and-title
      expected: PASS
    - id: plot-matched-character-assets
      expected: PASS
    - id: styled-bookmark-pins
      expected: PASS
    - id: core-word-cards
      expected: PASS
    - id: generation-self-check-and-repair
      expected: PASS
```

不要重复逐页行为规格。

## 设计自检与返工

`explore` 模式完成后，自检每套候选是否有故事依据、至少三项真实视觉差异、概念板生产请求和明确风险；不通过就只修候选，不进入选择阶段。

`lock` 模式完成后，自检唯一艺术方向是否完整、每页是否有 `visual.colorPhase`、`visual.motionIntent`、`primaryFocus`、`textBeatMap` 和 `environmentEffects`、场景 `richnessPlan`、旁白正文/发音/轻柔要求是否明确、角色/场景/互动/资产需求是否闭合。发现问题时进入 `repair`，修复后重新自检；未通过不得声明 `book-spec` 已冻结。

## 输出

`explore` 模式输出 `art-direction-options.yaml` 或等价结构化结果；`lock` 模式输出一个完整 `book-spec.yaml` 或 `book-spec.json`。候选概念板不属于 `book-spec` 正式资产。

同时给出一份简短设计摘要，包括：

- 故事一句话。
- 选定艺术方向、候选 ID/修订号、选择理由和主要取舍。
- 每本书的色彩剧情、动效语言、排版方向和文化表达风险。
- 主角和成长弧线。
- 页数。
- 角色核心图片从最小集合开始，新增图片均有剧情状态和不可替代表达原因。
- 每个角色视觉资产组数量及每组剧情用途；数量不设固定上限，新增组必须有不可替代表达理由。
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
