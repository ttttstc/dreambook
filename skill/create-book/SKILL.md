---
name: create-book
description: |
  Dreambook 新书生产总入口。把用户的创作意图编排为设计、素材生产、运行时构建和验收四个阶段，最终交付一套完整、可运行、可互动的新书。适用于“创建一本 Dreambook”“根据主题生成一本互动绘本”“新增一套完整书籍资源”等请求。第一版默认采用纸艺主角 + Three.js 动效，不进入 3D/GLB 链路；图像使用 GPT Image 2.5；语音只生成中英日，本地 Fun-CosyVoice3-0.5B 优先，OpenAI TTS 兜底，本地 Whisper 优先对齐；音乐和环境音只生成 Prompt 资产。
---

# create-book

`create-book` 是制书流程的唯一推荐入口。它只负责编排、门禁、状态和失败路由，不在自身实现图像生成、TTS、Three.js 页面开发等细节。

开始前读取同级上方 `../CONTRACTS.md`，把其中的共享合同作为硬约束。

## 目标

把一个创作意图稳定转换为一条依赖驱动的生产图。只有真正存在语义依赖的节点串行，其余工作通过子 Agent 并行：

```text
用户意图
  ↓
design-book
  ↓
冻结 book-spec
  ↓
verify-book preflight
  ↓ PASS
  ├──────────────────────────────┐
  │                              │
produce-assets               build-book prepare
  │                              │
  │  素材逐项 ready ───────────→ 页面/模块 finalize
  │                              │
  └──────── required ready ──────┘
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
7. 只在用户明确要求时修改 `skill/` 以外的 Skill 定义；制书产物应写入目标 Dreambook 工作区。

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
```

含义：

- 设计完成后允许一次关键审核。
- 最终成书后允许一次验收。
- 素材阶段不为每个资产逐个打断用户。

支持：

- `auto`：从设计到验收自动完成，只有阻塞性外部权限/凭证问题才停止。
- `design-and-final`：默认。
- `required`：设计、关键角色参考、最终结果均需人工审核。

不要自动引入比用户要求更多的门禁。

## 状态文件

在目标书籍工作区维护一个可恢复状态，例如 `.dreambook/create-book-state.yaml`：

```yaml
schemaVersion: dreambook-create/v1
bookId: null
phase: intake | design | production | finalize | verify | ready | blocked
reviewPolicy: design-and-final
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
2. 每个子 Agent 必须拿到固定的 `bookSpecVersion`、明确任务范围、只读输入和独占输出路径。
3. 子 Agent 不得自行修改冻结后的故事语义，也不得修改不属于自己的文件。
4. 多个子 Agent 不得同时写 `book-spec`、`asset-manifest`、`scenes.js`、`books/index.json` 等共享文件；它们只返回结构化结果或独立片段，由父 Agent 合并。
5. 默认最多并行 4 个子 Agent。外部生成服务、本地 GPU 等稀缺资源按资源槽位限流，不因为 Agent 数量增加而并发轰炸同一模型。
6. 某个并行任务失败，只阻塞依赖它的节点；不取消无依赖且已在执行的任务。
7. 若运行环境不支持子 Agent，按同一依赖图串行执行，产物合同保持不变。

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

## 阶段 1：设计

调用 `design-book`。

成功条件：

- 产出完整 `book-spec`。
- 页面、互动、角色行为和素材需求已闭合。
- 主角图片预算符合合同。
- 语音语言明确为 `en/zh/ja`。
- 音乐/环境音明确为 Prompt 资产。

若审核策略需要，在此展示高密度设计摘要，不要求用户逐字段检查。

## 阶段 2：生产预检

`book-spec` 冻结后，先调用一次 `verify-book` 的 `preflight` 模式。这里只做便宜的合同检查：页面闭合、语义动作可实现性、素材依赖完整性、主角资产预算、语言/语音范围等。

存在 blocker 时先修设计，避免在错误设计上并行消耗生图和语音成本。

## 阶段 3：并行生产波次

预检 PASS 后同时启动：

```text
子 Agent A：produce-assets
子 Agent B：build-book prepare
```

`produce-assets` 内部继续按依赖图并行；`build-book prepare` 不等待最终素材，只根据 `book-spec` 和素材逻辑 ID 生成运行时骨架、语义索引、页面场景片段和多语言结构。

当某一页或某一模块依赖的素材已经 ready 时，可以立即触发该页/模块的 `build-book finalize` 和增量静态验收，不需要等待整本书所有素材完成。

角色视觉参考只阻塞依赖主角视觉的图像任务，不应阻塞语音、音乐 Prompt、无主角背景等独立任务。

### 推荐并行波次

```text
Wave 1  book-spec preflight
  ↓
Wave 2  素材计划 + 构建 prepare
  ↓
Wave 3  图像类 / 语音类 / 词卡 / Prompt 并行
  ↓      每个产物完成即加工、验收、写回结果
Wave 4  页面级 finalize + 增量验证（可流水触发）
  ↓
Wave 5  全量 required ready → build finalize
```

成功条件：

- 所有 required 资产在 `asset-manifest` 中为 `ready`。
- 所有页面/模块已 finalize。
- 运行时文件完整，静态检查通过，可启动并进入目标书籍。

## 阶段 4：最终验收

调用 `verify-book`。

如果 PASS：

- 状态写为 `ready`。
- 输出最终产物路径、主要能力摘要、已知限制。

如果 FAIL：

根据每条 finding 的 `ownerStage` 路由：

```text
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

## 完成报告

最终只报告高价值信息：

- 书籍 ID / 标题 / 页数。
- 主角及纸艺资产数量。
- 场景素材总量。
- 中英日语音是否完整；本地/云端 TTS 实际采用了什么。
- Whisper 对齐是否成功。
- Quiz / Pin 是否完整。
- 验收结果。
- 任何明确的降级或未生成项。

不要把内部每一步流水账全部输出给用户。
