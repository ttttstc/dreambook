---
name: verify-book
description: |
  验收 Dreambook 新书是否达到可交付标准。检查艺术方向与故事匹配、整书视觉一致性、运行时结构、素材完整性、故事/页面一致性、纸艺主角生命感、Three.js 互动、语义动作、多语言、中英日旁白与时间轴、Quiz、Pin 和性能风险，并输出主场景 PASS/FAIL 以及可被 create-book 精确路由的修复 finding。适用于新书最终验收和局部修复后的回归。
---

# verify-book

阶段放行只按 [生产门禁](../verify-book/references/stage-gates.md) 执行；状态与证据规则不在本阶段重复定义。

制书前按 [检视执行指南](../verify-book/references/inspection-playbook.md) 第 1–2 节确定参考与阶段出口；本阶段自检使用第 3–4 节的对应案例及证据规则。维护本 Skill 时执行第 5 节反例演练。

开始前读取 `../CONTRACTS.md`。

先读取 `.dreambook/production-brief.yaml`，确认本轮 `acceptanceScope`、有效 `maxRuntimeBytes`、语言和 hard requirements。状态等级、候选/运行时哈希仲裁、素材类别、真实渲染/听读证据和 READY 门禁统一按共享合同第 0 节执行；本文件只定义验收范围与 finding 输出。

同系列高还原任务须读取 [三本设计基因](../design-book/references/reference-design-genes.md)，按本阶段对应章节实施；进度书签（主题布带）与收藏 Pin（珐琅徽章）分别验收。


## 目标

回答两个问题：

1. 这本书能不能完整运行和阅读？
2. 它是否达到 Dreambook 第一版的体验门槛，而不只是“代码没报错”？

不要把验收写成长篇行为规格。只输出主场景 PASS/FAIL 和有证据的 findings。

仓库提供 `scripts/quality_audit.py` 作为可重复的静态门禁入口。它用于检查 book-spec/asset-manifest 与实际文件、画幅、外壳、Pin、词卡和音频节奏证据；它不能替代真实浏览器阅读流、画面抽检或 ASR 复听。

脚本结果 `scope: static-contract / releaseStatus: NOT_EVALUATED` 只表明检查范围。整书验收必须按设计基因第 7 节保留当前修订的视觉、交互和听读证据。ASR 阈值不可为了通过而降低；旧报告也必须重新检查证据与覆盖范围。

`severity: review` 是单页节奏预警，只有预警时脚本返回 `REVIEW_REQUIRED`。父 Agent 在最终证据中记录逐页复听、输入音频哈希及接受/返工理由；不篡改静态报告或把预警静默当 PASS。全书/页中位默认 ±15% 仍为静态门槛。

有无外部专家 Skill 使用同一套 PASS/FAIL、`NOT VERIFIED`/`DEGRADED` 和 READY 标准。外部 Skill 缺失只触发构建阶段的自主实现回退；GPT Image 2.5、TTS、真实浏览器或其他必需工具/验收环境不可用时，仍按对应 finding 处理，不能以“没有外部 Skill”跳过。存在程序化视觉效果时，验收还要检查共享合同要求的生命周期、剧情意义、可见性、暂停/恢复、`reducedMotion`、移动性能和正文/主角遮挡；复杂效果或高风险代表页缺少有效性能证据时不能 PASS。

外部 Skill 的五场景演练只用于确认流程预期，不能替代真实行为或端到端证据：

- 当前已安装或已可访问且匹配：按需读取并只生成 Dreambook 自有实现，不产生外部运行时依赖。
- 未安装或无匹配：不下载、不联网拉取、不提示用户安装，直接自主实现。
- 建议与 Dreambook 合同冲突：忽略冲突部分，产品语义、性能预算和验收标准保持不变。
- Skill 读取失败：记录 warning，继续自主实现，验收标准不下降。
- 已有 Runtime 足够：直接复用并停止外部检索，不为使用专家 Skill 重写已有原语。

