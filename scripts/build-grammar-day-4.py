#!/usr/bin/env python3
"""Build Ngày 4 — 50 ngữ pháp trọng điểm + 50 câu luyện.

Nội dung lấy từ mapping explicit `scripts/data/grammar-day-4-curated.json`
(rank → mẫu, đối chiếu chặt với `source_pattern` trong file thống kê).
Không tìm kiếm mờ trong corpus, không sinh câu fallback/placeholder:
thiếu trường bắt buộc thì dừng build.
"""
from __future__ import annotations

import json
import random
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "scripts" / "data" / "grammar-day-4-source.json"
CURATED = ROOT / "scripts" / "data" / "grammar-day-4-curated.json"
DATA = ROOT / "study-data"

CARD_FIELDS = ("pattern", "meaning", "structure", "usage", "example", "example_vi", "distinction")
RUBY = re.compile(r"\{([^{}|]+)\|([^{}|]+)\}")
KANJI = re.compile(r"[一-鿿々]")
# Seed cố định: vị trí đáp án đa dạng nhưng tái lập được giữa các lần build.
ANSWER_SEED = 71


def parse_ruby(markup: str) -> tuple[str, list[dict]]:
    """`{漢字|よみ}` → (plain text, segments). Mọi kanji phải nằm trong ruby."""
    segments: list[dict] = []
    pos = 0
    for m in RUBY.finditer(markup):
        if m.start() > pos:
            segments.append({"text": markup[pos:m.start()]})
        segments.append({"text": m.group(1), "reading": m.group(2)})
        pos = m.end()
    if pos < len(markup):
        segments.append({"text": markup[pos:]})
    for seg in segments:
        if "reading" not in seg and KANJI.search(seg["text"]):
            raise SystemExit(f"Kanji thiếu furigana: {seg['text']!r} trong {markup!r}")
        if "{" in seg["text"] or "}" in seg["text"]:
            raise SystemExit(f"Markup ruby lỗi: {markup!r}")
    return "".join(s["text"] for s in segments), segments


