# Orchestration Notes

## 推荐的局部失效传播

当 `book-spec` 修改时，不要默认让全部资产失效。

- 标题/简介变化：只影响本地化文本、封面文字派生、目录元数据。
- 单页文本变化：影响该页语音、timings、语义动作校验；若场景语义未变，不重生成图片。
- 主角视觉设定变化：主角参考及所有主角派生资产失效；场景背景若不含主角则保持有效。
- 页面互动变化：优先影响 `scenes.js`；只有新增视觉对象时才回到素材阶段。
- Quiz 文案变化：只影响对应 Quiz 文本和语音，尽量复用原视觉素材。

## 高成本操作

以下操作应谨慎执行，并在状态中可追踪：

- 大批量重新生图。
- 全书重新生成旁白。
- 全量重建所有多语言封面。

默认优先局部修复。

## 并行生产图

第一版默认采用“少量关键串行 + 大块并行 + 页面级流水收口”，不要把四个 Skill 机械串行。

```text
Design Kernel（串行）
  ↓
Frozen book-spec
  ↓
Preflight（短门禁）
  ↓
  ├─ Asset Coordinator
  │    ├─ image workers
  │    ├─ voice workers
  │    ├─ word-card worker
  │    └─ prompt worker
  │
  └─ Build Prepare Coordinator
       ├─ story/lang skeleton
       ├─ semantic registry
       └─ page scene fragments

asset/page dependency ready
  ↓
page finalize + incremental checks
  ↓
all required ready
  ↓
final link + final verify
```

### 写入所有权

为避免子 Agent 冲突：

- `book-spec`：只由 `design-book` 父 Agent 写。
- `asset-manifest`：只由 `produce-assets` 协调 Agent 写；生成子 Agent 返回 `asset-result`。
- `scenes.js`：只由 `build-book` 协调 Agent 合并；页面子 Agent返回 scene fragment，不直接写共享文件。
- `books/index.json`：只在最终构建阶段由一个 Agent 写。
- `create-book-state.yaml`：只由 `create-book` 父 Agent 写。

### 子 Agent 粒度

避免“一页一个 Agent”造成调度开销。8–12 页绘本推荐：

- 场景构建：2–4 页/子 Agent，最多 3 个页面构建子 Agent。
- 图片生成：按“主角 / 场景 / 封面词卡”分组，不按单图片启动 Agent。
- 语音：按语言分组；同一本地 GPU 上通过资源锁顺序推理。
- 最终验收：按结构语义、视觉互动、语音本地化三个领域并行，父 Agent 汇总。

### 不适合并行的节点

以下仍应保持串行：

1. 故事核心和角色弧线冻结前的设计决策。
2. 主角参考图与依赖它的主角派生视觉之间。
3. TTS 音频与该音频的 Whisper 对齐之间。
4. 共享文件的最终合并与索引注册。
5. 全书端到端阅读流最终验收。
