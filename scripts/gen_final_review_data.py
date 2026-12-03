#!/usr/bin/env python3
"""One-shot: export final-review bundle + compiled quiz (run locally with N3_CLAUDE_ANALYSIS_DIR)."""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from claude_exam_lib import (  # noqa: E402
    claude_dir,
    day_rows,
    exact_day_matches,
    load_csv,
    load_json,
    load_priority,
    load_questions,
    short_ref,
    upper_hv,
)

DATA = ROOT / "scripts" / "data"

# New stems / choices only — not verbatim from third-party exam PDFs.
COMPILED: dict[str, dict] = {
    "2015-T07#19": {
        "stem_jp": "熱が出たので、明日の美容院の予約を（　）した。",
        "stem_gloss_vi": "Vì bị sốt nên tôi đã hủy lịch hẹn salon ngày mai.",
        "choices": ["キャンセル", "コピー", "サイン", "ノック"],
        "correct_key": "1",
    },
    "2015-T07#28": {
        "stem_jp": "一日中歩いたので、本当にくたびれた。",
        "stem_gloss_vi": "Vì đi bộ cả ngày nên tôi thật sự mệt.",
        "choices": ["疲れた", "困った", "眠かった", "恥ずかしかった"],
        "correct_key": "1",
        "subtype_hint": "synonym_mcq",
        "target": "くたびれた",
    },
    "2016-T12#19": {
        "stem_jp": "山田さんが会社を辞めるという（　）を聞いた。",
        "stem_gloss_vi": "Tôi nghe tin đồn anh Yamada nghỉ công ty.",
        "choices": ["うわさ", "宣伝", "うそ", "冗談"],
        "correct_key": "1",
    },
    "2017-T07#8": {
        "stem_jp": "夏休みに＿過去＿の写真を見返した。",
        "stem_gloss_vi": "Trong kỳ nghỉ hè tôi xem lại ảnh quá khứ.",
        "choices": ["かこ", "かきょ", "かこう", "かきょう"],
        "correct_key": "1",
        "subtype_hint": "kanji_reading_mcq",
        "target": "過去",
    },
    "2018-T07#16": {
        "stem_jp": "将来の自分の姿を（　）してみた。",
        "stem_gloss_vi": "Tôi thử hình dung bản thân trong tương lai.",
        "choices": ["想像", "観察", "期待", "確認"],
        "correct_key": "1",
    },
    "2018-T07#24": {
        "stem_jp": "荷物が落ちないよう、袋の口を（　）結んだ。",
        "stem_gloss_vi": "Để đồ không rơi, tôi buộc miệng túi chặt.",
        "choices": ["はっきり", "しっかり", "ぐっすり", "そっくり"],
        "correct_key": "2",
    },
    "2019-T07#15": {
        "stem_jp": "先生の部屋に入る前に、ドアを（　）してください。",
        "stem_gloss_vi": "Trước khi vào phòng giáo viên, hãy gõ cửa.",
        "choices": ["スタート", "サイン", "ノック", "カット"],
        "correct_key": "3",
    },
    "2019-T07#17": {
        "stem_jp": "田中さんはいつも（　）を言って、みんなを笑わせる。",
        "stem_gloss_vi": "Anh Tanaka luôn nói đùa làm mọi người cười.",
        "choices": ["冗談", "感想", "文句", "意見"],
        "correct_key": "1",
    },
    "2019-T12#27": {
        "stem_jp": "母は今、＿キッチン＿で料理をしています。",
        "stem_gloss_vi": "Mẹ đang nấu ăn trong bếp.",
        "choices": ["廊下", "居間", "玄関", "台所"],
        "correct_key": "4",
        "subtype_hint": "synonym_mcq",
        "target": "キッチン",
    },
    "2020-T12#3": {
        "stem_jp": "この海岸には＿岩＿がたくさんある。",
        "stem_gloss_vi": "Bờ biển này có nhiều đá.",
        "choices": ["かい", "いわ", "すな", "どろ"],
        "correct_key": "2",
        "target": "岩",
    },
    "2020-T12#8": {
        "stem_jp": "旅行中なので、しばらく＿留守＿にします。",
        "stem_gloss_vi": "Đang đi du lịch nên nhà sẽ không có người một thời gian.",
        "choices": ["るす", "るしゅ", "りゅうす", "りゅうしゅ"],
        "correct_key": "1",
        "target": "留守",
    },
    "2020-T12#22": {
        "stem_jp": "二つのプランを（　）してから、安いほうを選んだ。",
        "stem_gloss_vi": "Tôi so sánh hai kế hoạch rồi chọn bản rẻ hơn.",
        "choices": ["競争", "選択", "区別", "比較"],
        "correct_key": "4",
    },
    "2021-T07#6": {
        "stem_jp": "＿努力＿することは、成功のために大切だ。",
        "choices": ["どうりょく", "とうりょく", "どりょく", "とりょく"],
        "correct_key": "3",
        "target": "努力",
    },
    "2021-T07#13": {
        "stem_jp": "お皿は＿かさねて＿棚にしまってください。",
        "choices": ["整れて", "列れて", "階ねて", "重ねて"],
        "correct_key": "4",
        "target": "かさねて",
    },
    "2021-T07#18": {
        "stem_jp": "朝6時に起きるよう、アラームを（　）した。",
        "stem_gloss_vi": "Tôi đặt báo thức để dậy lúc 6 giờ.",
        "choices": ["スタート", "セット", "ストップ", "マーク"],
        "correct_key": "2",
    },
    "2021-T07#20": {
        "stem_jp": "このケーキを作る（　）を教えてください。",
        "stem_gloss_vi": "Hãy chỉ cho tôi nguyên liệu làm bánh này.",
        "choices": ["資源", "材料", "部品", "原因"],
        "correct_key": "2",
    },
    "2021-T07#38": {
        "stem_jp": "学生に（　）、一番大切なのは健康だと思う。",
        "stem_gloss_vi": "Đối với sinh viên, tôi nghĩ quan trọng nhất là sức khỏe.",
        "choices": ["とって", "ついて", "よって", "対して"],
        "correct_key": "1",
        "target": "（　）",
    },
    "2021-T07#53": {
        "subtype_hint": "star_rearrange",
        "stem_jp": "この山は、上から＿＿＿＿＿＿＿＿★＿＿＿＿「富士山」と呼ばれています。",
        "stem_gloss_vi": "Ngọn núi này được gọi là Fuji vì nhìn từ trên giống hình núi.",
        "choices": ["形", "に見えることから", "雪のような", "見ると"],
        "correct_key": "1",
        "star_position": 3,
        "correct_order": ["4", "3", "1", "2"],
        "completed_jp": "この山は、上から見ると雪のような形に見えることから「富士山」と呼ばれています。",
        "completed_vi": "Ngọn núi này được gọi là Fuji vì nhìn từ trên thấy giống hình núi phủ tuyết.",
        "grammar_points": ["見える", "ことから"],
    },
    "2021-T12#5": {
        "stem_jp": "試験の結果は、メールで通知します。",
        "stem_gloss_vi": "Kết quả thi sẽ được thông báo qua email.",
        "choices": ["つうち", "つうし", "とおち", "つち"],
        "correct_key": "1",
        "target": "通知",
    },
    "2021-T12#6": {
        "stem_jp": "庭に＿生えた＿草を抜いた。",
        "stem_gloss_vi": "Tôi nhổ cỏ mọc trong vườn.",
        "choices": ["はえた", "せいえた", "しょうえた", "うえた"],
        "correct_key": "1",
        "target": "生えた",
    },
    "2021-T12#12": {
        "stem_jp": "銀行にお金を＿あずけ＿に行きます。",
        "choices": ["預け", "借け", "替け", "貯け"],
        "correct_key": "1",
        "target": "あずけ",
    },
    "2021-T12#37": {
        "stem_jp": "長い間工事していたマンションが、昨日（　）完成した。",
        "stem_gloss_vi": "Chung cư thi công lâu ngày cuối cùng cũng hoàn thành hôm qua.",
        "choices": ["ずっと", "今にも", "次第に", "ついに"],
        "correct_key": "4",
    },
    "2023-T07#6": {
        "stem_jp": "来月、＿夫婦＿で温泉旅行に行く予定だ。",
        "choices": ["ふうふう", "ふうふ", "ふいふう", "ふふ"],
        "correct_key": "2",
        "target": "夫婦",
    },
    "2023-T07#7": {
        "stem_jp": "留守の間、宅配便が届いたようだ。",
        "stem_gloss_vi": "Có vẻ gói hàng đã đến khi không có người nhà.",
        "choices": ["るしゅ", "るす", "りゅうす", "りゅうしゅ"],
        "correct_key": "2",
        "target": "留守",
    },
    "2023-T07#12": {
        "stem_jp": "会議は＿かならず＿10時に始まります。",
        "choices": ["確ず", "要ず", "必ず", "直ず"],
        "correct_key": "3",
        "target": "かならず",
    },
    "2023-T07#14": {
        "stem_jp": "＿やっきょく＿は、この角を曲がったところです。",
        "choices": ["薬局", "薬曲", "楽局", "楽曲"],
        "correct_key": "1",
        "target": "やっきょく",
    },
    "2023-T07#16": {
        "stem_jp": "疲れている日は、料理を作るのが（　）のでテイクアウトにする。",
        "choices": ["だらしない", "めんどうくさい", "くわしい", "にくらしい"],
        "correct_key": "2",
    },
    "2023-T07#17": {
        "stem_jp": "昨夜寝不足なので、会議中何度も（　）が出た。",
        "choices": ["しゃっくり", "くしゃみ", "せき", "あくび"],
        "correct_key": "4",
    },
    "2023-T12#2": {
        "stem_jp": "オリンピックに出場する＿選手＿が揃った。",
        "choices": ["ぜんしゅ", "せんしゅう", "せんしゅ", "ぜんしゅう"],
        "correct_key": "3",
        "target": "選手",
    },
    "2023-T12#11": {
        "stem_jp": "玉ねぎを＿こまかく＿切ってください。",
        "choices": ["角かく", "平かく", "丸かく", "細かく"],
        "correct_key": "4",
        "target": "こまかく",
    },
    "2024-T07#3": {
        "stem_jp": "荷物は机の＿横＿に置いてください。",
        "choices": ["よこ", "そば", "となり", "ゆか"],
        "correct_key": "1",
        "target": "横",
    },
    "2024-T07#5": {
        "stem_jp": "図書館で借りた本を＿返しました＿。",
        "choices": ["わかしました", "もどしました", "かしました", "かえしました"],
        "correct_key": "4",
        "target": "返しました",
    },
    "2024-T07#17": {
        "stem_jp": "マラソン中、足が痛くても（　）して走り続けた。",
        "choices": ["我慢", "苦労", "遠慮", "努力"],
        "correct_key": "1",
    },
    "2025-T07#5": {
        "stem_jp": "ゆっくり＿呼吸＿をしてください。",
        "choices": ["こきょう", "こきゅう", "こうきゅう", "こうきょう"],
        "correct_key": "2",
        "target": "呼吸",
    },
    "2025-T07#7": {
        "stem_jp": "道に迷って、少し＿困って＿いるようだ。",
        "choices": ["まよって", "おこって", "こまって", "だまって"],
        "correct_key": "3",
        "target": "困って",
    },
    "2025-T07#18": {
        "stem_jp": "最後の一点を取られて試合に負け、とても（　）。",
        "choices": ["くやしかった", "まずしかった", "ゆるかった", "ずるかった"],
        "correct_key": "1",
    },
    "2025-T07#24": {
        "stem_jp": "人気店の前には、開店待ちの長い（　）ができていた。",
        "choices": ["帯", "線", "列", "壁"],
        "correct_key": "3",
    },
    "2025-T07#29": {
        "stem_jp": "日本に来てから、もう一週間＿たちました＿。",
        "choices": ["待ちました", "続けました", "休みました", "過ぎました"],
        "correct_key": "4",
        "subtype_hint": "synonym_mcq",
        "target": "たちました",
    },
    "2025-T12#18": {
        "stem_jp": "彼は面白い（　）を言う人だ。",
        "choices": ["感想", "文句", "冗談", "自慢"],
        "correct_key": "3",
    },
    "2026-T07#12": {
        "stem_jp": "プレゼントを早く＿つつんで＿ください。",
        "choices": ["運んで", "結んで", "包んで", "選んで"],
        "correct_key": "3",
        "target": "つつんで",
    },
    "2026-T07#17": {
        "stem_jp": "最近、洗濯機の（　）が悪くて困っている。",
        "choices": ["環境", "調子", "事情", "都合"],
        "correct_key": "2",
    },
    "2026-T07#21": {
        "stem_jp": "自転車に乗るときは、ハンドルを（　）握ってください。",
        "choices": ["ぴったり", "しっかり", "はっきり", "うっかり"],
        "correct_key": "2",
    },
    "2026-T07#28": {
        "stem_jp": "このくつは、＿サイズ＿が合わない。",
        "choices": ["色", "重さ", "大きさ", "形"],
        "correct_key": "3",
        "subtype_hint": "synonym_mcq",
        "target": "サイズ",
    },
}

