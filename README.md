中文 | [English](./README.en.md)

<p align="center">
  <img src="./app/public/brand/dreambook-wordmark.png" alt="DreamBook" width="360" />
</p>

<p align="center"><strong>把故事变成会翻页、会呼吸、会回应的小世界。</strong></p>

DreamBook 是一个面向互动童书的创作与阅读项目。它把一本书当成一个完整的小世界：故事先决定艺术方向，再由分层绘本资产、Three.js 程序化动效、多语言文本、旁白、词卡、收藏与 Quiz 共同组成可以真正打开、翻页和互动的成书体验。

它最在意的一件事，是让**每本书长得像它自己的故事**。新书不会直接套固定模板；创作阶段先提出 2–3 套艺术方向，选定后再冻结整本书的视觉、角色、动作、声音与交互约束。当前 V1 优先使用纸艺分层与二维绘本资产，把“活起来”的部分交给运行时，而不是靠堆叠大量静态图片。

<p align="center">
  <img src="./app/books/xiao-li-chooses-mama/art/choice-board.webp" alt="DreamBook 艺术方向选择板" width="48%" />
  <img src="./app/books/xiao-li-chooses-mama/art/cover-shelf.webp" alt="DreamBook 成书封面示例" width="32%" />
</p>

## ✨ 一本 DreamBook 有什么不一样

| 能力 | 它带来的体验 |
| --- | --- |
| 故事驱动的艺术方向 | 先理解故事，再选择视觉语言；不同故事可以拥有完全不同的气质，而不是统一换皮。 |
| 分层绘本 + Three.js | 背景、角色、道具保持绘本质感，光影、路径、粒子、形变和角色动作由运行时驱动。 |
| 会“活”的角色 | 主角会根据剧情、情绪和点击产生动作；优先复用少量高质量角色资产，通过程序化变换制造生命感。 |
| 多语言阅读 | 当前书籍规格支持英文、中文、日文、法文和西班牙文文本；语音重点覆盖英文、中文和日文。 |
| 听、读、点、收集 | 支持旁白、逐词高亮、场景点击、词卡、Pin、书签、Quiz 等阅读互动。 |
| 从设计到验收的产物链 | `book-spec` 固化设计事实，`asset-manifest` 管理素材事实，最终构建出 `story.json`、`scenes.js` 等运行时内容。 |
| 局部返工 | 某个角色、页面或声音失败时优先局部修复，不因为一个问题重新生成整本书。 |

## 🚀 三步打开一本书

需要 **Python 3.11+** 与 **Node.js/npm**。前端本身不依赖额外的打包框架；npm 主要作为统一命令入口。

```bash
npm run prepare
npm run check
npm run dev
```

然后打开：

```text
http://127.0.0.1:5173/
```

`npm run check` 会检查生成状态、资源引用与项目结构。开发时主要修改 `app/`；阅读进度保存在当前浏览器的 `localStorage` 中。

## 🎨 风格从故事里长出来

DreamBook 的视觉原则不是“所有书都长得一样”，而是让艺术方向服务剧情。

创作一本文本时，会先回答这些问题：故事应该温暖、神秘、热闹还是安静？角色最重要的轮廓和动作是什么？哪些东西必须是高质量绘本资产，哪些变化适合由运行时完成？读者点一下角色时，它应该做什么，而不是只播放一段无关动画？

当前 V1 的默认落地方式是：

- **高质量二维绘本资产**承担角色、背景和关键道具；
- **纸艺分层**提供清晰的空间层次与翻书感；
- **Three.js**承担光影、漂浮、弹跳、路径、粒子、发光、形变等动态效果；
- **剧情动作**绑定到角色状态和页面语义，避免“为了动而动”；
- **少而精的素材预算**控制资产数量，让一本书更容易维护和持续修改。

例如《我在天上找妈妈》的设计规格将氛围冻结为“温柔、希望、安静的魔法感”，用午夜蓝、薰衣草、暖琥珀和狐狸橙组织画面，同时给主角定义“竖耳倾听、退后观察、向前小跳、卷尾依偎”等可由运行时表达的动作。这些约束会一路进入素材生产、场景构建和最终验收。

## 🪄 从一句故事，到一本会动的书

DreamBook 把制书过程拆成五个稳定 Skill，并用标准化产物在阶段之间交接：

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

- **`create-book`**：完整制书流程的唯一推荐入口，负责阶段编排与失败回路。
- **`design-book`**：理解故事、提出 2–3 套艺术方向，并在选定后生成唯一权威 `book-spec`。
- **`produce-assets`**：生成概念预览与正式媒体资产，并维护 `asset-manifest`。
- **`build-book`**：把设计与素材编译成可运行的 DreamBook 内容。
- **`verify-book`**：验证结构、内容、视觉、交互、语言、旁白以及角色生命感。

详细约束见 [skill/README.md](./skill/README.md) 与 [skill/CONTRACTS.md](./skill/CONTRACTS.md)。

## 📚 运行时里有什么

阅读主路径是：**书架 → 选择故事 → 打开立体绘本 → 阅读 / 听旁白 → 点击场景 → Quiz / 收藏 → 返回书架**。

主要模块包括：

- `app/src/main.js`：书架、故事载入、页面状态与事件编排；
- `app/src/book.js`、`app/src/scenes.js`：翻页与通用场景能力；
- `app/books/index.json`：书架目录和多语言标题；
- `app/books/<id>/story.json`：页面正文、旁白和资源配置；
- `app/books/<id>/scenes.js`：每本书独有的互动场景；
- `app/books/<id>/lang/`：多语言正文与标签；
- `app/src/narration.js`、`app/src/reading.js`：旁白、时间轴与逐词阅读；
- `app/src/quiz.js`、`app/src/souvenirs.js`：Quiz 与收藏体验。

更完整的开发入口见 [docs/DEVELOPMENT.md](./docs/DEVELOPMENT.md)。

## ✅ “能打开”还不算完成

DreamBook 的验收不会停在“网页能加载”或“脚本没报错”。一本书最终要在真实展开视口完成端到端检查，包括：

- 书名、封面、正文与当前语言一致；
- 角色比例、动作与剧情语义匹配；
- 可点击对象、Pin、词卡与 Quiz 可真实触发；
- 旁白与正文对应，节奏和发音可接受；
- 页面结束、回到书架、刷新恢复等阅读路径成立；
- 当前修订真正加载到运行时，而不是只存在于生成目录。

静态检查是门槛，真实阅读体验才是最终证据。

## 🗂️ 仓库结构

```text
app/                 可运行的阅读体验与故事内容
skill/               DreamBook 制书 Skills 与共享合同
scripts/             本地准备、检查、开发服务与部署辅助脚本
docs/                开发、验证与部署说明
upstream/             历史参考文件；新开发不要直接修改
```

如果要增加自己的故事，请从 `app/books/<id>/` 建立独立故事目录，并同步维护目录、语言、资源与场景模块；不要只新增一张书架卡片。

## 🔒 内容与授权边界

DreamBook 的代码许可见 [LICENSE](./LICENSE)。仓库中的图片、音频、字体、角色和示例内容可能有各自的权利边界，代码许可证并不会自动授予这些媒体资产的再分发或商业使用权。

继续制作和发布新书时，请优先使用**自有或已获许可**的故事与素材。历史参考目录用于研究、兼容和开发验证，不应被视为新的内容授权来源。

---

<p align="center"><strong>希望每次翻开 DreamBook，都像推开一扇只属于这个故事的小门。</strong></p>
