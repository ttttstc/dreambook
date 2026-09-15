[中文](./README.md) | English

<p align="center">
  <img src="./app/public/brand/dreambook-wordmark.png" alt="DreamBook" width="360" />
</p>

<p align="center"><strong>Turn a story into a little world that can open, breathe, and answer back.</strong></p>

DreamBook is an interactive picture-book project.

Its goal is simple: an electronic picture book should feel like more than pictures and text placed on a screen. You should be able to turn pages, hear narration, touch characters, discover details hidden in a scene, and step into the same story again through another language.

More importantly, **every book should look like its own story**.

Some stories belong under quiet moonlight and textured paper. Some need bright festival colors. Some should feel like travel postcards. Others should open like tiny theaters floating above the clouds. DreamBook does not try to force every book into one product template. Opening a new book should feel a little like entering a genuinely different world.

<p align="center">
  <img src="./app/books/xiao-li-chooses-mama/art/choice-board.webp" alt="Different DreamBook art directions" width="48%" />
  <img src="./app/books/xiao-li-chooses-mama/art/cover-shelf.webp" alt="DreamBook picture-book cover example" width="32%" />
</p>

## ✨ What does it feel like to read?

DreamBook brings the tactile rhythm of a picture book together with the interaction of the web.

| Experience | What you get |
| --- | --- |
| 📖 A book that actually turns | Pages are presented as a book you can open and turn, not as a vertical stack of web content. |
| 🎨 A different visual world for every story | Color, material, character design, and atmosphere change with the story. |
| 🦊 Characters that are more than pasted images | Characters can float, hop, turn, glow, or respond when you touch them. |
| 🎧 Stories you can listen to | Narration, reading rhythm, and word highlighting can happen directly on the page. |
| 🌍 Read it again in another language | Current content supports English, Chinese, Japanese, French, and Spanish text, with narration available for selected languages. |
| 🪄 Small things to discover | Tap characters and props, find word cards, collect Pins, and answer quizzes along the way. |
| 🔖 It remembers where you were | Reading progress, bookmarks, and selected collectible state can be kept in the current browser. |

## 🎨 Every book should open into a different world

The part DreamBook tries hardest to preserve is the imagination of picture books themselves.

There is no requirement that every story use the same illustration template, the same set of character motions, or the same palette. The story gets to shape the visual language:

- a gentle bedtime story can use deep blues, moonlight, and slow floating motion;
- a festival story can use paper craft, lanterns, fireworks, and livelier movement;
- a travel story can feel like a postcard, scrapbook, or tiny stage;
- a myth can use an entirely different composition, texture, and sense of space.

Motion should also belong to the story. Characters are not animated just to show off effects; their reactions should match the plot, emotion, and the reader's touch.

<p align="center"><em>One book, one style. One story, its own rules.</em></p>

## 📚 A book contains more than its text

A complete DreamBook story can include:

- a cover and bookshelf presentation;
- multiple illustrated pages;
- characters, backgrounds, and interactive props;
- page-level motion and touch feedback;
- localized titles, text, and labels;
- narration and word-by-word reading;
- word cards, Pins, and bookmarks;
- a quiz or small interaction after reading.

All of these pieces serve one goal: **give a child one more reason to stay on the page, tap something, listen to one more line, or turn back to see what they missed.**

## 🚀 Open DreamBook locally

You need **Python 3.11+** and **Node.js/npm**.

```bash
npm run prepare
npm run check
npm run dev
```

Then open:

```text
http://127.0.0.1:5173/
```

The frontend does not depend on a complex build pipeline. Day-to-day development happens mainly under `app/`. `npm run check` validates asset references and project structure, and reading progress is stored in the current browser's `localStorage`.

## 🗺️ Where to start in the code

If you only want to understand DreamBook, these entry points are enough:

```text
app/
├─ index.html              Bookshelf entry
├─ src/                    Shared reader, page-turning, narration, and interaction code
└─ books/
   ├─ index.json           Bookshelf catalog
   └─ <book-id>/           Content, art, and scenes for one book
```

Useful files:

- `app/src/main.js`: bookshelf, story loading, and the main reading flow;
- `app/src/book.js`, `app/src/scenes.js`: book behavior and interactive scenes;
- `app/books/index.json`: the current bookshelf catalog;
- `app/books/<id>/story.json`: page content and book configuration;
- `app/books/<id>/scenes.js`: scenes and motion unique to that book;
- `app/books/<id>/lang/`: localized content.

For a fuller development map, see [docs/DEVELOPMENT.md](./docs/DEVELOPMENT.md).

## ✅ How do we know a book is finished?

“A webpage opens” is only the beginning.

The real check comes back to reading: do pages turn naturally, are characters the right size, does motion happen at the right moment, do taps actually respond, does narration match the text, does language switching miss anything, and does the final page end cleanly and return to the bookshelf?

Static checks catch errors. Real reading tells us whether it feels like a complete book.

## 🧩 You can also create your own books

The repository includes a small DreamBook Skill set and supporting rules for extending the project with new stories, covering art direction, media, runtime content, and verification. If you want to build your own interactive book, start with [skill/README.md](./skill/README.md). This creation toolchain is optional and not required to understand or run DreamBook itself.

## 🔒 Content and licensing boundaries

DreamBook code licensing is described in [LICENSE](./LICENSE). Images, audio, fonts, characters, and sample content in the repository may have their own rights and restrictions; the code license does not automatically grant redistribution or commercial rights for those media assets.

When creating and publishing your own books, prefer **content you own or are licensed to use**.

---

<p align="center"><strong>Every time DreamBook opens, it should feel like pushing open a tiny door made for that story alone.</strong></p>
