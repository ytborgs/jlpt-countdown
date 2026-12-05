/** Read-only quiz summary. Source objects, answer keys and study progress are never mutated. */
import { createRubyText } from './grammar.js?v=83';
import { answerKeys } from './study-session.js?v=83';
import { el, createPracticeStem, createStarStem, sentenceGloss, quickExplanation, learningExplanation, learningReason } from './study-render.js?v=83';
import { inline } from './mock-render.js?v=83';

export function summaryAnswerKeys(item) {
  if (!Array.isArray(item.accepted_answers)) return answerKeys(item);
  const keys = item.accepted_answers.map(String);
  return keys.length && keys.every(key => item.choices?.some(c => String(c.key) === key)) ? [...new Set(keys)] : [];
}

/** Proposed study answers never become canonical grading keys. */
export const summaryDisplayKeys = item => summaryAnswerKeys(item).length ? summaryAnswerKeys(item) : item.summary_solution?.answer_keys || [];
export function applySummarySolution(row, supplement) {
  if(summaryAnswerKeys(row.item).length || supplement?.answer_source!=='linguistic_solution')return row;
  const solution=supplement.items?.[row.item.id];
  if(!solution || !Array.isArray(solution.answer_keys) || !solution.explanation_vi || !solution.answer_jp)return row;
  if(solution.answer_keys.some(key=>!row.item.choices.some(c=>String(c.key)===String(key))))return row;
  if(!solution.answer_keys.length && solution.resolution!=='source_error')return row;
  return {...row,item:{...row.item,summary_solution:solution}};
}

