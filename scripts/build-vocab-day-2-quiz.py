#!/usr/bin/env python3
"""Build Day 2 vocab MCQ review HTML + interactive quiz JSON from local solver data."""
from __future__ import annotations

import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_HTML_NAME = "vocab-day-2-quiz-source.html"
EXPECTED_COUNT = 240


def resolve_data_path() -> Path:
    """Prefer env path; never hardcode a personal machine path in the repo."""
    env = os.environ.get("N3_VOCAB_DAY2_DATA", "").strip()
    candidates = []
    if env:
        candidates.append(Path(env).expanduser())
    candidates.append(ROOT / "study-materials" / "vocab-day-2" / "data_vocab.json")
    for path in candidates:
        if path.is_file():
            return path
    raise SystemExit(
        "Missing vocab day-2 solver JSON. Set N3_VOCAB_DAY2_DATA to data_vocab.json"
    )
# Anki: only the kanji run immediately before [reading] gets ruby.
ANKI_TOKEN = re.compile(
    r"([\u3400-\u9fff々〇〆ヶ]+)\[([^\]]+)\]|"
    r"([^\[\u3400-\u9fff々〇〆ヶ]+)|"
    r"([\u3400-\u9fff々〇〆ヶ]+)"
)


def strip_anki(text: str) -> str:
    return re.sub(r"\[[^\]]+\]", "", text or "")


def iter_anki(anki: str):
    for match in ANKI_TOKEN.finditer(anki or ""):
        if match.group(1) is not None:
            yield match.group(1), match.group(2)
        elif match.group(3) is not None:
            yield match.group(3), None
        else:
            yield match.group(4), None


def furi_html(anki: str) -> str:
    parts: list[str] = []
    for base, reading in iter_anki(anki):
        if reading:
            parts.append(
                f'<ruby lang="ja">{html.escape(base)}'
                f"<rt>{html.escape(reading)}</rt></ruby>"
            )
        else:
            parts.append(html.escape(base))
    return "".join(parts)


def stem_ruby_segments(anki: str) -> list[dict]:
    segs: list[dict] = []
    for base, reading in iter_anki(anki):
        if not base:
            continue
        if reading:
            segs.append({"text": base, "reading": reading})
        else:
            segs.append({"text": base})
    return segs


def option_face(jp_furi: str) -> str:
    return strip_anki(jp_furi).strip()


def option_reading(jp_furi: str) -> str:
    """Expand Anki tokens to a reading-ish string; keep kana as-is."""
    bits: list[str] = []
    for base, reading in iter_anki(jp_furi):
        bits.append(reading if reading else base)
    return re.sub(r"\s+", "", "".join(bits))


def read_release() -> str:
    text = (ROOT / "release.js").read_text(encoding="utf-8")
    match = re.search(r"RELEASE = '(\d+)'", text)
    if not match:
        raise SystemExit("Cannot parse RELEASE")
    return match.group(1)


def load_source() -> dict:
    data_path = resolve_data_path()
    return json.loads(data_path.read_text(encoding="utf-8"))


def build_choice_html(detail: dict, provisional: bool) -> str:
    key = str(detail["no"])
    jp = furi_html(detail.get("jp_furi") or "")
    hv = (detail.get("han_viet") or "").strip()  # keep source UPPERCASE
    meaning = (detail.get("meaning_vi") or "").strip()
    meaning_en = (detail.get("meaning_en") or "").strip()
    chunks = [f'<span lang="ja">{jp}</span>']
    if hv:
        chunks.append(html.escape(hv))
    if meaning:
        chunks.append(html.escape(meaning))
    if meaning_en:
        chunks.append(f'<span lang="en">{html.escape(meaning_en)}</span>')
    label = " · ".join(chunks)
    if detail.get("is_correct") and provisional:
        cls = ' class="provisional"'
        check = '<span class="check" aria-label="Đáp án dự kiến">?</span>'
    elif detail.get("is_correct"):
        cls = ' class="right"'
        check = '<span class="check" aria-label="Đáp án đúng">✓</span>'
    else:
        cls = ""
        check = '<span class="check"></span>'
    return (
        f"<li{cls}>{check}"
        f'<span class="number">{key}.</span>'
        f'<span class="choice-text">{label}</span></li>'
    )


