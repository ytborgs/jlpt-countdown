#!/usr/bin/env python3
"""Discover canonical quiz documents and source-only display facts. No answer edits."""
import re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import html
import hashlib
import json
import unicodedata

ROOT = Path(__file__).resolve().parent.parent
GROUPS = [
    ('kanji', 'Kanji'), ('vocab', 'Từ vựng · Cách dùng từ'),
    ('synonyms', 'Đồng nghĩa · Gần nghĩa'), ('grammar', 'Ngữ pháp · Bài ★'),
    ('reading', 'Đọc hiểu'), ('mixed', 'Đề tổng hợp · Câu khó'), ('listening', 'Nghe hiểu'),
]
SHEETS = {'kanji-day-1-quiz':'exam-kanji-day-1.html', 'vocab-day-2-quiz':'exam-vocab-day-2-quiz.html',
          'synonym-day-3-quiz':'exam-synonym-day-3-quiz.html', 'usage-day-3-quiz':'exam-usage-day-3.html'}

def questions(value):
    if isinstance(value, dict):
        if isinstance(value.get('choices'), list) and value['choices']:
            yield value
        else:
            for k, child in value.items():
                if k not in ('choices', 'choice_analyses'): yield from questions(child)
    elif isinstance(value, list):
        for child in value: yield from questions(child)

def answer_keys(q):
    # Follow the study contract, and the listening page's accepted-answer contract.
    keys = q.get('accepted_answers', q.get('correct_answers'))
    if not isinstance(keys, list): keys = [] if q.get('correct_answer') is None else [q['correct_answer']]
    valid = {str(c['key']) for c in q['choices']}
    return list(dict.fromkeys(map(str, keys))) if keys and all(str(k) in valid for k in keys) else []

class Node:
    def __init__(self, tag='', attrs=()): self.tag=tag; self.attrs=dict(attrs); self.children=[]
    def all(self, predicate):
        if predicate(self): yield self
        for c in self.children:
            if isinstance(c, Node): yield from c.all(predicate)
    def text(self): return ''.join(c.text() if isinstance(c,Node) else c for c in self.children)
    def has(self, cls): return cls in self.attrs.get('class','').split()

class Tree(HTMLParser):
    def __init__(self, content):
        super().__init__(convert_charrefs=True); self.root=Node(); self.stack=[self.root]; self.feed(content)
    def handle_starttag(self,t,a):
        n=Node(t,a);self.stack[-1].children.append(n)
        if t not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:self.stack.append(n)
    def handle_endtag(self,t):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==t:del self.stack[i:];break
    def handle_data(self,s):self.stack[-1].children.append(s)

def segments(node):
    result=[]
    def walk(n):
        if isinstance(n,str):result.append({'text':n});return
        if n.tag in ('rt','rp'):return
        if n.tag=='ruby':
            base=''.join(c if isinstance(c,str) else ''.join(x.text() for x in [c] if x.tag not in ('rt','rp')) for c in n.children)
            reading=''.join(c.text() for c in n.children if isinstance(c,Node) and c.tag=='rt')
            if base:result.append({'text':base,**({'reading':reading} if reading else {})})
            return
        for c in n.children:walk(c)
    walk(node)
    # Day 1's choice-text includes a VI tail after the Japanese/ruby word.
    cut=''.join(s['text'] for s in result).find(' · ')
    if cut>=0:
        trimmed=[]
        for s in result:
            if cut<=0:break
            t=s['text'][:cut];trimmed.append({**s,'text':t});cut-=len(t)
        result=trimmed
    if result:result[0]['text']=result[0]['text'].lstrip();result[-1]['text']=result[-1]['text'].rstrip()
    return [s for s in result if s['text']]

def comparable(t): return ''.join(unicodedata.normalize('NFKC',t).split())

def sheet_facts(set_id, items):
    sheet=SHEETS[set_id];raw=(ROOT/sheet).read_text();tree=Tree(raw).root
    anchors={n.attrs['id']:n for n in tree.all(lambda n:'id' in n.attrs)};facts={};skipped=0
    for q in items:
        anchor=urlsplit(q.get('source_anchor','')).fragment
        if anchor not in anchors:skipped+=len(q['choices']);continue
        root=anchors[anchor];lists=list(root.all(lambda n:n.tag=='ol' and any(n.has(c) for c in ('choices','synonym-options','usage-options'))))
        if not lists:skipped+=len(q['choices']);continue
        lis=[n for n in lists[0].children if isinstance(n,Node) and n.tag=='li'];bykey={str(c['key']):c for c in q['choices']}
        rows={}
        for i,li in enumerate(lis,1):
            key=str(i)
            if key not in bykey:continue
            japanese=list(li.all(lambda n:n.attrs.get('lang')=='ja'))
            host=next(li.all(lambda n:n.has('choice-text')),None) or (japanese[0] if japanese else None)
            if host is None:continue
            ruby=segments(host);jp=''.join(s['text'] for s in ruby);kana=''.join(s.get('reading',s['text']) for s in ruby)
            original=bykey[key]['text_jp']
            if comparable(original) not in (comparable(jp),comparable(kana)):skipped+=1;continue
            if jp and ruby:rows[key]={'text_jp':jp,'ruby':ruby}
        if rows:facts[q['id']]=rows
    return {'schema_version':1,'set_id':set_id,'source_html':sheet,'source_sha256':hashlib.sha256(raw.encode()).hexdigest(),
            'note':'Display text and ruby only; answer keys always come from the canonical quiz JSON.', 'items':facts}, skipped

