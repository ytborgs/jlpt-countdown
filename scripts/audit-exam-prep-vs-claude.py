#!/usr/bin/env python3
"""Phase A audit: existing exam-prep data vs the 32-exam analysis.

Report only (writes _work/audit/, gitignored). Never edits study data.
Env: N3_CLAUDE_ANALYSIS_DIR.
"""
from __future__ import annotations

import collections
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from claude_exam_lib import (
    ROOT, any_day_word, claude_dir, classify, day_rows, exact_day_matches, index_vocab,
    load_csv, load_json, load_priority, load_questions, meaning_compatible, norm_jp,
    norm_kana, short_ref,
)

OUT = ROOT / "_work" / "audit"


def qnorm(text: str) -> str:
    text = re.sub(r"[＿_\s（）()　]", "", text or "")
    return norm_jp(text)


def grams(text: str, n: int = 3) -> set[str]:
    return {text[i:i + n] for i in range(max(0, len(text) - n + 1))}


def near_dups(day_qs: list[dict], exam_qs: list[dict], threshold: float = 0.85) -> list[dict]:
    index: dict[str, set[int]] = collections.defaultdict(set)
    norm_exam = [qnorm(q["question_text"]) for q in exam_qs]
    for i, t in enumerate(norm_exam):
        for g in grams(t):
            index[g].add(i)
    out = []
    for dq in day_qs:
        t = qnorm(dq["stem"])
        if len(t) < 6:
            continue
        cand = collections.Counter()
        for g in grams(t):
            for i in index.get(g, ()):
                cand[i] += 1
        best = None
        for i, _ in cand.most_common(8):
            ratio = SequenceMatcher(None, t, norm_exam[i]).ratio()
            if ratio >= threshold and (not best or ratio > best[1]):
                best = (i, ratio)
        if best:
            eq = exam_qs[best[0]]
            same_choices = sorted(map(norm_jp, dq["choices"])) == sorted(map(norm_jp, eq["choices"]))
            day_ans = norm_jp(dq["answer"] or "")
            exam_ans = norm_jp(eq.get("correct_text") or "")
            out.append({
                "day_id": dq["id"], "exam_ref": short_ref(eq["question_id"]),
                "ratio": round(best[1], 3), "identical_stem": t == norm_exam[best[0]],
                "same_choice_set": same_choices,
                "answer_diff": bool(day_ans and exam_ans and day_ans != exam_ans),
                "day_answer": dq["answer"], "exam_answer": eq.get("correct_text"),
                "exam_answer_source": eq.get("answer_source"),
            })
    return out


def day_quiz_rows() -> list[dict]:
    rows = []
    for name in ("kanji-day-1-quiz", "vocab-day-2-quiz", "synonym-day-3-quiz"):
        for x in json.loads((ROOT / "study-data" / f"{name}.json").read_text(encoding="utf-8"))["items"]:
            choices = [c["text_jp"] for c in x.get("choices", [])]
            ans = next((c["text_jp"] for c in x.get("choices", []) if str(c["key"]) == str(x.get("correct_answer"))), None)
            rows.append({"id": x["id"], "stem": x.get("stem_jp", ""), "choices": choices, "answer": ans})
    return rows


def usage_dups(exam_qs: list[dict]) -> list[dict]:
    """用法: compare the four example sentences (stem is just the word)."""
    exam_use = [q for q in exam_qs if q.get("subtype") == "用法"]
    out = []
    for x in json.loads((ROOT / "study-data" / "usage-day-3-quiz.json").read_text(encoding="utf-8"))["items"]:
        mine = [qnorm(c["text_jp"]) for c in x["choices"]]
        for q in exam_use:
            if norm_jp(q.get("target_knowledge") or q["question_text"]) != norm_jp(x["stem_jp"]):
                continue
            theirs = [qnorm(c) for c in q["choices"]]
            hits = sum(1 for m in mine if any(SequenceMatcher(None, m, t).ratio() >= 0.85 for t in theirs))
            if hits >= 2:
                out.append({"day_id": x["id"], "exam_ref": short_ref(q["question_id"]), "similar_sentences": hits})
    return out