同一 `book-spec` 在有/无外部 Skill 时，剧情语义和验收标准必须相同；两条代表页是否通过必须由当前修订的真实浏览器、动作、移动性能和听读证据证明，未执行只能标记 `NOT VERIFIED`/`DEGRADED`。

## 输入

- `book-spec`
- `asset-manifest`
- 构建后的运行时目录
- 可启动的 Dreambook 环境（若有）

## 验收模式

为了避免所有问题都拖到最后发现，`verify-book` 支持三种模式：

### `preflight`

在开始高成本素材生产前执行，只检查设计和合同：

- 页面/scene/assetNeeds 是否闭合。
- 新书是否存在已选且冻结的唯一艺术方向；候选方向和概念板没有被误当成正式生产输入。已冻结的 legacy 书籍可沿用原有方向，但必须明确记录 legacy 依据。
- 艺术方向是否有故事依据、至少三项真实候选差异、每页 `visual.colorPhase`/`visual.motionIntent` 和可实现的运行时映射。
- 故事是否能通过儿童复述测试，且每页 `continuity` 形成可观察的因果推进；选择类剧情是否有候选差异、证据和结果。
- 语义 target/action 是否有可实现定义。
- 主角资产预算和行为设计是否合理，且每个剧情页都有可见动作。
- 角色视觉组是否按剧情需要、身份一致且页面 `characterVisualFit` 逐页绑定；新增视觉组是否有不能由 Three.js 或已有素材表达的理由。
- 封面/书架/Logo/墙面/Pin/词卡等外壳与支持资产是否列入 required 计划。
- 语言范围与语音范围是否一致。
- Quiz/Pin 是否有可复用视觉来源。
- 旁白是否明确要求正文一致、`narration.pronunciation` 标准发音、`narration.voiceQuality` 轻柔稳定声音和速度基准。
- 是否已登记跨页重复对象的身份锚点、页面 1/关键选择页/展开视口的质量基准、角色比例安全区和关系线终点。

只要存在 blocker，就先回 design，不启动高成本并行生产。

### `incremental`

对已经完成的资产组或页面做局部验收。输入 hash 未变化且已有 PASS 证据时可以复用结果。局部 FAIL 只阻塞其依赖链。

### `final`

`acceptanceScope: full-book` 完成后的最终验收。必须包含一次当前 revision 的真实端到端阅读流，不允许只拼接历史局部 PASS 后直接判 READY；`page-range`/`single-page` 只能输出对应范围结果和未覆盖项。

建议先执行：

```powershell
python skill/verify-book/scripts/quality_audit.py `
  --book-dir app/books/<book-id> `
  --benchmark app/books/otto-shy-moon `
  --benchmark app/books/nia-runaway-kite `
  --benchmark app/books/fin-glowing-sea
```

脚本失败时先按 finding 路由修复；脚本通过后仍需完成浏览器和音频人工抽检。

### 最终真实浏览器收口矩阵

最终验收必须在实际展开书籍的尺寸完成一次单线程收口，至少覆盖：

