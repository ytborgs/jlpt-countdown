#!/usr/bin/env python3
"""Validate compiled review answers separately from immutable source grading keys."""
import hashlib,json,re
from pathlib import Path
R=Path(__file__).resolve().parent.parent
catalog=json.loads((R/'study-data/quiz-summary-catalog.json').read_text())
def questions(items):
    for q in items:
        if q.get('choices'):yield q
        if q.get('questions'):yield from questions(q['questions'])
def source_keys(q):
    keys=q.get('accepted_answers',q.get('correct_answers'))
    return keys if isinstance(keys,list) else ([q['correct_answer']] if q.get('correct_answer') is not None else [])
missing=[];compiled=0;keyed=0;errors=0
for st in catalog['sets']:
    p=R/st['path'].removeprefix('./');doc=json.loads(p.read_text());qs=list(questions(doc['items']));byid={q['id']:q for q in qs}
    need={q['id'] for q in qs if not source_keys(q)}
    solutions={}
    if st.get('solution_path'):
        supplement=json.loads((R/st['solution_path'].removeprefix('./')).read_text())
        assert supplement['set_id']==st['id'] and supplement['base_sha256']==hashlib.sha256(p.read_bytes()).hexdigest(),st['id']
        assert supplement['answer_source']=='linguistic_solution' and supplement['review_status']=='ai_compiled_needs_review'
        solutions=supplement['items'];assert set(solutions)==need,st['id']
        assert st['solution_count']==len(solutions)
    for qid in need:
        if qid not in solutions:missing.append(qid);continue
        a=solutions[qid];q=byid[qid];keys=a['answer_keys']
        allowed={'answer_keys','answer_ruby','answer_jp','reading','han_viet','meaning_vi','explanation_vi','note_vi','resolution','evidence_refs'}
        assert set(a)<=allowed and not set(a)&{'correct_answer','answer_source','status'},qid
        assert isinstance(keys,list) and len(set(keys))==len(keys)
        assert all(isinstance(k,str) and any(str(c['key'])==k and c['text_jp'].strip() for c in q['choices']) for k in keys),qid
        for name in ['answer_jp','meaning_vi','explanation_vi']:assert isinstance(a.get(name),str) and a[name].strip(),(qid,name)
        assert len(a['explanation_vi'])>=20,qid
        if a.get('answer_ruby'):assert ''.join(s['text'] for s in a['answer_ruby'])==a['answer_jp'],qid
        if a.get('han_viet'):assert a['han_viet']==a['han_viet'].upper(),qid
        if a.get('reading'):assert re.fullmatch(r'[ぁ-ゖァ-ヶー]+',a['reading']),qid
        if not keys:
            assert a.get('resolution')=='source_error' and a.get('note_vi'),qid;errors+=1
        else:
            assert a.get('resolution') is None,qid;keyed+=1
        compiled+=1
assert not missing,missing
assert (compiled,keyed,errors)==(224,222,2),(compiled,keyed,errors)
# The first 96 questions independently match the existing keyed reading set.
sol=json.loads((R/'study-data/quiz-summary/kanji-quiz-192-solutions.json').read_text())['items']
ref={q['stem_jp']:q for q in json.loads((R/'study-data/kanji-quiz.json').read_text())['items']}
for q in json.loads((R/'study-data/kanji-quiz-192.json').read_text())['items'][:96]:
    known=ref[q['stem_jp']];correct=next(c['text_jp'] for c in known['choices'] if str(c['key'])==str(known['correct_answer']))
    assert correct in [c['text_jp'] for c in q['choices'] if c['key'] in sol[q['id']]['answer_keys']],q['id']
assert sol['kanji192-d24-q25']['answer_keys']==['3'] # 多量 is たりょう, not たいりょう.
assert sol['kanji192-d23-q22']['reading']=='せいぶつ' # 生物学 context.
assert sol['kanji192-d25-q23']['answer_keys']==['2','3']
assert sol['kanji192-d26-q21']['answer_keys']==['2','4']
print(f'compiled summary solutions PASS: {compiled} resolved ({keyed} choice answers, {errors} faulty-source corrections), all 28 sets covered')
