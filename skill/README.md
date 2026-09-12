# Dreambook V1 Skills

这是一套用于 Dreambook 新书生产的五个稳定 Skill。第一版目标是：用少量高质量纸艺资产、Three.js 程序化动效和标准化产物合同，自动生成一套完整、可运行、可互动、可验收的新书。

## Skill 列表

- `create-book`：唯一推荐的用户入口，负责编排完整制书流程与失败回路。
- `design-book`：把创作意图转成唯一权威设计源 `book-spec`。
- `produce-assets`：根据冻结的 `book-spec` 生成和归档全部媒体资产。
- `build-book`：把设计和素材编译成 Dreambook 运行时内容。
- `verify-book`：执行结构、内容、视觉、交互和角色生命感验收，并输出可路由修复的问题。

## 第一版关键决策

1. 默认不进入 3D/GLB 链路。主角、配角、道具均优先使用纸艺资产。
2. 主角必须有生命感，但不靠堆图片：每个主角原则上只维护 2–4 个核心图片资产。
3. 主角动作由 Three.js 运行时驱动，按剧情、情绪、环境和用户交互进行编排。
4. 生图统一使用 GPT Image 2.5；具体运行时模型标识以实际可用能力为准，不臆造模型 ID。
5. 背景音乐和环境音第一版不生成最终音频，只生成可直接投喂音乐/音频模型的 Prompt 规格资产。
6. 语音类资产只生成中文、英文、日文三种；法语、西班牙语只保留文本类本地化。
7. TTS 优先本地 `Fun-CosyVoice3-0.5B`；本地不可用时使用 OpenAI TTS 兜底。
8. 语音时间对齐优先本地 Whisper；不可用时才降级到供应商时间戳或现有能量对齐。
9. `book-spec` 是“设计事实源”；`asset-manifest` 是“素材生产事实源”；`story.json`、`scenes.js` 等是构建输出。
10. 任何局部失败都优先局部返工，不重新生成整本书。

## 推荐调用关系

```text
create-book
  ├─ design-book
  ├─ produce-assets
  ├─ build-book
  └─ verify-book
```

不要继续拆出 `generate-image`、`generate-voice`、`generate-pin`、`generate-word-card` 等微型 Skill；这些都是 `produce-assets` 内部阶段或工具调用。