1. 从书架进入时显示本地化书名；展开后的主角尺寸、正文面板和页面层次与前三本基准相当。
2. 在中文模式走完整阅读流：封面、正文、页面标题、收藏 Pin、Quiz 和点击词均无英文或内部 ID；抽查当前书籍实际声明的代表角色、主角和一个物体时，显示词与发音都是标准普通话。
3. 检查第一页的材质/层次、关键选择页的候选数量和跨页一致性、亲子角色比例/不重叠、路径/金线/光束是否真正连到目标。
4. 朗读或点击包含相邻语义标记的页面，以及最后一页和 Quiz；界面、TTS、点击标签均不得出现 `{...}`、`objectId`、`action`、提示词或 `[object Object]`。
5. 翻到最后一页完成 Quiz：结尾不是单独的“完”，题目与故事对应，q/r/w 音频和实际显示文案一致，配乐/环境音与剧情情绪匹配或走明确 fallback。
6. 获取并打开收藏 Pin，确认主图和 strip 与前三本的徽章视觉系统一致，且所用角色姿态/道具符合获取页剧情。
7. 对带内部窗洞/帘幕/镂空的代表素材查看母版对照和三底色 contrast sheet；触发相关遮挡动作，确认内部结构保真且窗外尾腿等不应像素没有出现。若实现使用局部 assembly，首帧/峰值/收束态位置必须一致。
8. 对拿取/承托/拥抱动作重复触发并前后翻页，确认道具可读、不遮脸、状态复位且无重复奖励；同时按 production brief 核对有效运行时依赖预算（未覆盖时 `<=10,000,000` bytes），母版仍在 source。
9. 对存在的程序化视觉效果检查其 `owner`、`meaning`、`trigger`、`duration`、`stop/cleanup`、`budget`、`visibility`、`pause/resume` 和 `reducedMotion`；确认离页、暂停、重播和低动态模式不会丢失剧情意义或累积临时对象。
10. 对复杂效果或高风险代表页复核已有证据中的 viewport/device、frame time 或稳定帧表现、draw calls、triangles、textures 和 console warnings/errors；没有有效性能预算时不捏造统一阈值。

任一项只能通过静态检查推断、无法在浏览器中观察时，记录 `NOT VERIFIED`/`DEGRADED`，不能写成完整 PASS。

验收报告同时写明每个 required 产物的生命周期：`candidate`、`generated`、`integrated` 或 `verified`。候选与运行时 hash/revision 不一致、缓存未更新或未覆盖本轮范围时，不得提升为 `integrated`/`verified`；`asset-manifest` 的 `ready` 不能替代这组证据。

## 并行验收

最终验收可把互不写状态的检查交给子 Agent 并行：

```text
A：结构 + 页面一致性 + 语义动作
B：主角生命感 + Three.js 互动
C：素材视觉质量
D：语音 + 本地化 + Quiz + Pin
```

子 Agent 只返回证据和 findings，不直接写最终结果。handoff 必须带路径、哈希、revision、直接依赖和未知项；父 Agent 统一去重、定级和生成主场景 PASS/FAIL。

浏览器中的完整阅读流、共享状态交互和最终 READY 判定保持单线程收口，避免多个测试会话互相污染。

## 验收层级

### A. 结构完整性

检查：

- 书籍目录存在。
- `story.json` / `scenes.js` / 语言资源存在。
- catalog/index 注册正确。
- required asset 全部存在。
- 按 production brief 的有效 `maxRuntimeBytes` 计算去重后的完整运行时依赖闭包；未覆盖时默认小于等于 `10,000,000` bytes。计入全部支持语言的正文/语音/Quiz、页面运行时和书籍专属 `app/public` 资源，不得只看单语言或 manifest 汇总。`source/` 母版、原始生成物和验证证据默认留在工作区或外部 Artifact，不进入 Git，并在报告中标为排除项。
- `art/cover.jpg`、`cover-shelf.webp`、`logo.png`、`logo-strip.webp` 及本书专属 `app/public/textures/walls/<book-id>.jpg` / `-normal.jpg` 均存在、可解析、路径不回退。
- `words/manifest.json` 与核心 `words/cards/*` 闭合；源 sheet 可留在工作区或外部 Artifact，并通过 provenance 追溯；若产品显示词卡入口，不接受空 cards。
- source-only 资产未被错误注册。

### B. 页面和故事一致性

逐页核对：

