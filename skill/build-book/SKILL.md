---
name: build-book
description: |
  把冻结的 Dreambook `book-spec` 与已验收的 `asset-manifest` 编译成可运行书籍。负责 story.json、scenes.js、多语言文件、索引注册、纸艺主角运行时接入、Three.js 剧情动作与互动、Quiz/Pin/旁白接入和静态校验。第一版重点复用现有 Diorama、纸片、弹簧、updater 和程序化效果，不重新设计一套渲染框架。
---

# build-book

开始前读取 `../CONTRACTS.md`。

## 核心职责

把：

```text
book-spec + asset-manifest
```

编译成：

```text
story.json
scenes.js
lang/*
books/index.json 注册项
完整资源引用
```

`build-book` 是“编译器”，不是“设计师”和“素材生成器”。

## 并行构建策略

`book-spec` 冻结后即可启动 `prepare`，与 `produce-assets` 同时执行。

推荐拆分：

```text
父 Agent
  ├─ story/lang/semantic skeleton
  ├─ Paper Hero Runtime 适配
  ├─ 页面场景子 Agent 1（2–4 页）
  ├─ 页面场景子 Agent 2（2–4 页）
  └─ 页面场景子 Agent 3（剩余页）
```

页面子 Agent 不允许直接写共享 `scenes.js`。它们只返回 scene fragment、对象注册表、动作注册表和依赖资产 ID；父 Agent 负责统一合并和去重。

当某页依赖资产全部 ready 时，父 Agent 可立即 finalize 该页并运行页面级静态检查，无需等待其他页面。

以下共享文件保持单写者：

- `scenes.js`：build 父 Agent 合并。
- `books/index.json`：最终阶段单独写入。
- 公共 Paper Hero Runtime：若允许修改共享运行时，只能由一个 Agent 负责。

## 执行模式与前置门禁

`build-book` 支持两种模式，以便和素材生产并行。

### `prepare` 模式

只要求：

- `book-spec` 存在且版本固定。
- 已有素材计划或逻辑资产 ID。

允许在 `produce-assets` 尚未完成时执行。可以生成运行时骨架、`story.json` 草案、多语言结构、语义索引、Paper Hero 逻辑、页面 scene fragment、Quiz/Pin 逻辑绑定等，但不得声称最终构建已完成，也不得把不存在的媒体当作 ready。

### `finalize` 模式

要求：

- 所有当前 finalize 范围内的 required 素材在 `asset-manifest` 中为 `ready`。
- 语音资产只期待 en/zh/ja。
- 音乐/环境音 Prompt 不应被当成可播放音频。

可按页面/模块逐步 finalize；只有全书 required 素材 ready 后才能执行最终链接、索引注册和 READY 前静态校验。

缺素材时返回 `ownerStage: assets`，不要临时调用生图/TTS。

## 阶段 1：建立书籍骨架

创建/更新目标书目录，保持与 Dreambook 当前约定一致：

```text
books/<id>/
  story.json
  scenes.js
  art/
  audio/
  voice/
  words/
  quiz/
  pins/
  lang/
```

不要把源设计文件混进运行时字段，但可以保留在 `source/`。

## 阶段 2：生成 `story.json`

从 `book-spec` 映射：

- id/title/subtitle/author 等元数据。
- 年龄和阅读等级。
- colors/theme。
- pages。
- narration 配置。
- quiz。
- pins。
- 语义动作 token。

不要重新改写故事正文。

### 语义动作

保证正文中的：

```text
{word:target/action}
```

都有对应场景对象和动作注册。

构建时对所有 token 建索引并做静态验证。

## 阶段 3：Paper Hero Runtime

第一版主角不是 GLB。

建议在 Dreambook 共享运行时中复用/抽象一个 `PaperHero`，但只有用户允许修改共享运行时时才能动公共文件；否则先在书籍 `scenes.js` 内实现最小兼容封装。

### 目标 API

```text
hero.idle()
hero.lookAt(target)
hero.wave()
hero.jump()
hero.hop()
hero.moveTo(target)
hero.run(target|direction)
hero.hold(target)
hero.react(type)
hero.sleep()
hero.wake()
hero.kick(x,y,z)
hero.update(dt,t)
```