def answer_positions(n: int) -> list[int]:
    slots = [1, 2, 3, 4] * ((n + 3) // 4)
    random.Random(ANSWER_SEED).shuffle(slots)
    return slots[:n]


def require(row: dict, keys, where: str) -> None:
    for key in keys:
        value = row.get(key)
        if not isinstance(value, str) or not value.strip():
            raise SystemExit(f"{where}: thiếu trường {key}")


def build_quiz(rank: int, card: dict, q: dict, position: int, source_label: str) -> dict:
    where = f"rank {rank} quiz"
    require(q, ("stem", "vi", "answer"), where)
    choices = q.get("choices")
    if not isinstance(choices, list) or len(choices) != 4:
        raise SystemExit(f"{where}: cần đúng 4 phương án")
    texts = [c[0] for c in choices]
    if len(set(texts)) != 4 or texts.count(q["answer"]) != 1:
        raise SystemExit(f"{where}: phương án trùng hoặc đáp án không duy nhất")
    for text, reason in choices:
        if not text.strip() or not reason.strip():
            raise SystemExit(f"{where}: thiếu giải thích phương án")
    correct = next(c for c in choices if c[0] == q["answer"])
    wrong = [c for c in choices if c[0] != q["answer"]]
    ordered = wrong[: position - 1] + [correct] + wrong[position - 1 :]
    stem, stem_ruby = parse_ruby(q["stem"])
    if stem.count("（　）") != 1:
        raise SystemExit(f"{where}: đề phải có đúng một chỗ trống （　）")
    key = str(position)
    return {
        "id": f"grammar-day-4-q-{rank:02d}",
        "type": "practice",
        "subtype": "grammar_mcq",
        "question_number": rank,
        "grammar_id": card["id"],
        "pattern_ref": card["source_pattern"],
        "stem_jp": stem,
        "stem_ruby": stem_ruby,
        "stem_gloss_vi": q["vi"],
        "target": "（　）",
        "choices": [{"key": str(i + 1), "text_jp": c[0]} for i, c in enumerate(ordered)],
        "correct_answer": key,
        "answer_source": "ai_compiled",
        "content_origin": "compiled_practice",
        "review_status": card["review_status"],
        "explanation": (
            f"Câu luyện biên soạn (không phải đề gốc) · Mẫu {rank}: {card['pattern']} — {card['meaning']}.\n"
            f"Câu hoàn chỉnh: {stem.replace('（　）', q['answer'])}\n"
            f"Dịch: {q['vi']}\n{source_label}"
        ),
        "explanation_source": "compiled",
        "choice_analyses": [
            {
                "key": str(i + 1),
                "text_jp": c[0],
                "status": "correct" if str(i + 1) == key else "wrong",
                "reason_vi": c[1],
            }
            for i, c in enumerate(ordered)
        ],
    }


def main() -> None:
    meta = json.loads(SOURCE.read_text(encoding="utf-8"))["patterns"]
    curated_doc = json.loads(CURATED.read_text(encoding="utf-8"))
    curated = {int(row["rank"]): row for row in curated_doc["items"]}
    source_label = "Nguồn: " + curated_doc["content_source_label"]
    review_status = curated_doc["review_status"]
    if len(meta) != 50 or sorted(curated) != sorted(int(r["rank"]) for r in meta):
        raise SystemExit("Mapping rank giữa thống kê và nội dung biên soạn không khớp")
    positions = answer_positions(len(meta))
    items: list[dict] = []
    quiz: list[dict] = []
    for idx, row in enumerate(sorted(meta, key=lambda r: int(r["rank"]))):
        rank = int(row["rank"])
        cur = curated[rank]
        if cur.get("source_pattern") != row["pattern"]:
            raise SystemExit(f"rank {rank}: mapping sai {cur.get('source_pattern')!r} ≠ {row['pattern']!r}")
        require(cur, CARD_FIELDS, f"rank {rank}")
        pattern, pattern_ruby = parse_ruby(cur["pattern"])
        example, example_ruby = parse_ruby(cur["example"])
        tokens = cur.get("match_tokens") or []
        if not tokens or not any(t in example for t in tokens):
            raise SystemExit(f"rank {rank}: ví dụ không chứa mẫu ngữ pháp")
        stats_pairs = row.get("confusable_with") or []
        note = "Phân biệt: " + cur["distinction"]
        if stats_pairs:
            note += " · Cặp dễ nhầm theo thống kê đề: " + " · ".join(stats_pairs)
        card = {
            "id": f"grammar-day-4-{rank:02d}",
            "type": "grammar",
            "level": "N3",
            "source_pattern": row["pattern"],
            "pattern": pattern,
            "meaning": cur["meaning"],
            "structure": cur["structure"],
            "usage": cur["usage"],
            "example_jp": example,
            "example_vi": cur["example_vi"],
            "distinction_vi": cur["distinction"],
            "note": note,
            "pattern_ruby": pattern_ruby,
            "example_ruby": example_ruby,
            "match_tokens": tokens,
            "content_source": curated_doc["content_source"],
            "content_source_label": curated_doc["content_source_label"],
            "review_status": review_status,
            # Giữ nguyên số liệu thống kê đề (Claude) — không tính lại ở đây.
            "exam_stats": {
                "n_exams_tested_strict": row.get("n_exams_tested_strict"),
                "n_exams_tested": row.get("n_exams_tested"),
                "n_distractor": row.get("n_distractor"),
                "last_tested": row.get("last_tested"),
            },
            "confusable_with": stats_pairs,
            "needs_verify": False,
        }
        q = build_quiz(rank, card, cur["quiz"], positions[idx], source_label)
        if not any(t in q["choices"][int(q["correct_answer"]) - 1]["text_jp"] for t in tokens):
            raise SystemExit(f"rank {rank}: đáp án đúng không thuộc mẫu ngữ pháp tương ứng")
        items.append(card)
        quiz.append(q)
    stems = [q["stem_jp"] for q in quiz]
    if len(set(stems)) != len(stems):
        raise SystemExit("Có đề trắc nghiệm trùng lặp")
    ts = datetime.now(timezone.utc).isoformat()
    card_doc = {
        "schema_version": "1.1",
        "document_id": "grammar-day-4",
        "title": "Ngày 4 - Ngữ pháp trọng điểm (Top 50)",
        "type": "grammar",
        "level": "N3",
        "item_count": len(items),
        "review_status": review_status,
        "produced_at": ts,
        "producer": "scripts/build-grammar-day-4.py",
        "items": items,
    }
    quiz_doc = {
        "schema_version": "1.1",
        "document_id": "grammar-day-4-quiz",
        "title": "Ngày 4 - Luyện mẫu ngữ pháp",
        "type": "practice",
        "level": "N3",
        "item_count": len(quiz),
        "gradable": True,
        "review_status": review_status,
        "produced_at": ts,
        "producer": "scripts/build-grammar-day-4.py",
        "items": quiz,
    }
    (DATA / "grammar-day-4.json").write_text(json.dumps(card_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (DATA / "grammar-day-4-quiz.json").write_text(json.dumps(quiz_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(items)} grammar + {len(quiz)} quiz")


if __name__ == "__main__":
    main()
