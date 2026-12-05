#!/usr/bin/env python3
"""Extract the supplied Katakana word table. Never generates questions or answer keys.
Usage: N3_KATAKANA_PDF=/path/to/source.pdf python3 scripts/build-katakana-summary.py
Requires PyMuPDF only for the extraction step; CI validates committed JSON without it.
"""
from pathlib import Path
import argparse,hashlib,json,os,re
ROOT=Path(__file__).resolve().parent.parent

def extract(pdf):
    import fitz
    source=Path(pdf);doc=fitz.open(source);items=[];continuations=[]
    for page_no,page in enumerate(doc,1):
        tables=page.find_tables().tables
        if len(tables)!=1:raise ValueError(f'Page {page_no}: expected one source table')
        for raw in tables[0].extract():
            cells=[v.strip() for v in raw if v is not None]
            if 'Katakana' in cells:continue
            if len(cells)!=4:raise ValueError(f'Page {page_no}: unexpected cells {cells!r}')
            number,word,notes,english=cells
            if not number:
                if not items or word or english:raise ValueError('Ambiguous continuation')
                items[-1]['meaning_vi']+='\n'+notes
                items[-1]['source_pages'].append(page_no);continuations.append(items[-1]['no']);continue
            match=re.fullmatch(r'(\d+)\.',number)
            if not match:raise ValueError(f'Invalid source number {number!r}')
            no=int(match[1]);assert no==len(items)+1,(no,len(items))
            items.append({'id':f'katakana-n3-121-{no:03d}','type':'vocabulary','subtype':'katakana','no':no,
                          'lemma_jp':word,'meaning_vi':notes or None,'meaning_en':' '.join(english.split()) or None,
                          'source_pages':[page_no],'content_source':'pdf_extract'})
    assert len(items)==121
    assert continuations==[46,75],continuations
    return {'schema_version':1,'document_id':'katakana-n3-121','title':'Katakana N3 · 121 từ trọng điểm',
            'type':'vocabulary','summary_kind':'vocabulary','level':'N3','item_count':len(items),'content_source':'pdf_extract',
            'source_document':{'title':'121 Katakana trọng điểm N3 (2010–2025)','page_count':len(doc),
                'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'file_published':False},
            'notice':'Bảng từ vựng, không phải bộ trắc nghiệm. Cột nghĩa giữ cả các ghi chú/cụm đi kèm của nguồn; English trống được giữ nguyên. Nhận định trọng điểm là của tài liệu, không đảm bảo xuất hiện trong đề thi.',
            'continuation_rows':continuations,'items':items}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--pdf',default=os.environ.get('N3_KATAKANA_PDF'));args=parser.parse_args()
    if not args.pdf:parser.error('Provide --pdf or N3_KATAKANA_PDF')
    data=extract(args.pdf);(ROOT/'study-data/katakana-n3-121.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(f'Katakana: {len(data["items"])} source entries; continuation rows 46/75; no quiz or answer keys')
if __name__=='__main__':main()