KANJI_RE = re.compile(r"[\u3400-\u9fff々]")


def simple_ruby(stem: str, target: str | None = None) -> list[dict]:
    """Minimal ruby: kanji runs without reading (validator allows segments without reading)."""
    segs: list[dict] = []
    buf = ""
    for ch in stem:
        if KANJI_RE.match(ch):
            if buf:
                segs.append({"text": buf})
                buf = ""
            buf += ch
        else:
            if buf and all(KANJI_RE.match(c) for c in buf):
                segs.append({"text": buf})
                buf = ""
            elif buf:
                segs.append({"text": buf})
                buf = ""
            buf += ch
    if buf:
        segs.append({"text": buf})
    return segs


def subtype_for(row: dict, hint: str | None) -> str:
    if hint:
        return hint
    st = row.get("subtype") or ""
    if st == "漢字読み":
        return "kanji_reading_mcq"
    if st == "表記":
        return "kanji_writing_mcq"
    if st == "言い換え類義":
        return "synonym_mcq"
    return "vocab_mcq"


def build_quiz_items(cdir) -> list[dict]:
    rows = load_csv(cdir, "item_reuse.csv")
    questions = load_questions(cdir)
    items: list[dict] = []
    n = 0
    for row in rows:
        if row.get("reuse_type") == "P_passage":
            continue
        qid = row["question_id"]
        ref = short_ref(qid)
        pack = COMPILED.get(ref)
        if not pack:
            raise SystemExit(f"Missing COMPILED entry for {ref}")
        n += 1
        subtype = subtype_for(row, pack.get("subtype_hint"))
        stem = pack["stem_jp"]
        choices = pack["choices"]
        correct_key = str(pack["correct_key"])
        correct_text = choices[int(correct_key) - 1]
        target = pack.get("target") or row.get("target") or ""
        hist_src = row.get("prev_answer_source") or row.get("answer_source") or ""
        item = {
            "id": f"final-review-q-{ref.replace('#', '-')}",
            "type": "practice",
            "subtype": subtype,
            "question_number": n,
            "stem_jp": stem,
            "stem_ruby": simple_ruby(stem, target),
            "stem_gloss_vi": pack.get("stem_gloss_vi", ""),
            "target": target or correct_text,
            "choices": [{"key": str(i + 1), "text_jp": c} for i, c in enumerate(choices)],
            "correct_answer": correct_key,
            "answer_source": "ai_compiled",
            "content_origin": "compiled_practice",
            "historical_answer_source": hist_src,
            "exam_refs": [ref, short_ref(row.get("reused_from") or "")],
            "reuse_type": row.get("reuse_type"),
            "explanation": (
                f"Câu luyện tập biên soạn (không phải đề gốc).\n"
                f"Đáp án: {correct_key}. {correct_text}.\n"
                f"Tham chiếu: {ref} ← {short_ref(row.get('reused_from') or '')}.\n"
                f"Nguồn đáp án câu gốc (tham khảo): {hist_src}."
            ),
            "explanation_source": "compiled",
            "choice_analyses": [],
            "answer_details": [],
            "source_notes": [
                "Câu luyện tập biên soạn; không chấm theo key đề gốc.",
                f"Tham chiếu lịch sử: {ref}.",
            ],
        }
        for i, c in enumerate(choices, start=1):
            status = "correct" if str(i) == correct_key else "wrong"
            item["choice_analyses"].append(
                {
                    "key": str(i),
                    "text_jp": c,
                    "status": status,
                    "reason_vi": "Đáp án biên soạn." if status == "correct" else "Không phải đáp án.",
                }
            )
        if subtype == "star_rearrange":
            star = int(pack["star_position"])
            item["star_position"] = star
            item["correct_order"] = [str(x) for x in pack["correct_order"]]
            item["completed_jp"] = pack["completed_jp"]
            item["completed_vi"] = pack["completed_vi"]
            item["grammar_points"] = [
                {
                    "pattern": g if isinstance(g, str) else g.get("pattern", ""),
                    "structure": "" if isinstance(g, str) else g.get("structure", ""),
                    "meaning": "" if isinstance(g, str) else g.get("meaning", ""),
                    "notes": None,
                }
                for g in pack["grammar_points"]
            ]
            if str(item["correct_order"][star - 1]) != correct_key:
                raise SystemExit(f"star invariant fail {ref}")
        items.append(item)
    if len(items) != 43:
        raise SystemExit(f"Expected 43 quiz items, got {len(items)}")
    return items


