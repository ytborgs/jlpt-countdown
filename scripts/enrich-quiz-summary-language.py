#!/usr/bin/env python3
"""Reuse exact existing translations/glosses; keep curated supplements separate from quiz answers.
--fill only fills empty supplement fields; --check rejects stale/invalid supplements or coverage gaps.
"""
from pathlib import Path
import collections,hashlib,json,re,unicodedata,argparse
ROOT=Path(__file__).resolve().parent.parent
DIR=ROOT/'study-data/quiz-summary'
def norm(value):return re.sub(r'[\s＿_「」『』。、・（）()]','',unicodedata.normalize('NFKC',str(value or '')))
def questions(doc):
    for q in doc.get('items',[]) if isinstance(doc,dict) else []:
        if q.get('choices'):yield q
        elif q.get('questions'):yield from questions({'items':q['questions']})
def gloss(q):
    direct=q.get('stem_gloss_vi') or q.get('question_trans') or q.get('translation_vi') or (q.get('meaning_vi') if not q.get('stem_jp') else None)
    if direct:return direct
    m=re.search(r'(?m)^Dịch:\s*(.+)',q.get('explanation') or '')
    return m[1] if m else q.get('completed_vi') or (q.get('script_vi') if not q.get('question_jp') and not q.get('stem_jp') else None)
def key(q):
    return [str(k) for k in q.get('accepted_answers',q.get('correct_answers',[q['correct_answer']] if q.get('correct_answer') is not None else []))]
