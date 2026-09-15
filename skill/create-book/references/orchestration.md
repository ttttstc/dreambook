# Orchestration Notes

## 推荐的局部失效传播

新书先建立 production brief，再完成 `design-book explore`、`produce-assets preview` 和用户方向选择，再由 `design-book lock` 产生冻结 `book-spec`。方向锁定前不生成正式整书资产；概念板失败只返工对应候选。简报中的 `acceptanceScope` 是本轮停止边界，范围外保持 pending。

当 `book-spec` 修改时，不要默认让全部资产失效。

- 标题/简介变化：影响本地化文本、封面文字派生、目录元数据；如果标题进入封面/书架/书签展示，必须同时复核实际字号、当前语言和书架可读性。
- 单页文本变化：影响该页语音、timings、语义动作校验；若场景语义未变，不重生成图片，但必须把受影响音频、ASR/听读证据和运行时缓存标记 stale，不能复用旧 mp3。
- 仅语义 target/action 变化：若清理后的朗读输入及声音配置哈希未变，可复用音频；重验标记解析、时间轴词序映射和动作触发。标点、点击发音标签或 Quiz 朗读文案变化则重新生成受影响语音。
- 仅页面标题/简介变化而未进入朗读源：只更新显示和派生图。页序变化需重绑定音频与时间轴到稳定页 ID，不能按旧序号错配。
- 主角视觉设定变化：主角参考及所有主角派生资产失效；场景背景若不含主角则保持有效。
- 页面互动变化：优先影响 `scenes.js`；只有新增视觉对象时才回到素材阶段。
- Quiz 文案变化：只影响对应 Quiz 文本和语音，尽量复用原视觉素材。
- 既有角色/物体素材质量、比例或剧情匹配不达基准：允许重新生成原有素材，并使其直接派生物和受影响页面的视觉验收证据失效；不得因为路径未变而保留低质量结果。
- 外部候选或迟到 handoff：先比较 revision、源/输出哈希、直接依赖和范围，并在真实运行时确认实际加载哈希；同名文件不构成替换授权。

## 高成本操作

以下操作应谨慎执行，并在状态中可追踪：

- 大批量重新生图。
- 全书重新生成旁白。
- 全量重建所有多语言封面。

默认优先局部修复。

## 并行生产图

第一版默认采用“少量关键串行 + 大块并行 + 页面级流水收口”，不要把四个 Skill 机械串行。

```text
Story + Art Direction Exploration（串行）
  ↓
Concept Boards（每候选一张，可并行）
  ↓
User selection / single-option refinement
  ↓
Design Kernel lock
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

asset/page dependency generated
  ↓
asset/page self-check + local repair
  ↓
page finalize + incremental checks
  ↓
all required generated
  ↓
final link + final verify
```

### 写入所有权

为避免子 Agent 冲突：

- `book-spec`：只由 `design-book` 父 Agent 写。
- `asset-manifest`：只由 `produce-assets` 协调 Agent 写；生成子 Agent 返回 `asset-result`。
- `scenes.js`：只由 `build-book` 协调 Agent 合并；页面子 Agent返回 scene fragment，不直接写共享文件。
- `books/index.json`：只在最终构建阶段由一个 Agent 写。
- `create-book-state.yaml`：只由 `create-book` 父 Agent 写，留在工作区，不进入 Git。
- 概念板状态：由 `create-book` 记录候选修订、概念板路径和选定方向；概念板不得进入正式 `asset-manifest`。
- production brief：由 `create-book` 维护有效值；下游只读，不在各自阶段重复定义预算、状态或验收范围。

### 子 Agent 粒度

避免“一页一个 Agent”造成调度开销。8–12 页绘本推荐：

- 场景构建：2–4 页/子 Agent，最多 3 个页面构建子 Agent。
- 图片生成：按“主角 / 场景 / 封面词卡”分组，不按单图片启动 Agent。
- 语音：按语言分组；同一本地 GPU 上通过资源锁顺序推理。每页生成后先核对清理正文、标准发音、轻柔声音和时间轴，再标记 generated。
- 最终验收：按结构语义、视觉互动、语音本地化三个领域并行，父 Agent 汇总。
- 每个 handoff 必须返回范围、路径、哈希、revision、直接依赖和未知项；共同根因最多两次机械修复，之后改变方法或路由真实 blocker。

### 不适合并行的节点

以下仍应保持串行：

1. 故事核心和角色弧线冻结前的设计决策。
2. 主角参考图与依赖它的主角派生视觉之间。
3. TTS 音频与该音频的 Whisper 对齐之间。
4. 共享文件的最终合并与索引注册。
5. 全书端到端阅读流最终验收。
