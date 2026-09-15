# 旁白提示词

## 参考音频与目标文本

- 参考音频：`D:/AI/tools/CosyVoice/asset/zero_shot_prompt.wav`
- 参考音频真实转写：`希望你以后能够做的比我还好呦。`
- CosyVoice3 `prompt_text`：`You are a helpful assistant.<|endofprompt|>希望你以后能够做的比我还好呦。`
- 风格要求不写入 `prompt_text`，只作为生产验收说明：标准普通话、轻柔、清楚、自然停顿、适合 4–6 岁儿童共读。

## 英文与日文跨语言提示

英文与日文使用 `You are a helpful assistant.<|endofprompt|>` 后接清理过交互标记的目标语言文本；日文输入按 CosyVoice3 官方示例转为片假名。

最终合成文本必须直接来自最终显示的 `story.json`/语言 JSON，剥离 `{label:object/action}` 后逐字一致；禁止读取旧稿、设计提示词或控制前缀。使用非流式 fp16 CUDA 推理并显式设置分语言速度：先以 `en=0.72`、`zh=0.55`、`ja=0.55` 校准，再用前三本书的同语言中位速率复核，目标为 ±15%。只生成正文、结束页和 Quiz 问答音频，不生成音乐或环境音。时间轴必须覆盖最终显示 token；优先使用 Whisper 词级转写，不能把等时切分冒充完整对齐。