def write(path,data):path.parent.mkdir(exist_ok=True,parents=True);path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--fill',action='store_true');parser.add_argument('--check',action='store_true');args=parser.parse_args()
    docs={p.stem:json.loads(p.read_text()) for p in (ROOT/'study-data').rglob('*.json') if 'quiz-summary' not in p.parts and p.name!='quiz-summary-catalog.json'}
    sentences=collections.defaultdict(list);words=collections.defaultdict(list)
    def addword(jp,vi,ref):
        if not isinstance(jp,str) or not isinstance(vi,str) or not jp.strip() or not vi.strip():return
        # A dictionary gloss must contain VI/Latin words, not just Japanese grammar examples.
        if not re.search('[A-Za-zÀ-ỹ]',vi):return
        vi=vi.split(' · ',1)[-1] if ' · ' in vi else vi
        words[norm(jp)].append((vi.strip(),ref))
    for sid,doc in docs.items():
        for q in questions(doc):
            vi=gloss(q)
            if vi and q.get('stem_jp'):sentences[norm(q['stem_jp'])].append((vi,f'{sid}/{q["id"]}'))
            if q.get('completed_jp') and q.get('completed_vi'):sentences[norm(q['completed_jp'])].append((q['completed_vi'],f'{sid}/{q["id"]}'))
            if q.get('target') and q.get('meaning_vi'):addword(q['target'],q['meaning_vi'],f'{sid}/{q["id"]}')
            for c in q.get('choice_analyses',[]):addword(c.get('text_jp'),c.get('meaning_vi'),f'{sid}/{q["id"]}')
            for a in q.get('answer_details',[]):addword(a.get('kanji_jp'),a.get('meaning_vi'),f'{sid}/{q["id"]}')
        if isinstance(doc,dict):
            for row in doc.get('items',[]):
                if not isinstance(row,dict):continue
                addword(row.get('lemma_jp') or row.get('connector_jp') or row.get('pattern'),row.get('meaning_vi') or row.get('meaning'),f'{sid}/{row.get("id","")}')
                if row.get('example_jp') and row.get('example_vi'):sentences[norm(row['example_jp'])].append((row['example_vi'],f'{sid}/{row.get("id","")}'))
    # Reuse an exact sentence translation already curated for another quiz edition.
    for supplement in DIR.glob('*-language.json'):
        data=json.loads(supplement.read_text());sid=data.get('set_id');base=docs.get(sid,{})
        byid={q['id']:q for q in questions(base)}
        for qid,row in data.get('items',{}).items():
            q=byid.get(qid)
            if q:
                bykey={str(c['key']):c for c in q['choices']}
                for ck,ce in row.get('choices',{}).items():
                    if ck in bykey:addword(bykey[ck]['text_jp'],ce.get('meaning_vi'),f'quiz-summary/{sid}/{qid}')
            if q and q.get('stem_jp') and row.get('stem_gloss_vi'):
                sentences[norm(q['stem_jp'])].append((row['stem_gloss_vi'],f'quiz-summary/{sid}/{qid}'))
    catalog=json.loads((ROOT/'study-data/quiz-summary-catalog.json').read_text());report={}
    for st in catalog['sets']:
        p=ROOT/st['path'][2:];qs=list(questions(docs[st['id']]));out=DIR/(st['id']+'-language.json')
        data=json.loads(out.read_text()) if out.exists() else {'schema_version':1,'set_id':st['id'],'base_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'content_source':'linguistic_supplement','review_status':'ai_compiled_needs_review','notice':'Bản dịch và giải thích bổ sung để ôn tập; không phải giải thích chính thức và không thay đổi key của tài liệu.','items':{}}
        assert data['base_sha256']==hashlib.sha256(p.read_bytes()).hexdigest(),st['id']+' source changed'
        ids={q['id'] for q in qs};assert set(data['items'])<=ids
        assert data['set_id']==st['id'] and data['content_source']=='linguistic_supplement'
        assert data['review_status']=='ai_compiled_needs_review'
        allowed={'choices','source_refs','stem_gloss_vi','explanation','study_note_vi','review_note_vi','target_meaning_vi'}
        byid={q['id']:q for q in qs}
        for qid,e in data['items'].items():
            assert set(e)<=allowed,(qid,'unexpected language field')
            assert set(e.get('choices',{}))<={str(c['key']) for c in byid[qid]['choices']},qid
            for c in e.get('choices',{}).values():assert set(c)<={'meaning_vi','reason_vi'},qid
            for k,v in e.items():
                if k not in ('choices','source_refs'):assert isinstance(v,str) and v.strip(),(qid,k)
        # Every full source passage needs its own translation, shared by identical passages.
        def passages(items):
            for item in items:
                if item.get('passage_jp'):yield item
                if item.get('questions'):yield from passages(item['questions'])
        originals=list(passages(docs[st['id']].get('items',[])))
        original_byid={p['id']:p for p in originals}
        translated=set()
        for pid,entry in data.get('passages',{}).items():
            assert {'question_ids','source_text_sha256','text_vi'}<=set(entry)<={'question_ids','source_text_sha256','text_vi','ruby','reading_source'},pid
            assert entry['question_ids'] and pid==entry['question_ids'][0],pid
            assert len(set(entry['question_ids']))==len(entry['question_ids']),pid
            source=original_byid[pid]['passage_jp']
            assert set(entry['question_ids'])=={p['id'] for p in originals if p['passage_jp']==source},pid
            assert entry['source_text_sha256']==hashlib.sha256(source.encode()).hexdigest(),pid
            assert isinstance(entry['text_vi'],str) and len(entry['text_vi'].strip())>=len(source)*.6,(pid,'incomplete passage translation')
            assert re.search('[À-ỹ]',entry['text_vi']),pid
            translated.add(source)
        miss={'translation':[],'explanation':[],'choice_meaning':[],'passage_translation':[]}
        for source in dict.fromkeys(p['passage_jp'] for p in originals):
            if source not in translated and not any(p.get('passage_vi') for p in originals if p['passage_jp']==source):miss['passage_translation'].append(next(p['id'] for p in originals if p['passage_jp']==source))
        for q in qs:
            e=data['items'].setdefault(q['id'],{'choices':{},'source_refs':[]})
            e.setdefault('choices',{});e.setdefault('source_refs',[])
            assert not set(e)&{'correct_answer','correct_answers','accepted_answers','answer_source','choice_analyses'},q['id']
            keys=key(q)
            if args.fill:
                if not gloss(q) and not e.get('stem_gloss_vi') and sentences.get(norm(q.get('stem_jp') or q.get('question_jp'))):
                    value,ref=sentences[norm(q.get('stem_jp') or q.get('question_jp'))][0];e['stem_gloss_vi']=value;e['source_refs'].append(ref)
                if q.get('completed_vi') and not e.get('stem_gloss_vi') and not q.get('stem_gloss_vi'):e['stem_gloss_vi']=q['completed_vi'];e['source_refs'].append('same_item/completed_vi')
                analyses={str(a['key']):a for a in q.get('choice_analyses',[])}
                for c in q['choices']:
                    ck=str(c['key']);ce=e['choices'].setdefault(ck,{})
                    # Wrong reading strings are not dictionary words. Do not invent a gloss.
                    reading=re.match(r'kanji_reading',q.get('subtype',''))
                    if not analyses.get(ck,{}).get('meaning_vi') and not ce.get('meaning_vi') and not reading:
                        candidates=words.get(norm(c['text_jp']),[])
                        if candidates:
                            value,ref=candidates[0];ce['meaning_vi']=value;e['source_refs'].append(ref)
                target=q.get('target') or q.get('lemma_jp')
                meaning=q.get('meaning_vi') or (words.get(norm(target),[(None,None)])[0][0] if target else None)
                if keys and not q.get('explanation') and not e.get('explanation') and meaning and target and q.get('subtype') not in ('star_rearrange','reading_comprehension_mcq'):
                    answers=' / '.join(c['text_jp'] for c in q['choices'] if str(c['key']) in keys)
                    if re.match('kanji_reading',q.get('subtype','')):e['explanation']=f'「{target}」 đọc là 「{answers}」, nghĩa là {meaning}. Giữ đúng trường âm và âm đục trong cách đọc này.'
                    elif 'synonym' in q.get('subtype',''):e['explanation']=f'「{target}」 trong câu mang nghĩa {meaning}. 「{answers}」 là cách diễn đạt tương ứng trong ngữ cảnh này.'
                    else:e['explanation']=f'Trong câu này, 「{target}」 được dùng với nghĩa {meaning}. Đọc cả câu để phân biệt với nghĩa của các phương án còn lại.'
                if not keys and q.get('meaning_vi') and not e.get('study_note_vi'):e['study_note_vi']=f'Từ đích 「{target}」: {q["meaning_vi"]}. Bộ này chưa có key nguồn để kết luận phương án đúng/sai.'
                e['source_refs']=list(dict.fromkeys(e['source_refs']))
                e['choices']={k:v for k,v in e['choices'].items() if v}
            if not (gloss(q) or e.get('stem_gloss_vi')):miss['translation'].append(q['id'])
            if keys and not(q.get('explanation') or q.get('tip_vi') or q.get('grammar_points') or any(a.get('reason_vi') for a in q.get('choice_analyses',[])) or e.get('explanation')):miss['explanation'].append(q['id'])
            for c in q['choices']:
                ce=e.get('choices',{}).get(str(c['key']),{})
                assert not set(ce)&{'correct_answer','status'},q['id']
                if keys and q.get('subtype')!='star_rearrange' and not re.match('kanji_reading',q.get('subtype','')) and not any(str(a.get('key'))==str(c['key']) and a.get('meaning_vi') for a in q.get('choice_analyses',[])) and not ce.get('meaning_vi'):miss['choice_meaning'].append(q['id']+'/'+str(c['key']))
        data['items']={k:v for k,v in data['items'].items() if any(v.get(f) for f in ['stem_gloss_vi','explanation','study_note_vi','choices'])}
        if args.fill:
            if data['items']:write(out,data)
            else:out.unlink(missing_ok=True)
        report[st['id']]=miss
        print(st['id'],*(f'{k}={len(v)}' for k,v in miss.items()))
    if args.fill:
        target=ROOT/'tmp/language-audit';target.mkdir(parents=True,exist_ok=True);write(target/'coverage.json',report)
    totals={k:sum(len(v[k]) for v in report.values()) for k in next(iter(report.values()))}
    print('TOTAL',totals)
    if args.check and any(totals.values()):raise SystemExit('Missing review language; fill and curate the listed items before shipping.')
if __name__=='__main__':main()