### 内部结构

```text
HeroRoot (THREE.Group)
├─ body card
├─ optional movable part(s)
├─ optional expression overlay
└─ optional alternate pose
```

### 运动状态

至少维护：

```text
basePosition
storyTarget
springOffset
velocity
attentionTarget
pose/state
```

最终位置允许组合：

```text
story target
+ spring offset
+ interaction offset
+ idle motion
```

不要把点击运动写成生硬的 `position += constant`。

## 阶段 4：主角生命感

主角出现的页面必须至少有轻量生命层：

- 呼吸/轻微起伏。
- 随机但受控的眨眼（若有眼睛层）。
- 微弱重心摆动。
- 看向当前关注对象/指针的自然变化。
- 特征部件延迟跟随（若存在）。

### 复杂度约束

生命层只做 2–3 个轻量组合，不要叠满所有效果。

剧情动作 1–2 个主要序列；用户主动互动 1–2 个。效果必须服务页面语义。

## 阶段 5：剧情动作编译

把 `heroBehavior` 编译成 Three.js 组合，而不是新增图片。

典型映射：

```text
curious
→ lookAt + lean + small spring

shy
→ move back + slight scale down + blink

happy
→ hop + sway + optional tail follow

run
→ moveTo + periodic vertical bounce + forward lean

sleep
→ expression overlay + slow breathing + lower center
```

不同角色的 `motionProfile` 应改变幅度、节奏和组合方式。

## 阶段 6：场景构建

优先使用现有共享能力：

- `Diorama`
- `backCard`
- `figure`
- `standingSpring`
- `hotspot`
- `action`
- `updaters`
- `burst`
- `glow`

背景用 back card；可交互前景用 paper-cut figure；程序化自然现象用 Three.js。

## 阶段 7：互动

每个对象的互动都应可追踪到 `book-spec`。

支持：

```text
onTap
onHover
onDrag
onDragEnd
story semantic action
```

点击主角通常由：

```text
onTap
→ react / wave / kick
→ updater
→ 自然位移和回弹
```

不要让同一页面所有对象都用完全相同的 bounce。

## 阶段 8：多语言

生成/接入：

```text
en / zh / ja / fr / es 文本
```

只接入：

```text
en / zh / ja voice + quiz audio
```

法语/西班牙语切换时不得尝试加载不存在的语音文件。

## 阶段 9：旁白和时间轴

接入：

```text
voice/page-N.mp3
voice/timings.json
lang/zh/voice/*
lang/ja/voice/*
```

确保朗读文本剥离语义 action marker 后和 timings 的词序匹配。

## 阶段 10：Quiz 和 Pin

- Quiz 图片优先引用 portrait/art/word cards。
- Quiz q/r/w 语音按语言正确选择。
- Pin 绑定到设计指定页面/对象。
- 收藏结果正确进入现有 souvenir/points 流程。

## 阶段 11：音乐/环境音处理

如果只有：

```text
music-prompt.json
ambience-prompt.json
```

则不得生成运行时音频引用。

只有目标音频文件真实存在且 manifest 标记 ready 时才注册播放。

## 页面级增量收口

每当某个页面的 `background/cutout/hero/voice` 等必需依赖都 ready 后，可以立即完成该页 scene fragment 绑定并执行：

- page.scene / builder 对应检查。
- target/action 注册检查。
- 该页素材路径检查。
- 该页语言和旁白引用检查。

页面级 PASS 可以缓存；后续若其输入 hash 未变化，最终验收不重复做相同静态工作。

## 阶段 12：静态构建校验

至少检查：

- 每个 page.scene 都有 builder。
- 每个语义 target 都已 register。
- 每个语义 action 都已定义。
- 所有素材路径存在。
- 所有语言文件结构完整。
- en/zh/ja voice 引用存在。
- fr/es 没有错误 voice 引用。
- Quiz / Pin 索引有效。
- scenes.js 可解析。
- 没有把 source-only 文件注册为运行时素材。

## repair mode

只修改 finding 指向的构建产物。

若问题来自 `book-spec`：返回 design。
若问题来自素材：返回 assets。

禁止通过改故事语义来“绕过”构建错误。
