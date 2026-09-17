# Dreambook V1 Skills

这是一套用于 Dreambook 新书生产的五个稳定 Skill。第一版目标是：先根据故事提出 2–3 套艺术方向，用户选定后，再用少量高质量二维分层资产、Three.js 程序化动效和标准化产物合同，生成一套完整、可运行、可互动、可验收的新书。每本书先冻结 production brief（硬要求、实际参考、语言、有效预算、验收范围和单写者），跨阶段状态统一使用 `candidate → generated → integrated → verified`。

## Skill 列表

- `create-book`：唯一推荐的用户入口，负责编排完整制书流程与失败回路。
- `design-book`：分析故事、提出艺术方向候选，并在用户选择后转成唯一权威设计源 `book-spec`。
- `produce-assets`：生成概念板，或根据冻结的 `book-spec` 生成和归档全部媒体资产。
- `build-book`：把设计和素材编译成 Dreambook 运行时内容。
- `verify-book`：执行结构、内容、视觉、交互和角色生命感验收，并输出可路由修复的问题。

## 第一版关键决策

1. 默认不进入 3D/GLB 链路。主角、配角、道具均优先使用纸艺资产。
2. 主角必须有生命感，但不靠堆图片：优先使用 Three.js、程序化变换和已有素材组合，只有无法表达剧情状态时才增加派生素材。
3. 主角动作由 Three.js 运行时驱动，按剧情、情绪、环境、艺术方向和用户交互进行编排。
4. 生图统一使用 GPT Image 2.5；具体运行时模型标识以实际可用能力为准，不臆造模型 ID。
5. 音乐和环境音必须有可追溯的 Prompt 规格；最终音频属于可选正式媒体资产，若被运行时引用则必须进入 manifest 并完成文件、格式、循环和听感验收。
6. 语音类资产只生成中文、英文、日文三种；法语、西班牙语只保留文本类本地化。
7. TTS 优先本地 `Fun-CosyVoice3-0.5B`；本地不可用时使用 OpenAI TTS 兜底。
8. 语音时间对齐优先本地 Whisper；不可用时才降级到供应商时间戳或现有能量对齐。
9. `book-spec` 是“设计事实源”；`asset-manifest` 是“素材生产事实源”；`story.json`、`scenes.js` 等是构建输出。
10. 任何局部失败都优先局部返工，不重新生成整本书。
11. 正式整书资产必须在用户选定方向后生成；所有生成产物都要自检，失败后局部返工并复检通过。
12. 素材必须同时通过“艺术方向、剧情用途、运行时分层”三项检查：封面/Logo/墙面/Pin/词卡不能漏产，背景不能烘焙交互前景，角色视觉状态按需派生并必须服务剧情。
13. 语音不能只看文件存在：必须逐页对应清理后的正文，发音清晰标准、声音轻柔稳定；参考音频转写、风格指令和速度参数分离，并检查语言/提示词泄漏和与前三本一致的节奏。
14. 关键角色、背景和需要高质量绘本质感的静态对象必须由 GPT Image 2.5 生成高质量栅格图像/纹理，并通过 `sceneAssets` 或 `art/manifest.json` 进入运行时；Three.js 只能承担光照、阴影、路径/金线、粒子、发光、形变和其他动态效果，不得手绘 SVG、Canvas/CSS 图形或用扁平 primitive 偷换房子、道具、交通工具、毯子、车票等正式绘本资产。
15. 当前语言贯穿标题、正文、点击标签/发音和 Quiz。朗读输入或声音配置变化使音频失效；仅动作路由变化重验映射，按共享合同第 11 节判断复用范围。进度书签与收藏 Pin 分别生产。
16. 最终必须在真实展开视口完成中文模式、书名、角色比例/动作、语义标记、结尾和 Quiz 的端到端检查；静态脚本通过或网页能打开都不能替代。
17. 外部专家 Skill 只作为可选知识增强：`build-book` 先复用已有 Runtime，再按需读取当前已安装或已可访问的匹配 Skill，最后自主实现；当前不可访问、无匹配或读取失败不阻塞流程，也不改变 Dreambook 的设计、运行时和验收合同。知识来源只可追溯到已有工作区构建证据，不进入产品运行时。

## 推荐调用关系

同系列高还原任务先读 [三本设计基因](design-book/references/reference-design-genes.md)，使用真实原图、场景动作和由 `extract_reference.py` 在工作区/CI 动态生成的实测基线。先做高风险代表页，再扩展全书；最终视觉与听读证据独立于静态检查。

```text
create-book
  ├─ design-book explore
  ├─ produce-assets preview
  ├─ user selection
  ├─ design-book lock
  ├─ produce-assets
  ├─ build-book
  └─ verify-book
```

不要继续拆出 `generate-image`、`generate-voice`、`generate-pin`、`generate-word-card` 等微型 Skill；这些都是 `produce-assets` 内部阶段或工具调用。新的资产约束应优先更新 `CONTRACTS.md` 及五个阶段 Skill，避免只在某一本书的脚本里硬编码。迟到 handoff 必须经过 revision/哈希和实际加载核对；静态生成结果、同名文件或网页能打开都不能直接升级为 `PASS`/`READY`。

## 检视经验如何进入下一本书

五个入口共同使用 [检视执行指南](verify-book/references/inspection-playbook.md)：先建立可比较的参考，再通过代表页复制生产方法；逐项复测透明图、动作语义、旁白同步、语言和真实加载版本。最终按当前修订与验收范围判定，未验证项不会被静态 PASS 抵消。维护 Skill 后执行指南中的反例演练。

生产执行以 [阶段门禁](verify-book/references/stage-gates.md) 为准：设计预检、生成自检、真实接入、代表页和最终证据分别放行。generated 可交构建，不再等待 integrated 才能接入。
