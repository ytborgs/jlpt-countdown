"""Validate source-position totals, complete extraction, folding and regeneration."""
from pathlib import Path
from html.parser import HTMLParser
import importlib.util,json
root=Path(__file__).resolve().parent.parent
doc=json.loads((root/'scripts/data/final-review-condensed-grammar.json').read_text())
assert doc['source']['scope']=='N3 · 問題1'
assert doc['source']['attachment_pages']==18
assert doc['source']['used_pages']==list(range(5,18))
assert doc['source']['file_published'] is False
assert doc['source']['statistics_status']=='source_claim_not_independently_verified'
assert len(doc['source']['sha256'])==64
assert [len(g['rows']) for g in doc['groups']]==[12,8,6,5,6,5,7,5,7,2,8,6]
assert [g['source_page'] for g in doc['groups']]==list(range(6,18))
assert [g['number'] for g in doc['groups']]==list(range(1,13))
matrix=doc['position_map']['groups']
assert len(matrix)==6 and all(len(g['counts'])==13 for g in matrix)
assert all(sum(g['counts'][i] for g in matrix)==22 for i in range(13))
assert matrix[0]['counts']==[21,12,10,6,1,0,1,0,9,2,1,2,0]
assert matrix[-1]['counts']==[1,3,2,4,9,10,4,3,4,10,6,3,1]
variants=[v for g in doc['groups'] for r in g['rows'] for v in r['variants']]
assert len(variants)==136
for g in doc['groups']:
 for r in g['rows']:
  assert r['pattern'] and isinstance(r['occurrences'],int) and r['occurrences']>=2
  assert 'question_number' not in r
  for v in r['variants']:assert v['pattern'].strip() and v['meaning_vi'].strip()
class Check(HTMLParser):
 def __init__(self):super().__init__();self.summary=False;self.rows=0;self.sections=[];self.groups=[];self.cells=[];self.cell=None
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if t=='section':self.sections.append(a.get('id'))
  if t=='details':
   if a.get('id')=='grammar-condensed-n3':
    assert self.sections[-1]=='sec-grammar';assert 'open' not in a;self.summary=True
   if 'ctnp-group' in a.get('class','').split():assert 'open' not in a;self.groups.append(a['id'])
  if t=='tr' and a.get('class')=='ctnp-variant':self.rows+=1
  if t=='td' and a.get('data-label') in ['Mẫu','Nghĩa mẫu']:self.cell=[]
 def handle_data(self,v):
  if self.cell is not None:self.cell.append(v)
 def handle_endtag(self,t):
  if t=='section':self.sections.pop()
  if t=='td' and self.cell is not None:self.cells.append(''.join(self.cell));self.cell=None
text=(root/'exam-final-review.html').read_text();p=Check();p.feed(text)
assert p.summary and p.rows==136
assert p.groups==[g['id'] for g in doc['groups']]
assert p.cells==[v[k] for v in variants for k in ['pattern','meaning_vi']]
assert text.index('Câu 1</th>')<text.index('Câu 13</th>')<text.index('id="ctnp-n3-group-1"')
spec=importlib.util.spec_from_file_location('build',root/'scripts/build-final-review.py');build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)
assert build.build_html(json.loads(build.BUNDLE.read_text()),json.loads((root/'study-data/final-review-quiz.json').read_text())['items'])==text
assert build.build_css()==(root/'exam-final-review.css').read_text()
css=build.build_css();assert '.ctnp-table caption, .ctnp-table tbody' in css
print('test-final-review-condensed PASS: 77 families, 136 forms, 13 positions × 22, closed inside grammar, generator parity')
