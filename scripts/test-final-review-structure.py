"""Regression: every vocabulary entry must be inside its section's disclosure."""
from html.parser import HTMLParser
from pathlib import Path
import importlib.util
import json

ROOT = Path(__file__).resolve().parent.parent
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.entries = {'top100': [], 'top300': []}
        self.sections = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get('class', '').split()
        if tag == 'section' and attrs.get('id', '').startswith('sec-'):
            self.sections.append(attrs['id'])
        if 'entry' in classes:
            group = attrs['data-section']
            expected = 'sec-' + group
            ancestors = [(t, a) for t, a in self.stack if t == 'section' and a.get('id', '').startswith('sec-')]
            assert ancestors and ancestors[-1][1]['id'] == expected, (attrs['id'], 'outside topic section')
            owner_index = next(i for i, (_, a) in enumerate(self.stack) if a.get('id') == expected)
            owner_children = self.stack[owner_index + 1:]
            assert any(t == 'details' and 'review-section' in a.get('class', '').split() for t, a in owner_children), (attrs['id'], 'outside disclosure')
            assert any('review-section-content' in a.get('class', '').split() for _, a in owner_children), (attrs['id'], 'outside disclosure content')
            self.entries[group].append(attrs['id'])
        if tag not in VOID:
            self.stack.append((tag, attrs))

    def handle_endtag(self, tag):
        if tag not in VOID:
            assert self.stack and self.stack[-1][0] == tag, ('unbalanced HTML', tag, self.stack[-1:] )
            self.stack.pop()


markup = (ROOT / 'exam-final-review.html').read_text()
parser = Structure()
parser.feed(markup)
assert not parser.stack
bundle = json.loads((ROOT / 'scripts/data/final-review-bundle.json').read_text())
for group, rows in [('top100', bundle['top100']), ('top300', bundle['top300_verified'])]:
    assert len(parser.entries[group]) == len(rows)
    assert len(set(parser.entries[group])) == len(rows)
assert len(parser.sections) == 10

spec = importlib.util.spec_from_file_location('builder', ROOT / 'scripts/build-final-review.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
# Nested section and tag-like escaped text must not prematurely end the wrapper.
fixture = '<section class="block" id="sec-example"><h2>Title</h2><section id="one">&lt;/section&gt;</section><section id="two">Two</section></section>'
expected = '<section class="block" id="sec-example"><details class="review-section" open><summary class="review-section-title"><h2>Title</h2></summary><div class="review-section-content"><section id="one">&lt;/section&gt;</section><section id="two">Two</section></div></details></section>'
assert builder.fold_review_sections(fixture) == expected
quiz = json.loads((ROOT / 'study-data/final-review-quiz.json').read_text())['items']
assert builder.build_html(bundle, quiz) == markup, 'generated page differs from generator'
print('test-final-review-structure PASS: all 100 + 144 entries contained; balanced HTML; nested-section regression')