- 选定艺术方向能够解释故事主题和情绪；不是随机套用画风。
- page number / sceneId / builder 一一对应。
- 页面正文没有被构建阶段擅自改写。
- 场景对象满足设计意图。
- 关键剧情对象确实可见或可触发。
- 每页 `continuity.observableChange` 在画面或交互中真实发生，且 `leadsTo` 能解释下一页；没有“说选中了但看不出候选/依据”的跳步。
- 每页有 `visual.primaryFocus` 和至少一条 `visual.changes`；正文主要节拍按顺序驱动文字高亮、镜头/对象聚焦和可观察后态。文字与画面不匹配、只高亮无变化、先动后说或焦点争抢均为 blocker；旧书可兼容 `textBeatMap`。
- `visual.changes` 描述关键环境/剧情后态，实际对象、动作、触发和时序只从 `scenes.js` 验证；旧书的 `environmentEffects` 继续按自身 `before/peak/after` 规则检查。
- 每页 `scene.richnessPlan` 闭合：背景、主焦点、主角、剧情支撑对象/配角和深度层有实际素材或已批准的程序化实现；关键页面不能由空背景、单一主角和无语义粒子组成。
- 每个出场角色的实际姿态、表情、道具与 `characterVisualFit` 和 `plotUse` 一致。
- 主角每个剧情页至少有一个与文字或 beat 对应的可见动作；配角只在承担当前剧情职责时要求少量动作。
- 主角和关键配角不会长期固定在同一位置；动作会产生可观察的剧情改变，且实际展开尺寸下角色可辨认、不被正文遮挡。

### C. 主角生命感

这是硬门槛。

只要主角出现在页面上，就检查：

- 有基础待机生命感。
- 主要剧情动作与当前 beat / emotion 相符。
- 用户点击有合理反馈。
- 环境响应存在时符合场景语义。
- 动作没有机械地在每页重复同一套组合。
- 动作不过度，页面不会同时堆满粒子、发光、抖动、弹跳。
- 主角视觉身份跨页面一致。
- 核心图片资产没有因动作需求无控制膨胀。
- 同一本书的媒材、边缘、光影、纹理、色彩阶段、排版和动效语言没有无原因漂移。

### D. Three.js 互动

检查：

- onTap / onHover / onDrag 正常。
- 点击主角的位移/回弹平滑，不瞬移、不漂离页面。
- `standingSpring` 或等效运动能回到合理基准位置。
- drag 释放后状态可恢复。
- updater 没有持续积累导致坐标爆炸。
- 对窗框、云或其他遮挡承诺，必须在真实渲染器中触发前态/峰值/后态，确认不应出现的窗外尾、腿等像素实际消失；仅有 depth-only mesh、`depthTest`/`depthWrite` 代码或静态 z 顺序不算通过。
- 对 `take`/`hold`/交付/拥抱，检查道具在承托关系中可辨认、不遮住关键脸部；重复点击、旁白重播、暂停继续和前后翻页后状态都能复位，不能累积位移或重复发奖。

### E. 文本语义动作

对全部 `{word:target/action}` 或等效映射检查：

- target 已注册。
- action 存在。
- 点击/朗读触发时调用正确对象。
- 目标使用同一精确 `objectId`，不可通过未声明别名、空对象或原点回退蒙混通过。
- 已声明的动作必须有可观察的视觉变化；纯音效或与剧情无关的统一 bounce 不能作为 PASS。
- `visual.changes` 每条意图都能在当前页面找到对应的运行时聚焦与动作结果；对象 target、action 和执行点只从 `scenes.js` 验证，不在 YAML 重复维护；找不到或只记录在 YAML 没有执行，按 blocker 路由回 build。旧书的 `textBeatMap` 作为兼容格式检查。
- 动作不会使场景进入不可恢复坏状态。
- `lookAt/watch/hold` 不会把角色移动到目标上造成重叠；关系线、路径和光束能随注册对象移动并落到可见锚点。

### F. 素材质量

检查：

