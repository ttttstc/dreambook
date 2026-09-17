---
name: create-book
description: |
  Dreambook 新书生产总入口。把用户的创作意图编排为故事视觉分析、2–3 套艺术方向、用户选择、book-spec 冻结、素材生产、运行时构建和验收，最终交付一套完整、可运行、可互动的新书。适用于“创建一本 Dreambook”“根据主题生成一本互动绘本”“新增一套完整书籍资源”等请求。第一版运行时采用二维分层 + 纸艺主角 + Three.js，不进入 3D/GLB 链路；图像使用 GPT Image 2.5；语音只生成中英日，本地 Fun-CosyVoice3-0.5B 优先，OpenAI TTS 兜底，本地 Whisper 优先对齐；音乐和环境音先定义 Prompt，是否生成最终音频由书籍目标决定，正式引用的音频必须进入 manifest 并验收。
---

# create-book

阶段放行只按 [生产门禁](../verify-book/references/stage-gates.md) 执行；状态与证据规则不在本阶段重复定义。

`create-book` 是制书流程的唯一推荐入口。它只负责编排、门禁、状态和失败路由，不在自身实现图像生成、TTS、Three.js 页面开发等细节。

开始前读取同级上方 `../CONTRACTS.md`，把其中的共享合同作为硬约束。

同系列高还原任务须读取 [三本设计基因](../design-book/references/reference-design-genes.md)，按本阶段对应章节实施；进度书签（主题布带）与收藏 Pin（珐琅徽章）分别验收。

制书前按 [检视执行指南](../verify-book/references/inspection-playbook.md) 第 1–2 节确定参考与阶段出口；本阶段自检使用第 3–4 节的对应案例及证据规则。维护本 Skill 时执行第 5 节反例演练。

并行粒度、写入所有权和局部失效传播见 [references/orchestration.md](references/orchestration.md)。
先按共享合同第 0 节建立 production brief、有效预算、验收范围和证据状态，再按阶段验收。共享合同是预算、状态、候选 handoff、素材类别、标记解析和返工次数的唯一来源；本文件只补充编排职责。

## 阶段 0：建立生产简报

在任何高成本生成或共享文件写入前，建立/恢复 `.dreambook/production-brief.yaml`。至少记录用户硬要求、可调整偏好、实际参考文件及用途、文本/语音语言、`maxRuntimeBytes`、`acceptanceScope` 和五个阶段的写入者。默认 `maxRuntimeBytes: 10000000`；用户最新明确值覆盖默认和旧简报，并只在简报中保存一份有效值。若本轮只交付单页或页段，写明范围并在范围外保持 `pending`，不把局部交付称为整书 READY。

接收任何外部候选或并行 handoff 时，先按共享合同核对 revision、源/输出哈希、依赖和范围，再确认真实运行时加载的是同一哈希；同名文件不能直接覆盖当前版本。`candidate → generated → integrated → verified` 的生命周期必须可追踪，缺失 required 真实证据就保持 `NOT VERIFIED`/`DEGRADED`。

## 目标

把一个创作意图稳定转换为一条依赖驱动的生产图。只有真正存在语义依赖的节点串行，其余工作通过子 Agent 并行：

```text
用户意图
  ↓
design-book explore
  ↓
produce-assets preview
  （每个候选一张概念板）
  ↓
用户选择 / 对单一候选微调
  ↓
design-book lock
  （冻结 book-spec）
  ↓
verify-book preflight
  ↓ PASS
  ├──────────────────────────────┐
  │                              │
produce-assets               build-book prepare
  │                              │
  │  素材逐项 generated ───────────→ 页面/模块 finalize
  │                              │
  └──────── required generated ──────┘
                 ↓
          build-book finalize
                 ↓
          verify-book final
          ├─ PASS → READY
          └─ FAIL → 精确路由后局部重跑
```

不要为了形式上的并行启动互相依赖的任务；并行的依据是产物合同和依赖图。

## 不可违反的边界

