#!/usr/bin/env python3
"""Build word-level reading aids separately from canonical reading questions.
Build: install fugashi==1.5.2 unidic-lite==1.0.8, then run this script.
Check needs only stdlib; it verifies text/hash/coverage without a tokenizer.
"""
from pathlib import Path
import argparse,hashlib,json,re,collections
ROOT=Path(__file__).resolve().parent.parent
SETS=['dokkai-n3-pilot','dokkai-n3-medium','dokkai-n3-long','dokkai-n3-info']
KANJI=re.compile(r'[\u3400-\u9fff々]')
KANA=re.compile(r'^[ぁ-ゖゝゞー]+$')
def hira(s):return ''.join(chr(ord(c)-96) if 'ァ'<=c<='ヶ' else c for c in s)
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def split_ruby(surface,reading):
    # Keep okurigana outside ruby; several kanji separated by kana align as one lexical word.
    runs=re.findall(r'[\u3400-\u9fff々]+|[^\u3400-\u9fff々]+',surface)
    pattern='^'+''.join('(.+?)' if KANJI.search(run) else re.escape(hira(run)) for run in runs)+'$'
    match=re.match(pattern,reading)
    if not match:return [{'text':surface,'reading':reading}]
    values=iter(match.groups())
    return [{'text':run,**({'reading':next(values)} if KANJI.search(run) else {})} for run in runs]
def number(n):
    digits=['','いち','に','さん','よん','ご','ろく','なな','はち','きゅう']
    return (digits[n//10] if n>=20 else '')+('じゅう' if n>=10 else '')+digits[n%10]
def build_segments(text,tagger,config,readings,unknown):
    phrases=config['phrases'];names=config['unverified_names']
    protected=re.compile('|'.join(map(re.escape,sorted([*phrases,*names],key=len,reverse=True)))+r'|[0-9０-９]{1,2}日|[一二三四五六七八九十]{1,3}日')
    segments=[]
    def ordinary(chunk):
        cursor=0
        for token in tagger(chunk):
            surface=token.surface;at=chunk.index(surface,cursor)
            if at>cursor:segments.append({'text':chunk[cursor:at]})
            cursor=at+len(surface)
            if KANJI.search(surface):
                reading=config['words'].get(surface) or hira(token.feature.kana or '')
                if surface=='何':
                    tail=chunk[cursor:]
                    reading='なん' if re.match(r'(とも|となく|の|です|でも|時|人|回|年|十|日|個|本|枚|番|歳|才|分|月)',tail) else 'なに'
                if reading and KANA.fullmatch(reading):
                    segments.extend(split_ruby(surface,reading));readings[(surface,reading)]+=1
                else:segments.append({'text':surface});unknown[surface]+=1
            else:segments.append({'text':surface})
        if cursor<len(chunk):segments.append({'text':chunk[cursor:]})
    cursor=0
    for match in protected.finditer(text):
        ordinary(text[cursor:match.start()]);word=match.group();cursor=match.end()
        if word in names:segments.append({'text':word});continue
        reading=phrases.get(word)
        if not reading:
            raw=word[:-1];digits={c:i for i,c in enumerate('〇一二三四五六七八九')}
            if raw.isdecimal():n=int(raw)
            elif '十' in raw:
                a,b=raw.split('十');n=(digits.get(a,1) if a else 1)*10+digits.get(b,0)
            else:n=digits.get(raw,0)
            if not 1<=n<=31:ordinary(word);continue
            special={1:'ついたち',2:'ふつか',3:'みっか',4:'よっか',5:'いつか',6:'むいか',7:'なのか',8:'ようか',9:'ここのか',10:'とおか',14:'じゅうよっか',20:'はつか',24:'にじゅうよっか'}
            reading=special.get(n,number(n)+'にち')
            if n==1 and text[match.end():].startswith(('間','中','百万')):reading='いちにち'
            if n==1 and text[max(0,match.start()-2):match.start()].endswith('／'):reading='いちにち'
        segments.append({'text':word,'reading':reading});readings[(word,reading)]+=1
    ordinary(text[cursor:])
    merged=[]
    for seg in segments:
        if merged and not seg.get('reading') and not merged[-1].get('reading'):merged[-1]['text']+=seg['text']
        else:merged.append(seg)
    return merged
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    tagger=None;unknown=collections.Counter();readings=collections.Counter();count=0;chars=0
    overrides=json.loads((ROOT/'scripts/data/reading-ruby-overrides.json').read_text())
    if not args.check:
        from fugashi import Tagger
        tagger=Tagger()
    if tagger:
        def sample(text):return build_segments(text,tagger,overrides,collections.Counter(),collections.Counter())
        assert sample('28日')[0]=={'text':'28日','reading':'にじゅうはちにち'}
        assert sample('14日')[0]['reading']=='じゅうよっか'
        assert sample('一日')[0]['reading']=='いちにち'
        assert sample('何か')[0]['reading']=='なに'
        assert sample('何とも')[0]['reading']=='なん'
        assert sample('三千')[0]['reading']=='さんぜん'
        assert sample('未夏')==[{'text':'未夏'}]
    for sid in SETS:
        src=ROOT/f'study-data/{sid}.json';doc=json.loads(src.read_text());groups={}
        for q in doc['items']:groups.setdefault(q['passage_jp'],[]).append(q['id'])
        p=ROOT/f'study-data/quiz-summary/{sid}-language.json';data=json.loads(p.read_text())
        assert data['base_sha256']==hashlib.sha256(src.read_bytes()).hexdigest(),sid
        for text,ids in groups.items():
            entry=data['passages'][ids[0]]
            assert entry['source_text_sha256']==hashlib.sha256(text.encode()).hexdigest()
            if tagger:
                merged=build_segments(text,tagger,overrides,readings,unknown)
                entry['ruby']=merged;entry['reading_source']='linguistic_auto_tokenizer'
            assert entry.get('reading_source')=='linguistic_auto_tokenizer'
            assert ''.join(seg['text'] for seg in entry['ruby'])==text,(sid,ids[0])
            for seg in entry['ruby']:
                assert seg['text'] and set(seg)<={'text','reading'}
                plain=seg['text']
                for name in overrides['unverified_names']:plain=plain.replace(name,'')
                if KANJI.search(plain):assert seg.get('reading') and KANA.fullmatch(seg['reading']),(sid,ids[0],seg)
                if seg.get('reading'):assert KANJI.search(seg['text']) and KANA.fullmatch(seg['reading']),seg
            count+=1;chars+=len(text)
        if tagger:dump(p,data)
    assert count==115
    print(f'reading ruby PASS: {count} passages, {chars} source characters preserved')
    if tagger:
        audit=ROOT/'tmp/reading-ruby';audit.mkdir(parents=True,exist_ok=True)
        dump(audit/'readings.json',[{'text':t,'reading':r,'count':n} for (t,r),n in sorted(readings.items())])
        print('Unknown kanji:',dict(unknown))
if __name__=='__main__':main()
