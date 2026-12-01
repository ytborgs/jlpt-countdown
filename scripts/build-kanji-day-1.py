#!/usr/bin/env python3
"""Build the quiz from the checked review HTML; never infer an answer key."""
from html.parser import HTMLParser
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent.parent

class Node:
    def __init__(self, tag='', attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []
    def find(self, predicate):
        if predicate(self): return self
        for child in self.children:
            if isinstance(child, Node):
                found = child.find(predicate)
                if found: return found
    def all(self, predicate):
        found = [self] if predicate(self) else []
        for child in self.children:
            if isinstance(child, Node): found.extend(child.all(predicate))
        return found
    def has(self, cls): return cls in self.attrs.get('class', '').split()

class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node('root'); self.stack = [self.root]
    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs); self.stack[-1].children.append(node)
        if tag not in {'meta', 'link', 'br', 'img', 'input', 'hr', 'source', 'wbr'}: self.stack.append(node)
    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                self.stack = self.stack[:i]; return
    def handle_data(self, text): self.stack[-1].children.append(text)

def text(node, reading=False):
    if isinstance(node, str): return node
    if node.tag in {'rt', 'rp'}: return ''
    if reading and node.tag == 'ruby':
        rt = node.find(lambda n: n.tag == 'rt')
        if rt: return ''.join(text(child) for child in rt.children)
    return ''.join(text(child, reading) for child in node.children)

def segments(node):
    if isinstance(node, str): return [{'text': node}] if node else []
    if node.tag in {'rt', 'rp'}: return []
    if node.tag == 'ruby':
        base = text(node); rt = node.find(lambda n: n.tag == 'rt')
        reading = ''.join(text(c) for c in rt.children) if rt else ''
        return [{'text': base, **({'reading': reading} if reading else {})}]
    return [seg for child in node.children for seg in segments(child)]

def build():
    source = ROOT / 'exam-kanji-day-1.html'
    tree = Tree(); tree.feed(source.read_text())
    main = tree.root.find(lambda n: n.tag == 'main')
    questions = main.all(lambda n: n.tag == 'section' and n.has('question'))
    assert len(questions) == 215
    items = []
    for index, q in enumerate(questions, 1):
        assert q.attrs['id'] == f'c{index}'
        stem = q.find(lambda n: n.has('stem'))
        jp = next(n for n in stem.children if isinstance(n, Node) and n.attrs.get('lang') == 'ja')
        vi = next(n for n in stem.children if isinstance(n, Node) and n.tag == 'span' and n is not jp)
        target = jp.find(lambda n: n.has('target'))
        assert target, f'Question {index}: missing target'
        target_text = text(target)
        reading_question = bool(re.search(r'[\u3400-\u9fff々]', target_text))
        choices, analyses, answers, answer_details = [], [], [], []
        for key, choice in enumerate(q.all(lambda n: n.tag == 'li'), 1):
            key = str(key)
            content = choice.find(lambda n: n.has('choice-text'))
            source_text = text(content).strip()
            # The review sheet expands kana choices into annotated kanji.
            # Reading questions restore kana from its existing <rt>, not generated readings.
            option = text(content, reading=reading_question).split('·', 1)[0].strip()
            meaning = source_text.split('·', 1)[1].strip() if '·' in source_text else ''
            correct = choice.has('right')
            if correct:
                answers.append(key)
                parts = [part.strip() for part in source_text.split('·')]
                answer_details.append({
                    'key': key, 'kanji_jp': parts[0],
                    'reading': text(content, reading=True).split('·', 1)[0].strip(),
                    'han_viet': parts[1] if len(parts) > 1 else None,
                    'meaning_vi': ' · '.join(parts[2:]) if len(parts) > 2 else None,
                })
            choices.append({'key': key, 'text_jp': option})
            analyses.append({'key': key, 'text_jp': option, 'meaning_vi': meaning,
                             'status': 'correct' if correct else 'wrong',
                             'reason_vi': ('Được đánh dấu ✓ trong tài liệu. ' if correct else 'Không được đánh dấu là đáp án trong tài liệu. ') + source_text})
        assert len(choices) == 4 and answers, f'Question {index}: incomplete choices/key'
        if len(answers) > 1:
            assert len({c['text_jp'] for c in choices if c['key'] in answers}) == 1, f'Question {index}: non-equivalent correct choices'
        notes = [text(n).strip() for n in q.all(lambda n: n.has('note'))]
        stem_jp = text(jp)
        stem_vi = re.sub(r'^→\s*', '', text(vi).strip())
        summary = 'Đáp án theo tài liệu: ' + ' / '.join(c['key'] + '. ' + c['text_jp'] for c in choices if c['key'] in answers) + '.'
        summary += '\nCâu: ' + stem_jp + '\nDịch: ' + stem_vi
        if notes: summary += '\n' + '\n'.join(notes)
        item = {'id': f'kanji-day-1-q-{index:03d}', 'type': 'practice',
                'subtype': 'kanji_reading_mcq' if reading_question else 'kanji_writing_mcq',
                'question_number': index, 'stem_jp': stem_jp, 'stem_ruby': segments(jp),
                'target': target_text, 'choices': choices, 'correct_answer': answers[0],
                'answer_source': 'provided_html_annotation',
                'explanation': summary, 'explanation_source': 'provided_html',
                'choice_analyses': analyses, 'answer_details': answer_details, 'source_notes': notes,
                'source_anchor': './exam-kanji-day-1.html#' + q.attrs['id']}
        if len(answers) > 1: item['correct_answers'] = answers
        assert ''.join(s['text'] for s in item['stem_ruby']) == stem_jp
        items.append(item)
    data = {'schema_version': '1.0', 'document_id': 'kanji-day-1-quiz',
            'title': 'Kanji ngày 1 · Ôn nhanh', 'type': 'practice', 'level': 'N3',
            'source_file': 'VODI_215_KANJI_N3.html', 'source_path': './exam-kanji-day-1.html',
            'source_content_sha256': hashlib.sha256(text(main).encode()).hexdigest(),
            'content_source': 'provided_html', 'item_count': len(items),
            'notes': ['Đáp án và chú giải lấy từ HTML được cung cấp; không gán official JLPT.',
                      '5 câu có lựa chọn trùng: chấp nhận mọi phương án được đánh dấu đúng trong tài liệu.',
                      'Câu đọc Kanji dùng âm đọc từ ruby của lựa chọn; câu viết Kanji giữ chữ gốc.'],
            'items': items}
    (ROOT / 'study-data/kanji-day-1-quiz.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print(f'Built {len(items)} questions; {sum(len(i.get("correct_answers", [])) > 1 for i in items)} duplicate-answer questions')

if __name__ == '__main__': build()