1. 不把每个生成步骤拆成新的 Skill。
2. 不把 `story.json` 当成创作源；它是构建输出。
3. 第一版默认不调用 3D/GLB 生产能力。
4. 不因单个素材失败而重做整本书。
5. 下游阶段不得自行修改已经冻结的故事语义、角色设定和页面意图。
6. 如果构建发现设计缺失，回到 `design-book`；如果素材缺失，回到 `produce-assets`；不要在 `build-book` 偷偷补设计或补图。
7. 概念板和方向选择完成前，不生成正式整书资产，不启动正式 `build-book` 生产收口。
8. 新书默认必须由用户选定一个艺术方向；不把多个候选直接混搭。只有用户明确要求自动决策时，才允许系统代选。
9. 每个生成或构建产物都必须完成自检；失败项局部返工并复检通过后，才能进入下游或标记 `ready`。
10. `ready` 只是兼容字段；只有已 `integrated` 且在声明范围内 `verified` 的产物才能进入 READY 判定。
11. 只在用户明确要求时修改 `skill/` 以外的 Skill 定义；制书产物应写入目标 Dreambook 工作区。
12. 外部专家 Skill 只作为阶段内可选知识增强，不新增用户安装步骤、顶层阶段或流程阻塞；当前不可访问、无匹配或读取失败时按共享合同回退自主实现。它不能替代 GPT Image 2.5、TTS、真实浏览器或其他必需工具/验收环境，也不能降低任何产品能力或验收标准。

## 输入

至少接受：

- 主题、创作意图或故事种子。
- 目标工作区/仓库（若已知）。

可选：

- 目标年龄、阅读等级、页数。
- 主角形象或参考图。
- 教育目标。
- 风格参考。
- 需要保留或禁止的元素。
- 审核策略。

已有信息足够时不要重复追问。缺少的信息可由 `design-book` 给出合理默认值并在设计摘要中明确。

## 默认模式

```yaml
reviewPolicy: design-and-final
artDirectionSelection: required
```

含义：

- 设计完成后允许一次关键审核。
- 最终成书后允许一次验收。
- 素材阶段不为每个资产逐个打断用户。

支持：

- `auto`：用户已选定艺术方向后，从设计到验收自动完成；不能静默跳过方向预览和选择。只有用户明确要求系统代选时，才允许自动选择方向。
- `design-and-final`：默认。
- `required`：设计、关键角色参考、最终结果均需人工审核。

不要自动引入比用户要求更多的门禁。

## 状态文件

在目标书籍工作区维护一个可恢复状态，例如 `.dreambook/create-book-state.yaml`；它是工作区执行状态，不提交 Git：

```yaml
schemaVersion: dreambook-create/v1
bookId: null
phase: intake | art-exploration | art-selection | design | production | finalize | verify | ready | blocked
reviewPolicy: design-and-final
artDirectionSelection: required
productionBrief:
  path: .dreambook/production-brief.yaml
  revision: null
  maxRuntimeBytes: 10000000
  acceptanceScope: full-book
evidenceStatus: candidate | generated | integrated | verified | NOT VERIFIED | DEGRADED
artDirection:
  optionsRevision: null
  optionIds: []
  conceptBoardPaths: []
  previewManifestPath: null
  selectedOptionId: null
  lockedRevision: null
bookSpecVersion: null
assetManifestVersion: null
buildRevision: null
verifyRevision: null
parallel:
  maxAgents: 4
  activeTasks: []
  completedTasks: []
attempts:
  design: 0
  assets: 0
  build: 0
  verify: 0
lastFailure: null
```

中断后优先从状态和已存在产物恢复，不重复执行已通过阶段。

## 子 Agent 并行规则

默认允许启动子 Agent，但必须遵守以下规则：

1. 父 Agent 是唯一编排者，负责版本、依赖、共享状态和最终合并。
2. 正式生产子 Agent 必须拿到固定的 `bookSpecVersion`；艺术探索子 Agent 使用固定的 `optionsRevision` 和候选 `optionId`。两类任务都必须有明确范围、只读输入和独占输出路径。
3. 子 Agent 不得自行修改冻结后的故事语义，也不得修改不属于自己的文件。
4. 多个子 Agent 不得同时写 `book-spec`、`asset-manifest`、`scenes.js`、`books/index.json` 等共享文件；它们只返回结构化结果或独立片段，由父 Agent 合并。
5. 默认最多并行 4 个子 Agent。外部生成服务、本地 GPU 等稀缺资源按资源槽位限流，不因为 Agent 数量增加而并发轰炸同一模型。
6. 某个并行任务失败，只阻塞依赖它的节点；不取消无依赖且已在执行的任务。
7. 若运行环境不支持子 Agent，按同一依赖图串行执行，产物合同保持不变。
8. 任何 handoff 必须带范围、路径、哈希、直接依赖和未知项；父 Agent 是唯一整合者，候选未核对前不得写入共享运行时。
9. 相同根因最多做两次机械修复；第三次必须改变方法或输出带证据的真实 blocker/降级。

