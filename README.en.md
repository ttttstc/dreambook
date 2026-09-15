[中文](./README.md) | English

<p align="center">
  <img src="./app/public/brand/dreambook-wordmark.png" alt="DreamBook" width="360" />
</p>

<p align="center"><strong>Turn a story into a little world that can open, breathe, and answer back.</strong></p>

DreamBook is a project for creating and reading interactive picture books. It treats every book as a complete little world: the story defines the art direction first, then layered picture-book assets, Three.js procedural motion, multilingual text, narration, word cards, collectibles, and quizzes come together as a book you can actually open, turn, hear, and explore.

The idea DreamBook cares about most is simple: **every book should look like its own story**. A new book does not jump straight into a fixed template. The creative stage first proposes 2–3 art directions; once one is chosen, the visual language, characters, motion, sound, and interaction constraints are frozen for the whole book. V1 currently favors layered paper-art and 2D illustration, while the runtime handles the parts that need to feel alive instead of multiplying static images.

<p align="center">
  <img src="./app/books/xiao-li-chooses-mama/art/choice-board.webp" alt="DreamBook art-direction choice board" width="48%" />
  <img src="./app/books/xiao-li-chooses-mama/art/cover-shelf.webp" alt="DreamBook finished-book cover example" width="32%" />
</p>

## ✨ What makes a DreamBook feel different

| Capability | What it changes for the reader |
| --- | --- |
| Story-driven art direction | Understand the story first, then choose its visual language. Different stories can have completely different personalities instead of becoming reskins. |
| Layered illustration + Three.js | Backgrounds, characters, and props keep a picture-book look while light, paths, particles, deformation, and character motion come from the runtime. |
| Characters that feel alive | Protagonists react to plot, emotion, and clicks. A small set of high-quality character assets is reused through procedural motion whenever possible. |
| Multilingual reading | Current book specs support English, Chinese, Japanese, French, and Spanish text, with voice focused on English, Chinese, and Japanese. |
| Listen, read, tap, collect | Narration, word highlighting, scene interaction, word cards, Pins, bookmarks, and quizzes are part of the reading experience. |
| A traceable production chain | `book-spec` freezes design facts, `asset-manifest` tracks media facts, and the build produces runtime content such as `story.json` and `scenes.js`. |
| Localized rework | If one page, character, or voice asset fails, fix that part first instead of regenerating the whole book. |

## 🚀 Open a book in three steps

You need **Python 3.11+** and **Node.js/npm**. The frontend itself does not require an additional bundling framework; npm mainly provides a consistent command entry point.

```bash
npm run prepare
npm run check
npm run dev
```

Then open:

```text
http://127.0.0.1:5173/
```

`npm run check` validates generated state, asset references, and project structure. Day-to-day development happens mainly under `app/`; reading progress is stored in the current browser's `localStorage`.

## 🎨 Style grows out of the story

DreamBook does not aim for every book to share one visual shell. The art direction is supposed to serve the narrative.

Before producing a book, the workflow asks questions such as: should this story feel warm, mysterious, loud, or quiet? Which silhouettes and actions define the characters? Which elements must remain high-quality picture-book assets, and which changes are better expressed at runtime? When the reader taps a character, what should that character do because of the story rather than simply playing an unrelated animation?

The current V1 default is:

- **High-quality 2D picture-book assets** for characters, backgrounds, and important props;
- **Layered paper-art composition** for readable depth and a tactile page-turning feel;
- **Three.js** for lighting, floating, bouncing, paths, particles, glow, deformation, and other dynamic effects;
- **Plot-aware motion** bound to character state and page semantics, avoiding motion for motion's sake;
- **A small, deliberate asset budget** so a book stays maintainable and easy to revise.

For example, the design spec for *I Chose My Mama from the Sky* freezes the mood as tender, hopeful, quietly magical, and safe. Midnight blue, lavender, warm amber, fox orange, and cream shape the visual world, while the protagonist gets runtime-friendly motions such as lifting his ears to listen, stepping back to observe, hopping forward with resolve, and curling his tail into a nuzzle. Those decisions flow into asset production, scene building, and final verification.

## 🪄 From one story to a moving book

DreamBook splits production into five stable Skills and hands work between stages through standardized artifacts:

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

- **`create-book`**: the single recommended entry point for the full production flow, orchestration, and failure loops.
- **`design-book`**: understands the story, proposes 2–3 art directions, then creates the authoritative `book-spec` after selection.
- **`produce-assets`**: produces concept previews and final media assets while maintaining `asset-manifest`.
- **`build-book`**: compiles design and media into runnable DreamBook content.
- **`verify-book`**: verifies structure, content, visuals, interaction, language, narration, and whether characters actually feel alive.

See [skill/README.md](./skill/README.md) and [skill/CONTRACTS.md](./skill/CONTRACTS.md) for the detailed contracts.

## 📚 What lives in the runtime

The main reading path is: **bookshelf → choose a story → open the pop-up book → read / listen → tap the scene → quiz / collect → return to the bookshelf**.

The main modules include:

- `app/src/main.js`: bookshelf, story loading, page state, and event orchestration;
- `app/src/book.js`, `app/src/scenes.js`: page turning and shared scene primitives;
- `app/books/index.json`: bookshelf catalog and multilingual titles;
- `app/books/<id>/story.json`: page text, narration, and asset configuration;
- `app/books/<id>/scenes.js`: the book-specific interactive scenes;
- `app/books/<id>/lang/`: localized text and labels;
- `app/src/narration.js`, `app/src/reading.js`: narration, timing, and word-by-word reading;
- `app/src/quiz.js`, `app/src/souvenirs.js`: quizzes and collectible experiences.

For a fuller development map, see [docs/DEVELOPMENT.md](./docs/DEVELOPMENT.md).

## ✅ “It opens” is not the finish line

DreamBook verification does not stop when the page loads or a script exits successfully. A finished book must be exercised in the real unfolded reading viewport, including checks that:

- title, cover, body text, and active language agree;
- character scale and motion match the narrative meaning;
- tappable objects, Pins, word cards, and quizzes really trigger;
- narration matches the text with acceptable pacing and pronunciation;
- ending, return-to-bookshelf, and refresh/resume flows work;
- the runtime is actually loading the current revision rather than an older generated copy.

Static checks are a gate. The real reading experience is the final evidence.

## 🗂️ Repository layout

```text
app/                 Runnable reading experience and book content
skill/               DreamBook production Skills and shared contracts
scripts/             Local preparation, checks, dev server, and deployment helpers
docs/                Development, verification, and deployment notes
upstream/             Historical reference files; do not develop directly here
```

To add your own story, create a dedicated `app/books/<id>/` directory and update the catalog, languages, assets, and scene module together. Adding only a bookshelf card is not enough.

## 🔒 Content and licensing boundaries

DreamBook code licensing is described in [LICENSE](./LICENSE). Images, audio, fonts, characters, and sample content in the repository may have their own rights and restrictions; the code license does not automatically grant redistribution or commercial rights for those media assets.

When creating and publishing new books, prefer **content you own or are licensed to use**. Historical reference directories exist for research, compatibility, and development validation and should not be treated as a new source of content rights.

---

<p align="center"><strong>Every time DreamBook opens, it should feel like pushing open a tiny door made for that story alone.</strong></p>
