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
