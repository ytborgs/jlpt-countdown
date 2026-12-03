#!/usr/bin/env python3
"""Export exam stats for Day 1–3 list entries (exact word+reading match only)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from claude_exam_lib import (  # noqa: E402
    claude_dir,
    load_csv,
    load_json,
    load_priority,
    norm_jp,
    norm_kana,
    short_ref,
)

OUT = ROOT / "study-data" / "exam-stats-day-1-3.json"

DATASETS = (
    ("kanji-day-1-list.json", "reading"),
    ("vocab-day-2.json", "reading"),
    ("synonym-day-3.json", "lemma_reading"),
)


def exam_stats(cdir, key: str) -> dict:
    occ = load_json(cdir, "occurrences.json")["occurrences"]
    exams_seen: set[str] = set()
    tested: set[str] = set()
    distractor: set[str] = set()
    correct_opt: set[str] = set()
    for row in occ:
        if row.get("key") != key and row.get("raw") != key:
            continue
        e = short_ref(row.get("exam_id") or "")
        if not e:
            continue
        exams_seen.add(e)
        role = row.get("role") or ""
        if role == "tested":
            tested.add(e)
        elif role == "distractor":
            distractor.add(e)
        elif role == "correct_option":
            correct_opt.add(e)
    return {
        "exams_appeared": len(exams_seen),
        "exams_tested_direct": len(tested),
        "exams_correct_option": len(correct_opt),
        "exams_distractor": len(distractor),
    }


def priority_index(cdir) -> dict[tuple[str, str], dict]:
    idx: dict[tuple[str, str], dict] = {}
    for row in load_csv(cdir, "priority_vocab.csv"):
        k = (norm_jp(row["jp"]), norm_kana(row["kana"]))
        if k not in idx or int(row["rank"]) < int(idx[k]["rank"]):
            idx[k] = row
    p = load_priority(cdir)
    for bucket, key_f in (("kanji_top", "jp"), ("synonym_top", "word")):
        for row in p.get(bucket) or []:
            jp = row.get(key_f) or row.get("jp") or ""
            kana = row.get("kana") or ""
            k = (norm_jp(jp), norm_kana(kana))
            if k not in idx:
                idx[k] = {
                    "rank": row.get("rank") or "",
                    "tier": row.get("tier") or "S",
                    "n_exams_direct": row.get("n_exams_direct") or row.get("n_exams") or 0,
                    "last_exam": row.get("last_exam") or "",
                }
    return idx


def main() -> None:
    try:
        cdir = claude_dir()
    except SystemExit:
        if not OUT.is_file():
            raise
        print(f"skip regenerate (no env), keep {OUT}")
        return
    idx = priority_index(cdir)
    by_id: dict[str, dict] = {}
    skipped = 0
    for filename, rd_key in DATASETS:
        path = ROOT / "study-data" / filename
        for item in json.loads(path.read_text(encoding="utf-8"))["items"]:
            jp = item.get("lemma_jp") or ""
            kana = item.get(rd_key) or item.get("reading") or ""
            k = (norm_jp(jp), norm_kana(kana))
            hit = idx.get(k)
            if not hit:
                skipped += 1
                continue
            rank = int(hit["rank"]) if str(hit.get("rank", "")).isdigit() else None
            tier = str(hit.get("tier") or "").upper() or None
            if not rank and not tier:
                skipped += 1
                continue
            stats = exam_stats(cdir, jp)
            trong_diem = rank is not None and rank <= 300
            by_id[item["id"]] = {
                "jp": jp,
                "tier": tier,
                "rank": rank,
                "trong_diem": trong_diem,
                "n_exams_direct": int(hit.get("n_exams_direct") or 0),
                "last_exam": short_ref(str(hit.get("last_exam") or "")),
                **stats,
            }
    doc = {
        "schema_version": "1.0",
        "document_id": "exam-stats-day-1-3",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "producer": "scripts/build-exam-stats-day-1-3.py",
        "match_rule": "exact word+reading vs priority_vocab / kanji_top / synonym_top",
        "item_count": len(by_id),
        "skipped_no_match": skipped,
        "by_id": by_id,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(by_id)} ids, skipped {skipped})")


if __name__ == "__main__":
    main()