def group_of(sid, qs, p):
    types={q.get('subtype','') for q in qs}
    if 'listening' in sid:return 'listening'
    if p.parent.name=='mock' or sid in ('final-review-quiz','hard-quiz'):return 'mixed'
    if any('reading_comprehension' in t for t in types):return 'reading'
    if any('kanji' in t for t in types):return 'kanji'
    if any('synonym' in t for t in types):return 'synonyms'
    if any('grammar' in t or 'star' in t for t in types):return 'grammar'
    return 'vocab'

def build():
    topics=json.loads((ROOT/'study-data/topics.json').read_text());by_path={t['path'].removeprefix('./'):t for t in topics}
    sets=[];supplements={};seen=set()
    for p in sorted((ROOT/'study-data').rglob('*.json')):
        if p.name=='quiz-summary-catalog.json' or 'quiz-summary' in p.parts:continue
        doc=json.loads(p.read_text());qs=list(questions(doc))
        if not qs:continue
        # Canonical documents only, preserving passages, source order and repeated question numbers.
        assert isinstance(doc,dict) and isinstance(doc.get('items'),list),p
        sid=p.stem;assert sid not in seen;seen.add(sid)
        rel=p.relative_to(ROOT).as_posix();topic=by_path.get(rel);keyed=sum(bool(answer_keys(q)) for q in qs)
        if topic:practice='./study.html#'+topic['id']
        elif 'listening' in sid:practice='./mock-listening.html'
        else:practice='./mock.html?set='+sid
        entry={'id':sid,'title':topic['title'] if topic else doc['title'],'group':group_of(sid,qs,p),'path':'./'+rel,
               'count':len(qs),'keyed_count':keyed,'unkeyed_count':len(qs)-keyed,'practice_url':practice,
               'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'answer_sources':sorted({q.get('answer_source') or 'none' for q in qs})}
        if sid in SHEETS:
            facts,skipped=sheet_facts(sid,qs);fp=f'study-data/quiz-summary/{sid}-facts.json';supplements[fp]=facts
            entry['facts_path']='./'+fp;entry['facts_count']=sum(len(rows) for rows in facts['items'].values());entry['facts_skipped']=skipped
        language=ROOT/f'study-data/quiz-summary/{sid}-language.json'
        if language.exists():
            supplement=json.loads(language.read_text())
            assert supplement['base_sha256']==entry['source_sha256'],f'{sid}: language supplement is stale'
            if supplement.get('items'):entry['language_path']='./'+language.relative_to(ROOT).as_posix()
        solution=ROOT/f'study-data/quiz-summary/{sid}-solutions.json'
        if solution.exists():
            compiled=json.loads(solution.read_text())
            assert compiled['set_id']==sid and compiled['base_sha256']==entry['source_sha256'],f'{sid}: solutions are stale'
            assert compiled['answer_source']=='linguistic_solution'
            entry['solution_path']='./'+solution.relative_to(ROOT).as_posix()
            entry['solution_count']=len(compiled['items'])
            entry['source_error_count']=sum(a.get('resolution')=='source_error' for a in compiled['items'].values())
        sets.append(entry)
    reference_lists=[]
    for rel in ['study-data/katakana-n3-121.json']:
        p=ROOT/rel;doc=json.loads(p.read_text())
        assert doc.get('summary_kind')=='vocabulary' and len(doc['items'])==doc['item_count']
        reference_lists.append({'id':doc['document_id'],'title':doc['title'],'group':'vocab','kind':'vocabulary',
            'path':'./'+rel,'count':len(doc['items']),'unit':'từ','notice':doc['notice'],
            'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    order={g[0]:i for i,g in enumerate(GROUPS)}
    topic_order={t['id']:i for i,t in enumerate(topics)}
    sets.sort(key=lambda s:(order[s['group']],0 if s['id'] in SHEETS else 1,topic_order.get(s['id'],999),s['id']))
    # Build inputs and the single inline theory example are audited but are not extra quiz sets.
    extra=[]
    for p in sorted((ROOT/'scripts/data').glob('*.json')):
        n=len(list(questions(json.loads(p.read_text()))))
        if n:extra.append({'path':p.relative_to(ROOT).as_posix(),'choice_blocks':n,'classification':'inline_theory_example' if p.name=='final-review-tips.json' else 'build_input_already_exported'})
    return {'schema_version':1,'title':'Danh sách tổng hợp trắc nghiệm','groups':[{'id':i,'title':t} for i,t in GROUPS],
            'set_count':len(sets),'question_count':sum(s['count'] for s in sets),'unkeyed_count':sum(s['unkeyed_count'] for s in sets),
            'sets':sets,'reference_lists':reference_lists,'audit':{'scope':'All study-data JSON recursively, plus build-input question blocks and static day-sheet display facts. Static sheets reuse canonical quiz sets.','excluded_inputs':extra}},supplements

def prep_html(catalog):
    page=(ROOT/'exam-prep.html').read_text()
    groups=[]
    for group in catalog['groups']:
        sets=[s for s in [*catalog['sets'],*catalog.get('reference_lists',[])] if s['group']==group['id']]
        links=[]
        for item in sets:
            note=f"{item['count']} {item.get('unit','câu')}"
            if item.get('solution_count'):note+=f" · {item['solution_count']} lời giải bổ sung"
            elif item.get('unkeyed_count'):note+=f" · {item['unkeyed_count']} chưa có đáp án"
            links.append(f'<a class="row" href="./exam-quiz-summary.html?set={item["id"]}"><span class="row-text"><strong>{html.escape(item["title"])}</strong><small>{note}</small></span><span class="arrow" aria-hidden="true">›</span></a>')
        groups.append(f'<details class="qs-catalog-group"><summary>{html.escape(group["title"])} <small>· {len(sets)} tài liệu</small></summary><div>{"".join(links)}</div></details>')
    section=f'<section id="prep-quiz-summaries" class="section qs-catalog" aria-labelledby="prep-quiz-summaries-title"><h2 id="prep-quiz-summaries-title">Danh sách tổng hợp trắc nghiệm</h2><p class="qs-catalog-intro">{catalog["set_count"]} bộ · {catalog["question_count"]:,} câu · {len(catalog.get("reference_lists",[]))} bảng từ vựng · Xem nhanh câu hỏi, đáp án và lời giải; có đáp án tự biên soạn.</p>{"".join(groups)}</section>'
    start='<!-- QUIZ_SUMMARIES:START -->';end='<!-- QUIZ_SUMMARIES:END -->'
    block=start+'\n'+section+'\n'+end
    if start in page:
        a=page.index(start);b=page.index(end,a)+len(end);page=page[:a]+block+page[b:]
    else:
        at=page.index('<section class="section"');page=page[:at]+block+'\n'+page[at:]
    asset='<link rel="stylesheet" href="./exam-quiz-summary-catalog.css?v=86-summary-quiz-7">'
    page=re.sub(r'''<link\b[^>]*href=["']\./exam-quiz-summary-catalog\.css\?v=[^"']*["'][^>]*>''','',page)
    page=page.replace('</head>',asset+'</head>')
    return page

def output_text(data):
    if isinstance(data.get('items'),dict) and data.get('set_id'):
        # Generated display facts: one question per line keeps diffs and payloads small.
        dump=lambda value:json.dumps(value,ensure_ascii=False,separators=(',',':'))
        lines=['{']+[f'  {dump(k)}:{dump(v)},' for k,v in data.items() if k!='items']+['  "items":{']
        rows=[f'    {dump(k)}:{dump(v)}' for k,v in data['items'].items()]
        return '\n'.join(lines)+('\n'+',\n'.join(rows) if rows else '')+'\n  }\n}\n'
    return json.dumps(data,ensure_ascii=False,indent=2)+'\n'

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    catalog,supplements=build();outputs={'study-data/quiz-summary-catalog.json':catalog,**supplements}
    for rel,data in outputs.items():
        text=output_text(data);path=ROOT/rel
        if args.check:assert path.read_text()==text, f'{rel} is stale; run {Path(__file__).name}'
        else:path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
    page=prep_html(catalog)
    if args.check:assert (ROOT/'exam-prep.html').read_text()==page, 'exam-prep catalog is stale'
    else:(ROOT/'exam-prep.html').write_text(page)
    print(f'quiz-summary catalog: {catalog["set_count"]} sets, {catalog["question_count"]} questions, {catalog["unkeyed_count"]} without keys')
    for s in catalog['sets']:
        if s.get('facts_path'):print(s['id'],'display facts',s['facts_count'],'unmatched',s['facts_skipped'])

if __name__=='__main__':main()