- 背景与 cutout 层次合理。
- 关键图像资产都有 GPT Image 2.5 的 provider/model、promptRef 和质量自检证据；获批的 Three.js 程序化效果必须有 `book-spec` 用途、目标锚点和质量自检。发现 SVG、Canvas/CSS 或几何 primitive 作为可见语义素材时直接 BLOCKER；语义素材必须来自 `sceneAssets`/`art/manifest.json` 的栅格图像。
- 角色、场景、封面和 Pin 符合冻结艺术方向；页面色彩阶段能看出与故事情绪的关系。
- 背景接近系列基线约 4:3，主角/正文 safe zone 可用；没有把会点击、移动或改变状态的对象烘焙后又重复注册。
- PNG 透明边缘无明显脏边；alpha extrema/perimeter 通过仍不充分。带窗洞、孔洞、帘幕/镂空或叠层的 cutout 必须对照未修改母版，并在深色、浅色、中间色三种纯色底的 contrast sheet 中确认内部透明结构、帘幕和边框均保真；残留棋盘格/黑底、误填窗洞或误删内部结构按 FAIL。
- 主角/配角无明显身份漂移。
- 封面与书内主角一致。
- 封面约 3:4，有真实标题、系列标识和单一清晰故事焦点；书架派生不丢失标题/主体。
- 没有乱码、水印、错误语言文字。
- 词卡可识别。
- Pin 主图/strip 采用基准书徽章视觉系统，与角色原图明显区分，并且画面状态匹配获取页剧情。
- 页面 1、关键选择页和低清/扁平占位素材不能仅因文件存在而通过；实际视口中的细节、纸艺层次和清晰度达到前三本基准。
- 关键页面的高质量素材角色覆盖完整；发现素材过少导致主焦点、角色关系或空间层次无法表达时，必须回 assets 补图/重生图，不能用粒子、缩放或文字提示掩盖。

### G. 语音

只验收：

```text
en / zh / ja
```

必须检查：

- 每个有旁白的页面都有音频。
- 音频语言正确。
- 无明显截断/空白/爆音。
- narrator 风格与设计一致。
- `timings.json` 时间单调且覆盖正文。
- 高亮与语音不存在明显持续错位。
- `after-narration` 序列由真实旁白结束事件触发，而不是固定延时。
- 通过 ASR 或等价检查确认语言和正文，无提示词/控制前缀泄漏；CosyVoice 参考转写与参考 WAV 实际内容一致。
- 清理语义标记后，音频逐页与目标正文一致，不漏读、不增读、不夹带提示词或其他语言。
- 阅读卡与 TTS 使用统一标记解析器；相邻标记/标点不会泄漏原始 `{...}`，所有语言正文和结尾均通过 malformed-marker 检查。
- 发音清晰、标准，吐字和重音自然，无明显方言化、含混或错误读音；旁白声音轻柔稳定，不过度表演。
- 每种语言至少有一个完整页面的人工听读或可靠声音质量检查证据；ASR 只能证明内容匹配，不能单独证明发音标准或声音轻柔。
- 按设计基因第 4 节分别计算正文总单位数/总时长与页速率中位数，两者各对同口径基准，默认 ±15%。单页超出基准页速率 ±25% 触发重点复听与返工判断；不靠增加静音掩盖快读。首尾静音、爆音、响度另检。
- 中文旁白必须抽检标准普通话、无英文腔/方言化/提示词朗读；点击对象的发音也必须遵循当前语言，不能只验证旁白音频。

如果 Whisper/ASR 或真实浏览器不可用，必须输出明确的 `DEGRADED`/`NOT VERIFIED` 证据，不能把文件存在或能量对齐当成完整 PASS。

法语和西班牙语：

- 文本完整。
- 不错误引用 en/zh/ja 语音。
- 没有因为缺语音阻断阅读。

### H. Quiz

检查：

- 题目、答案、反馈闭环。
- 图片引用存在。
- q/r/w 音频在 en/zh/ja 完整。
- q/r/w 音频只朗读对应文本，发音清晰标准、声音轻柔稳定。
- 错误答案能够友好恢复继续答题。
- 题目必须对应故事事实；渲染树中不得出现 `[object Object]`，q/r/w 音频不得对应旧题目、错误选项或错误语言。

