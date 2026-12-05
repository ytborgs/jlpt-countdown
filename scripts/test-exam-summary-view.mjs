import assert from 'node:assert/strict';
import fs from 'node:fs';
import { summaryKind, summaryColumns, startSummaryView } from '../exam-summary-view.js';
const root = new URL('../', import.meta.url);
const read = path => fs.readFileSync(new URL(path, root), 'utf8');
for (const page of ['exam-kanji-day-1-list.html','exam-vocab-day-2.html','exam-synonym-day-3.html']) assert(summaryKind('/jlpt-countdown/'+page));
assert.equal(summaryKind('/jlpt-countdown/study.html','#grammar-day-4'), 'grammar');
for (const hash of ['#grammar-day-4-quiz','#grammar','#verbs','']) assert.equal(summaryKind('/jlpt-countdown/study.html',hash), null);
assert.equal(summaryKind('/jlpt-countdown/exam-final-review.html'), null);
assert.equal(summaryColumns('grammar').length, 5);
assert.equal(summaryColumns('synonyms').length, 4);

class Node {
  constructor(className='') { this.className=className;this.children=[];this.hidden=false;this.attrs={};this.listeners={};this.isConnected=true;this.offsetHeight=96;this.classes=new Set();this.classList={contains:n=>this.classes.has(n),toggle:(n,on)=>on?this.classes.add(n):this.classes.delete(n)}; }
  append(n){this.children.push(n);}
  prepend(n){this.children.unshift(n);}
  querySelector(selector){return selector.includes('review-summary-columns')?this.children.find(n=>n.className==='review-summary-columns')||null:null;}
  querySelectorAll(){return this.children.filter(n=>n.className==='entry'||n.className==='grammar-card');}
  setAttribute(k,v){this.attrs[k]=v;}
  addEventListener(k,fn){this.listeners[k]=fn;}
  getBoundingClientRect(){return {top:100,bottom:160};}
}
function setup(study=false){
  const list=new Node(),toolbar=new Node(),body=new Node(),callbacks={},observers=[];
  const entries=[new Node(study?'grammar-card':'entry'),new Node(study?'grammar-card':'entry')];list.children=[...entries];
  const check={checked:true};entries[0].existingControl=check;
  globalThis.location={pathname:study?'/jlpt-countdown/study.html':'/jlpt-countdown/exam-vocab-day-2.html',hash:study?'#grammar-day-4':''};
  globalThis.document={body,documentElement:{style:{setProperty(){}}},getElementById:id=>id==='study-list'?list:toolbar.children.find(n=>n.id===id),querySelector:selector=>selector==='main'?list:toolbar,createElement:()=>new Node()};
  globalThis.window={addEventListener:(name,fn)=>callbacks[name]=fn,scrollBy(){}};
  globalThis.requestAnimationFrame=fn=>fn();
  globalThis.MutationObserver=class{constructor(fn){this.fn=fn;}observe(target){observers.push({target,fn:this.fn});}};
  startSummaryView();
  return {list,toolbar,body,entries,check,callbacks,observers,button:toolbar.children.find(n=>n.id==='exam-summary-toggle')};
}
for(const study of [false,true]){
  const s=setup(study);
  assert.equal(s.button.textContent,'Bảng tổng hợp');assert(!s.body.classes.has('exam-summary-view'));
  s.button.listeners.click();assert.equal(s.button.textContent,'Dạng thẻ');assert(s.body.classes.has('exam-summary-view'));
  assert.equal(s.button.attrs['aria-pressed'],'true');
  const columns=s.list.querySelector(':scope > .review-summary-columns');assert(columns&&!columns.hidden);
  assert.equal(columns.children.length,study?5:4);
  assert(s.entries.every(n=>s.list.children.includes(n)));assert.equal(s.entries[0].existingControl,s.check);assert(s.check.checked);
  s.button.listeners.click();assert.equal(s.button.textContent,'Bảng tổng hợp');assert(columns.hidden);assert(!s.body.classes.has('exam-summary-view'));
  s.button.listeners.click();assert.equal(s.list.children.filter(n=>n.className==='review-summary-columns').length,1);
  if(study){
    s.list.children=[...s.entries];s.observers.find(o=>o.target===s.list).fn();
    assert(s.list.querySelector(':scope > .review-summary-columns'),'header restored after search/filter render');
    location.hash='#synonyms';s.callbacks.hashchange();assert(s.button.hidden);assert(!s.body.classes.has('exam-summary-view'));
    location.hash='#grammar-day-4';s.callbacks.hashchange();assert(!s.button.hidden);assert(s.body.classes.has('exam-summary-view'));
    s.body.classes.add('study-flash-active');s.observers.find(o=>o.target===s.body).fn();assert(s.button.hidden);assert(!s.body.classes.has('exam-summary-view'));
    s.body.classes.delete('study-flash-active');s.observers.find(o=>o.target===s.body).fn();assert(!s.button.hidden);assert(s.body.classes.has('exam-summary-view'));
  }
}
for(const name of ['exam-kanji-day-1-list','exam-vocab-day-2','exam-synonym-day-3','study'])for(const ext of ['js','css'])assert(read(name+'.html').includes('exam-summary-view.'+ext+'?v=77-summary-4'));
for(const script of ['build-kanji-day-1-list.py','build-vocab-day-2.py','build-synonym-day-3.py'])assert(read('scripts/'+script).includes('exam-summary-view.js?v={release}-summary-4'));
assert(!/localStorage|sessionStorage|fetch\(/.test(read('exam-summary-view.js')), 'presentation must not duplicate data or storage');
assert(read('sw.js').includes('exam-summary-view.css?v=${RELEASE}-summary-4'));
assert(read('sw.js').includes('exam-summary-view.js?v=${RELEASE}-summary-4'));
console.log('test-exam-summary-view PASS: 4 pages, reversible DOM, controls preserved, rerender/hash/flash scoping');

const css=read('exam-summary-view.css');
// Compact rows must keep the existing exam-style copy, with lighter normal weight.
assert(!css.includes(".lemma .lemma-plain,\n"));
assert(/\.lemma \.lemma-plain \{[^}]*display:inline;[^}]*font-weight:400;[^}]*color:var\(--muted\)/s.test(css));

assert(css.includes(':not(.lemma-plain-pair) { display:none; }'));
assert(/\.lemma-plain-pair \{\s*display:block; grid-column:2; grid-row:2;/.test(css));
