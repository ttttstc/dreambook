# Paper Hero Runtime Design Notes

## 原子动作建议

底层原子动作控制在稳定集合，不为每本书发明新引擎：

- `breathe`
- `blink`
- `sway`
- `lean`
- `lookAt`
- `bounce`
- `hop`
- `kick`
- `moveTo`
- `shake`
- `squash`
- `follow`
- `rotatePart`
- `swapOverlay`

## 三层混合

同一帧可同时存在：

1. `idle channel`
2. `story channel`
3. `feedback channel`

最终 transform 由三个通道合成，避免一个点击直接打断所有待机生命感。

## 节制原则

- 每页只选择真正与剧情相关的 1–2 个主要动作。
- 粒子、发光不是默认必选项。
- 如果位移/旋转/弹簧足以表达，就不加额外视觉特效。
- 不为了动作增加新图片，除非合同前三层方法均不够。