def build_question_html(q: dict) -> str:
    no = int(q["no"])
    provisional = bool(q.get("needs_verify")) or q.get("answer_status") == "provisional"
    stem_jp = furi_html(q.get("prompt_furi") or q.get("prompt") or "")
    stem_vi = html.escape((q.get("question_trans") or "").strip())
    choices = "".join(build_choice_html(d, provisional) for d in q["option_details"])
    notes = []
    if q.get("reason"):
        notes.append(f'<p class="note">{html.escape(q["reason"].strip())}</p>')
    if provisional and q.get("verify_note"):
        notes.append(
            f'<p class="note provisional-note">Đáp án dự kiến · '
            f'{html.escape(q["verify_note"].strip())}</p>'
        )
    return (
        f'<section id="c{no}" class="question">'
        f'<div class="no">{no}.</div>'
        f'<div class="body">'
        f'<div class="stem"><span lang="ja">{stem_jp}</span>'
        f'<span>→ {stem_vi}</span></div>'
        f'<ol class="choices">{choices}</ol>'
        f'{"".join(notes)}'
        f"</div></section>"
    )


def jump_nav(sections: list[dict], total: int) -> str:
    links = []
    if sections:
        for section in sections:
            a = section["first_question"]
            b = section["last_question"]
            title = section.get("title", "")
            short = title.replace("Bài tập ", "")
            links.append(f'<a href="#c{a}">{a}–{b} · {html.escape(short)}</a>')
    else:
        start = 1
        while start <= total:
            end = min(start + 29, total)
            links.append(f'<a href="#c{start}">{start}–{end}</a>')
            start = end + 1
    return " ".join(links)


def build_html(doc: dict, release: str) -> str:
    questions = doc["QUESTIONS"]
    meta = doc["META"]
    sections_html = "\n".join(build_question_html(q) for q in questions)
    jumps = jump_nav(meta.get("sections") or [], len(questions))
    provisional = meta.get("provisional_question_nos") or []
    provisional_note = (
        f" · Đáp án dự kiến (?): {', '.join(str(n) for n in provisional)}"
        if provisional
        else ""
    )
    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="theme-color" content="#0b1729">
  <script src="./theme.js?v={release}"></script>
  <link rel="stylesheet" href="./theme.css?v={release}">
  <link rel="icon" type="image/svg+xml" href="./icon.svg">
  <title>Ngày 2 - Trắc nghiệm từ vựng · Ôn tủ trước thi</title>
  <style>
* {{box-sizing:border-box}}
body {{font:15.5px/1.52 system-ui,sans-serif;color:var(--text);max-width:1120px;padding:12px;margin:0 auto}}
h1 {{font-size:22px;margin:0 0 2px}}
p,nav {{margin:2px 0 6px}}
a,.right {{color:var(--green)}}
.question {{display:grid;grid-template-columns:37px minmax(0,1fr);padding:0 5px 0;margin:0 0 17px;break-inside:avoid}}
.question:target {{background:var(--green-bg)}}
.no {{font-weight:700;color:var(--muted)}}
.stem {{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 9px}}
.target {{text-decoration:underline;text-underline-offset:.16em;font-weight:700}}
[lang=ja] {{font-family:"Hiragino Sans","Yu Gothic",sans-serif}}
rt {{font-size:.61em;font-weight:400}}
.choices {{list-style:none;margin:5px 0 0;padding:0 0 0 7px;display:grid;grid-template-columns:minmax(0,1fr);gap:3px;font-size:.97em}}
.choices li {{display:grid;grid-template-columns:16px 20px minmax(0,auto);align-items:baseline;justify-content:start;min-width:0;width:fit-content;max-width:100%;padding:0 5px 0 3px;border-radius:3px}}
.choices .right {{font-weight:700;background:var(--green-bg)}}
.choices .provisional {{font-weight:700;background:color-mix(in srgb, var(--accent) 18%, transparent);color:var(--accent)}}
.choices .number {{font-variant-numeric:tabular-nums}}
.choices .check {{font-weight:700}}
.note {{color:var(--accent);font-size:.9em;margin:5px 0 0}}
.provisional-note {{color:var(--accent)}}
@media print {{body {{font-size:10.5pt;max-width:none;padding:0}} nav {{display:none}}}}
@page {{size:A4;margin:8mm}}