推荐资源槽位：

```yaml
parallelPolicy:
  maxAgents: 4
  lanes:
    local-gpu: 1
    remote-image: 2
    cpu-io: 4
```

这些是保守默认值；运行环境明确支持更高并发时可以调整。

## 阶段 1：艺术方向探索

用户已明确选定系列方向或沿用方向时，保存选择证据并直接进入设计冻结与代表页，不重复要求候选确认。

先调用 `design-book explore`，再调用 `produce-assets preview` 为每个候选生成一张概念板。此阶段只允许输出结构化候选和预览资产，不生成正式角色、背景、封面、语音或运行时资源。

成功条件：

- 产出 2–3 套有故事依据、至少三项真实视觉差异的艺术方向。
- 每套候选都有概念板、选择理由、主要取舍、风险和运行时映射。
- 概念板自检通过；未通过时只返工该候选及其概念板。

## 阶段 2：用户选择与设计冻结

等待用户选择一个候选，或对一个候选提出自然语言微调。微调后重新生成该候选概念板并自检，不支持跨候选拼接。

收到明确选择后调用 `design-book lock`，产出完整冻结 `book-spec`。

成功条件：

- `book-spec` 只包含一个已选艺术方向，并记录选项 ID、修订号和选择理由。
- 故事能通过儿童复述测试，页面 `continuity` 形成可理解的因果链。
- 页面、互动、角色行为和素材需求已闭合；每页角色状态有 `characterVisualFit`。
- 主角图片预算符合合同。
- 角色视觉组数量按剧情需要决定，新增组有不可替代表达理由；书籍外壳、墙面、Pin、词卡资产已列入计划。
- 每页都有 `visual.colorPhase` 和 `visual.motionIntent`。
- 旁白定义了正文一致性、标准发音、轻柔声音和速度基准。
- 语音语言明确为 `en/zh/ja`。
- 音乐/环境音明确为 Prompt 资产。
- 封面标题、收藏 Pin、结束页标题、Quiz 字段和当前语言点击词均已定义；不允许用对象字面量、英文 ID 或单独“完”作为正式显示内容。

若审核策略需要，在此展示高密度设计摘要，不要求用户逐字段检查。

## 阶段 3：生产预检

`book-spec` 冻结后，先调用一次 `verify-book` 的 `preflight` 模式。这里只做便宜的合同检查：唯一艺术方向和选择证据、页面色彩/动效字段、儿童可理解的因果链、页面闭合、`visual.changes` 和 `richnessPlan`、语义动作可实现性、主角每页可见动作、配角按需动作、跨页对象身份锚点、角色比例/关系线安全区、素材依赖完整性、外壳资产计划、角色视觉组的必要性、语言/语音范围、正文一致/标准发音/轻柔声音要求等。旧书可兼容 `textBeatMap`/`environmentEffects`。

只要内容—焦点—动效或场景资产覆盖出现 blocker，就停止后续素材生产并按 finding 回到 design/assets/build；不能带着缺陷进入并行生产。

存在 blocker 时先修设计，避免在错误设计上并行消耗生图和语音成本。

## 阶段 4：并行生产波次

同系列高还原任务先做一个最能暴露质量风险的代表页，完整接入背景、角色、主要动作和中文样音，按设计基因对照原图与真实视口。父 Agent 审核图文、动作前后态、声音后才扩展同类素材；无需重新请求已给出的方向确认。代表页 FAIL 只返工依赖项。后续仍按原依赖图并行，不要求所有页面排队。

预检 PASS 后同时启动：

```text
子 Agent A：produce-assets
子 Agent B：build-book prepare
```

