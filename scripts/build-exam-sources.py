#!/usr/bin/env python3
"""Build study-data/exam-sources.json: which real JLPT N3 sittings (Txx/20xx) each item comes from.

Verified only against the 32-exam dataset (read-only, env N3_CLAUDE_ANALYSIS_DIR):
  * quiz items  - identical stem (and target/choices) as an exam question;
  * list items  - the word/pattern was the directly tested target (role "tested") in that exam.
Anything that cannot be matched gets no entry, so the site shows no note for it.
Labels written by third-party PDFs (e.g. hard-quiz exam_label) are NOT used as evidence.
"""
from __future__ import annotations

import ast
import collections
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from claude_exam_lib import claude_dir, load_csv, load_json, short_ref  # noqa: E402

DATA = ROOT / "study-data"
OUT = DATA / "exam-sources.json"
# Compiled/simulated sets are never presented as real exam questions.
SKIP_SETS = {"mock-n3-01", "mini-mock-n3-01", "mock-n3-01-listening", "mini-mock-n3-01-listening", "final-review-quiz"}
LISTS = (("kanji-day-1-list.json", "lemma_jp"), ("vocab-day-2.json", "lemma_jp"),
         ("synonym-day-3.json", "lemma_jp"), ("katakana-n3-121.json", "lemma_jp"))
MIN_STEM = 6
STATIC_PAGES = {"exam-kanji-day-1.html": "kanji-day-1-quiz", "exam-vocab-day-2-quiz.html": "vocab-day-2-quiz",
                "exam-synonym-day-3-quiz.html": "synonym-day-3-quiz", "exam-usage-day-3.html": "usage-day-3-quiz"}


def norm(value) -> str:
    s = unicodedata.normalize("NFKC", str(value or ""))
    return re.sub(r"[\s　＿_（）()\[\]「」『』、。，．,.!！?？★\-ー〜~・:：;；\"'“”]", "", s)


def exam_choices(q: dict) -> set[str]:
    c = q["choices"]
    c = ast.literal_eval(c) if isinstance(c, str) else c
    return {norm(x) for x in c if norm(x)}


def walk(items):
    for it in items:
        if isinstance(it.get("questions"), list):
            yield from walk(it["questions"])
        else:
            yield it


def item_choices(item: dict) -> set[str]:
    out = set()
    for c in item.get("choices") or []:
        text = c.get("text_jp") if isinstance(c, dict) else c
        if norm(text):
            out.add(norm(text))
    return out


def sort_key(exam: str):
    m = re.match(r"(\d{4})-T(\d\d)", exam)
    return (int(m.group(1)), int(m.group(2)))


def main() -> None:
    cdir = claude_dir()
    questions = load_json(cdir, "normalized_questions.json")["questions"]
    by_stem: dict[str, list] = collections.defaultdict(list)
    by_target: dict[str, list] = collections.defaultdict(list)
    for q in questions:
        rec = (q, exam_choices(q), norm(q["question_text"]), norm(q.get("target_knowledge")))
        by_stem[rec[2]].append(rec)
        by_target[rec[3]].append(rec)

    def match(item: dict) -> set[str]:
        choices = item_choices(item)
        stem = norm(item.get("stem_jp") or item.get("question_jp") or "")
        target = norm(item.get("target") or item.get("lemma_jp") or "")
        cands = []
        if len(stem) >= MIN_STEM:
            cands += by_stem.get(stem, [])
        elif target and not stem:
            cands += by_target.get(target, [])
        if target and stem:
            cands += [r for r in by_target.get(target, []) if r[2] == stem]
        hits = set()
        for q, qc, _qs, qt in cands:
            overlap = len(choices & qc)
            same_target = bool(target and qt and (target == qt or target in qt or qt in target))
            if overlap >= 2 or (same_target and overlap >= 1):
                hits.add(short_ref(q["exam_id"]))
        return hits

    catalog = json.loads((DATA / "quiz-summary-catalog.json").read_text(encoding="utf-8"))
    quiz: dict[str, dict[str, list[str]]] = {}
    for s in catalog["sets"]:
        if s["id"] in SKIP_SETS or s.get("kind") == "vocabulary":
            continue
        doc = json.loads((ROOT / s["path"].replace("./", "")).read_text(encoding="utf-8"))
        found = {}
        for it in walk(doc.get("items") or doc.get("questions") or []):
            hits = match(it)
            if hits:
                found[it["id"]] = sorted(hits, key=sort_key)
        if found:
            quiz[s["id"]] = found

    # Lists: exams where the word was the directly tested target.
    tested: dict[str, set[str]] = collections.defaultdict(set)
    for row in load_json(cdir, "occurrences.json")["occurrences"]:
        if row.get("role") != "tested":
            continue
        e = short_ref(row.get("exam_id") or "")
        if not e:
            continue
        for k in {row.get("key"), row.get("raw")}:
            if k:
                tested[norm(k)].add(e)
    lists: dict[str, list[str]] = {}
    for fname, field in LISTS:
        doc = json.loads((DATA / fname).read_text(encoding="utf-8"))
        for it in doc["items"]:
            exams = tested.get(norm(it.get(field)))
            if exams:
                lists[it["id"]] = sorted(exams, key=sort_key)

    # Grammar: strict-tested exams of the matching statistics row.
    freq = {r["pattern"]: r for r in load_csv(cdir, "grammar_frequency.csv")}

    def grammar_exams(pattern: str) -> list[str]:
        row = freq.get(pattern)
        if not row:
            return []
        ids = [x for x in (row.get("question_ids_strict") or "").split(";") if x]
        return sorted({short_ref(i).split("#")[0] for i in ids}, key=sort_key)

    g4 = json.loads((DATA / "grammar-day-4.json").read_text(encoding="utf-8"))
    changed = False
    for it in g4["items"]:
        exams = grammar_exams(it["source_pattern"])
        if exams:
            lists[it["id"]] = exams
            if it["exam_stats"].get("tested_exams") != exams:
                it["exam_stats"]["tested_exams"] = exams
                changed = True
    if changed:
        (DATA / "grammar-day-4.json").write_text(json.dumps(g4, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # 4b extras: evidence labels there are loose, so they stay unverified (no note).

    # Static review pages number their questions 1..n in item order (checked in test-exam-sources).
    pages = {}
    for page, set_id in STATIC_PAGES.items():
        items = json.loads((DATA / f"{set_id}.json").read_text(encoding="utf-8"))["items"]
        found = quiz.get(set_id, {})
        pages[page] = {str(n): found[it["id"]] for n, it in enumerate(items, 1) if it["id"] in found}

    doc = {
        "schema_version": "1.0",
        "document_id": "exam-sources",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "producer": "scripts/build-exam-sources.py",
        "rule": ("quiz: câu trùng thân câu (và phương án/đích) với câu trong đề thật 32 kỳ; "
                 "lists: kỳ mà từ/mẫu được hỏi trực tiếp (role tested). Không khớp thì không ghi."),
        "quiz": quiz,
        "pages": pages,
        "lists": lists,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("quiz:", {k: len(v) for k, v in quiz.items()})
    print("lists:", len(lists), "grammar-day-4 patched" if changed else "grammar-day-4 unchanged")


if __name__ == "__main__":
    main()