### I. Pin

进度书签另验：`public/bookmarks/<book-id>.png` 可解码，细长主题布带与基准一致；进度未开始、中间和完成状态正确，书架/展开显示一致，不回退纯色。Pin 通过不能代替这项。

检查：

- Pin 可被获取。
- 获取时机与设计一致。
- 收藏板显示正确。
- 主图与 strip 都来自统一的风格化 Pin 资产，不能是 raw character cutout 的直接缩略图。
- 没有硬编码数量导致缺图/空槽。
- 收藏 Pin 的视觉风格不能漂移成普通角色缩略图；角色视觉组数量按剧情需要，不以固定三组或其他硬上限验收。

### J. 音乐/环境音

必须检查：

- Prompt 文件存在。
- 内容足够完整，可供后续模型直接生成。
- 如果 `book-spec` 或 `asset-manifest` 声明最终 music/ambience 音频，文件存在、可解析、格式和循环约束通过，并有对应的 manifest ready 证据。
- 运行时没有错误引用不存在或未通过验收的 music/ambience 音频；未提供最终音频时，明确验证 fallback。
- 已接入的音乐/环境音必须通过情绪、剧情阶段和听感对应检查；错误配乐按 FAIL 处理，不以“可播放”通过。

## 主场景 PASS/FAIL

至少输出：

```yaml
scenarios:
  - id: full-reading-flow
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: art-direction-story-fit
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: art-direction-consistency
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: page-scene-integrity
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: hero-aliveness
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: semantic-actions
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: asset-completeness
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: voice-en-zh-ja
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: localization-nonvoice-fr-es
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: quiz-flow
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: pin-flow
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: story-continuity
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: text-focus-motion-coherence
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: story-beat-quality
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: scene-richness-and-asset-coverage
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: asset-style-and-plot-fit
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: book-shell-and-wall
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: voice-language-pace-and-leakage
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: voice-text-pronunciation-and-softness
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: core-word-cards
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
  - id: generation-self-check-and-repair
    result: PASS|FAIL|NOT VERIFIED|DEGRADED
```

## Finding 格式

每条失败必须能直接路由：

```yaml
- id: V-001
  ownerStage: design|assets|build|verify
  artifact: path-or-object
  severity: blocker|major|minor
  evidence: "可复现事实"
  repairInstruction: "只描述需要修的结果，不重新设计整本书"
  retest:
    - scenario-id
```

### ownerStage 判定

- 设计语义错误 → `design`
- 图像/语音/词卡/Pin 素材错误 → `assets`
- 代码、注册、路径、运行时行为错误 → `build`
- 测试本身失效/环境误判 → `verify`

## 自检结果闭环

验收发现不符合项时，必须先输出可复现证据，再路由到唯一责任阶段。修复后只重跑受影响场景和直接依赖，确认通过后再更新主场景结果；不能只把 finding 标成已处理。

`generation-self-check-and-repair` 只有在概念板、正式素材、构建页面和语音均有自检证据，且失败项已局部返工并通过复检时才能 PASS。相同根因两次机械返工仍未解决时保留 FAIL/DEGRADED，不得判定 READY。

## 完成判定

`READY` 需要：

- 所有 blocker = 0。
- 所有 required scenario = PASS。
- major 问题若存在，必须明确用户接受降级，否则不能标 READY。
- `acceptanceScope` 覆盖整书；范围外的页面、语言或证据不能用历史结果补齐。
- 所有 required 运行时资产已 `integrated`，并在当前 revision 的真实浏览器/听读等适用证据中达到 `verified`；缺少每种 required 语言的听读证据时保持 `DEGRADED`/`NOT VERIFIED`。

不要因为“能打开网页”就判定通过。
