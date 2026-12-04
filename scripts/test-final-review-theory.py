"""Check theory-only provenance, Mondai grouping and rendered navigation."""
from pathlib import Path
from html.parser import HTMLParser
import json

root = Path(__file__).resolve().parent.parent
data = json.loads((root / 'scripts/data/final-review-reading-listening-theory.json').read_text())
assert data['includes_exercises'] is False
assert data['includes_source_pdf'] is False
sources = {s['id']:s['pages'] for s in data['sources']}
assert len(sources) == 5
cards = [c for g in data['groups'] for c in g['cards']]
assert len(cards) == len({c['id'] for c in cards}) == 12
seen = set()
for c in cards:
    assert c['title'] and c['summary'] and len(c['steps']) >= 3
    assert not {'choices','correct_answer','choice_analyses','star','exercise','example'} & c.keys()
    for ref in c['sources']:
        seen.add(ref['document_id'])
        assert ref['document_id'] in sources
        assert all(isinstance(p,int) and 1 <= p <= sources[ref['document_id']] for p in ref['pages'])
assert seen == sources.keys()
assert [c['mondai'] for c in data['groups'][1]['cards']] == [4,5,6,7]
assert [c['mondai'] for c in data['groups'][2]['cards']] == [1,2,3,4,5]
# Match real parentage, not a string count: every card belongs to the right section.
class Check(HTMLParser):
    def __init__(self):
        super().__init__();self.sections=[];self.found={};self.links=set()
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='section':self.sections.append(a.get('id'))
        if tag=='details' and 'review-theory-card' in a.get('class','').split():self.found[a['id']]=self.sections[-1]
        if tag=='a':self.links.add(a.get('href'))
    def handle_endtag(self,tag):
        if tag=='section':self.sections.pop()
parser=Check();parser.feed((root/'exam-final-review.html').read_text())
for c in cards:
    assert parser.found[c['id']] == ('sec-listening' if c['id'].startswith('theory-listening-') else 'sec-tech')
    assert '#'+c['id'] in parser.links
assert 'source_printed' not in json.dumps(data)
print('test-final-review-theory PASS: 12 theory cards, 5 sources, reading 4–7/listening 1–5, no exercises')

# Each phrase row renders all three fields; ambiguous signals require context notes.
phrase_groups = [g for c in cards for g in c.get('phrase_groups', [])]
phrase_rows = [r for g in phrase_groups for r in g['rows']]
assert len(phrase_groups) == 26
assert len(phrase_rows) == 103
for g in phrase_groups:
    assert g['title'] and g['rows']
    for row in g['rows']:
        assert set(row) == {'jp','meaning_vi','note_vi'}
        assert all(isinstance(v,str) and v.strip() for v in row.values())
class Tables(HTMLParser):
    def __init__(self):
        super().__init__();self.cells=[];self.current=None;self.text=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='td' and a.get('data-label') in ['Cụm từ','Nghĩa','Lưu ý']:
            self.current=a['data-label'];self.text=[]
    def handle_data(self,data):
        if self.current:self.text.append(data)
    def handle_endtag(self,tag):
        if tag=='td' and self.current:
            self.cells.append((self.current,''.join(self.text)));self.current=None
parsed=Tables();parsed.feed((root/'exam-final-review.html').read_text())
expected=[]
for r in phrase_rows:expected += [('Cụm từ',r['jp']),('Nghĩa',r['meaning_vi']),('Lưu ý',r['note_vi'])]
assert parsed.cells == expected, 'missing, escaped incorrectly or reordered phrase fields'
byid = {c['id']:c for c in cards}
m1 = ' '.join(r['jp'] for g in byid['theory-listening-m1']['phrase_groups'] for r in g['rows'])
for phrase in ['はじめに','今すぐ','後回し','申し訳ないんですが','てくれない','たらどう','ておこうか','必要','頼むね','なくてもかまいません','そうかな','そのまま']:
    assert phrase in m1, phrase
assert byid['theory-reading-m7'].get('phrase_note')
assert not byid['theory-reading-m7'].get('phrase_groups'), 'do not invent a source phrase table'
print('test-mondai-phrase-tables PASS: 26 groups, 103 rows, all three columns and context notes')

# The mobile block-table layout must also reset the caption's table-caption role.
css = (root / 'exam-final-review.css').read_text()
mobile = css.split('@media screen and (max-width:600px) {')[1].split('\n}')[0]
assert '.review-phrase-table caption { display:block; width:100%;' in mobile
assert 'word-break:normal; overflow-wrap:normal;' in mobile
print('test-mobile-phrase-caption PASS: full-width block caption in mobile media only')