html{{background:var(--bg)}}
body{{background:var(--bg);color:var(--text);padding:0 20px calc(32px + env(safe-area-inset-bottom))}}
.review-header{{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--line);padding:calc(10px + env(safe-area-inset-top)) 0 12px;margin-bottom:20px}}
.review-back{{display:inline-flex;align-items:center;min-height:44px;color:var(--accent);text-decoration:none;font-size:14px}}
.review-title-row{{display:flex;align-items:center;justify-content:space-between;gap:12px}}.review-quick{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 16px;border-radius:999px;background:var(--accent);color:var(--bg);font-size:14px;font-weight:750;text-decoration:none;white-space:nowrap;flex-shrink:0}}
.review-header h1{{font-size:26px;line-height:1.3;margin:2px 0 8px}}
.review-header p{{color:var(--muted);font-size:13px;line-height:1.6;margin:0 0 12px}}
.review-jumps{{display:flex;gap:8px;overflow-x:auto;padding-bottom:4px;margin:0}}
.review-jumps a{{flex-shrink:0;display:inline-flex;align-items:center;justify-content:center;min-height:36px;border:1px solid var(--line);border-radius:999px;padding:5px 12px;background:var(--card);color:var(--text);text-decoration:none;font-size:13px}}
a:focus-visible{{outline:2px solid var(--accent);outline-offset:3px}}
.question{{padding:18px 14px;margin:0 0 14px;border:1px solid var(--line);border-radius:16px;background:var(--card);scroll-margin-top:calc(var(--review-header-height,240px) + 12px)}}
.question:target{{border-color:var(--accent);background:var(--card)}}
.stem{{line-height:2.3}}.stem>span:not([lang]){{font-size:14px;color:var(--muted);line-height:1.7}}
.choices{{gap:7px;margin-top:12px}}.choices li{{padding:5px 8px;line-height:2.1}}.note{{line-height:1.7}}
@media(max-width:600px){{body{{padding-left:12px;padding-right:12px}}.review-header h1{{font-size:23px}}.question{{grid-template-columns:30px minmax(0,1fr);padding:14px 10px}}.stem{{gap:3px}}.choices{{padding-left:0}}.choices li{{width:100%;grid-template-columns:16px 20px minmax(0,1fr)}}.choice-text{{overflow-wrap:anywhere}}}}
@media print{{html,body{{background:white;color:black}}.review-header{{position:static;border:0;padding:0}}.review-back,.review-jumps,.review-quick{{display:none}}.question{{background:white;border-color:#ccc;padding:8px;margin-bottom:10px}}.choices .right{{background:#eee;color:#15594d}}.choices .provisional{{background:#f3e6d8;color:#794012}}.no,.stem>span:not([lang]){{color:#333}}}}
@media screen and (min-width:900px){{
  body{{max-width:860px;padding-left:28px;padding-right:28px;font-size:20px;line-height:1.7}}
  .review-header{{padding-top:16px;margin-bottom:24px}}
  .review-header h1{{font-size:32px}}
  .review-header p{{font-size:14px}}
  .review-back{{font-size:15px}}
  .review-quick{{font-size:16px;padding:11px 20px}}
  .review-jumps a{{font-size:14px;min-height:40px}}
  .question{{grid-template-columns:42px minmax(0,1fr);padding:24px 22px;margin-bottom:20px;border-radius:20px}}
  .stem{{display:block}}
  .stem>span{{display:block}}
  .stem>span[lang=ja]{{font-size:24px;line-height:2.2}}
  .stem>span:not([lang]){{font-size:18px;line-height:1.7;margin-top:8px}}
  rt{{font-size:.65em}}
  .choices{{font-size:20px;margin-top:18px;padding-left:0;gap:10px}}
  .choices li{{grid-template-columns:22px 26px minmax(0,auto);padding:6px 10px;line-height:2}}
  .choice-text{{overflow-wrap:anywhere}}
  .note{{font-size:17px;margin-top:12px}}
}}
  </style>
  <script src="./register-sw.js" defer></script>
  <link rel="stylesheet" href="./exam-review-header.css?v={release}-compact-1">
  <script src="./exam-review-header.js?v={release}-compact-1" defer></script>
</head>
<body>
  <header class="review-header">
    <a class="review-back" href="./study.html">← Tài liệu ôn tập N3</a>
    <div class="review-title-row"><h1>Ngày 2 - Trắc nghiệm từ vựng</h1><a class="review-quick" href="./study.html#vocab-day-2-quiz">Ôn nhanh →</a></div>
    <p>Ôn tủ trước thi · {len(questions)} câu từ vựng N3<br>✓ Phương án đúng · Hán Việt (khi có) đứng trước nghĩa{provisional_note}.</p>
    <nav class="review-jumps" aria-label="Tới nhóm câu">{jumps}</nav>
  </header>
  <main aria-label="{len(questions)} câu Ngày 2 - Trắc nghiệm từ vựng">
{sections_html}
  </main>
  <script>
  (() => {{
    const header = document.querySelector('.review-header');
    if (!header) return;
    const sync = () => document.documentElement.style.setProperty('--review-header-height', header.offsetHeight + 'px');
    sync();
    window.addEventListener('resize', sync);
    if ('ResizeObserver' in window) new ResizeObserver(sync).observe(header);
  }})();
  </script>
</body>
</html>
"""


def build_quiz_item(q: dict) -> dict:
    no = int(q["no"])
    prompt_furi = q.get("prompt_furi") or q.get("prompt") or ""
    stem_jp = strip_anki(prompt_furi)
    stem_ruby = stem_ruby_segments(prompt_furi)
    target = "（　）" if "（　）" in stem_jp else (q.get("source_target") or "（　）")
    choices = []
    analyses = []
    answer_details = []
    answers = []
    provisional = bool(q.get("needs_verify")) or q.get("answer_status") == "provisional"
    for detail in q["option_details"]:
        key = str(detail["no"])
        face = option_face(detail.get("jp_furi") or "")
        hv = (detail.get("han_viet") or "").strip()
        meaning = (detail.get("meaning_vi") or "").strip()
        meaning_en = (detail.get("meaning_en") or "").strip()
        meaning_bits = [part for part in (hv, meaning, meaning_en) if part]
        meaning_joined = " · ".join(meaning_bits)
        correct = bool(detail.get("is_correct"))
        if correct:
            answers.append(key)
            answer_details.append(
                {
                    "key": key,
                    "kanji_jp": face,
                    "reading": option_reading(detail.get("jp_furi") or ""),
                    "han_viet": hv,
                    "meaning_vi": meaning or None,
                    "meaning_en": meaning_en or None,
                }
            )
        choices.append({"key": key, "text_jp": face})
        status = "correct" if correct else "wrong"
        reason = (
            ("Đáp án dự kiến trong tài liệu. " if correct and provisional else "")
            + ("Được đánh dấu đúng trong tài liệu. " if correct and not provisional else "")
            + ("Không phải đáp án trong tài liệu. " if not correct else "")
            + face
            + ((" · " + meaning_joined) if meaning_joined else "")
        )
        analyses.append(
            {
                "key": key,
                "text_jp": face,
                "meaning_vi": meaning_joined,
                "status": status,
                "reason_vi": reason,
            }
        )
    if not answers:
        raise SystemExit(f"Question {no}: missing correct answer")
    notes = []
    if q.get("reason"):
        notes.append(q["reason"].strip())
    if provisional and q.get("verify_note"):
        notes.append("Đáp án dự kiến · " + q["verify_note"].strip())
    explanation = (
        "Đáp án theo tài liệu: "
        + " / ".join(c["key"] + ". " + c["text_jp"] for c in choices if c["key"] in answers)
        + ".\nCâu: "
        + stem_jp
        + "\nDịch: "
        + (q.get("question_trans") or "").strip()
    )
    if notes:
        explanation += "\n" + "\n".join(notes)
    stem_gloss = (q.get("question_trans") or "").strip()
    item = {
        "id": f"vocab-day-2-q-{no:03d}",
        "type": "practice",
        "subtype": "vocab_mcq",
        "question_number": no,
        "mondai": q.get("mondai"),
        "stem_jp": stem_jp,
        "stem_ruby": stem_ruby,
        "stem_gloss_vi": stem_gloss or None,
        "target": target,
        "choices": choices,
        "correct_answer": answers[0],
        "answer_source": "provided_html_annotation",
        "explanation": explanation,
        "explanation_source": "provided_html",
        "choice_analyses": analyses,
        "answer_details": answer_details,
        "source_notes": notes,
        "source_anchor": f"./exam-vocab-day-2-quiz.html#c{no}",
        "needs_verify": provisional,
    }
    if len(answers) > 1:
        item["correct_answers"] = answers
    if "".join(seg["text"] for seg in stem_ruby) != stem_jp:
        # Fall back to plain stem if Anki parse drifts.
        item["stem_ruby"] = [{"text": stem_jp}]
    return item


def build_quiz_json(doc: dict) -> dict:
    meta = doc["META"]
    items = [build_quiz_item(q) for q in doc["QUESTIONS"]]
    provisional = meta.get("provisional_question_nos") or []
    return {
        "schema_version": "1.0",
        "document_id": "vocab-day-2-quiz",
        "title": "Ngày 2 - Trắc nghiệm từ vựng",
        "type": "practice",
        "level": "N3",
        "source_file": SOURCE_HTML_NAME,
        "source_path": "./exam-vocab-day-2-quiz.html",
        "source_data": "data_vocab.json",
        "content_source": "provided_solver_json",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "item_count": len(items),
        "notes": [
            "Đáp án lấy từ solver JSON / HTML review đã cung cấp; không gán official JLPT.",
            "Tên PDF ghi 300 câu; số câu thực trong đề/solver là 240.",
            f"Câu đáp án dự kiến cần verify: {', '.join(map(str, provisional))}."
            if provisional
            else "Không có câu provisional.",
        ],
        "items": items,
    }


def main() -> None:
    doc = load_source()
    questions = doc["QUESTIONS"]
    if len(questions) != EXPECTED_COUNT:
        raise SystemExit(f"Expected {EXPECTED_COUNT} questions, got {len(questions)}")
    for index, q in enumerate(questions, 1):
        if int(q["no"]) != index:
            raise SystemExit(f"Question order broken at {index}: no={q.get('no')}")
        if len(q.get("option_details") or []) != 4:
            raise SystemExit(f"Question {index}: need 4 options")
        if not any(d.get("is_correct") for d in q["option_details"]):
            raise SystemExit(f"Question {index}: no correct option")

    release = read_release()
    html_path = ROOT / "exam-vocab-day-2-quiz.html"
    json_path = ROOT / "study-data" / "vocab-day-2-quiz.json"
    html_path.write_text(build_html(doc, release), encoding="utf-8")
    json_path.write_text(
        json.dumps(build_quiz_json(doc), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    provisional = doc["META"].get("provisional_question_nos") or []
    print(f"wrote {html_path} ({len(questions)} questions)")
    print(f"wrote {json_path}")
    print(f"provisional: {provisional}")


if __name__ == "__main__":
    main()
