---
name: create-book
description: |
  Dreambook 新书生产总入口。把用户的创作意图编排为设计、素材生产、运行时构建和验收四个阶段，最终交付一套完整、可运行、可互动的新书。适用于“创建一本 Dreambook”“根据主题生成一本互动绘本”“新增一套完整书籍资源”等请求。第一版默认采用纸艺主角 + Three.js 动效，不进入 3D/GLB 链路；图像使用 GPT Image 2.5；语音只生成中英日，本地 Fun-CosyVoice3-0.5B 优先，OpenAI TTS 兜底，本地 Whisper 优先对齐；音乐和环境音只生成 Prompt 资产。
---

# create-book

`create-book` 是制书流程的唯一推荐入口。它只负责编排、门禁、状态和失败路由，不在自身实现图像生成、TTS、Three.js 页面开发等细节。

开始前读取同级上方 `../CONTRACTS.md`，把其中的共享合同作为硬约束。

## 目标

把一个创作意图稳定转换为：

```text
用户意图
  ↓
design-book
  ↓
book-spec
  ↓
produce-assets
  ↓
asset-manifest + 媒体资产
  ↓
build-book
  ↓
Dreambook 运行时内容
  ↓
verify-book
  ├─ PASS → READY
  └─ FAIL → 精确路由至责任阶段后再验收
```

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
phase: intake | design | assets | build | verify | ready | blocked
reviewPolicy: design-and-final
bookSpecVersion: null
assetManifestVersion: null
buildRevision: null
verifyRevision: null
attempts:
  design: 0
  assets: 0
  build: 0
  verify: 0
lastFailure: null
```

中断后优先从状态和已存在产物恢复，不重复执行已通过阶段。

## 阶段 1：设计

调用 `design-book`。

成功条件：

- 产出完整 `book-spec`。
- 页面、互动、角色行为和素材需求已闭合。
- 主角图片预算符合合同。
- 语音语言明确为 `en/zh/ja`。
- 音乐/环境音明确为 Prompt 资产。

若审核策略需要，在此展示高密度设计摘要，不要求用户逐字段检查。

## 阶段 2：素材生产

调用 `produce-assets`，输入冻结版本的 `book-spec`。

允许并行的素材生产：

- 场景背景与 cutout。
- 封面体系。
- Pin。
- 词卡。
- 旁白和 Quiz 语音。
- 音乐/环境音 Prompt。

角色视觉参考必须先锁定，再生成该角色其他派生图。

成功条件：所有 `required` 资产在 `asset-manifest` 中为 `ready`。

## 阶段 3：构建

调用 `build-book`。

构建只消费：

- `book-spec`
- `asset-manifest`
- 已生成素材
- Dreambook 现有运行时能力

成功条件：运行时文件完整，静态检查通过，可启动并进入目标书籍。

## 阶段 4：验收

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