/** Preserve source sequence, including nested mock passages and repeated source numbering. */
/** ["2018-T07","2020-T12"] -> "N3: T7/2018, T12/2020"; '' when nothing is verified. */
export function formatExamSources(exams) {
  const parts = (Array.isArray(exams) ? exams : []).map(e => {
    const m = /^(\d{4})-T(07|12)$/.exec(String(e));
    return m ? 'T' + Number(m[2]) + '/' + m[1] : '';
  }).filter(Boolean);
  return parts.length ? 'N3: ' + parts.join(', ') : '';
}
/** "2015-T07#19" -> "2015-T07"; null when malformed. */
const examRefKey = ref => { const m = /^(20\d\d-T(?:07|12))#\d+$/.exec(String(ref || '')); return m ? m[1] : null; };
/**
 * One short line about where a set comes from, from verified data only:
 * `sources` maps item id -> exams found by matching the 32 real exams; compiled sets list their references.
 */
export function examSourceLine(rows, sources = {}) {
  const refs = new Set();
  for (const { item } of rows) for (const r of Array.isArray(item.exam_refs) ? item.exam_refs : []) { const k = examRefKey(r); if (k) refs.add(k); }
  if (refs.size) {
    const list = [...refs].sort().map(k => formatExamSources([k]).replace('N3: ', ''));
    return 'Câu biên soạn, không phải đề gốc; kiến thức tham chiếu từ các kỳ thi JLPT N3 thật: ' + list.join(', ') + '.';
  }
  const hit = rows.filter(({ item }) => formatExamSources(sources[item.id])).length;
  return hit ? 'Đối chiếu với đề thật 32 kỳ: ' + hit + '/' + rows.length + ' câu có trong đề JLPT N3 (ghi N3: Txx/20xx ở từng câu); câu còn lại không tìm thấy trong đề.' : '';
}
export function flattenSummaryDocument(doc) {
  if (doc.summary_kind==='vocabulary') return (doc.items || []).map((item,index)=>({item,index,passage:null,groupId:'',label:''}));
  const rows = [];
  const visit = (items, passage = null, groupId = '') => {
    for (const item of items || []) {
      if (!item || typeof item !== 'object') continue;
      if (item.item_kind === 'passage' || Array.isArray(item.questions)) {
        visit(item.questions, item, item.id);
      } else if (Array.isArray(item.choices) && item.choices.length) {
        const ownPassage = item.passage_jp ? item : passage;
        rows.push({ item, index: rows.length, passage: ownPassage,
          groupId: ownPassage ? (groupId || ownPassage.passage_jp) : '',
          label: [item.section, item.mondai != null ? 'Mondai ' + item.mondai : ''].filter(Boolean).join(' · ') });
      }
    }
  };
  visit(doc.items);
  return rows;
}
const normalize = value => String(value || '').normalize('NFKC').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
export function matchesSummarySearch(row, query) {
  const needle = normalize(query.trim());
  if (!needle) return true;
  const q = row.item;
  return normalize([q.stem_jp,q.question_jp,q.lemma_jp,q.target,q.stem_gloss_vi,q.translation_vi,q.meaning_vi,row.label,
    q.meaning_en,...(q.choices || []).map(c => c.text_jp),...(q.choice_analyses || []).map(c => c.meaning_vi),
    ...(q.answer_details || []).flatMap(d => [d.kanji_jp,d.reading,d.han_viet,d.meaning_vi]),row.passage?.passage_jp].join(' ')).includes(needle);
}
export const normalRuby = segments => Array.isArray(segments) ? segments.map(s => ({ text: s.text ?? s.t, ...(s.reading || s.r ? { reading: s.reading || s.r } : {}) })) : undefined;
const validRuby = (value, segs) => Array.isArray(segs) && segs.every(s => typeof s?.text === 'string') && segs.map(s=>s.text).join('') === value;
function sourceText(tag, value, ruby, isMock = false, target = '') {
  value = String(value || '');
  const normalized = normalRuby(ruby);
  if (isMock) {
    const node = el(tag, '', '', 'ja');
    node.append(inline(value, validRuby(value, normalized) ? normalized.map(s=>({t:s.text,r:s.reading})) : null, true));
    return node;
  }
  if (target) return createPracticeStem(value, normalized, target);
  return createRubyText(tag, value, normalized);
}
function shortWord(jp) { return jp && jp.length <= 18 && !/[。、！？]/.test(jp); }
function glossParts(value) {
  // Existing day-sheet glosses encode Hán Việt before a middle dot.
  const parts = String(value || '').split(' · ');
  return parts.length > 1 ? { hv: parts.shift().toLocaleUpperCase('vi'), meaning: parts.join(' · ') } : { hv:'', meaning:String(value || '') };
}
export function choiceFacts(item, choice, facts = {}) {
  const key = String(choice.key);
  const detail = (item.answer_details || []).find(d=>String(d.key)===key) || {};
  const analysis = (item.choice_analyses || []).find(d=>String(d.key)===key) || {};
  const correct=summaryDisplayKeys(item).includes(key);
  const kanjiReading=/^kanji_reading/.test(item.subtype || '');
  const kanjiWriting=/^kanji_writing/.test(item.subtype || '');
  const targetWord=correct && kanjiReading && /[\u3400-\u9fff々]/.test(item.target || '') ? item.target : '';
  const targetReading=correct && kanjiWriting && !/[\u3400-\u9fff々]/.test(item.target || '') ? item.target : '';
  const reading=detail.reading || (targetWord ? choice.text_jp : targetReading) || '';
  const display = facts[item.id]?.[key];
  const source = display?.text_jp ? display : null;
  let jp = choice.text_jp || '';
  let ruby = choice.text_ruby || choice.ruby;
  if (source) { jp=source.text_jp; ruby=source.ruby; }
  else if (shortWord(detail.kanji_jp || targetWord)) {
    jp=detail.kanji_jp || targetWord;
    if (reading && reading!==jp) ruby=[{text:jp,reading}];
  }
  const solution=correct ? item.summary_solution : null;
  if(solution && shortWord(choice.text_jp) && shortWord(solution.answer_jp)) {
    // Keep each distinct dictionary variant as printed rather than replacing it with the preferred one.
    jp=solution.answer_keys[0]===key ? solution.answer_jp : choice.text_jp;
    if(solution.reading && solution.reading!==jp && solution.answer_keys[0]===key)ruby=solution.answer_ruby || [{text:jp,reading:solution.reading}];
  }
  const encoded = glossParts(analysis.meaning_vi);
  return { jp, ruby, reading, hanViet: String(solution?.han_viet || detail.han_viet || (correct && (kanjiReading || kanjiWriting) ? item.han_viet : '') || encoded.hv).toLocaleUpperCase('vi'),
    meaning: solution?.meaning_vi || detail.example_vi || detail.meaning_vi || (correct && (kanjiReading || kanjiWriting) ? item.meaning_vi : '') || encoded.meaning || '', english: detail.meaning_en || '', analysis };
}

export function createSummaryQuestion(row, options = {}) {
  const { item, index } = row;
  if(item.type==='vocabulary') return createSummaryVocabulary(row);
  const keys = summaryDisplayKeys(item), keyed=keys.length>0, solution=item.summary_solution;
  const card = el('article', '', 'qs-question');
  card.id='question-'+(index+1); card.dataset.questionId=item.id || '';
  const head=el('div','','qs-question-head');
  head.append(el('span',String(index+1)+'.','qs-number'));
  if (row.label) head.append(el('small',row.label,'qs-label'));
  const examText = formatExamSources(options.sources?.[item.id]);
  if (examText) head.append(el('small',examText,'qs-label qs-exam'));
  card.append(head);
  const stem=item.stem_jp || item.question_jp || item.lemma_jp || '';
  const isMock=!!item.item_kind;
  const stemNode=item.subtype==='star_rearrange' ? createStarStem(stem,item.star_position)
    : sourceText('p',stem,item.stem_ruby || item.lemma_ruby,isMock,item.target);
  stemNode.classList.add('qs-stem');card.append(stemNode);
  if (item.intro_jp) card.append(el('p',item.intro_jp,'qs-intro','ja'));
  const gloss=sentenceGloss(item) || item.translation_vi || (!item.stem_jp ? item.meaning_vi : '') || '';
  if(gloss)card.append(el('p','→ '+gloss,'qs-translation'));
  if(!keyed && !solution)card.append(el('p','Chưa có đáp án để đối chiếu.','qs-unkeyed'));
  if(solution)head.append(el('small',solution.resolution==='source_error'?'Câu nguồn có lỗi':'Tự giải','qs-solution-label'));
  if(item.study_note_vi && !solution)card.append(el('p',item.study_note_vi,'qs-translation'));
  if(item.review_note_vi)card.append(el('p',item.review_note_vi,'qs-unkeyed'));
  const list=el('ol','','qs-choices');
  if (item.choices.some(c=>String(c.text_jp || '').length>45)) list.classList.add('qs-long-choices');
  for(const choice of item.choices) {
    const key=String(choice.key), correct=keyed && keys.includes(key);
    const facts=choiceFacts(item,choice,options.facts);
    const li=el('li','','qs-choice');li.dataset.key=key;
    if(correct){li.classList.add('qs-correct');li.setAttribute('aria-label','Phương án '+key+' · Đáp án đúng');}
    li.append(el('span',key+'.','qs-choice-number'));
    const content=el('div','','qs-choice-content');
    const line=el('div','','qs-choice-line');
    line.append(sourceText('span',facts.jp,facts.ruby,false));
    if(facts.hanViet)line.append(el('span',facts.hanViet,'qs-hv'));
    if(facts.meaning)line.append(el('span',facts.meaning,'qs-meaning'));
    content.append(line);
    if(facts.reading && shortWord(facts.jp) && !normalRuby(facts.ruby)?.some(s=>s.reading) && facts.reading!==facts.jp)content.append(el('small',facts.reading,'qs-reading','ja'));
    if(facts.english)content.append(el('small',facts.english,'qs-reading','en'));
    li.append(content);
    if(correct){const tick=el('span','✓','qs-tick');tick.setAttribute('aria-hidden','true');li.append(tick);}
    list.append(li);
  }
  card.append(list);
  if(keyed && item.subtype==='star_rearrange') {
    if(Array.isArray(item.correct_order))card.append(el('p','Thứ tự: '+item.correct_order.join(' → ')+' · ★ ô '+item.star_position,'qs-order'));
    if(item.completed_jp)card.append(sourceText('p',item.completed_jp,item.completed_ruby,false));
    if(item.completed_vi && item.completed_vi!==gloss)card.append(el('p',item.completed_vi,'qs-translation'));
  }
  if(solution) {
    const answer=el('div','','qs-solution');
    answer.append(el('small',solution.resolution==='source_error'?'Cách diễn đạt đúng để nhớ':'Đáp án tự giải · Ghi nhớ'));
    answer.append(sourceText('strong',solution.answer_jp,solution.answer_ruby || (solution.reading && solution.reading!==solution.answer_jp ? [{text:solution.answer_jp,reading:solution.reading}] : null)));
    if(solution.han_viet)answer.append(el('span',solution.han_viet,'qs-hv'));
    if(solution.meaning_vi)answer.append(el('span',solution.meaning_vi));
    answer.append(el('p',solution.explanation_vi,'qs-solution-reason'));
    if(solution.note_vi)answer.append(el('p',solution.note_vi,'qs-solution-note'));
    card.append(answer);
  }
  if(keyed && !solution) {
    const quick=quickExplanation(item) || item.tip_vi || '';
    const tip=item.summary_language_added && quick.length>180 ? '' : quick;
    if(tip && tip!==gloss)card.append(el('p',tip,'qs-tip'));
    const reasons=(item.choice_analyses || []).filter(a=>a.reason_vi);
    const explanation=learningExplanation(item);
    if(reasons.length || explanation || (item.grammar_points || []).length) {
      const more=el('details','','qs-explanation');more.append(el('summary','Giải thích'));
      if(explanation)more.append(el('p',explanation));
      for(const analysis of reasons)more.append(el('p',analysis.key+'. '+learningReason(item,analysis)));
      for(const point of item.grammar_points || []) {
        if(point.pattern)more.append(el('strong',point.pattern,'','ja'));
        for(const value of [point.structure,point.meaning,point.notes])if(value)more.append(el('p',value));
      }
      card.append(more);
    }
  }
  if(Array.isArray(item.script) && item.script.length) {
    const script=el('details','','qs-passage');script.append(el('summary','Hội thoại · bản dịch'));
    for(const line of item.script){const p=el('p','','qs-script','ja');p.append(el('strong',(line.speaker || '')+': '),sourceText('span',line.text_jp,line.text_ruby));script.append(p);}
    if(item.script_vi)script.append(el('p',item.script_vi,'qs-translation'));
    card.append(script);
  }
  return card;
}
export function createSummaryPassage(row) {
  const p=row.passage;if(!p)return null;
  const details=el('details','','qs-passage');details.append(el('summary',p.title_jp || 'Mở bài đọc / đoạn văn'));
  const japanese=sourceText('div',p.passage_jp,p.passage_ruby,!!p.item_kind);
  if(!p.passage_vi){details.append(japanese);return details;}
  const uid='qs-passage-'+row.index, tabs=el('div','','qs-passage-tabs');
  tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label','Ngôn ngữ bài đọc');
  const languages=[['ja','日本語'],['vi','Tiếng Việt']];
  const panels=[el('div','','qs-passage-panel'),el('div','','qs-passage-panel')];
  panels[0].append(japanese);panels[1].append(el('div',p.passage_vi,'qs-passage-vi','vi'));
  const buttons=languages.map(([lang,label],i)=>{
    const button=el('button',label,'qs-passage-tab',lang);button.type='button';button.id=uid+'-tab-'+lang;
    button.setAttribute('role','tab');button.setAttribute('aria-controls',uid+'-panel-'+lang);
    panels[i].id=uid+'-panel-'+lang;panels[i].setAttribute('role','tabpanel');
    panels[i].setAttribute('aria-labelledby',button.id);panels[i].tabIndex=0;
    return button;
  });
  const activate=(index,focus=false)=>{
    buttons.forEach((button,i)=>{button.setAttribute('aria-selected',String(i===index));button.tabIndex=i===index?0:-1;panels[i].hidden=i!==index;});
    if(focus)buttons[index].focus();
  };
  buttons.forEach((button,i)=>{
    button.addEventListener('click',()=>activate(i));
    button.addEventListener('keydown',event=>{
      const target=event.key==='Home'?0:event.key==='End'?1:event.key==='ArrowLeft'||event.key==='ArrowRight'?1-i:null;
      if(target!==null){event.preventDefault();activate(target,true);}
    });
  });
  activate(0);tabs.append(...buttons);details.append(tabs,...panels);
  return details;
}

export function createSummaryVocabulary({item,index}) {
  const card=el('article','','qs-question qs-vocab');card.id='question-'+(index+1);card.dataset.questionId=item.id;
  const word=el('div','','qs-vocab-word');word.append(el('span',(index+1)+'.','qs-number'),createRubyText('h2',item.lemma_jp,item.lemma_ruby));
  const english=el('p',item.meaning_en || '—','qs-vocab-english','en');
  if(!item.meaning_en)english.setAttribute('aria-label','English chưa ghi trong tài liệu');
  card.append(word,english,el('p',item.meaning_vi || 'Chưa ghi nghĩa trong tài liệu.','qs-vocab-notes'));
  return card;
}

/** Add language fields only; keys/choices/provenance and the original objects stay intact. */
export function applySummaryLanguage(row, supplement) {
  const source=row.item, extra=supplement?.items?.[source.id];
  const passageExtra=row.passage && Object.values(supplement?.passages || {}).find(p=>p.question_ids.includes(row.passage.id));
  const passage=passageExtra ? {...row.passage,
    passage_vi:row.passage.passage_vi || passageExtra.text_vi,
    passage_ruby:row.passage.passage_ruby || passageExtra.ruby
  } : row.passage;
  if(!extra)return passage===row.passage?row:{...row,passage};
  const item={...source,summary_language_added:true};
  if(!sentenceGloss(source) && !source.translation_vi && extra.stem_gloss_vi)item.stem_gloss_vi=extra.stem_gloss_vi;
  if(!source.explanation && extra.explanation)item.explanation=extra.explanation;
  if(!source.meaning_vi && extra.target_meaning_vi)item.meaning_vi=extra.target_meaning_vi;
  if(extra.study_note_vi)item.study_note_vi=extra.study_note_vi;
  if(extra.review_note_vi)item.review_note_vi=extra.review_note_vi;
  const byKey=new Map((source.choice_analyses || []).map(a=>[String(a.key),a]));
  item.choice_analyses=(source.choices || []).map(choice=>{
    const original=byKey.get(String(choice.key)) || {}, fill=extra.choices?.[String(choice.key)] || {};
    return {...original,key:String(choice.key),text_jp:original.text_jp || choice.text_jp,
      meaning_vi:original.meaning_vi || fill.meaning_vi || '', reason_vi:original.reason_vi || fill.reason_vi || ''};
  });
  return {...row,item,passage};
}