def exam_stats(cdir, key: str) -> dict:
    occ = load_json(cdir, "occurrences.json")["occurrences"]
    exams_seen: set[str] = set()
    tested: set[str] = set()
    distractor: set[str] = set()
    for row in occ:
        if row.get("key") != key and row.get("raw") != key:
            continue
        e = short_ref(row["exam_id"]).replace("jlpt-n3-", "")
        if not e:
            e = row["exam_id"].replace("jlpt-n3-", "")
        exams_seen.add(e)
        role = row.get("role") or ""
        if role == "tested":
            tested.add(e)
        elif role == "distractor":
            distractor.add(e)
    return {
        "exams_appeared": len(exams_seen),
        "exams_tested": len(tested),
        "exams_distractor": len(distractor),
    }


def main() -> None:
    cdir = claude_dir()
    audit_path = ROOT / "_work" / "audit" / "report.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.is_file() else {}
    priority = load_priority(cdir)
    rows_day = day_rows()
    vocab_rank = load_csv(cdir, "priority_vocab.csv")

    top100 = []
    for row in priority["vocab_top"]:
        sync = exact_day_matches(row["jp"], row["kana"], row["meaning_vi"], rows_day)
        sync_targets = [
            {"topic": s["topic"], "entry": s["entry"], "id": s["id"]}
            for s in sync
            if s.get("entry")
        ]
        top100.append(
            {
                "rank": int(row["rank"]),
                "jp": row["jp"],
                "kana": row["kana"],
                "hanviet": upper_hv(row.get("hanviet") or ""),
                "meaning_vi": row["meaning_vi"],
                "tier": row["tier"],
                "n_exams_direct": int(row.get("n_exams_direct") or 0),
                "last_exam": short_ref(row.get("last_exam") or ""),
                "in_day13": bool(sync_targets),
                "sync_targets": sync_targets,
                "is_new_to_day": not sync_targets,
                "stats": exam_stats(cdir, row["jp"]),
            }
        )

    missing_jp = {m.get("jp") for m in (audit.get("top100_missing") or []) if isinstance(m, dict)}
    missing_kana = {m.get("kana") for m in (audit.get("top100_missing") or []) if isinstance(m, dict)}
    for row in top100:
        row["missing_from_day"] = row["jp"] in missing_jp or row["kana"] in missing_kana

    top300_verified = []
    for row in vocab_rank:
        rank = int(row["rank"])
        if rank <= 100 or rank > 300:
            continue
        sync = exact_day_matches(row["jp"], row["kana"], row["meaning_vi"], rows_day)
        if not sync:
            continue
        top300_verified.append(
            {
                "rank": rank,
                "jp": row["jp"],
                "kana": row["kana"],
                "hanviet": upper_hv(row.get("hanviet") or ""),
                "meaning_vi": row["meaning_vi"],
                "sync_targets": [
                    {"topic": s["topic"], "entry": s["entry"], "id": s["id"]} for s in sync if s.get("entry")
                ],
            }
        )

    reuse_meta = []
    for row in load_csv(cdir, "item_reuse.csv"):
        if row.get("reuse_type") == "P_passage":
            continue
        reuse_meta.append(
            {
                "ref": short_ref(row["question_id"]),
                "reuse_type": row["reuse_type"],
                "target": row.get("target"),
                "reused_from": short_ref(row.get("reused_from") or ""),
                "answer_source": row.get("answer_source"),
                "prev_answer_source": row.get("prev_answer_source"),
            }
        )

    bundle = {
        "schema_version": "1.0",
        "produced_at": datetime.now(timezone.utc).isoformat(),
        "top100": top100,
        "top100_missing_count": len(missing_jp),
        "top100_exact_sync_count": int(audit.get("top100_exact_sync") or 0),
        "top300_verified": top300_verified,
        "grammar_top10": priority["grammar_top"][:10],
        "grammar_confusable": priority["grammar_confusable_pairs"][:12],
        "kanji_trap_rules": [
            "Bốn phương án thường kết hợp có/không ゛ và trường âm — nhớ đúng từng mora.",
            "Bẫy hay gặp: đổi âm một chữ trong từ ghép, giữ phần còn lại.",
            "表記: phương án sai là từ không tồn tại hoặc ghép chữ cùng âm On.",
        ],
        "yoho_trap_top5": priority.get("yoho_trap_top", [])[:5],
        "techniques": {
            "dokkai": [
                "Đáp án đúng thường diễn đạt lại, không copy từ trong bài.",
                "Đọc 1–2 câu trước/sau chỗ gạch chân.",
            ],
            "choukai": [
                "Sau けど・でも・じゃあ thường có quyết định cuối.",
                "Ôn kính ngữ cơ bản: くださる, いらっしゃる, 伺う.",
            ],
            "chung": [
                "Vị trí đáp án 1–4 phân bố đều — không đoán theo vị trí.",
            ],
        },
        "reuse_meta": reuse_meta,
        "disclaimer": "Tài liệu ôn từ phân tích 32 kỳ; không phải dự đoán đề. Câu luyện tập là biên soạn.",
    }

    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "final-review-bundle.json").write_text(
        json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    quiz_items = build_quiz_items(cdir)
    (DATA / "final-review-compiled.json").write_text(
        json.dumps({"items": quiz_items}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote bundle top100={len(top100)} top300v={len(top300_verified)} quiz={len(quiz_items)}")


if __name__ == "__main__":
    main()