`produce-assets` 内部继续按依赖图并行；`build-book prepare` 不等待最终素材，只根据 `book-spec` 和素材逻辑 ID 生成运行时骨架、语义索引、页面场景片段和多语言结构。

当某一页或某一模块依赖的素材已经通过 generated 门禁 时，可以立即触发该页/模块的 `build-book finalize` 和增量静态验收，不需要等待整本书所有素材完成。

角色视觉参考只阻塞依赖主角视觉的图像任务，不应阻塞语音、音乐 Prompt、无主角背景等独立任务。

### 推荐并行波次

```text
Wave 1  book-spec preflight
  ↓
Wave 2  素材计划 + 构建 prepare
  ↓
Wave 3  图像类 / 语音类 / 词卡 / Prompt 并行
  ↓      每个产物完成即加工、自检；失败则局部返工、复检、写回结果
Wave 4  页面级 finalize + 增量验证（可流水触发）
  ↓
Wave 5  全量 required generated → build finalize
```

成功条件：

- 所有 required 资产在 `asset-manifest` 中通过 generated 门禁。
- `asset-manifest` 中的 ready 必须有真实文件、尺寸/哈希、参考资产、剧情用途、自检结果和验证证据；不能只根据汇总计数判定。
- 封面/书架/Logo/墙面/Pin/核心词卡与正文页面资源全部闭合。
- 所有页面/模块已 finalize。
- 运行时文件完整，静态检查通过，可启动并进入目标书籍。
- 语音逐页对应清理后的正文，发音清晰标准、声音轻柔稳定，并通过自检。

## 阶段 5：最终验收

调用 `verify-book`。

如果 PASS：

- 先确认当前 `acceptanceScope` 内所有 required 产物已 `verified`；`ready` 仅作为兼容输出，不能由静态计数或文件存在直接赋予。
- 输出最终产物路径、主要能力摘要、已知限制。

只有 `verify-book final` 的真实阅读流（含中文模式、书名、点击发音、关键页面布局、结尾和 Quiz）、艺术方向/剧情匹配、书籍外壳、词卡和语音正文一致性/标准发音/轻柔声音/节奏检查都通过，才能写为 `ready`；manifest 全部 ready 或网页能打开都不能替代最终验收。

如果 FAIL：

根据每条 finding 的 `ownerStage` 路由：

```text
方向候选/概念板 → `design-book explore/lock` 或 `produce-assets preview`
design  → design-book repair mode
assets  → produce-assets repair mode
build   → build-book repair mode
verify  → verify-book configuration/test repair
```

修复时只处理问题项和直接依赖项，然后重新执行必要的下游阶段。

## 失败回路约束

### 设计问题

例：页面互动无法支撑故事文本、主角行为与剧情冲突。

处理：修改 `book-spec` 对应局部，并标记受影响素材/页面为 stale。

### 素材问题

例：主角身份漂移、cutout 背景未清干净、某语言语音生成失败。

处理：只重生成该素材和受其影响的派生资源。

### 构建问题

例：语义动作未注册、场景对象不存在、路径错误。

处理：只修构建产物，不改变上游设计。

### 生成后自检问题

处理：保留已通过的产物，只返工失败资产或其直接依赖；复检通过后才能继续。相同根因两次机械返工仍未解决，或外部能力不可用时，改变方法并输出 `FAIL`/`DEGRADED` 和证据，不标记 `ready`。

## 完成报告

最终只报告高价值信息：

- 书籍 ID / 标题 / 页数。
- 选定艺术方向 ID/修订号及其自检结果。
- 主角及纸艺资产数量。
- 场景素材总量。
- 中英日语音是否完整；本地/云端 TTS 实际采用了什么。
- Whisper 对齐是否成功。
- Quiz / Pin 是否完整。
- 封面/Logo/书架/墙面、艺术方向、Pin 风格、词卡和角色视觉组是否通过。
- 语音正文一致性、标准发音、轻柔声音和节奏是否通过。
- 有效 `maxRuntimeBytes`、去重闭包结果和本轮 `acceptanceScope`。
- 仍处于 `candidate`/`generated` 或未验证的候选、迟到 handoff 及其与实际运行时的哈希差异。
- 验收结果。
- 任何明确的降级或未生成项。

不要把内部每一步流水账全部输出给用户。
