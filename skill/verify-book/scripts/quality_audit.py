#!/usr/bin/env python3
"""Deterministic quality preflight for a Dreambook book.

This is intentionally a contract audit, not a replacement for visual/browser
review.  It catches the omissions that a self-reported asset manifest cannot:
missing book shell assets, unstyled pins, empty word cards, bad aspect ratios,
unbound character states, and audio without pace/language evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover - environment diagnostic
    raise SystemExit("PyYAML is required: python -m pip install pyyaml") from exc

try:
    from PIL import Image
except ImportError:  # pragma: no cover - the report remains useful without it
    Image = None


KINSHIP_TYPES = {"mother", "father", "parent", "mom", "mama", "dad", "child", "sibling"}
DEFAULT_RUNTIME_DEPENDENCY_MAX_BYTES = 10_000_000
TEXT_MARKER = re.compile(r"\{([^{}:/]+)(?::([^{}:/]+)(?:/([^{}:/]+))?)?\}")
RAW_MARKER = re.compile(r"\{[^{}]*\}")
EN_WORD = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)?")
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
JP_UNIT = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]")


def load_data(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        if path.suffix.lower() in {".yaml", ".yml"}:
            return yaml.safe_load(handle) or {}
        return json.load(handle)


def image_info(path: Path) -> tuple[int, int] | None:
    if Image is None or not path.is_file():
        return None
    try:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            return image.width, image.height
    except Exception:
        return None


@lru_cache(maxsize=512)
def duration_seconds(path: Path) -> float | None:
    try:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            check=True,
            capture_output=True,
            text=True,
        )
        value = result.stdout.strip()
        if result.returncode == 0 and value:
            return float(value)
    except (OSError, ValueError, subprocess.CalledProcessError):
        pass

    # Some Windows installations expose ffprobe from a different FFmpeg build
    # than ffmpeg.  Fall back to ffmpeg's stable human-readable header instead
    # of turning valid MP3 files into false missing-audio findings.
    try:
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(path), "-f", "null", "-"],
            check=False,
            capture_output=True,
            text=True,
        )
        match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", result.stderr)
        if match:
            hours, minutes, seconds = match.groups()
            return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    except (OSError, ValueError):
        pass
    return None


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def clean_text(value: str) -> str:
    # Keep the visible label from {label:target/action}; only remove the
    # semantic routing payload before counting words/characters or sending text
    # to a language/pace check.
    return TEXT_MARKER.sub(lambda match: match.group(1), value or "").strip()


def marker_issues(value: str) -> list[str]:
    """Return malformed semantic markers that could leak into the reading card."""
    issues = []
    for match in RAW_MARKER.finditer(value or ""):
        if not TEXT_MARKER.fullmatch(match.group(0)):
            issues.append(match.group(0))
    cleaned = clean_text(value)
    if "{" in cleaned or "}" in cleaned:
        issues.append("unclosed-brace")
    return issues


def text_units(text: str, language: str) -> int:
    text = clean_text(text)
    if language == "en":
        return len(EN_WORD.findall(text))
    if language == "zh":
        return len(HAN.findall(text))
    return len(JP_UNIT.findall(text))


def story_texts(book_dir: Path, language: str) -> list[str]:
    candidates = [book_dir / "story.json"] if language == "en" else [book_dir / "lang" / f"{language}.json"]
    for path in candidates:
        if not path.is_file():
            continue
        data = load_data(path)
        pages = data.get("pages", []) if isinstance(data, dict) else []
        result = []
        for page in pages:
            if isinstance(page, dict):
                result.append(str(page.get("text", "")))
        if result:
            return result
    return []


def voice_rates(book_dir: Path, language: str) -> list[float]:
    folder = book_dir / "voice" if language == "en" else book_dir / "lang" / language / "voice"
    texts = story_texts(book_dir, language)
    rates = []
    for index, text in enumerate(texts, start=1):
        audio = folder / f"page-{index}.mp3"
        seconds = duration_seconds(audio) if audio.is_file() else None
        units = text_units(text, language)
        if seconds and seconds > 0 and units:
            rates.append(units / seconds)
    return rates


def whole_book_rate(book_dir: Path, language: str) -> float | None:
    folder = book_dir / 'voice' if language == 'en' else book_dir / 'lang' / language / 'voice'
    texts = story_texts(book_dir, language)
    durations = [duration_seconds(folder / f'page-{n}.mp3') for n in range(1, len(texts) + 1)]
    if not texts or not all(durations):
        return None
    return sum(text_units(text, language) for text in texts) / sum(durations)


def add_finding(findings: list[dict[str, Any]], owner: str, artifact: str, severity: str, evidence: str, repair: str, retest: list[str]) -> None:
    findings.append({
        "ownerStage": owner,
        "artifact": artifact,
        "severity": severity,
        "evidence": evidence,
        "repairInstruction": repair,
        "retest": retest,
    })


def resolve_output(book_dir: Path, app_root: Path, raw_path: str) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path
    normalized = str(path).replace("\\", "/")
    if normalized.startswith("app/"):
        return app_root.parent / path
    return book_dir / path


def effective_runtime_budget(book_dir: Path) -> int:
    brief_path = book_dir / ".dreambook" / "production-brief.yaml"
    if not brief_path.is_file():
        return DEFAULT_RUNTIME_DEPENDENCY_MAX_BYTES
    brief = load_data(brief_path)
    if not isinstance(brief, dict) or "maxRuntimeBytes" not in brief:
        return DEFAULT_RUNTIME_DEPENDENCY_MAX_BYTES
    try:
        budget = int(brief["maxRuntimeBytes"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid maxRuntimeBytes in {brief_path}") from exc
    if budget <= 0:
        raise ValueError(f"maxRuntimeBytes must be positive in {brief_path}")
    return budget


def manifest_asset_path(asset: dict[str, Any]) -> str:
    """Read the compact manifest path while keeping legacy manifests readable."""
    raw_path = asset.get("path")
    if raw_path:
        return str(raw_path)
    return str((asset.get("output") or {}).get("path") or "")


def manifest_alignment(manifest: dict[str, Any]) -> dict[str, Any]:
    """Read the compact generation alignment, with a legacy fallback."""
    generation = manifest.get("generation") or {}
    return generation.get("alignment") or (manifest.get("providers") or {}).get("alignment") or {}


def referenced_scene_asset_ids(scenes_source: str) -> set[str]:
    """Collect literal and simple selector-based art IDs used by scene helpers."""
    ids = set(re.findall(r"\b(?:sceneCard|pageAssetCard|localSceneCard)\(\s*d,\s*['\"]([^'\"]+)", scenes_source))
    ids.update(re.findall(r"\baddPageHome\(\s*d,\s*['\"][^'\"]+['\"]\s*,\s*['\"]([^'\"]+)", scenes_source))
    for expression in re.findall(r"\bassetId\s*=\s*([^;\n]+)", scenes_source):
        ids.update(re.findall(r"['\"]([A-Za-z0-9_-]+)['\"]", expression))
    return ids


def runtime_dependency_closure(
    book_dir: Path,
    app_root: Path,
    manifest: dict[str, Any],
    story: dict[str, Any],
    art_manifest: dict[str, Any],
    words: dict[str, Any],
    max_runtime_bytes: int,
) -> dict[str, Any]:
    """Measure the de-duplicated files the book can ship or load at runtime.

    Source masters, generation inputs, word-card source sheets and verification
    sheets are deliberately excluded from this release budget, but never
    removed by the audit. The
    closure is assembled from runtime metadata plus every manifest output so a
    single-language or summary-only size check cannot pass by omission.
    """
    book_dir = book_dir.resolve()
    app_root = app_root.resolve()
    repo_root = app_root.parent
    files: dict[Path, dict[str, Any]] = {}

    def add(path: Path, role: str) -> None:
        try:
            resolved = path.resolve()
        except OSError:
            return
        if not resolved.is_file():
            return
        record = files.setdefault(resolved, {"bytes": resolved.stat().st_size, "roles": []})
        if role not in record["roles"]:
            record["roles"].append(role)

    for relative in ("story.json", "scenes.js", "art/manifest.json", "words/manifest.json"):
        add(book_dir / relative, "book-runtime")
    for language_path in sorted((book_dir / "lang").glob("*.json")):
        add(language_path, "localized-text")
    audio_roots = [
        (book_dir / "voice", "narration-audio"),
        (book_dir / "quiz", "quiz-audio"),
    ]
    language_root = book_dir / "lang"
    if language_root.is_dir():
        for language_dir in sorted(
            (path for path in language_root.iterdir() if path.is_dir()),
            key=lambda path: str(path).lower(),
        ):
            audio_roots.extend(
                (
                    (language_dir / "voice", "localized-narration-audio"),
                    (language_dir / "quiz", "localized-quiz-audio"),
                )
            )
    for audio_root, role in audio_roots:
        if not audio_root.is_dir():
            continue
        for path in sorted(audio_root.rglob("*"), key=lambda item: str(item).lower()):
            if path.is_file():
                add(path, role)
    for key in ("cover", "logo", "portrait"):
        raw_path = story.get(key) if isinstance(story, dict) else None
        if raw_path:
            add(book_dir / str(raw_path), f"story:{key}")
    for raw_path in ((story.get("audio") or {}).values() if isinstance(story, dict) and isinstance(story.get("audio"), dict) else []):
        if not isinstance(raw_path, str) or not raw_path:
            continue
        path = Path(raw_path.replace("\\", "/"))
        add(app_root / path.relative_to("public") if str(path).replace("\\", "/").startswith("public/") else book_dir / path, "story:audio")

    for item in (manifest.get("assets") or []) if isinstance(manifest, dict) else []:
        if not isinstance(item, dict):
            continue
        if item.get("type") == "word-card-source":
            continue
        raw_output = manifest_asset_path(item)
        if raw_output:
            output_path = resolve_output(book_dir, app_root, str(raw_output))
            try:
                output_path.resolve().relative_to(book_dir / "source")
                continue
            except ValueError:
                pass
            try:
                output_path.resolve().relative_to(book_dir / "words" / "sheets")
                continue
            except ValueError:
                pass
            add(output_path, f"manifest:{item.get('id', 'unknown')}")

    for item in (art_manifest.get("cards") or []) if isinstance(art_manifest, dict) else []:
        if isinstance(item, dict) and item.get("file"):
            add(book_dir / "art" / str(item["file"]), f"art:{item.get('id', 'unknown')}")

    if isinstance(words, dict):
        folder = Path(str(words.get("folder", "words/cards")))
        file_format = str(words.get("format", "jpg")).lstrip(".")
        for card in words.get("cards") or []:
            raw_card = card if isinstance(card, str) else ((card or {}).get("file") or (card or {}).get("path"))
            if not raw_card:
                continue
            card_path = Path(str(raw_card).replace("\\", "/"))
            if not card_path.suffix:
                card_path = Path(f"{card_path}.{file_format}")
            if card_path.is_absolute():
                add(card_path, "word-card")
            elif str(card_path).replace("\\", "/").startswith("words/"):
                add(book_dir / card_path, "word-card")
            else:
                add(book_dir / folder / card_path, "word-card")

    public_root = app_root / "public"
    # The book-specific public convention currently consists of its bookmark
    # and hover-wall pair. Include any future same-slug public derivative too.
    for path in public_root.rglob("*") if public_root.is_dir() else []:
        if path.is_file() and book_dir.name.lower() in path.name.lower():
            add(path, "book-specific-public")
    add(public_root / "bookmarks" / f"{book_dir.name}.png", "book-specific-public")
    for suffix in (".jpg", "-normal.jpg"):
        add(public_root / "textures" / "walls" / f"{book_dir.name}{suffix}", "book-specific-public")

    def display_path(path: Path) -> str:
        try:
            return str(path.relative_to(repo_root)).replace("\\", "/")
        except ValueError:
            return str(path).replace("\\", "/")

    entries = [
        {"path": display_path(path), "bytes": record["bytes"], "roles": sorted(record["roles"])}
        for path, record in sorted(files.items(), key=lambda item: str(item[0]).lower())
    ]
    total = sum(int(item["bytes"]) for item in entries)
    return {
        "bytes": total,
        "maxBytes": max_runtime_bytes,
        "withinBudget": total <= max_runtime_bytes,
        "fileCount": len(entries),
        "files": entries,
        "excludedSourceRoots": ["source/", "source/generation/", "source/verification/", "words/sheets/"],
    }


def merged_quiz(base: dict, translation: dict) -> list[dict]:
    """Mirror the reader: translated labels inherit base answers and images."""
    have_translation = len(translation.get('pages') or []) == len(base.get('pages') or [])
    translated = ((translation.get('quiz') or {}).get('questions') or []) if have_translation else []
    result = []
    for index, question in enumerate((base.get('quiz') or {}).get('questions') or []):
        tr = translated[index] if index < len(translated) else {}
        tr = tr if isinstance(tr, dict) else {}
        merged = {**question}
        for field in ('q', 'right', 'wrong'):
            merged[field] = tr.get(field) or question.get(field)
        options = []
        labels = tr.get('options') or []
        for i, option in enumerate(question.get('options') or []):
            item = dict(option) if isinstance(option, dict) else {'word': option}
            label = labels[i] if isinstance(labels, list) and i < len(labels) else None
            if isinstance(label, dict):
                if label.get('image'):
                    item['image'] = label['image']
                label = next((label.get(key) for key in ('label', 'word', 'text') if label.get(key) is not None), None)
            item['label'] = label or item.get('label') or item.get('word')
            options.append(item)
        merged['options'] = options
        result.append(merged)
    return result


def check_runtime_parser(app_root: Path) -> bool:
    """Execute the real tokenizer; comments/function spellings are not evidence."""
    code = r'''
import {pathToFileURL} from 'node:url';
const {tokenize} = await import(pathToFileURL(process.argv[1]).href);
const tokens = tokenize('{云阶:path/build}。{月弯:moonwan/hold}');
const old = tokenize('{Otto} {window} {sky:window}');
if (tokens.length !== 2 || tokens[0].text !== '云阶。' || tokens[0].link !== 'path' || tokens[1].action !== 'hold' || old.length !== 3 || old[2].link !== 'window') process.exit(1);
'''
    try:
        checked = subprocess.run(['node', '--input-type=module', '-e', code,
                                  str(app_root / 'src/reading.js')], capture_output=True, timeout=20)
        return checked.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def timing_issue(rows, duration):
    if not duration or not isinstance(rows, list) or not rows:
        return '音频或时间轴缺失'
    previous_start = 0.0
    previous_end = 0.0
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            return f'token {index}: 时间项不是对象'
        start, end = row.get('start'), row.get('end')
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (start, end)):
            return f'token {index}: 时间值无效'
        # Whisper word spans may overlap slightly.  Reject backward starts or
        # shrinking ends, while still allowing a valid overlapping highlight.
        if not (previous_start <= start <= end <= duration + 0.1 and previous_end <= end):
            return f'token {index}: previousStart={previous_start}, previousEnd={previous_end}, start={start}, end={end}, duration={duration}'
        previous_start = start
        previous_end = end
    return None


def audit(args: argparse.Namespace) -> dict[str, Any]:
    book_dir = Path(args.book_dir).resolve()
    app_root = Path(args.app_root).resolve() if args.app_root else book_dir.parents[1]
    findings: list[dict[str, Any]] = []
    spec_path = book_dir / "source" / "book-spec.yaml"
    manifest_path = book_dir / "source" / "asset-manifest.yaml"
    spec = load_data(spec_path) if spec_path.is_file() else {}
    manifest = load_data(manifest_path) if manifest_path.is_file() else {}
    story = load_data(book_dir / "story.json") if (book_dir / "story.json").is_file() else {}
    scenes_path = book_dir / "scenes.js"
    scenes_source = scenes_path.read_text(encoding="utf-8") if scenes_path.is_file() else ""
    book_id = str((spec.get("book") or {}).get("id") or story.get("id") or book_dir.name)
    pages = spec.get("pages") or []
    appearance = spec.get("bookAppearance") or {}
    style = appearance.get("assetStyle") or {}

    if not spec_path.is_file():
        add_finding(findings, "design", "source/book-spec.yaml", "blocker", "book-spec 不存在", "先生成并冻结唯一设计事实源", ["story-continuity"])
    if not manifest_path.is_file():
        add_finding(findings, "assets", "source/asset-manifest.yaml", "blocker", "asset-manifest 不存在", "生成带验证证据的权威素材清单", ["asset-completeness"])

    if not style:
        add_finding(findings, "design", "bookAppearance.assetStyle", "major", "未声明系列视觉基线、封面/背景比例和 Pin visual system", "补齐并冻结 bookAppearance.assetStyle", ["book-shell-and-wall", "asset-style-and-plot-fit"])

    if not check_runtime_parser(app_root):
        add_finding(findings, "build", "app/src/reading.js:semantic-marker-parser", "blocker", "阅读卡没有使用可处理相邻语义标记的全局解析器", "用统一解析器先剥离所有 {label:object/action} 控制标记，再渲染可见文字；覆盖 }。{ 的相邻场景", ["story-continuity", "voice-language-pace-and-leakage"])

    raster_scene_assets = story.get("sceneAssets") or []
    words_manifest_path = book_dir / "words" / "manifest.json"
    words_manifest = load_data(words_manifest_path) if words_manifest_path.is_file() else {}
    words_folder = str(words_manifest.get("folder", "words/cards"))
    words_format = str(words_manifest.get("format", "jpg"))
    art_manifest = load_data(book_dir / "art" / "manifest.json") if (book_dir / "art" / "manifest.json").is_file() else {}
    art_files = {str(item.get("id")): str(item.get("file")) for item in (art_manifest.get("cards") or []) if isinstance(item, dict)}
    for asset_id in raster_scene_assets:
        asset_path = book_dir / words_folder / f"{asset_id}.{words_format}"
        if not asset_path.is_file() and asset_id in art_files:
            asset_path = book_dir / "art" / art_files[asset_id]
        if not asset_path.is_file():
            add_finding(findings, "assets", f"sceneAssets:{asset_id}", "blocker", "语义场景素材未落到真实栅格文件", "补齐 PNG/JPG/WebP 素材并在 sceneAssets 中登记", ["asset-completeness", "raster-asset-boundary"])
    forbidden_vector_patterns = [
        r"\.svg\b",
        r"P\.makeHouse\s*\(",
        r"P\.makeCloud\s*\(",
        r"P\.box\s*\(",
        r"P\.capsule\s*\(",
        r"new THREE\.(SphereGeometry|ConeGeometry|TorusGeometry|CircleGeometry)\b",
    ]
    vector_hits = [pattern for pattern in forbidden_vector_patterns if re.search(pattern, scenes_source, re.IGNORECASE)]
    if vector_hits:
        add_finding(findings, "build", "scenes.js:raster-asset-boundary", "blocker", f"可见场景代码仍含自绘语义素材/矢量 primitive：{', '.join(vector_hits)}", "把语义对象改为 sceneAssets 或 art/manifest 栅格素材；Three.js 只保留光照、阴影、粒子、路径和碰撞层", ["raster-asset-boundary", "scene-richness-and-asset-coverage"])
    if any(str(item.get("file", "")).lower().endswith(".svg") for item in (art_manifest.get("cards") or [])):
        add_finding(findings, "assets", "art/manifest.json", "blocker", "art manifest 仍声明 SVG 素材", "替换为真实 PNG/JPG/WebP 资产并重新校验", ["raster-asset-boundary"])

    for language in ("en", "zh", "ja", "fr", "es"):
        translation_path = book_dir / "story.json" if language == "en" else book_dir / "lang" / f"{language}.json"
        if not translation_path.is_file():
            add_finding(findings, 'build', str(translation_path), 'blocker', '支持的语言文件缺失', '补齐目标语言后复验', ['localization'])
            continue
        translation_data = load_data(translation_path)
        if len(translation_data.get('pages') or []) != len(story.get('pages') or []):
            add_finding(findings, 'build', str(translation_path), 'blocker', '翻译页数与底稿不一致，运行时会回退英文', '补齐同序页面再检查实际显示语言', ['localization'])
        for page_index, page in enumerate(translation_data.get("pages") or [], start=1):
            if not isinstance(page, dict):
                continue
            issues = marker_issues(str(page.get("text", "")))
            if issues:
                add_finding(findings, "build", f"{translation_path.name}:pages[{page_index}].text", "blocker", f"存在无法解析的语义标记：{', '.join(issues)}", "修正为完整的 {可见词:精确objectId/action}，并用运行时解析器验证相邻标记和标点不会泄漏", ["story-continuity", "voice-language-pace-and-leakage"])
        end = translation_data.get("end") or {}
        end_issues = marker_issues(f"{end.get('heading', '')} {end.get('text', '')} {end.get('prompt', '')}")
        if end_issues:
            add_finding(findings, "build", f"{translation_path.name}:end", "blocker", f"结尾文本存在无法解析的语义标记：{', '.join(end_issues)}", "修正结尾标记并重新生成阅读文本、旁白和时间轴", ["voice-language-pace-and-leakage"])
        if str(end.get("heading", "")).strip() == "完":
            add_finding(findings, "design", f"{translation_path.name}:end.heading", "major", "最后一页使用单独的‘完’作为标题", "改为有意义且符合当前语言的收束标题或句子，并重新生成受影响语音", ["story-continuity", "book-shell-and-wall"])
        if "[object Object]" in json.dumps(translation_data, ensure_ascii=False):
            add_finding(findings, "build", f"{translation_path.name}", "blocker", "语言资源包含 [object Object]，说明对象被直接插入可见文案", "将标题、Quiz、标签和反馈规范化为字符串字段后重新构建并浏览器复验", ["story-continuity", "quiz-flow", "voice-language-pace-and-leakage"])
        title = translation_data.get("title")
        if not isinstance(title, str) or not title.strip():
            add_finding(findings, "build", f"{translation_path.name}:title", "blocker", "书名缺失或不是可渲染字符串", "传入当前语言的本地化字符串，不要直接渲染对象或图片对象", ["book-shell-and-wall"])

        quiz_questions = merged_quiz(story, translation_data)
        for question_index, question in enumerate(quiz_questions, start=1):
            location = f"{translation_path.name}:quiz.questions[{question_index}]"
            if not isinstance(question, dict) or not isinstance(question.get("q"), str):
                add_finding(findings, "build", f"{location}.q", "blocker", "Quiz 题目不是字符串", "规范化题目文本后重新构建 Quiz 和 q 音频", ["quiz-flow"])
                continue
            options = question.get("options") or []
            if not isinstance(options, list) or not options or any(not isinstance(option, dict) or not isinstance(option.get("label", option.get("word")), str) for option in options):
                add_finding(findings, "build", f"{location}.options", "blocker", "Quiz 选项不是可渲染的字符串数组", "规范化 options 的 label/word 字段并重新构建", ["quiz-flow"])
            answer = question.get("answer")
            if not isinstance(answer, int) or answer < 0 or answer >= len(options):
                add_finding(findings, "design", f"{location}.answer", "major", "Quiz 正确答案索引无效", "将答案绑定到当前题目的有效选项并重新生成 q/r/w 音频", ["quiz-flow"])
            for field in ("right", "wrong"):
                if not isinstance(question.get(field), str):
                    add_finding(findings, "build", f"{location}.{field}", "blocker", f"Quiz {field} 反馈不是字符串", "规范化反馈字段并重新构建", ["quiz-flow"])

    characters = spec.get("characters") or []
    character_by_id = {str(item.get("id")): item for item in characters if isinstance(item, dict) and item.get("id")}
    for character in characters:
        if not isinstance(character, dict):
            continue
        character_id = str(character.get("id", "unknown"))
        relation = character.get("relation") or {}
        relation_type = str(relation.get("type", "")).lower() if isinstance(relation, dict) else str(relation).lower()
        if not character.get("species"):
            add_finding(findings, "design", f"characters[{character_id}].species", "blocker", "剧情角色没有物种", "补充可识别且与亲属逻辑一致的物种", ["story-continuity", "asset-style-and-plot-fit"])
        if not character.get("displayName") and not character.get("name") and relation_type not in KINSHIP_TYPES:
            add_finding(findings, "design", f"characters[{character_id}].displayName", "major", "非亲属剧情角色没有名字", "给角色补充短、易读、可在正文中使用的名字", ["story-continuity"])
        groups = character.get("visualGroups") or character.get("assetGroups") or []
        if pages and not groups:
            add_finding(findings, "design", f"characters[{character_id}].visualGroups", "major", "角色没有可引用的剧情视觉组", "按实际剧情状态定义视觉组并写明页码、姿态、道具和剧情用途", ["asset-style-and-plot-fit"])

    for character in characters:
        relation = character.get("relation") if isinstance(character, dict) else None
        if not isinstance(relation, dict) or not relation.get("of"):
            continue
        relation_type = str(relation.get("type", "")).lower()
        child = character_by_id.get(str(relation["of"]))
        if child and relation_type in {"mother", "father", "parent", "child", "sibling"}:
            if character.get("species") and child.get("species") and character["species"] != child["species"]:
                add_finding(findings, "design", f"characters[{character.get('id')}].relation", "blocker", "直系/血缘亲属物种不一致且未声明特殊设定", "统一亲属物种，或在 book-spec 明确收养/幻想变形等例外", ["story-continuity"])

    required_continuity = {"startsFrom", "immediateGoal", "observableChange", "leadsTo"}
    story_design = spec.get('story') or {}
    beat_plan = story_design.get('beatPlan') or {}
    beats = beat_plan.get('beats') or []
    turning_points = beat_plan.get('turningPoints') or []
    if len(beats) < 5 or len(turning_points) < 2:
        add_finding(findings, 'design', 'story.beatPlan', 'blocker',
                    '故事缺少足够的节拍与转折证据，无法证明内容有线索、行动、阻碍和结果变化',
                    '补充至少五个可复述 beat 和两个 turningPoints，并让页面 continuity/textBeatMap 逐项承接',
                    ['story-beat-quality', 'story-continuity'])
    scene_asset_ids = referenced_scene_asset_ids(scenes_source)
    declared_scene_ids = {str(asset_id) for asset_id in raster_scene_assets}
    available_scene_ids = set(art_files) | declared_scene_ids
    for asset_id in sorted(scene_asset_ids - available_scene_ids):
        add_finding(
            findings,
            "assets",
            f"scenes.js:sceneAsset:{asset_id}",
            "blocker",
            f"场景代码引用的资源 ID {asset_id!r} 未在 art/manifest.json 或 story.sceneAssets 中登记",
            "为该 ID 提供真实 PNG/JPG/WebP 文件，并在 art/manifest.json 或 story.sceneAssets 中登记同一 ID",
            ["asset-completeness", "raster-asset-boundary"],
        )
    for asset_id in sorted(scene_asset_ids & set(art_files)):
        asset_path = book_dir / "art" / art_files[asset_id]
        if not asset_path.is_file():
            add_finding(
                findings,
                "assets",
                f"art/manifest.json:{asset_id}",
                "blocker",
                f"场景资源 ID {asset_id!r} 已登记但文件不存在",
                "补齐 manifest 指向的真实 PNG/JPG/WebP 文件，或删除错误的运行时引用",
                ["asset-completeness", "raster-asset-boundary"],
            )
    for page in pages:
        if not isinstance(page, dict):
            continue
        number = page.get("number", "?")
        continuity = page.get("continuity") or {}
        missing = sorted(required_continuity - set(continuity))
        if missing:
            add_finding(findings, "design", f"pages[{number}].continuity", "major", f"缺少 {', '.join(missing)}", "补齐上一页承接、本页目标、可观察变化和下一页动机", ["story-continuity"])
        scene = page.get("scene") or {}
        visual = page.get('visual') or {}
        text_map = visual.get('textBeatMap') or []
        if not visual.get('primaryFocus') or not text_map:
            add_finding(findings, 'design', f'pages[{number}].visual', 'blocker',
                        '页面没有主焦点或文字—焦点—动效映射',
                        '补充 primaryFocus 和每个主要叙事节拍的 textBeatMap，写明 cue、focus、before、after 和 visualChange',
                        ['text-focus-motion-coherence'])
        for map_index, beat in enumerate(text_map, start=1):
            if not isinstance(beat, dict) or not all(beat.get(key) for key in ('cue', 'focus', 'visualChange', 'before', 'after')):
                add_finding(findings, 'design', f'pages[{number}].visual.textBeatMap[{map_index}]', 'blocker',
                            '文字节拍映射缺少 cue/focus/visualChange/before/after',
                            '补齐文字读到时的焦点、动作和前后状态', ['text-focus-motion-coherence'])
                continue
        effects = visual.get('environmentEffects') or []
        if not effects:
            add_finding(findings, 'design', f'pages[{number}].visual.environmentEffects', 'blocker',
                        '页面没有光照/阴影/材质/环境/深度/镜头等环境效果计划',
                        '至少声明一个服务当前 beat 的环境效果，并记录 before/peak/after/visualChange', ['text-focus-motion-coherence', 'scene-richness-and-asset-coverage'])
        allowed_channels = {'lighting', 'shadow', 'tint', 'material', 'particle', 'atmosphere', 'depth', 'camera', 'path'}
        for effect_index, effect in enumerate(effects, start=1):
            if not isinstance(effect, dict) or not all(effect.get(key) for key in ('cue', 'channel', 'before', 'peak', 'after', 'visualChange')):
                add_finding(findings, 'design', f'pages[{number}].visual.environmentEffects[{effect_index}]', 'blocker',
                            '环境效果缺少 cue/channel/before/peak/after/visualChange',
                            '补齐环境变化的前态、峰值、后态和屏幕可见结果', ['text-focus-motion-coherence'])
                continue
            if effect.get('channel') not in allowed_channels:
                add_finding(findings, 'design', f'pages[{number}].visual.environmentEffects[{effect_index}].channel', 'major',
                            f'未识别的环境效果通道 {effect.get("channel")!r}',
                            '改用 lighting/shadow/tint/material/particle/atmosphere/depth/camera/path', ['text-focus-motion-coherence'])
        richness = scene.get('richnessPlan') or {}
        if not richness.get('backgroundDetail') or not richness.get('focalObject') or not richness.get('depthLayers') or not richness.get('supportingObjects'):
            add_finding(findings, 'design', f'pages[{number}].scene.richnessPlan', 'blocker',
                        '页面没有闭合的场景丰富度角色覆盖计划',
                        '补充背景细节、主焦点、剧情支撑对象和深度层；若极简必须记录剧情理由', ['scene-richness-and-asset-coverage'])
        hero_present = scene.get('heroPresence', page.get('heroPresence', True))
        if hero_present and not scene.get("characterVisualFit"):
            add_finding(findings, "design", f"pages[{number}].scene.characterVisualFit", "major", "出场角色没有绑定视觉组/姿态/道具", "按页面剧情补齐 characterVisualFit", ["asset-style-and-plot-fit", "hero-aliveness"])
        constraints = scene.get("backgroundConstraints") or {}
        if scene and not constraints:
            add_finding(findings, "design", f"pages[{number}].scene.backgroundConstraints", "major", "页面未声明背景比例、安全区和烘焙对象边界", "补齐 backgroundConstraints 并确认交互前景独立分层", ["asset-style-and-plot-fit"])
        intent = page.get("heroIntent") or page.get("heroBehavior") or {}
        sequence = intent.get("storyBeats") or intent.get("storySequence") or []
        if hero_present and not sequence and not page.get('semanticActions'):
            add_finding(findings, "design", f"pages[{number}].heroIntent.storyBeats", "major", "主角出场页没有剧情节拍意图", "为主角安排至少一个与本页 beat 对应的可见动作，并写清 visualChange", ["hero-aliveness"])
        for step_index, step in enumerate(sequence, start=1):
            if not isinstance(step, dict):
                continue
            location = f"pages[{number}].heroIntent.storyBeats[{step_index}]"
            if not step.get("visualChange"):
                add_finding(findings, "design", f"{location}.visualChange", "major", "序列步骤没有写可观察的画面变化", "写清角色或环境将如何移动、变姿态、显隐或改变状态", ["hero-aliveness"])

    for character in characters:
        budget = character.get("assetBudget") or {}
        if any(key in budget for key in ("maxVisualGroups", "maxCoreImages")):
            add_finding(findings, "design", f"characters[{character.get('id', 'unknown')}].assetBudget", "major", "角色仍带有固定视觉组/核心图上限", "移除硬上限，改为按剧情状态记录 startingCoreImages 与 expansionRationale", ["asset-style-and-plot-fit"])
        for group in character.get("visualGroups") or []:
            if not isinstance(group, dict) or not group.get("assetIds"):
                add_finding(findings, "design", f"characters[{character.get('id', 'unknown')}].visualGroups", "major", "视觉组缺少可执行 assetIds", "按剧情状态绑定实际角色素材；能由 Three.js 表达的状态不额外生成图", ["asset-style-and-plot-fit"])

    shared_scenes_path = app_root / "src" / "scenes.js"
    shared_scenes_source = shared_scenes_path.read_text(encoding="utf-8") if shared_scenes_path.is_file() else ""
    runtime_scenes_source = f"{scenes_source}\n{shared_scenes_source}"
    needs_narration_end = "after-narration" in scenes_source or "onNarrationEnd" in scenes_source
    if needs_narration_end and scenes_path.is_file() and "onNarrationEnd" not in runtime_scenes_source:
        add_finding(findings, "build", "scenes.js:onNarrationEnd", "major", "页面序列没有绑定真实旁白结束事件", "用 Diorama.onNarrationEnd 接入 Narrator 完成事件，不能只用固定延时", ["hero-aliveness", "voice-language-pace-and-leakage"])
    main_source_path = app_root / "src" / "main.js"
    main_source = main_source_path.read_text(encoding="utf-8") if main_source_path.is_file() else ""
    if needs_narration_end and "notifyNarrationEnd" not in main_source:
        add_finding(findings, "build", "app/src/main.js:notifyNarrationEnd", "major", "Narrator 完成事件没有通知场景调度器", "在真实旁白 onEnd 且 complete 时通知当前 Diorama", ["hero-aliveness", "voice-language-pace-and-leakage"])

    # Book shell: these are required even when the asset manifest forgot to list them.
    shell = [book_dir / str(story.get("cover") or "art/cover.webp"), book_dir / "art" / "cover-shelf.webp", book_dir / str(story.get("logo") or "art/logo.webp"), book_dir / "art" / "logo-strip.webp"]
    shell.append(app_root / 'public/bookmarks' / f'{book_id}.png')
    for path in shell:
        if not path.is_file():
            add_finding(findings, "assets", str(path), "blocker", "系列外壳或进度书签必需素材缺失", "补齐封面、标题和独立布带进度书签", ["book-shell-and-wall", "asset-completeness"])
    wall_dir = app_root / "public" / "textures" / "walls"
    for suffix in (".jpg", "-normal.jpg"):
        path = wall_dir / f"{book_id}{suffix}"
        if not path.is_file():
            add_finding(findings, "assets", str(path), "blocker", "本书专属 Hover 墙面资源缺失", "生成低对比无文字墙面并确定性派生 normal", ["book-shell-and-wall"])

    expected_cover = float(style.get("coverAspectRatio", 0.75) or 0.75)
    cover_path = book_dir / str(story.get("cover") or "art/cover.webp")
    cover_info = image_info(cover_path)
    if cover_info:
        actual = cover_info[0] / cover_info[1]
        if abs(actual - expected_cover) / expected_cover > 0.08:
            add_finding(findings, "assets", str(cover_path), "major", f"封面宽高比 {actual:.3f}，目标 {expected_cover:.3f}", "按系列约 3:4 竖构图重新派生封面", ["book-shell-and-wall"])
    elif cover_path.is_file():
        add_finding(findings, "verify", str(cover_path), "major", "封面无法解析或当前环境缺少图像检查能力", "修复图片或安装可用的图像解析依赖后复验", ["book-shell-and-wall"])

    art_manifest_path = book_dir / "art" / "manifest.json"
    art_manifest = load_data(art_manifest_path) if art_manifest_path.is_file() else {}
    background_items = [item for item in (art_manifest.get("cards") or []) if isinstance(item, dict) and item.get("cutout") is False and str(item.get("file", "")).lower() not in {"cover.jpg", "cover.jpeg"}]
    expected_background = float(style.get("backgroundAspectRatio", 1.34) or 1.34)
    for item in background_items:
        path = book_dir / "art" / str(item.get("file"))
        info = image_info(path)
        if not info:
            add_finding(findings, 'assets', str(path), 'major', '背景缺失或无法解码', '修复背景并重新解码验证', ['asset-completeness'])
            continue
        actual = info[0] / info[1]
        if abs(actual - expected_background) / expected_background > 0.08:
            add_finding(findings, "assets", str(path.relative_to(book_dir)), "major", f"背景宽高比 {actual:.3f}，目标 {expected_background:.3f}", "按系列约 4:3 横构图重做或统一裁切背景卡", ["asset-style-and-plot-fit"])

    word_manifest_path = book_dir / "words" / "manifest.json"
    words = load_data(word_manifest_path) if word_manifest_path.is_file() else {}
    cards = words.get("cards") if isinstance(words, dict) else None
    if not cards:
        add_finding(findings, "assets", "words/manifest.json", "major", "词卡入口存在但 cards 为空", "生成正文/Quiz/学习目标对应的核心词卡和源 sheet", ["core-word-cards"])
    else:
        card_files = list((book_dir / "words" / "cards").glob("*"))
        if not card_files:
            add_finding(findings, "assets", "words/cards", "major", "词卡 manifest 存在但卡片文件缺失", "补齐卡片文件；源 sheet 通过外部 Artifact provenance 追溯", ["core-word-cards"])
        for card in cards:
            if isinstance(card, str):
                path = book_dir / words.get('folder', 'words/cards') / f"{card}.{words.get('format', 'jpg')}"
                if not image_info(path):
                    add_finding(findings, 'assets', str(path), 'major', '声明的词卡缺失或无法解码', '补齐该词卡', ['core-word-cards'])

    max_runtime_bytes = effective_runtime_budget(book_dir)
    dependency_closure = runtime_dependency_closure(book_dir, app_root, manifest, story, art_manifest, words, max_runtime_bytes)
    if not dependency_closure["withinBudget"]:
        add_finding(
            findings,
            "assets",
            "runtime-dependency-closure",
            "blocker",
            f"去重后的运行时依赖闭包为 {dependency_closure['bytes']} bytes，必须小于等于 {dependency_closure['maxBytes']} bytes",
            "压缩或局部替换运行时派生物，覆盖全部语言、语音/Quiz、页面运行时和书籍专属 public；在工作区或外部 Artifact 保留 source 母版与验证证据并明确排除",
            ["asset-completeness", "book-shell-and-wall", "voice-language-pace-and-leakage"],
        )

    pins = ((spec.get("collectibles") or {}).get("pins") or []) if isinstance(spec, dict) else []
    for pin in pins:
        if not isinstance(pin, dict):
            continue
        pin_id = str(pin.get("id"))
        story_pin = next((item for item in (story.get("pins") or []) if isinstance(item, dict) and str(item.get("id")) == pin_id), {})
        main = book_dir / "pins" / str(story_pin.get("asset") or f"{pin_id}.png")
        strip = book_dir / "pins" / f"{pin_id}-strip.webp"
        if not main.is_file() or not strip.is_file():
            add_finding(findings, "assets", f"pins/{pin_id}(.png/-strip.webp)", "major", "Pin 主图或 strip 缺失", "生成统一徽章风格的主图和 strip 派生", ["pin-flow", "asset-style-and-plot-fit"])
        character_art = book_dir / "art" / f"{pin_id}.webp"
        if main.is_file() and character_art.is_file() and sha256(main) == sha256(character_art):
            add_finding(findings, "assets", str(main.relative_to(book_dir)), "major", "Pin 主图与角色原图哈希相同，属于 raw cutout 直接复用", "重新生成纸艺/珐琅徽章式 Pin，不直接缩小角色原图", ["pin-flow", "asset-style-and-plot-fit"])

    assets = manifest.get("assets") or [] if isinstance(manifest, dict) else []
    if isinstance(manifest, dict):
        summary = manifest.get("summary") or {}
        if summary.get("failed", 0):
            add_finding(findings, "assets", "source/asset-manifest.yaml:summary", "blocker", f"manifest 仍有 {summary['failed']} 个 failed 资产", "只修复失败资产及其派生后重新验收", ["asset-completeness"])
        for asset in assets:
            if not isinstance(asset, dict):
                continue
            asset_type = asset.get("type")
            if asset_type == "pin":
                if "visualSystem" in asset or "source" in asset:
                    if not (asset.get("visualSystem") or (asset.get("source") or {}).get("visualSystem")):
                        add_finding(findings, "assets", f"manifest:{asset.get('id')}", "major", "Pin 条目没有 visualSystem 证据", "记录基准 Pin、主图/strip 派生关系和剧情用途", ["asset-style-and-plot-fit"])
                    if not (asset.get("plotUse") or (asset.get("source") or {}).get("plotUse")):
                        add_finding(findings, "assets", f"manifest:{asset.get('id')}", "major", "Pin 条目没有 plotUse 证据", "记录获取页、角色视觉组、姿态和道具", ["asset-style-and-plot-fit"])
            raw_output = manifest_asset_path(asset)
            if raw_output:
                output_path = resolve_output(book_dir, app_root, str(raw_output))
                if not output_path.is_file() and asset_type not in {"wall", "wall-normal"}:
                    add_finding(findings, "assets", str(raw_output), "major", "manifest 输出路径不存在", "修正路径或补齐真实输出文件", ["asset-completeness"])

    alignment = manifest_alignment(manifest) if isinstance(manifest, dict) else {}
    actual_alignment = str((alignment or {}).get("actual", ""))
    if "energy" in actual_alignment.lower() or "equal-duration" in actual_alignment.lower():
        add_finding(findings, "verify", "generation.alignment.actual", "major", f"当前时间轴是降级对齐：{actual_alignment}", "优先使用本地 Whisper 或可靠词级时间戳并记录证据", ["voice-language-pace-and-leakage"])
    voice_validation_path = book_dir / "source" / "voice-validation.json"
    verification_ref = str((((manifest.get("provenance") or {}).get("external") or {}).get("verification")) or "external Artifact") if isinstance(manifest, dict) else "external Artifact"
    if not voice_validation_path.is_file():
        add_finding(findings, "verify", verification_ref, "review", "当前工作树未挂载本地 ASR/人工听读核验记录，需从外部 Artifact 加载证据；不能据此声明语音已验收", "加载 external Artifact 的逐页文本一致性、提示词泄漏和听感抽查证据后再判定 READY", ["voice-language-pace-and-leakage"])
    else:
        voice_validation = load_data(voice_validation_path)
        if voice_validation.get("asrStatus") not in {'PASS', 'PASS_WITH_ASR_VARIANTS'} or voice_validation.get("storyNonExact") or voice_validation.get("promptLeakage") or voice_validation.get("missing"):
            add_finding(findings, "verify", "source/voice-validation.json", "major", f"语音核验未通过：status={voice_validation.get('asrStatus')}，错读/漏读={len(voice_validation.get('storyNonExact') or [])}，泄漏={len(voice_validation.get('promptLeakage') or [])}", "只重生成失败音频并重新做 ASR、时间轴和人耳抽查；ASR 可记录发音等价变体，但不能忽略结构性缺词", ["voice-language-pace-and-leakage"])
        if voice_validation.get("inputContract", {}).get("status") != "PASS":
            add_finding(findings, "verify", "source/voice-validation.json:inputContract", "major", "没有证明 TTS 输入来自最终显示正文且与 prompt 分离", "从最终 JSON 生成清理后的语音输入，并保留输入来源/标记剥离证据", ["voice-language-pace-and-leakage"])
    narration = spec.get("narration") or {}
    reference = narration.get("voiceReference") or {}
    if not reference.get("transcript"):
        add_finding(findings, "design", "narration.voiceReference.transcript", "major", "没有记录参考音频真实转写", "分离记录 prompt WAV 实际转写与风格指令", ["voice-language-pace-and-leakage"])

    for language in ("en", "zh", "ja"):
        rates = voice_rates(book_dir, language)
        expected_pages = len(story_texts(book_dir, language))
        if expected_pages and len(rates) != expected_pages:
            add_finding(findings, "assets", f"{language} voice", "major", f"正文页 {expected_pages} 页但可测音频 {len(rates)} 页", "补齐逐页音频并重新对齐", ["voice-language-pace-and-leakage"])
        voice_folder = book_dir / 'voice' if language == 'en' else book_dir / 'lang' / language / 'voice'
        timing_path = voice_folder / 'timings.json'
        timing_data = load_data(timing_path) if timing_path.is_file() else {}
        for number in range(1, expected_pages + 2):
            path = voice_folder / f'page-{number}.mp3'
            duration = duration_seconds(path) if path.is_file() else None
            rows = timing_data.get(f'page-{number}') if isinstance(timing_data, dict) else None
            issue = timing_issue(rows, duration)
            if issue:
                add_finding(findings, 'assets', str(path), 'major', issue, '修复本段音频与时间轴；词级同步还需浏览器验证', ['voice-language-pace-and-leakage'])
        quiz_folder = book_dir / 'quiz' if language == 'en' else book_dir / 'lang' / language / 'quiz'
        for number, _ in enumerate((story.get('quiz') or {}).get('questions', []), 1):
            for prefix in ('q', 'r', 'w'):
                path = quiz_folder / f'{prefix}{number}.mp3'
                if not path.is_file() or not duration_seconds(path):
                    add_finding(findings, 'assets', str(path), 'major', 'Quiz 音频缺失或无法解析', '补齐对应问题/反馈语音', ['quiz-flow'])

    benchmark_dirs = [Path(item).resolve() for item in (args.benchmark or [])]
    if benchmark_dirs:
        for language in ("en", "zh", "ja"):
            current = voice_rates(book_dir, language)
            benchmark_rates = [statistics.median(rates) for path in benchmark_dirs if (rates := voice_rates(path, language))]
            if current and benchmark_rates:
                baseline = statistics.median(benchmark_rates)
                # Compare each page and the median so one long page cannot hide an outlier.
                current_median = statistics.median(current)
                if abs(current_median - baseline) / baseline > 0.15:
                    add_finding(findings, "assets", f"{language} voice pace", "major", f"中位速率 {current_median:.3f}，基准 {baseline:.3f}，超出 ±15%", "显式调节 TTS speed 并重生成离群页", ["voice-language-pace-and-leakage"])
                if any(abs(rate - baseline) / baseline > 0.25 for rate in current):
                    add_finding(findings, "verify", f"{language} voice page outliers", "review", "存在单页语速离群超过基准 ±25%", "复听句内语速和情绪停顿；记录接受依据或返工决定，不能直接认定音频错误", ["voice-language-pace-and-leakage"])
            totals = [rate for path in benchmark_dirs if (rate := whole_book_rate(path, language))]
            current_total = whole_book_rate(book_dir, language)
            if current_total and totals:
                total_baseline = statistics.median(totals)
                if abs(current_total - total_baseline) / total_baseline > 0.15:
                    add_finding(findings, 'assets', f'{language} whole-book pace', 'major',
                                f'正文总字词数/总时长={current_total:.3f}, 基准={total_baseline:.3f}，超出 ±15%',
                                '检查句内语速与停顿，不用填充静音凑速率', ['voice-language-pace-and-leakage'])

    status = 'FAIL' if any(f['severity'] != 'review' for f in findings) else ('REVIEW_REQUIRED' if findings else 'PASS')
    return {"status": status, "scope": "static-contract", "releaseStatus": "NOT_EVALUATED",
            "unverified": ["visual-fidelity", "per-page-action-execution", "pronunciation-and-softness", "full-browser-flow"],
            "bookId": book_id, "findingCount": len(findings), "findings": findings,
            "dependencyClosure": dependency_closure}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book-dir", required=True, help="Path to app/books/<book-id>")
    parser.add_argument("--app-root", help="Path to app; defaults to book-dir/../../")
    parser.add_argument("--benchmark", action="append", help="Benchmark book directory; repeatable")
    parser.add_argument("--json-out", help="Optional report path")
    args = parser.parse_args()
    report = audit(args)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.json_out:
        Path(args.json_out).write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
