---
name: verify-book
description: |
  验收 Dreambook 新书是否达到可交付标准。检查运行时结构、素材完整性、故事/页面一致性、纸艺主角生命感、Three.js 互动、语义动作、多语言、中英日旁白与时间轴、Quiz、Pin 和性能风险，并输出主场景 PASS/FAIL 以及可被 create-book 精确路由的修复 finding。适用于新书最终验收和局部修复后的回归。
---

# verify-book

开始前读取 `../CONTRACTS.md`。

## 目标

回答两个问题：

1. 这本书能不能完整运行和阅读？
2. 它是否达到 Dreambook 第一版的体验门槛，而不只是“代码没报错”？

不要把验收写成长篇行为规格。只输出主场景 PASS/FAIL 和有证据的 findings。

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
- 语义 target/action 是否有可实现定义。
- 主角资产预算和行为设计是否合理。
- 语言范围与语音范围是否一致。
- Quiz/Pin 是否有可复用视觉来源。

只要存在 blocker，就先回 design，不启动高成本并行生产。

### `incremental`

对已经完成的资产组或页面做局部验收。输入 hash 未变化且已有 PASS 证据时可以复用结果。局部 FAIL 只阻塞其依赖链。

### `final`

全书完成后的最终验收。必须包含一次真实端到端阅读流，不允许只拼接历史局部 PASS 后直接判 READY。

## 并行验收

最终验收可把互不写状态的检查交给子 Agent 并行：

```text
A：结构 + 页面一致性 + 语义动作
B：主角生命感 + Three.js 互动
C：素材视觉质量
D：语音 + 本地化 + Quiz + Pin
```

子 Agent 只返回证据和 findings，不直接写最终结果。父 Agent 统一去重、定级和生成主场景 PASS/FAIL。

浏览器中的完整阅读流、共享状态交互和最终 READY 判定保持单线程收口，避免多个测试会话互相污染。

## 验收层级

### A. 结构完整性

检查：

- 书籍目录存在。
- `story.json` / `scenes.js` / 语言资源存在。
- catalog/index 注册正确。
- required asset 全部存在。
- source-only 资产未被错误注册。

### B. 页面和故事一致性

逐页核对：

- page number / sceneId / builder 一一对应。
- 页面正文没有被构建阶段擅自改写。
- 场景对象满足设计意图。
- 关键剧情对象确实可见或可触发。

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

### D. Three.js 互动

检查：

- onTap / onHover / onDrag 正常。
- 点击主角的位移/回弹平滑，不瞬移、不漂离页面。
- `standingSpring` 或等效运动能回到合理基准位置。
- drag 释放后状态可恢复。
- updater 没有持续积累导致坐标爆炸。

### E. 文本语义动作

对全部 `{word:target/action}` 或等效映射检查：

- target 已注册。
- action 存在。
- 点击/朗读触发时调用正确对象。
- 动作不会使场景进入不可恢复坏状态。

### F. 素材质量

检查：

- 背景与 cutout 层次合理。
- PNG 透明边缘无明显脏边。
- 主角/配角无明显身份漂移。
- 封面与书内主角一致。
- 没有乱码、水印、错误语言文字。
- 词卡可识别。
- Pin 风格一致。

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

法语和西班牙语：

- 文本完整。
- 不错误引用 en/zh/ja 语音。
- 没有因为缺语音阻断阅读。

### H. Quiz

检查：

- 题目、答案、反馈闭环。
- 图片引用存在。
- q/r/w 音频在 en/zh/ja 完整。
- 错误答案能够友好恢复继续答题。

### I. Pin

检查：

- Pin 可被获取。
- 获取时机与设计一致。
- 收藏板显示正确。
- 没有硬编码数量导致缺图/空槽。

### J. 音乐/环境音 Prompt

第一版仅检查：

- Prompt 文件存在。
- 内容足够完整，可供后续模型直接生成。
- 运行时没有错误引用不存在的 music/ambience 音频。

## 主场景 PASS/FAIL

至少输出：

```yaml
scenarios:
  - id: full-reading-flow
    result: PASS|FAIL
  - id: page-scene-integrity
    result: PASS|FAIL
  - id: hero-aliveness
    result: PASS|FAIL
  - id: semantic-actions
    result: PASS|FAIL
  - id: asset-completeness
    result: PASS|FAIL
  - id: voice-en-zh-ja
    result: PASS|FAIL
  - id: localization-nonvoice-fr-es
    result: PASS|FAIL
  - id: quiz-flow
    result: PASS|FAIL
  - id: pin-flow
    result: PASS|FAIL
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

## 完成判定

`READY` 需要：

- 所有 blocker = 0。
- 所有 required scenario = PASS。
- major 问题若存在，必须明确用户接受降级，否则不能标 READY。

不要因为“能打开网页”就判定通过。