def main() -> None:
    cdir = claude_dir()
    pri = load_priority(cdir)
    rank = load_csv(cdir, "priority_vocab.csv")
    by_jp, by_kana = index_vocab(rank)
    rows = day_rows()
    report: dict = {"sets": {}, "diffs": {}}

    # 1) set-level overlap
    for key, rs in rows.items():
        c = collections.Counter()
        diffs = []
        for r in rs:
            status, hit = classify(r, by_jp, by_kana)
            c[status] += 1
            if status == "exact" and hit and r["meaning"] and not meaning_compatible(r["meaning"], hit.get("meaning_vi", "")):
                c["exact_meaning_diff"] += 1
                diffs.append({"kind": "meaning", "id": r["id"], "jp": r["jp"], "day": r["meaning"], "claude": hit["meaning_vi"]})
            if status == "reading_diff":
                diffs.append({"kind": "reading", "id": r["id"], "jp": r["jp"], "day": r["reading"], "claude": hit["kana"]})
        report["sets"][key] = {"total": len(rs), **c}
        report["diffs"][key] = diffs

    # 2) coverage of the ranked list by Day 1–3 (word + reading)
    union_hits = {}
    for r in rank:
        hits = any_day_word(r["jp"], r["kana"], rows)
        if hits:
            union_hits[r["jp"]] = hits
    cov = {}
    for k in (100, 300, 800):
        top = [r for r in rank if int(r["rank"]) <= k]
        cov[f"top{k}"] = {"covered": sum(1 for r in top if r["jp"] in union_hits), "of": len(top)}
    report["coverage"] = cov
    top100 = [r for r in rank if int(r["rank"]) <= 100]
    report["top100_missing"] = [
        {"rank": int(r["rank"]), "jp": r["jp"], "kana": r["kana"], "meaning": r["meaning_vi"]}
        for r in top100 if r["jp"] not in union_hits
    ]
    report["top100_exact_sync"] = sum(
        1 for r in top100 if exact_day_matches(r["jp"], r["kana"], r["meaning_vi"], rows)
    )
    for name, key, field in (("kanji_top", "jp", "kana"), ("synonym_top", "word", "kana")):
        lst = pri[name]
        report[f"{name}_in_day"] = {
            "covered": sum(1 for x in lst if any_day_word(x[key], x[field], rows)), "of": len(lst)}

    # 3) near-duplicate questions vs real exams
    qs = list(load_questions(cdir).values())
    report["near_dup_questions"] = near_dups(day_quiz_rows(), qs)
    report["near_dup_usage"] = usage_dups(qs)

    # 4) reuse answer-source breakdown (43 = A+B+C, P excluded)
    reuse = [r for r in load_csv(cdir, "item_reuse.csv") if r["reuse_type"][:1] in "ABC"]
    report["reuse_counts"] = dict(collections.Counter(r["reuse_type"][:1] for r in reuse))
    report["reuse_answer_source_pairs"] = {
        f"{a}|{b}": n for (a, b), n in collections.Counter(
            (r["answer_source"], r["prev_answer_source"]) for r in reuse).items()}
    report["reuse_answer_source_new"] = dict(collections.Counter(r["answer_source"] for r in reuse))
    by_q = load_questions(cdir)
    report["reuse_source_mismatch_vs_normalized"] = [
        r["question_id"] for r in reuse if by_q.get(r["question_id"], {}).get("answer_source") != r["answer_source"]]
    report["qa_corrections"] = list(load_json(cdir, "qa_corrections.json").keys())[1:]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["# Audit Ôn tủ vs phân tích 32 kỳ", ""]
    for key, s in report["sets"].items():
        lines.append(f"- {key}: {json.dumps(s, ensure_ascii=False)}")
    lines.append(f"- coverage: {json.dumps(cov)}")
    lines.append(f"- top100 missing: {len(report['top100_missing'])} · exact-sync: {report['top100_exact_sync']}")
    lines.append(f"- kanji_top in day: {report['kanji_top_in_day']} · synonym_top: {report['synonym_top_in_day']}")
    nd = report["near_dup_questions"]
    lines.append(f"- near-dup questions: {len(nd)} (identical stem {sum(d['identical_stem'] for d in nd)}, "
                 f"same choices {sum(d['same_choice_set'] for d in nd)}, answer diff {sum(d['answer_diff'] for d in nd)})")
    lines.append(f"- near-dup usage: {len(report['near_dup_usage'])}")
    lines.append(f"- reuse: {report['reuse_counts']} · sources new {report['reuse_answer_source_new']} · pairs {report['reuse_answer_source_pairs']}")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
