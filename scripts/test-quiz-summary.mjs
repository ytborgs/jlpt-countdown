/** Coverage and DOM contract for source-only, read-only quiz summaries. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
const root=new URL('../',import.meta.url), read=p=>fs.readFileSync(new URL(p,root),'utf8'), json=p=>JSON.parse(read(p));
execFileSync('python3',[new URL('build-quiz-summary-catalog.py',import.meta.url).pathname,'--check'],{stdio:'inherit'});
execFileSync('python3',[new URL('enrich-quiz-summary-language.py',import.meta.url).pathname,'--check'],{stdio:'inherit'});
execFileSync('python3',[new URL('build-reading-passage-ruby.py',import.meta.url).pathname,'--check'],{stdio:'inherit'});
execFileSync('python3',[new URL('check-quiz-summary-solutions.py',import.meta.url).pathname],{stdio:'inherit'});
// A small DOM implements real text/ruby/mark operations; no browser dependencies in CI.
class Node {
  constructor(tag='',text=''){this.localName=tag;this.nodeType=tag==='#text'?3:tag==='#fragment'?11:1;this.childNodes=[];this.parentNode=null;this.dataset={};this.attributes={};this.className='';this._text=text;this.events={};
    this.classList={add:(...names)=>this.className=[...new Set([...this.className.split(' ').filter(Boolean),...names])].join(' '),contains:n=>this.className.split(' ').includes(n)};}
  append(...nodes){for(let node of nodes){if(typeof node==='string')node=new Node('#text',node);if(node.nodeType===11){this.append(...node.childNodes);continue;}node.parentNode=this;this.childNodes.push(node);}}
  set textContent(value){this.childNodes=[];this._text=String(value);}
  get textContent(){return this._text+this.childNodes.map(c=>c.textContent).join('');}
  get children(){return this.childNodes.filter(c=>c.nodeType===1);}
  setAttribute(k,v){this.attributes[k]=String(v);}
  addEventListener(name,handler){(this.events[name] ||= []).push(handler);}
  focus(){this.focused=true;}
  replaceWith(...nodes){const parent=this.parentNode,index=parent.childNodes.indexOf(this);for(const n of nodes)n.parentNode=parent;parent.childNodes.splice(index,1,...nodes);}
}
globalThis.document={createElement:tag=>new Node(tag),createTextNode:s=>new Node('#text',s),createDocumentFragment:()=>new Node('#fragment'),getElementById:()=>null};
const {flattenSummaryDocument,summaryAnswerKeys,choiceFacts,createSummaryQuestion,createSummaryPassage,matchesSummarySearch,applySummaryLanguage}=await import('../exam-quiz-summary-render.js');
const {answerKeys}=await import('../study-session.js');
const all=(n,p)=>[...(p(n)?[n]:[]),...n.childNodes.flatMap(c=>all(c,p))];
const baseText=n=>['rt','rp'].includes(n.localName)?'':n._text+n.childNodes.map(baseText).join('');
const freeze=value=>{if(value&&typeof value==='object'){Object.freeze(value);Object.values(value).forEach(freeze);}return value;};
const catalog=json('study-data/quiz-summary-catalog.json');
assert.equal(catalog.set_count,catalog.sets.length);
assert.equal(new Set(catalog.sets.map(s=>s.path)).size,catalog.set_count);
const independent=[];
const scan=dir=>{for(const e of fs.readdirSync(new URL(dir,root),{withFileTypes:true})){const name=dir+'/'+e.name;if(e.isDirectory())scan(name);else if(name.endsWith('.json')&&!name.includes('/quiz-summary/')&&!name.endsWith('/quiz-summary-catalog.json')){const d=json(name);if(d.summary_kind!=='vocabulary' && flattenSummaryDocument(d).length)independent.push('./'+name);}}};scan('study-data');
assert.deepEqual([...catalog.sets.map(s=>s.path)].sort(),independent.sort(),'every canonical quiz file, including nested mock files, must be listed exactly once');
let count=0,unkeyed=0,rendered=0,languageCount=0;
for(const set of catalog.sets){
  const file=set.path.replace(/^\.\//,'');assert.equal(crypto.createHash('sha256').update(read(file)).digest('hex'),set.source_sha256);
  const doc=freeze(json(file)),before=JSON.stringify(doc),rows=flattenSummaryDocument(doc);
  assert.equal(rows.length,set.count);assert.equal(rows.filter(r=>!summaryAnswerKeys(r.item).length).length,set.unkeyed_count);
  count+=rows.length;unkeyed+=set.unkeyed_count;
  let facts={};
  if(set.facts_path){
    const supplement=json(set.facts_path.slice(2));facts=freeze(supplement.items);
    assert.equal(crypto.createHash('sha256').update(read(supplement.source_html)).digest('hex'),supplement.source_sha256);
    assert.equal(set.facts_skipped,0);
    const byId=new Map(rows.map(r=>[r.item.id,r.item]));let factCount=0;
    for(const [id,choices] of Object.entries(facts))for(const [key,fact] of Object.entries(choices)){
      const q=byId.get(id),choice=q.choices.find(c=>String(c.key)===key);assert(choice);
      assert.equal(fact.ruby.map(s=>s.text).join(''),fact.text_jp);
      const normalize=s=>s.normalize('NFKC').replace(/\s/g,'');
      assert([fact.text_jp,fact.ruby.map(s=>s.reading || s.text).join('')].map(normalize).includes(normalize(choice.text_jp)));
      assert(!('correct_answer' in fact));factCount++;
    }assert.equal(factCount,set.facts_count);
  }
  let language=null;
  if(set.language_path){
    language=freeze(json(set.language_path.slice(2)));
    assert.equal(language.base_sha256,set.source_sha256);
    assert.equal(language.set_id,set.id);
    assert.equal(language.review_status,'ai_compiled_needs_review');
    languageCount+=Object.keys(language.items).length;
  }
  for(const sourceRow of rows){
    const row=applySummaryLanguage(sourceRow,language);
    const q=row.item,keys=summaryAnswerKeys(q);
    assert.deepEqual(keys,summaryAnswerKeys(sourceRow.item));
    assert.strictEqual(q.choices,sourceRow.item.choices,'supplement never replaces choices');
    for(const field of ['correct_answer','correct_answers','accepted_answers','answer_source','knowledge_id','id'])assert.deepEqual(q[field],sourceRow.item[field],field+' unchanged');
    if(!q.accepted_answers)assert.deepEqual(keys,answerKeys(q),'preserve the grading contract');
    const card=createSummaryQuestion(row,{facts});
    const choices=all(card,n=>n.classList.contains('qs-choice'));
    assert.equal(choices.length,q.choices.length);
    assert.deepEqual(choices.filter(c=>c.classList.contains('qs-correct')).map(c=>c.dataset.key),q.choices.map(c=>String(c.key)).filter(k=>keys.includes(k)));
    assert.equal(all(card,n=>n.classList.contains('qs-tick')).length,keys.length);
    assert.equal(all(card,n=>n.localName==='button'||n.localName==='input').length,0,'review must not accept/record an answer');
    if(!keys.length)assert(card.textContent.includes('Chưa có đáp án'));
    if(row.passage)assert(baseText(createSummaryPassage(row)).includes(row.passage.passage_jp.replace(/＿/g,'')));
    if(q.subtype==='star_rearrange'&&keys.length){assert(card.textContent.includes(q.correct_order.join(' → ')));if(q.completed_jp)assert(baseText(card).includes(q.completed_jp));}
    const extra=language?.items?.[q.id];
    if(extra?.stem_gloss_vi && !sourceRow.item.stem_gloss_vi && !sourceRow.item.question_trans && !sourceRow.item.translation_vi && !/^Dịch:/m.test(sourceRow.item.explanation || ''))assert(card.textContent.includes(extra.stem_gloss_vi),'render the supplementary translation');
    if(extra?.explanation && !sourceRow.item.explanation && keys.length)assert(card.textContent.includes(extra.explanation),'supplementary reason in expandable explanation');
    rendered++;
  }
  assert.equal(JSON.stringify(doc),before,'render/search must never mutate original question data');
}
assert.equal(count,catalog.question_count);assert.equal(unkeyed,catalog.unkeyed_count);
const kanji=flattenSummaryDocument(json('study-data/kanji-day-1-quiz.json'));
const detail=choiceFacts(kanji[0].item,kanji[0].item.choices[0],json('study-data/quiz-summary/kanji-day-1-quiz-facts.json').items);
assert.equal(detail.jp,'涙');assert.equal(detail.hanViet,'LỆ');assert(detail.ruby.some(s=>s.reading==='なみだ'));
assert.deepEqual(summaryAnswerKeys(kanji[38].item),['2','4']);
const legacyKanji=json('study-data/kanji-quiz.json').items[0];
const legacyFacts=choiceFacts(legacyKanji,legacyKanji.choices[1]);
assert.equal(legacyFacts.jp,'行事');assert.equal(legacyFacts.reading,'ぎょうじ');assert.equal(legacyFacts.hanViet,'HÀNH SỰ');assert.equal(legacyFacts.meaning,'sự kiện');
assert.equal(choiceFacts(legacyKanji,legacyKanji.choices[0]).hanViet,'');
assert(matchesSummarySearch(kanji[0],'nuoc mat'));
const noKey={id:'no-key',stem_jp:'例',choices:[{key:'1',text_jp:'例'}],correct_answer:null,choice_analyses:[{key:'1',status:'correct',reason_vi:'Không được dùng làm key.'}]};
assert.equal(all(createSummaryQuestion({item:noKey,index:0}),n=>n.classList.contains('qs-correct')).length,0);
assert.deepEqual(summaryAnswerKeys({...noKey,accepted_answers:['1']}),['1']);
const malicious=createSummaryQuestion({item:{...noKey,stem_jp:'<img src=x onerror=alert(1)>'},index:0});assert.equal(all(malicious,n=>n.localName==='img').length,0);
const prep=read('exam-prep.html');for(const set of catalog.sets)assert(prep.includes(`href="./exam-quiz-summary.html?set=${set.id}"`));
assert(!read('exam-quiz-summary.js').includes('localStorage'));
assert(!read('exam-quiz-summary-render.js').includes('innerHTML'));
assert(read('exam-quiz-summary.js').includes('AbortController'));
assert(read('exam-quiz-summary.css').includes('grid-template-columns:minmax(0,1fr)'));
console.log(`test-quiz-summary PASS: ${catalog.set_count} sets, ${count} questions rendered, ${unkeyed} unkeyed, canonical answers, display ruby, nested passages, readonly DOM`);

const reference=catalog.reference_lists.find(r=>r.id==='katakana-n3-121');assert(reference && reference.unit==='từ');
const words=json(reference.path.slice(2));assert.equal(words.items.length,121);assert.deepEqual(words.items.map(w=>w.no),Array.from({length:121},(_,i)=>i+1));
assert.deepEqual(words.items[45].source_pages,[4,5]);assert(words.items[45].meaning_vi.includes('暗証番号'));
assert.deepEqual(words.items[74].source_pages,[6,7]);assert(words.items[74].meaning_vi.includes('vượt quá'));
assert.equal(words.items[10].meaning_en,null);assert.equal(words.items[13].meaning_en,null);
for(const row of flattenSummaryDocument(words)){assert.equal(summaryAnswerKeys(row.item).length,0);const card=createSummaryQuestion(row);assert.equal(all(card,n=>n.classList.contains('qs-choice')).length,0);assert(card.textContent.includes(row.item.lemma_jp));}
assert(matchesSummarySearch(flattenSummaryDocument(words)[0],'hint'));
assert(read('exam-prep.html').includes('exam-quiz-summary.html?set=katakana-n3-121'));
console.log('katakana-reference PASS: 121 ordered words, English blanks preserved, rows 46/75 continued, no quizzes invented');

assert.equal(languageCount,1418);
const hqDoc=json('study-data/gan-nghia-hq-p1.json');
const hqLanguage=freeze(json('study-data/quiz-summary/gan-nghia-hq-p1-language.json'));
const hqRows=flattenSummaryDocument(hqDoc).map(r=>applySummaryLanguage(r,hqLanguage));
const hqCard=createSummaryQuestion(hqRows[0]);
assert(hqCard.textContent.includes('tiền') && hqCard.textContent.includes('Giải thích'));
assert.equal(all(hqCard,n=>n.classList.contains('qs-translation')).length,1);
assert.equal(all(hqCard,n=>n.classList.contains('qs-meaning')).length,4);
assert(matchesSummarySearch(hqRows[0],'tien'));
const ignoredKey=applySummaryLanguage({item:freeze(noKey),index:0},{items:{'no-key':{correct_answer:'1',choices:{'1':{status:'correct',meaning_vi:'ví dụ'}},stem_gloss_vi:'Ví dụ.'}}});
assert.deepEqual(summaryAnswerKeys(ignoredKey.item),[]);
assert.equal(all(createSummaryQuestion(ignoredKey),n=>n.classList.contains('qs-correct')).length,0);
const review=json('study-data/quiz-summary/dokkai-n3-info-language.json');
const flagged=applySummaryLanguage(flattenSummaryDocument(json('study-data/dokkai-n3-info.json'))[6],review);
assert(createSummaryQuestion(flagged).textContent.includes('Cần đối chiếu'));
console.log(`language supplements PASS: ${languageCount} rows; translations, choice glosses, explanations, immutable keys and uncertain-source notes`);

// Full passage translations share one copy per passage and are tabs, not answer controls.
let translatedPassages=0,sourcePassages=0;
for(const sid of ['dokkai-n3-pilot','dokkai-n3-medium','dokkai-n3-long','dokkai-n3-info','mini-mock-n3-01','mock-n3-01']){
  const set=catalog.sets.find(s=>s.id===sid),doc=freeze(json(set.path.slice(2))),before=JSON.stringify(doc);
  const language=set.language_path?freeze(json(set.language_path.slice(2))):null;
  translatedPassages+=Object.keys(language?.passages || {}).length;
  const rows=flattenSummaryDocument(doc).map(row=>applySummaryLanguage(row,language));
  const seen=new Set();
  for(const row of rows){
    if(!row.passage || seen.has(row.groupId))continue;
    seen.add(row.groupId);sourcePassages++;
    assert(row.passage.passage_vi,'full passage translated: '+row.item.id);
    const view=createSummaryPassage(row),tabs=all(view,n=>n.attributes.role==='tab'),panels=all(view,n=>n.attributes.role==='tabpanel');
    assert.equal(tabs.length,2);assert.equal(panels.length,2);
    if(language?.passages){
      assert(row.passage.passage_ruby?.length);
      assert.equal(row.passage.passage_ruby.map(s=>s.text).join(''),row.passage.passage_jp);
      assert(all(panels[0],n=>n.localName==='rt').length>0);
    }
    assert.equal(tabs[0].textContent,'日本語');assert.equal(tabs[1].textContent,'Tiếng Việt');
    assert.equal(tabs[0].attributes['aria-selected'],'true');assert.equal(panels[0].hidden,false);assert.equal(panels[1].hidden,true);
    assert(baseText(panels[0]).includes(row.passage.passage_jp.replace(/＿/g,'')));
    assert.equal(panels[1].textContent,row.passage.passage_vi);
    tabs[1].events.click[0]();
    assert.equal(panels[0].hidden,true);assert.equal(panels[1].hidden,false);assert.equal(tabs[1].tabIndex,0);
    assert.equal(tabs[1].attributes['aria-selected'],'true');
    let prevented=false;tabs[1].events.keydown[0]({key:'ArrowLeft',preventDefault(){prevented=true;}});
    assert(prevented && !panels[0].hidden && panels[1].hidden && tabs[0].focused);
    assert.deepEqual(summaryAnswerKeys(row.item),summaryAnswerKeys(flattenSummaryDocument(doc).find(r=>r.item.id===row.item.id).item));
  }
  assert.equal(JSON.stringify(doc),before,'passage translation and toggling preserve original source');
}
assert.equal(translatedPassages,115);assert.equal(sourcePassages,130);
assert(read('exam-quiz-summary.css').includes('.qs-passage-panel[hidden] { display:none; }'));
console.log('full-passage tabs PASS: 115 new + 15 existing translations; Japanese default, click/keyboard, hidden panels, untouched source/keys');

assert.equal([...read('exam-prep.html').matchAll(/<link[^>]*exam-quiz-summary-catalog\.css/g)].length,1,'generator replaces old stylesheet URLs');

// Mobile rule follows the desktop rule, targets Japanese passages only, and keeps zoom available.
const readingCss=read('exam-quiz-summary.css');
assert(readingCss.lastIndexOf('font-size:16px; line-height:2')>readingCss.lastIndexOf('font-size:19px'));
assert(/@media screen and \(max-width:600px\) \{\s*\.qs-passage > div\[lang="ja"\], \.qs-passage-panel > div\[lang="ja"\]/.test(readingCss));
assert(!read('exam-quiz-summary.html').includes('user-scalable=no'));

// Supplemental solutions resolve every missing source key without changing practice answers.
const {applySummarySolution,summaryDisplayKeys}=await import('../exam-quiz-summary-render.js');
let resolved=0,corrected=0;
for(const set of catalog.sets){
  const doc=freeze(json(set.path.slice(2))),before=JSON.stringify(doc);
  const lang=set.language_path?freeze(json(set.language_path.slice(2))):null;
  const solution=set.solution_path?freeze(json(set.solution_path.slice(2))):null;
  for(const original of flattenSummaryDocument(doc)){
    const row=applySummarySolution(applySummaryLanguage(original,lang),solution);
    const q=row.item,keys=summaryDisplayKeys(q),view=createSummaryQuestion(row);
    assert.deepEqual(summaryAnswerKeys(q),summaryAnswerKeys(original.item));
    assert.strictEqual(q.choices,original.item.choices);
    for(const name of ['correct_answer','correct_answers','accepted_answers','answer_source','id'])assert.deepEqual(q[name],original.item[name]);
    assert(!view.textContent.includes('Chưa có đáp án để đối chiếu.'));
    if(q.summary_solution){
      resolved++;
      assert.equal(all(view,n=>n.classList.contains('qs-solution')).length,1);
      assert(view.textContent.includes(q.summary_solution.explanation_vi));
      assert(view.textContent.includes(q.summary_solution.meaning_vi));
      assert(!view.textContent.includes('chưa có key nguồn'));
      assert.deepEqual(all(view,n=>n.classList.contains('qs-correct')).map(n=>n.dataset.key),q.choices.map(c=>String(c.key)).filter(k=>keys.includes(k)));
      if(!keys.length){corrected++;assert(view.textContent.includes('Cách diễn đạt đúng'));assert.equal(all(view,n=>n.classList.contains('qs-tick')).length,0);}
    }else assert(summaryAnswerKeys(q).length);
  }
  assert.equal(JSON.stringify(doc),before,'quick solutions preserve the canonical source');
}
assert.equal(resolved,224);assert.equal(corrected,2);
const keyedOriginal=flattenSummaryDocument(json('study-data/kanji-quiz.json'))[0];
assert.strictEqual(applySummarySolution(keyedOriginal,{answer_source:'linguistic_solution',items:{[keyedOriginal.item.id]:{answer_keys:['4'],answer_jp:'bad',explanation_vi:'bad'}}}),keyedOriginal);
console.log('compiled solutions DOM PASS: all 2269 summaries resolved; 224 supplements, 2 source corrections, canonical grading unchanged');
