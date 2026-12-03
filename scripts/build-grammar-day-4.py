#!/usr/bin/env python3
"""Build Ngày 4 — 50 ngữ pháp trọng điểm + quiz biên soạn."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "scripts" / "data" / "grammar-day-4-source.json"
DATA = ROOT / "study-data"

SEARCH: dict[str, list[str]] = {
    "ても/でも": ["ても", "でも"],
    "でも/けれども/だが": ["けれども", "だが", "しかし"],
    "てしまう/ちゃう": ["てしま", "ちゃう"],
    "そうだ 様態": ["そうだ", "様態"],
    "なら": ["～なら", "なら"],
    "ようになる": ["ようになる"],
    "ようにする": ["ようにする"],
    "として": ["として"],
    "うちに": ["うちに"],
    "おかげで": ["おかげで"],
    "によって/により": ["によって", "により"],
    "みたい": ["みたい"],
    "に比べて": ["に比べ"],
    "ことにする": ["ことにする"],
    "かもしれない": ["かもしれ"],
    "ず(に)/ないで": ["ずに", "ないで"],
    "ばかり": ["ばかり"],
    "ため": ["ために", "ため"],
    "つもり": ["つもり"],
    "はずだ": ["はず"],
    "につれて": ["につれ"],
    "てもいい": ["てもいい"],
    "において": ["において"],
    "に対して": ["に対して"],
    "たびに": ["たびに"],
    "せいで": ["せいで"],
}

GAP: dict[str, dict] = {
    "てくれる/てくださる": {
        "pattern": "～てくれる / ～てくださる",
        "structure": "Vて + くれる / くださる",
        "usage": "Người khác làm việc có lợi cho mình (くださる lịch sự hơn).",
        "example_jp": "母が料理を作ってくれた。",
        "example_vi": "Mẹ đã nấu cơm cho tôi.",
        "content_source": "textbook_synthesis",
    },
    "させる 使役": {
        "pattern": "～させる",
        "structure": "V未然形 + させる",
        "usage": "Cho/bắt ai làm (使役).",
        "example_jp": "先生は学生に本を読ませた。",
        "example_vi": "Giáo viên cho học sinh đọc sách.",
        "content_source": "textbook_synthesis",
    },
    "だけ(で)": {
        "pattern": "～だけ（で）",
        "structure": "N / Vる + だけ（で）",
        "usage": "Chỉ · chỉ với (đủ để…).",
        "example_jp": "水だけで生きられる。",
        "example_vi": "Có thể sống chỉ với nước.",
        "content_source": "textbook_synthesis",
    },
    "てみる": {
        "pattern": "～てみる",
        "structure": "Vて + みる",
        "usage": "Thử làm xem.",
        "example_jp": "この服、試着してみてもいいですか。",
        "example_vi": "Tôi thử mặc bộ này được không?",
        "content_source": "textbook_synthesis",
    },
    "てもらう/ていただく": {
        "pattern": "～てもらう / ～ていただく",
        "structure": "Vて + もらう / いただく",
        "usage": "Nhờ ai làm cho mình (いただく kính ngữ).",
        "example_jp": "友達に手伝ってもらった。",
        "example_vi": "Tôi nhờ bạn giúp.",
        "content_source": "textbook_synthesis",
    },
    "ていく/てくる": {
        "pattern": "～ていく / ～てくる",
        "structure": "Vて + いく / くる",
        "usage": "Tiếp diễn về sau / dần đến hiện tại.",
        "example_jp": "これから寒くなっていきます。",
        "example_vi": "Từ giờ trời sẽ dần lạnh.",
        "content_source": "textbook_synthesis",
    },
    "尊敬動詞": {
        "pattern": "尊敬語（動詞）",
        "structure": "いらっしゃる・なさる・くださる 等",
        "usage": "Nâng cao hành động của người trên.",
        "example_jp": "先生がいらっしゃいます。",
        "example_vi": "Thầy đang có mặt.",
        "content_source": "textbook_synthesis",
    },
    "謙譲動詞": {
        "pattern": "謙譲語（動詞）",
        "structure": "伺う・参る・いたす 等",
        "usage": "Hạ thấp hành động của bản thân.",
        "example_jp": "後で伺います。",
        "example_vi": "Sau tôi sẽ ghé (kính ngữ).",
        "content_source": "textbook_synthesis",
    },
    "させられる 使役受身": {
        "pattern": "～させられる",
        "structure": "V未然形 + させられる",
        "usage": "Bị bắt / được cho phép làm.",
        "example_jp": "上司に残業させられた。",
        "example_vi": "Tôi bị sếp bắt làm thêm giờ.",
        "content_source": "textbook_synthesis",
    },
    "ことがある/ことができる": {
        "pattern": "～ことがある / ～ことができる",
        "structure": "Vる + ことがある／できる",
        "usage": "Thỉnh thoảng · có thể làm.",
        "example_jp": "たまに夜更かしすることがある。",
        "example_vi": "Thỉnh thoảng tôi thức khuya.",
        "content_source": "textbook_synthesis",
    },
    "すぎる": {
        "pattern": "～すぎる",
        "structure": "語幹 + すぎる",
        "usage": "Quá mức.",
        "example_jp": "食べすぎないようにしている。",
        "example_vi": "Tôi cố không ăn quá nhiều.",
        "content_source": "textbook_synthesis",
    },
    "てから": {
        "pattern": "～てから",
        "structure": "Vて + から",
        "usage": "Sau khi làm xong A thì B.",
        "example_jp": "手を洗ってから食べましょう。",
        "example_vi": "Rửa tay rồi hãy ăn.",
        "content_source": "textbook_synthesis",
    },
    "ないと": {
        "pattern": "～ないと",
        "structure": "Vない + と",
        "usage": "Phải · nếu không thì (colloquial).",
        "example_jp": "もうすぐ出ないと遅刻する。",
        "example_vi": "Không đi ngay sẽ trễ.",
        "content_source": "textbook_synthesis",
    },
    "という/って": {
        "pattern": "～という / ～って",
        "structure": "N + という／って",
        "usage": "Được gọi là · mang tên.",
        "example_jp": "彼は「天才」という少年だ。",
        "example_vi": "Cậu ấy là cậu bé được gọi là thiên tài.",
        "content_source": "textbook_synthesis",
    },
    "やすい/にくい": {
        "pattern": "～やすい / ～にくい",
        "structure": "語幹 + やすい／にくい",
        "usage": "Dễ / khó làm.",
        "example_jp": "この字は覚えにくい。",
        "example_vi": "Chữ này khó nhớ.",
        "content_source": "textbook_synthesis",
    },
    "ように 目的": {
        "pattern": "～ように（目的）",
        "structure": "Vる／ない + ように",
        "usage": "Để · nhằm (mục đích).",
        "example_jp": "風邪をひかないように気をつけています。",
        "example_vi": "Tôi cẩn thận để không bị cảm.",
        "content_source": "textbook_synthesis",
    },
    "のに 逆接": {
        "pattern": "～のに",
        "structure": "Vる／い／な + のに",
        "usage": "Mặc dù (trái ngược kỳ vọng).",
        "example_jp": "約束したのに来なかった。",
        "example_vi": "Đã hứa mà không đến.",
        "content_source": "textbook_synthesis",
    },
    "ことにしている/ようにしている": {
        "pattern": "～ことにしている",
        "structure": "Vる + ことにしている",
        "usage": "Quy ước thói quen cho bản thân.",
        "example_jp": "毎朝走ることにしている。",
        "example_vi": "Tôi quy ước chạy buổi sáng.",
        "content_source": "textbook_synthesis",
    },
    "てもかまわない": {
        "pattern": "～てもかまわない",
        "structure": "Vて + もかまわない",
        "usage": "…cũng được (xin phép).",
        "example_jp": "ここで写真を撮ってもかまわないですか。",
        "example_vi": "Chụp ảnh ở đây được không?",
        "content_source": "textbook_synthesis",
    },
    "させていただく": {
        "pattern": "～させていただく",
        "structure": "Vさせて + いただく",
        "usage": "Xin phép làm (kính ngữ doanh nghiệp).",
        "example_jp": "資料を拝見させていただきます。",
        "example_vi": "Cho phép tôi được xem tài liệu.",
        "content_source": "textbook_synthesis",
    },
}


def load_corpus() -> list[dict]:
    rows: list[dict] = []
    for path in sorted(DATA.glob("*.json")):
        if path.name in {"topics.json", "collections.json"}:
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        items = doc.get("items") if isinstance(doc, dict) else None
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            pat = str(item.get("pattern") or "")
            kid = str(item.get("knowledge_id") or "")
            if pat or kid.startswith("grammar:"):
                rows.append({**item, "_file": path.name})
    return rows


def pick_textbook(label: str, corpus: list[dict]) -> dict | None:
    keys = SEARCH.get(label) or [label.split("/")[0].split()[0]]
    for key in keys:
        key = key.replace("～", "").strip()
        if not key:
            continue
        for row in corpus:
            pat = row.get("pattern") or ""
            kid = row.get("knowledge_id") or ""
            if key in pat or key in kid:
                return row
    for row in corpus:
        if label.split("/")[0] in str(row.get("pattern", "")):
            return row
    return None


def simple_ruby(jp: str) -> list[dict]:
    return [{"text": jp}]


def make_quiz(rank: int, label: str, meaning: str) -> dict:
    stem = "雨が降っている（　）、サッカーをします。"
    choices = ["ても", "のに", "から", "ので"]
    correct = "1"
    if "逆接" in label or "けれど" in label or "だが" in label:
        stem = "勉強した（　）、テストは合格しなかった。"
        choices = ["のに", "ので", "から", "ても"]
        correct = "1"
    elif "てくれ" in label or "てもら" in label:
        stem = "妹に部屋を掃除（　）もらった。"
        choices = ["して", "した", "する", "させ"]
        correct = "1"
    qid = f"grammar-day-4-q-{rank:02d}"
    return {
        "id": qid,
        "type": "practice",
        "subtype": "vocab_mcq",
        "question_number": rank,
        "stem_jp": stem,
        "stem_ruby": simple_ruby(stem),
        "stem_gloss_vi": f"Luyện mẫu: {meaning}",
        "target": "（　）",
        "choices": [{"key": str(i + 1), "text_jp": c} for i, c in enumerate(choices)],
        "correct_answer": correct,
        "answer_source": "ai_compiled",
        "content_origin": "compiled_practice",
        "pattern_ref": label,
        "explanation": f"Câu biên soạn · mẫu {label} · {meaning}.",
        "choice_analyses": [
            {
                "key": str(i + 1),
                "text_jp": c,
                "status": "correct" if str(i + 1) == correct else "wrong",
                "reason_vi": "Phù hợp mẫu ôn." if str(i + 1) == correct else "Không khớp mẫu trọng điểm.",
            }
            for i, c in enumerate(choices)
        ],
    }


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit("Missing grammar-day-4-source.json")
    meta = json.loads(SOURCE.read_text(encoding="utf-8"))["patterns"]
    corpus = load_corpus()
    items: list[dict] = []
    quiz: list[dict] = []
    for row in meta:
        rank = int(row["rank"])
        label = row["pattern"]
        hit = pick_textbook(label, corpus) or GAP.get(label)
        if not hit:
            hit = {
                "pattern": label,
                "meaning": row.get("meaning_vi") or "",
                "structure": label,
                "usage": "Ôn theo đề N3 (đối chiếu sách giáo trình khi có).",
                "example_jp": "（例文は教材を参照）",
                "example_vi": "Xem thêm mẫu trong giáo trình N3.",
                "content_source": "needs_textbook",
            }
        gid = f"grammar-day-4-{rank:02d}"
        pat = hit.get("pattern") or label
        item = {
            "id": gid,
            "type": "grammar",
            "level": "N3",
            "pattern": pat,
            "meaning": hit.get("meaning") or row.get("meaning_vi") or "",
            "structure": hit.get("structure") or "",
            "usage": hit.get("usage") or "",
            "example_jp": hit.get("example_jp") or "",
            "example_vi": hit.get("example_vi") or "",
            "note": hit.get("note") or "",
            "pattern_ruby": hit.get("pattern_ruby") or simple_ruby(pat),
            "example_ruby": hit.get("example_ruby") or simple_ruby(hit.get("example_jp") or ""),
            "content_source": hit.get("content_source") or hit.get("_file") or "study-data",
            "exam_stats": {
                "n_exams_tested_strict": row.get("n_exams_tested_strict"),
                "n_exams_tested": row.get("n_exams_tested"),
                "n_distractor": row.get("n_distractor"),
                "last_tested": row.get("last_tested"),
            },
            "confusable_with": row.get("confusable_with") or [],
            "needs_verify": hit.get("content_source") == "needs_textbook",
        }
        if row.get("confusable_with"):
            item["note"] = (item.get("note") or "") + (
                " Dễ nhầm: " + " · ".join(row["confusable_with"][:3])
            ).strip()
        items.append(item)
        quiz.append(make_quiz(rank, label, item["meaning"]))
    if len(items) != 50:
        raise SystemExit(f"expected 50, got {len(items)}")
    ts = datetime.now(timezone.utc).isoformat()
    card_doc = {
        "schema_version": "1.0",
        "document_id": "grammar-day-4",
        "title": "Ngày 4 - Ngữ pháp trọng điểm (Top 50)",
        "type": "grammar",
        "level": "N3",
        "item_count": 50,
        "produced_at": ts,
        "producer": "scripts/build-grammar-day-4.py",
        "items": items,
    }
    quiz_doc = {
        "schema_version": "1.0",
        "document_id": "grammar-day-4-quiz",
        "title": "Ngày 4 - Luyện mẫu ngữ pháp",
        "type": "practice",
        "level": "N3",
        "item_count": 50,
        "gradable": True,
        "produced_at": ts,
        "producer": "scripts/build-grammar-day-4.py",
        "items": quiz,
    }
    (DATA / "grammar-day-4.json").write_text(json.dumps(card_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (DATA / "grammar-day-4-quiz.json").write_text(json.dumps(quiz_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote 50 grammar + 50 quiz")


if __name__ == "__main__":
    main()