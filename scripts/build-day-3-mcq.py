#!/usr/bin/env python3
"""Build Day 3 MCQ review pages + study JSON from local answer HTML."""
from __future__ import annotations

import hashlib
import html as html_lib
import json
import os
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

USAGE_SOURCE = "VODI_NGAY_3_DAP_AN_CACH_DUNG_TU.html"
SYNONYM_SOURCE = "VODI_NGAY_3_DAP_AN_DONG_NGHIA.html"


class Node:
    def __init__(self, tag="", attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    def has(self, cls: str) -> bool:
        return cls in self.attrs.get("class", "").split()

    def find(self, predicate):
        if predicate(self):
            return self
        for child in self.children:
            if isinstance(child, Node):
                found = child.find(predicate)
                if found:
                    return found
        return None

    def all(self, predicate):
        found = [self] if predicate(self) else []
        for child in self.children:
            if isinstance(child, Node):
                found.extend(child.all(predicate))
        return found


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in {"meta", "link", "br", "img", "input", "hr", "source", "wbr"}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                self.stack = self.stack[:i]
                return

    def handle_data(self, text):
        self.stack[-1].children.append(text)


def text(node, reading: bool = False) -> str:
    if isinstance(node, str):
        return node
    if node.tag in {"rt", "rp"}:
        return ""
    if reading and node.tag == "ruby":
        rt = node.find(lambda n: n.tag == "rt")
        if rt:
            return "".join(text(child) for child in rt.children)
    return "".join(text(child, reading) for child in node.children)


def segments(node) -> list[dict]:
    if isinstance(node, str):
        return [{"text": node}] if node else []
    if node.tag in {"rt", "rp"}:
        return []
    if node.tag == "ruby":
        base = text(node)
        rt = node.find(lambda n: n.tag == "rt")
        reading = "".join(text(c) for c in rt.children) if rt else ""
        return [{"text": base, **({"reading": reading} if reading else {})}]
    return [seg for child in node.children for seg in segments(child)]


def release_id() -> str:
    m = re.search(r"RELEASE = '(\d+)'", (ROOT / "release.js").read_text(encoding="utf-8"))
    return m.group(1) if m else "63"


def resolve_html_dir() -> Path:
    env = os.environ.get("N3_DAY3_HTML_DIR", "").strip()
    candidates = []
    if env:
        candidates.append(Path(env).expanduser())
    candidates.append(ROOT / "study-materials" / "day-3")
    for path in candidates:
        if path.is_dir() and (path / USAGE_SOURCE).is_file() and (path / SYNONYM_SOURCE).is_file():
            return path
    raise SystemExit(
        "Missing Day 3 answer HTML dir. Set N3_DAY3_HTML_DIR to the folder that contains "
        f"{USAGE_SOURCE} and {SYNONYM_SOURCE}"
    )


def relocate_answer_ticks(inner: str) -> str:
    """Move ✓ out of choice-no so it can sit as a trailing badge (no overlap)."""

    def repl(match: re.Match[str]) -> str:
        open_li, choice_open, num, tick, body = match.groups()
        return f"{open_li}{choice_open}{num}</span>{body}{tick}"

    return re.sub(
        r'(<li\b[^>]*\bcorrect\b[^>]*>)\s*'
        r'(<span class="choice-no">)(\d+\.\s*)'
        r'(<span class="tick"[^>]*>✓</span>)</span>'
        r'(.*?)(?=</li>)',
        repl,
        inner,
        flags=re.I | re.S,
    )


def extract_main_inner(raw: str) -> str:
    m = re.search(r"<main\b[^>]*>(.*)</main>", raw, flags=re.I | re.S)
    if not m:
        raise SystemExit("Source HTML missing <main>")
    inner = m.group(1)
    # Drop original in-page nav/header leftovers if any slipped into main.
    inner = re.sub(r"<header\b.*?</header>", "", inner, flags=re.I | re.S)
    # Source ships a second jump nav without gaps between <a>; header already has pills.
    inner = re.sub(r'<nav\b[^>]*class="jump"[^>]*>.*?</nav>', "", inner, flags=re.I | re.S)
    inner = relocate_answer_ticks(inner)
    return inner.strip()


def chunk_jumps(total: int, size: int = 25) -> list[tuple[int, int]]:
    jumps = []
    start = 1
    while start <= total:
        end = min(start + size - 1, total)
        jumps.append((start, end))
        start = end + 1
    return jumps


def review_shell(
    *,
    title: str,
    subtitle: str,
    count: int,
    quick_href: str,
    id_prefix: str,
    main_inner: str,
    extra_css: str,
) -> str:
    rel = release_id()
    jumps = " ".join(
        f'<a href="#{id_prefix}{a}">{a}–{b}</a>' for a, b in chunk_jumps(count, 25)
    )
    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="theme-color" content="#0b1729">
  <script src="./theme.js?v={rel}"></script>
  <link rel="stylesheet" href="./theme.css?v={rel}">
  <link rel="icon" type="image/svg+xml" href="./icon.svg">
  <title>{html_lib.escape(title)} · Ôn tủ trước thi</title>
  <style>
* {{box-sizing:border-box}}
html{{background:var(--bg)}}
body{{font:15.5px/1.45 system-ui,sans-serif;color:var(--text);max-width:1120px;margin:0 auto;background:var(--bg);padding:0 20px calc(32px + env(safe-area-inset-bottom))}}
[lang=ja]{{font-family:"Hiragino Sans","Yu Gothic","Noto Sans CJK JP",sans-serif}}
ruby{{ruby-align:center}}
rt{{font-size:.59em;font-weight:400}}
.review-header{{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--line);padding:calc(10px + env(safe-area-inset-top)) 0 12px;margin-bottom:18px}}
.review-back{{display:inline-flex;align-items:center;min-height:44px;color:var(--accent);text-decoration:none;font-size:14px}}
.review-title-row{{display:flex;align-items:center;justify-content:space-between;gap:12px}}
.review-quick{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 16px;border-radius:999px;background:var(--accent);color:var(--bg);font-size:14px;font-weight:750;text-decoration:none;white-space:nowrap;flex-shrink:0}}
.review-header h1{{font-size:26px;line-height:1.3;margin:2px 0 8px}}
.review-header p{{color:var(--muted);font-size:13px;line-height:1.6;margin:0 0 12px}}
.review-jumps{{display:flex;gap:8px;overflow-x:auto;padding-bottom:4px;margin:0}}
.review-jumps a{{flex-shrink:0;display:inline-flex;align-items:center;justify-content:center;min-height:36px;border:1px solid var(--line);border-radius:999px;padding:5px 12px;background:var(--card);color:var(--text);text-decoration:none;font-size:13px}}
a:focus-visible{{outline:2px solid var(--accent);outline-offset:3px}}
main>h2,.period{{font-size:16px;margin:18px 0 8px;color:var(--muted)}}
article{{border:1px solid var(--line);border-radius:16px;background:var(--card);padding:14px 14px 12px;margin:0 0 12px;scroll-margin-top:calc(var(--review-header-height,220px) + 12px);break-inside:avoid}}
article:target{{border-color:var(--accent)}}
.qno,.choice-no{{color:var(--muted);font-weight:700;font-variant-numeric:tabular-nums}}
.hv{{font-weight:650;color:var(--accent)}}
.gloss,.use,.vi,.inline-note{{color:var(--muted)}}
.tick,.correction,.correction-meaning{{color:var(--green);font-weight:700}}
.correct{{background:var(--green-bg);border-radius:8px}}
.source-note{{margin:8px 0 0;font-size:.92em;line-height:1.6;color:var(--accent)}}
{extra_css}
@media screen and (min-width:900px){{
  body{{max-width:900px;padding-left:28px;padding-right:28px;font-size:18px}}
  .review-header h1{{font-size:30px}}
  article{{padding:18px 18px 14px;margin-bottom:14px}}
}}
@media print{{
  html,body{{background:white;color:black}}
  .review-header{{position:static;border:0;padding:0}}
  .review-back,.review-jumps,.review-quick{{display:none}}
  article{{background:white;border-color:#ccc}}
}}
@page{{size:A4;margin:9mm}}
  </style>
  <script src="./register-sw.js" defer></script>
  <link rel="stylesheet" href="./exam-review-header.css?v={rel}-compact-1">
  <script src="./exam-review-header.js?v={rel}-compact-1" defer></script>
</head>
<body>
  <header class="review-header">
    <a class="review-back" href="./study.html">← Tài liệu ôn tập N3</a>
    <div class="review-title-row"><h1>{html_lib.escape(title)}</h1><a class="review-quick" href="{quick_href}">Ôn nhanh →</a></div>
    <p>{subtitle}</p>
    <nav class="review-jumps" aria-label="Tới nhóm câu">{jumps}</nav>
  </header>
  <main aria-label="{html_lib.escape(title)} · {count} câu">
{main_inner}
  </main>
  <script>
  (() => {{
    const header = document.querySelector('.review-header');
    if (!header) return;
    const sync = () => document.documentElement.style.setProperty('--review-header-height', header.offsetHeight + 'px');
    sync();
    window.addEventListener('resize', sync);
  }})();
  </script>
</body>
</html>
"""


USAGE_CSS = """
h3{font-size:1.02em;margin:0 0 10px;font-weight:650;line-height:1.7}
h3 [lang=ja],h3 ruby{line-height:2}
.usage-options{list-style:none;padding:0;margin:0;display:grid;gap:8px}
.usage-options li{display:grid;grid-template-columns:1.75rem minmax(0,1fr) auto;column-gap:8px;row-gap:6px;align-items:start;padding:10px 12px;border:1px solid var(--line);border-radius:10px;overflow-wrap:anywhere}
.usage-options .choice-no{grid-column:1;padding-top:.45em;line-height:1.2}
.usage-options li>[lang=ja]{grid-column:2;line-height:2;min-width:0}
.usage-options .vi{grid-column:2;display:block;margin:0;font-size:.95em;line-height:1.55}
.usage-options .tick{grid-column:3;grid-row:1;align-self:center;margin:0;font-size:1.2em;line-height:1}
.target-vi s{text-decoration:line-through}
nav.jump{display:none !important}
@media (max-width:700px){
  article{padding:12px 10px}
  .usage-options li{grid-template-columns:1.5rem minmax(0,1fr) auto;padding:10px}
}
"""

SYNONYM_CSS = """
.synonym-stem{display:grid;grid-template-columns:34px minmax(0,1fr);gap:6px;align-items:start;margin-bottom:10px}
.stem-text{line-height:2;min-width:0;overflow-wrap:anywhere}
.stem-text>[lang=ja]{display:block}
.inline-note,.stem-text>.vi{display:block;margin-top:6px;font-weight:650;line-height:1.5}
.inline-note{color:var(--green)}
.stem-text>.vi{font-weight:500;color:var(--muted)}
.synonym-target{text-decoration:underline;text-underline-offset:.16em;font-weight:700}
.synonym-options{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.synonym-options li{display:grid;grid-template-columns:1.6rem minmax(0,1fr) auto;column-gap:8px;align-items:baseline;padding:8px 10px;border:1px solid var(--line);border-radius:10px;min-width:0;overflow-wrap:anywhere}
.synonym-options .choice-no{grid-column:1;line-height:1.2}
.synonym-options li>span:not(.choice-no):not(.tick){grid-column:2;min-width:0}
.synonym-options .tick{grid-column:3;align-self:center;margin:0;font-size:1.15em;line-height:1}
nav.jump{display:none !important}
@media (max-width:700px){
  .synonym-stem{grid-template-columns:28px minmax(0,1fr)}
  .synonym-options{grid-template-columns:minmax(0,1fr)}
}
"""


def parse_usage_items(tree: Node, review_path: str) -> list[dict]:
    articles = tree.all(lambda n: n.tag == "article" and n.attrs.get("id", "").startswith("u"))
    items = []
    for art in articles:
        qno_node = art.find(lambda n: n.has("qno"))
        no = int(re.search(r"\d+", text(qno_node) or "0").group())
        h3 = art.find(lambda n: n.tag == "h3")
        head_jp = h3.find(lambda n: n.attrs.get("lang") == "ja") if h3 else None
        gloss = h3.find(lambda n: n.has("gloss")) if h3 else None
        use = h3.find(lambda n: n.has("use")) if h3 else None
        hv_node = gloss.find(lambda n: n.has("hv")) if gloss else None
        gloss_text = re.sub(r"^·\s*", "", text(gloss) or "").strip()
        if hv_node:
            gloss_text = re.sub(
                r"^" + re.escape(text(hv_node).strip()) + r"\s*·\s*",
                "",
                gloss_text,
            ).strip()
        stem_jp = text(head_jp).strip() if head_jp else ""
        stem_ruby = segments(head_jp) if head_jp else [{"text": stem_jp}]
        use_note = re.sub(r"^→\s*", "", text(use) or "").strip()
        choices, analyses, answers, answer_details = [], [], [], []
        for li in art.all(lambda n: n.tag == "li"):
            key_m = re.search(r"(\d+)", text(li.find(lambda n: n.has("choice-no")) or ""))
            key = key_m.group(1) if key_m else str(len(choices) + 1)
            ja = li.find(lambda n: n.attrs.get("lang") == "ja")
            vi = li.find(lambda n: n.has("vi"))
            face = text(ja).strip() if ja else text(li).strip()
            vi_text = re.sub(r"^→\s*", "", text(vi) or "").strip()
            corr = vi.find(lambda n: n.has("correction")) if vi else None
            corr_mean = vi.find(lambda n: n.has("correction-meaning")) if vi else None
            correct = li.has("correct")
            reason_bits = []
            if correct:
                reason_bits.append("Được đánh dấu ✓ trong tài liệu.")
                answers.append(key)
                # Quick reveal shows the headword, not the whole example sentence.
                answer_details.append(
                    {
                        "key": key,
                        "kanji_jp": stem_jp,
                        "reading": text(head_jp, reading=True).strip() if head_jp else "",
                        "han_viet": (text(hv_node).strip() if hv_node else "") or None,
                        "meaning_vi": gloss_text or None,
                        "example_jp": face,
                        "example_vi": vi_text or None,
                    }
                )
            else:
                reason_bits.append("Không phải đáp án trong tài liệu.")
                if corr:
                    reason_bits.append("Sửa: " + re.sub(r"^→\s*", "", text(corr)).strip())
                if corr_mean:
                    reason_bits.append(re.sub(r"^·\s*", "", text(corr_mean)).strip())
            if vi_text:
                reason_bits.append(vi_text)
            choices.append({"key": key, "text_jp": face})
            analyses.append(
                {
                    "key": key,
                    "text_jp": face,
                    "meaning_vi": vi_text or None,
                    "status": "correct" if correct else "wrong",
                    "reason_vi": " ".join(reason_bits).strip(),
                }
            )
        notes = []
        if use_note:
            notes.append(use_note)
        explanation = (
            "Đáp án theo tài liệu: "
            + (" / ".join(f"{c['key']}. {c['text_jp']}" for c in choices if c["key"] in answers) or "(chưa có ✓)")
            + ".\nTừ: "
            + stem_jp
            + (("\nNghĩa: " + gloss_text) if gloss_text else "")
            + (("\nCách dùng: " + use_note) if use_note else "")
        )
        item = {
            "id": f"usage-day-3-q-{no:03d}",
            "type": "practice",
            "subtype": "usage_mcq",
            "question_number": no,
            "stem_jp": stem_jp,
            "stem_ruby": stem_ruby,
            "stem_gloss_vi": gloss_text or None,
            "target": stem_jp,
            "choices": choices,
            "answer_source": "provided_html_annotation",
            "explanation": explanation,
            "explanation_source": "provided_html",
            "choice_analyses": analyses,
            "answer_details": answer_details,
            "source_notes": notes,
            "source_anchor": f"{review_path}#u{no}",
            "needs_verify": not bool(answers),
        }
        if answers:
            item["correct_answer"] = answers[0]
            if len(answers) > 1:
                item["correct_answers"] = answers
        else:
            item["correct_answer"] = None
            item["verify_reason"] = "no_marked_answer_in_source"
        items.append(item)
    items.sort(key=lambda row: row["question_number"])
    return items


def parse_synonym_items(tree: Node, review_path: str) -> list[dict]:
    articles = tree.all(lambda n: n.tag == "article" and n.attrs.get("id", "").startswith("s"))
    items = []
    for art in articles:
        qno_node = art.find(lambda n: n.has("qno"))
        no = int(re.search(r"\d+", text(qno_node) or "0").group())
        stem_wrap = art.find(lambda n: n.has("stem-text"))
        ja = stem_wrap.find(lambda n: n.attrs.get("lang") == "ja") if stem_wrap else None
        vi = stem_wrap.find(lambda n: n.has("vi")) if stem_wrap else None
        note = stem_wrap.find(lambda n: n.has("inline-note")) if stem_wrap else None
        target = ja.find(lambda n: n.has("synonym-target")) if ja else None
        stem_jp = text(ja).strip() if ja else ""
        stem_ruby = segments(ja) if ja else [{"text": stem_jp}]
        stem_vi = text(vi).strip() if vi else ""
        target_text = text(target).strip() if target else ""
        note_text = re.sub(r"→\s*$", "", text(note) or "").strip()
        en_node = note.find(lambda n: n.attrs.get("lang") == "en") if note else None
        hv_node = note.find(lambda n: n.has("hv")) if note else None
        choices, analyses, answers, answer_details = [], [], [], []
        for li in art.all(lambda n: n.tag == "li"):
            key_m = re.search(r"(\d+)", text(li.find(lambda n: n.has("choice-no")) or ""))
            key = key_m.group(1) if key_m else str(len(choices) + 1)
            ja_opt = li.find(lambda n: n.attrs.get("lang") == "ja")
            gloss = li.find(lambda n: n.has("gloss"))
            hv = gloss.find(lambda n: n.has("hv")) if gloss else None
            face = text(ja_opt).strip() if ja_opt else ""
            gloss_raw = re.sub(r"^·\s*", "", text(gloss) or "").strip()
            meaning_vi = gloss_raw
            han_viet = text(hv).strip() if hv else ""
            if han_viet:
                meaning_vi = re.sub(
                    r"^" + re.escape(han_viet) + r"\s*·\s*",
                    "",
                    gloss_raw,
                ).strip()
            # EN sometimes sits in gloss without lang=en; keep VI only when HV stripped.
            correct = li.has("correct")
            if correct:
                answers.append(key)
                answer_details.append(
                    {
                        "key": key,
                        "kanji_jp": face,
                        "reading": text(ja_opt, reading=True).strip() if ja_opt else "",
                        "han_viet": han_viet or None,
                        "meaning_vi": meaning_vi or None,
                        "meaning_en": text(en_node).strip() if en_node else None,
                    }
                )
            choices.append({"key": key, "text_jp": face})
            analyses.append(
                {
                    "key": key,
                    "text_jp": face,
                    "meaning_vi": " · ".join(p for p in (han_viet, meaning_vi) if p) or None,
                    "status": "correct" if correct else "wrong",
                    "reason_vi": (
                        ("Được đánh dấu ✓ trong tài liệu. " if correct else "Không được đánh dấu là đáp án trong tài liệu. ")
                        + face
                        + ((" · " + gloss_raw) if gloss_raw else "")
                    ).strip(),
                }
            )
        source_notes = []
        for note_p in art.all(lambda n: n.tag == "p" and n.has("source-note")):
            source_notes.append(text(note_p).strip())
        if note_text:
            source_notes.insert(0, note_text)
        explanation = (
            "Đáp án theo tài liệu: "
            + (" / ".join(f"{c['key']}. {c['text_jp']}" for c in choices if c["key"] in answers) or "(không đánh dấu ✓)")
            + ".\nCâu: "
            + stem_jp
            + (("\nDịch: " + stem_vi) if stem_vi else "")
        )
        if source_notes:
            explanation += "\n" + "\n".join(source_notes)
        item = {
            "id": f"synonym-day-3-q-{no:03d}",
            "type": "practice",
            "subtype": "synonym_mcq",
            "question_number": no,
            "stem_jp": stem_jp,
            "stem_ruby": stem_ruby,
            "stem_gloss_vi": stem_vi or None,
            "target": target_text or None,
            "choices": choices,
            "answer_source": "provided_html_annotation",
            "explanation": explanation,
            "explanation_source": "provided_html",
            "choice_analyses": analyses,
            "answer_details": answer_details,
            "source_notes": source_notes,
            "source_anchor": f"{review_path}#s{no}",
            "needs_verify": not bool(answers),
        }
        if answers:
            item["correct_answer"] = answers[0]
            if len(answers) > 1:
                item["correct_answers"] = answers
        else:
            item["correct_answer"] = None
            item["verify_reason"] = "no_marked_answer_in_source"
        items.append(item)
    items.sort(key=lambda row: row["question_number"])
    return items


def write_json(path: Path, doc: dict) -> None:
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_one(
    *,
    source_name: str,
    review_name: str,
    json_name: str,
    document_id: str,
    title: str,
    subtitle_html: str,
    id_prefix: str,
    quick_hash: str,
    parser,
    extra_css: str,
    expected: int,
) -> tuple[int, int]:
    src_dir = resolve_html_dir()
    raw = (src_dir / source_name).read_text(encoding="utf-8")
    # Hygiene: never ship center branding even if a future source includes it.
    for brand in ("Vô Diện", "VÔ DIỆN", "Vo Dien", "Kosei"):
        if brand in raw:
            raw = raw.replace(brand, "")
    inner = extract_main_inner(raw)
    # Prefer section body without the source <h2> duplicate of page title when present.
    inner = re.sub(r"<section\b[^>]*>", "", inner, count=1, flags=re.I)
    inner = re.sub(r"</section>\s*$", "", inner, flags=re.I)
    review_path = "./" + review_name
    html_out = review_shell(
        title=title,
        subtitle=subtitle_html,
        count=expected,
        quick_href=f"./study.html#{quick_hash}",
        id_prefix=id_prefix,
        main_inner=inner,
        extra_css=extra_css,
    )
    (ROOT / review_name).write_text(html_out, encoding="utf-8")

    tree = Tree()
    tree.feed(raw)
    items = parser(tree.root, review_path)
    if len(items) != expected:
        raise SystemExit(f"{document_id}: expected {expected} items, got {len(items)}")
    missing = [n for n in range(1, expected + 1) if n not in {i["question_number"] for i in items}]
    if missing:
        raise SystemExit(f"{document_id}: missing question numbers {missing[:12]}")
    unverified = sum(1 for i in items if i.get("needs_verify"))
    doc = {
        "schema_version": "1.0",
        "document_id": document_id,
        "title": title,
        "type": "practice",
        "level": "N3",
        "source_file": source_name,
        "source_path": review_path,
        "source_content_sha256": hashlib.sha256(inner.encode()).hexdigest(),
        "content_source": "provided_html",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "producer": "scripts/build-day-3-mcq.py",
        "item_count": len(items),
        "needs_verify_count": unverified,
        "notes": [
            "Đáp án/chú giải lấy từ HTML đáp án được cung cấp; không gán official JLPT.",
            "Câu không có ✓ trong nguồn giữ correct_answer=null + needs_verify.",
            f"HTML review: {review_name}.",
        ],
        "items": items,
    }
    write_json(ROOT / "study-data" / json_name, doc)
    print(f"wrote {review_name} + study-data/{json_name} ({len(items)} q, verify {unverified})")
    return len(items), unverified


def main() -> None:
    build_one(
        source_name=USAGE_SOURCE,
        review_name="exam-usage-day-3.html",
        json_name="usage-day-3-quiz.json",
        document_id="usage-day-3-quiz",
        title="Ngày 3 - Cách dùng đúng của từ",
        subtitle_html="Ôn tủ trước thi · 140 câu chọn câu dùng đúng<br>✓ Phương án đúng · Hán Việt IN HOA · câu sai có gợi ý sửa.",
        id_prefix="u",
        quick_hash="usage-day-3-quiz",
        parser=parse_usage_items,
        extra_css=USAGE_CSS,
        expected=140,
    )
    build_one(
        source_name=SYNONYM_SOURCE,
        review_name="exam-synonym-day-3-quiz.html",
        json_name="synonym-day-3-quiz.json",
        document_id="synonym-day-3-quiz",
        title="Ngày 3 - Trắc nghiệm đồng nghĩa",
        subtitle_html="Ôn tủ trước thi · 150 câu đồng nghĩa<br>✓ Phương án đúng · Hán Việt IN HOA · EN khi có · câu 16 &amp; 104 không có ✓ trong nguồn.",
        id_prefix="s",
        quick_hash="synonym-day-3-quiz",
        parser=parse_synonym_items,
        extra_css=SYNONYM_CSS,
        expected=150,
    )


if __name__ == "__main__":
    main()
