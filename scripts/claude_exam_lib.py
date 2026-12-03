"""Shared loaders/matchers for the 32-exam analysis (read-only inputs).

Inputs come from env dirs only; nothing here writes outside the repo.
"""
from __future__ import annotations

import csv
import json
import os
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def env_dir(name: str, must_contain: str) -> Path:
    raw = os.environ.get(name, "").strip()
    if not raw:
        raise SystemExit(f"Set {name} (folder containing {must_contain})")
    path = Path(raw).expanduser()
    if not (path / must_contain).exists():
        raise SystemExit(f"{name} does not contain {must_contain}")
    return path


def claude_dir() -> Path:
    return env_dir("N3_CLAUDE_ANALYSIS_DIR", "data/priority_study.json")


def load_priority(cdir: Path) -> dict:
    return json.loads((cdir / "data" / "priority_study.json").read_text(encoding="utf-8"))


def load_csv(cdir: Path, name: str) -> list[dict]:
    with open(cdir / "data" / name, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_json(cdir: Path, name: str):
    return json.loads((cdir / "data" / name).read_text(encoding="utf-8"))


def load_questions(cdir: Path) -> dict[str, dict]:
    data = load_json(cdir, "normalized_questions.json")
    return {q["question_id"]: q for q in data["questions"]}


def short_ref(qid: str) -> str:
    """jlpt-n3-2021-T12#5 -> 2021-T12#5."""
    return re.sub(r"^jlpt-n3-", "", qid or "")


# ---------------------------------------------------------------- normalize

def kata_to_hira(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c for c in text or "")


_STRIP_RE = re.compile(r"[\s～〜~（）()\[\]［］・、。,.!！?？「」『』:：;；/／＿_\-]")


def norm_jp(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = re.sub(r"[（(][^)）]*[)）]", "", text)
    return _STRIP_RE.sub("", text)


def norm_kana(text: str) -> str:
    return kata_to_hira(norm_jp(text))


_VI_STOP = {
    "sự", "việc", "làm", "bị", "được", "cho", "một", "cái", "các", "những", "là",
    "của", "và", "hoặc", "với", "ra", "lên", "xuống", "đi", "đến", "người", "điều",
    "rất", "hơi", "khi", "để", "thì", "mà", "có", "không", "ai", "gì", "cách",
}


def _vi(text: str) -> str:
    text = unicodedata.normalize("NFC", (text or "").lower())
    return re.sub(r"\([^)]*\)", " ", text)


def vi_tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[0-9a-zà-ỹđ]+", _vi(text)) if w not in _VI_STOP}


def vi_phrases(text: str) -> set[str]:
    parts = re.split(r"[,;/、·…]|\s-\s", _vi(text))
    return {re.sub(r"\s+", " ", p).strip(" .") for p in parts if p.strip(" .")}


def meaning_compatible(a: str, b: str) -> bool:
    """True when two VI glosses share a phrase or ≥half the content words."""
    if not a or not b:
        return False
    if vi_phrases(a) & vi_phrases(b):
        return True
    ta, tb = vi_tokens(a), vi_tokens(b)
    if not ta or not tb:
        return False
    return len(ta & tb) / min(len(ta), len(tb)) >= 0.5


def upper_hv(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip()).upper()


# ---------------------------------------------------------------- day 1–3

def _items(name: str) -> list[dict]:
    return json.loads((ROOT / "study-data" / f"{name}.json").read_text(encoding="utf-8"))["items"]


def day_rows() -> dict[str, list[dict]]:
    """Unified rows for Day 1–3 lists + Day 3 usage stems (existing ids kept)."""
    rows: dict[str, list[dict]] = {}
    for key, name, topic, rd_key in (
        ("day1", "kanji-day-1-list", "exam-kanji-day-1-list", "reading"),
        ("day2", "vocab-day-2", "exam-vocab-day-2", "reading"),
        ("day3syn", "synonym-day-3", "exam-synonym-day-3", "lemma_reading"),
    ):
        rows[key] = [
            {"set": key, "topic": topic, "entry": f"c{x['stt']}", "id": x["id"],
             "jp": x["lemma_jp"], "reading": x.get(rd_key) or "", "meaning": x.get("meaning_vi") or "",
             "hv": x.get("han_viet") or "", "xh": x.get("xh")}
            for x in _items(name)
        ]
    rows["day3usage"] = []
    for x in _items("usage-day-3-quiz"):
        ruby = x.get("stem_ruby") or []
        reading = "".join(seg.get("reading") or seg.get("text", "") for seg in ruby)
        rows["day3usage"].append(
            {"set": "day3usage", "topic": "usage-day-3-quiz", "entry": None, "id": x["id"],
             "jp": x["stem_jp"], "reading": reading, "meaning": x.get("stem_gloss_vi") or "",
             "hv": "", "xh": None}
        )
    return rows


def index_vocab(rank_rows: list[dict]) -> tuple[dict, dict]:
    by_jp: dict[str, dict] = {}
    by_kana: dict[str, list[dict]] = {}
    for r in rank_rows:
        by_jp.setdefault(norm_jp(r["jp"]), r)
        by_kana.setdefault(norm_kana(r["kana"]), []).append(r)
    return by_jp, by_kana


def classify(row: dict, by_jp: dict, by_kana: dict) -> tuple[str, dict | None]:
    """exact | reading_diff | kana_only | missing, plus the Claude row."""
    jp, rd = norm_jp(row["jp"]), norm_kana(row["reading"])
    hit = by_jp.get(jp)
    if hit:
        if not rd or not hit.get("kana") or norm_kana(hit["kana"]) == rd:
            return "exact", hit
        return "reading_diff", hit
    if rd and rd in by_kana:
        return "kana_only", by_kana[rd][0]
    return "missing", None


def exact_day_matches(word: str, kana: str, meaning: str, rows: dict[str, list[dict]]) -> list[dict]:
    """Day 1–3 list entries matching word + reading + meaning (safe for known sync)."""
    jp, rd = norm_jp(word), norm_kana(kana)
    out = []
    for key in ("day1", "day2", "day3syn"):
        for row in rows[key]:
            if norm_jp(row["jp"]) == jp and norm_kana(row["reading"]) == rd \
                    and meaning_compatible(row["meaning"], meaning):
                out.append(row)
    return out


def any_day_word(word: str, kana: str, rows: dict[str, list[dict]]) -> list[dict]:
    """Day 1–3 rows (incl. usage stems) with same word + reading, meaning not checked."""
    jp, rd = norm_jp(word), norm_kana(kana)
    return [r for rs in rows.values() for r in rs
            if norm_jp(r["jp"]) == jp and (not r["reading"] or norm_kana(r["reading"]) == rd)]
