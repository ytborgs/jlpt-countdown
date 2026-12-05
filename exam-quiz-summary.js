/** Read-only entry point: fetch one selected set, no study selections/progress writes. */
import { orderIndexes, examSourceLine, flattenSummaryDocument, matchesSummarySearch, createSummaryQuestion, createSummaryPassage, applySummaryLanguage, applySummarySolution } from './exam-quiz-summary-render.js?v=86-summary-quiz-7';
const allSets=()=>[...catalog.sets,...(catalog.reference_lists || [])];
const VERSION='86-summary-quiz-7', DATA_VERSION='86', PAGE_SIZE=60;
const select=document.getElementById('qs-set'), search=document.getElementById('qs-search'), list=document.getElementById('qs-list');
const status=document.getElementById('qs-status'), more=document.getElementById('qs-more'), errorBox=document.getElementById('qs-error');
let catalog, selected, rows=[], facts={}, sources={}, limit=PAGE_SIZE, requestId=0;
const localUrl=(path,version=DATA_VERSION)=>{
  if(typeof path!=='string' || !path.startsWith('./study-data/') || path.includes('..'))throw new Error('Đường dẫn dữ liệu không hợp lệ.');
  return path+'?v='+version;
};
async function fetchJSON(path,version=DATA_VERSION) {
  const controller=new AbortController(), timer=setTimeout(()=>controller.abort(),20000);
  try {
    const response=await fetch(localUrl(path,version),{signal:controller.signal});
    if(!response.ok)throw new Error('Không tải được dữ liệu (HTTP '+response.status+').');
    return await response.json();
  } finally {clearTimeout(timer);}
}
function setError(message){errorBox.hidden=false;document.getElementById('qs-error-text').textContent=message;status.textContent='Chưa tải được danh sách.';more.hidden=true;}
function render(){
  const matches=rows.filter(row=>matchesSummarySearch(row,search.value));list.replaceChildren();
  let host=list,lastGroup='';
  for(const row of matches.slice(0,limit)) {
    if(row.passage && row.groupId!==lastGroup){host=document.createElement('section');host.className='qs-group';host.append(createSummaryPassage(row));list.append(host);lastGroup=row.groupId;}
    else if(!row.passage){host=list;lastGroup='';}
    host.append(createSummaryQuestion(row,{facts,sources}));
  }
  const visible=Math.min(matches.length,limit);
  const unit=selected.unit || 'câu';
  const unresolved=rows.filter(r=>!r.item.summary_solution && !r.item.correct_answer && !r.item.correct_answers?.length && !r.item.accepted_answers?.length).length;
  const note=selected.kind==='vocabulary' ? 'Bảng từ vựng · không chấm điểm' : unresolved ? unresolved+' câu chưa tải được lời giải' : selected.solution_count ? 'Đáp án hiện sẵn · có lời giải biên soạn' : 'Đáp án hiện sẵn';
  status.textContent=`Hiện ${visible}/${matches.length} ${unit}${search.value.trim() ? ' phù hợp · Bộ có '+rows.length+' '+unit : ''} · ${note}`;
  if(!matches.length)status.textContent='Không có câu phù hợp.';
  more.hidden=visible===matches.length;more.textContent='Xem thêm '+Math.min(PAGE_SIZE,matches.length-visible)+' '+unit;
}
const sourceNames={none:'Chưa có key',visual_annotation:'Đánh dấu trong tài liệu',provided_html_annotation:'Đánh dấu trong bản tài liệu',source_printed:'Đáp án in trong tài liệu',official_answer_key:'Key đáp án của tài liệu',ai_compiled:'Câu tự biên soạn, chưa có người duyệt',authored_selfchecked:'Câu mô phỏng, tự kiểm tra'};
function updateHeader(){
  document.getElementById('qs-title').textContent=selected.title;
  document.title=selected.title+' · Danh sách tổng hợp · JLPT N3';
  const practice=document.getElementById('qs-practice');practice.hidden=!selected.practice_url;if(selected.practice_url)practice.href=selected.practice_url;
  const info=document.getElementById('qs-source');info.replaceChildren();
  if(selected.kind==='vocabulary'){for(const text of ['Danh sách tổng hợp · '+selected.count+' từ.',selected.notice]){const p=document.createElement('p');p.textContent=text;info.append(p);}return;}
  if(selected.language_path){const p=document.createElement('p');p.textContent='Có bản dịch/giải thích bổ sung để ôn tập (biên soạn ngôn ngữ, chưa có người duyệt).';info.append(p);}
  if(selected.solution_count){const p=document.createElement('p');p.textContent=selected.solution_count+' câu có đáp án/lời giải tự biên soạn, chưa có người duyệt; không phải key nguồn hay đáp án chính thức. Câu nguồn có lỗi được ghi cách diễn đạt đúng riêng, không tô một lựa chọn sai.';info.append(p);}
  for(const text of [`Danh sách tổng hợp · ${selected.count} câu · ${selected.keyed_count} có đáp án · ${selected.unkeyed_count} thiếu key gốc · ${selected.solution_count || 0} có lời giải bổ sung.`,
    'Chế độ đọc ôn nhanh, không chấm điểm và không thay đổi tiến độ luyện tập.',
    'Nguồn đáp án: '+selected.answer_sources.map(s=>sourceNames[s] || s).join('; '),
    'Cách đọc/Hán Việt có theo nguồn; bản dịch và giải thích còn thiếu được bổ sung riêng. Bài đọc mở khi cần, có tab 日本語 / Tiếng Việt để xem bản dịch toàn văn. Hội thoại và giải thích mở riêng.']){const p=document.createElement('p');p.textContent=text;info.append(p);}
}
async function loadSet(id,updateURL=true){
  const ticket=++requestId;selected=allSets().find(s=>s.id===id);
  if(!selected){rows=[];list.replaceChildren();document.getElementById('qs-practice').hidden=true;setError('Không tìm thấy bộ câu hỏi. Hãy chọn một bộ trong danh sách.');return;}
  select.value=id;rows=[];facts={};sources={};limit=PAGE_SIZE;search.value='';list.replaceChildren();more.hidden=true;errorBox.hidden=true;
  status.textContent='Đang tải câu hỏi…';updateHeader();
  if(updateURL){const url=new URL(location.href);url.searchParams.set('set',id);url.hash='';history.pushState(null,'',url);}
  try{
    const doc=await fetchJSON(selected.path);if(ticket!==requestId)return;
    rows=flattenSummaryDocument(doc);
    if(rows.length!==selected.count)throw new Error('Danh mục và bộ câu hỏi chưa đồng bộ. Vui lòng tải lại trang.');
    try{const all=await fetchJSON('./study-data/exam-sources.json',VERSION);if(ticket!==requestId)return;sources=all.quiz?.[selected.id]||{};}catch{sources={};}
    // STT Order: items with no verified exam first, then newest exam first. The source number stays in data-source-no only.
    if(Object.keys(sources).length && !rows.some(r=>r.passage)){
      rows=orderIndexes(rows.map(r=>sources[r.item.id])).map((from,index)=>({...rows[from],index,sourceIndex:rows[from].index}));
    }
    {const line=examSourceLine(rows,sources);if(line){const p=document.createElement('p');p.className='qs-exam-source';p.textContent=line;document.getElementById('qs-source').prepend(p);}}
    if(selected.solution_path){
      // Load solutions before first render so a successful request never flashes an unresolved card.
      const solutions=await fetchJSON(selected.solution_path,VERSION);if(ticket!==requestId)return;
      if(solutions.set_id!==selected.id || solutions.base_sha256!==selected.source_sha256)throw new Error('Lời giải chưa khớp phiên bản câu hỏi.');
      rows=rows.map(row=>applySummarySolution(row,solutions));
    }
    render();
    if(selected.language_path){
      try{const language=await fetchJSON(selected.language_path,VERSION);if(ticket!==requestId)return;
        if(language.base_sha256!==selected.source_sha256)throw new Error('Bản dịch chưa khớp phiên bản câu hỏi.');
        rows=rows.map(row=>applySummaryLanguage(row,language));render();
      }catch{if(ticket===requestId)status.textContent+=' · Chưa tải được bản dịch bổ sung.';}
    }
    if(selected.facts_path){
      try{const data=await fetchJSON(selected.facts_path,VERSION);if(ticket===requestId){facts=data.items || {};render();}}
      catch{if(ticket===requestId)status.textContent+=' · Một số furigana bổ sung chưa tải được.';}
    }
  }catch(error){if(ticket===requestId)setError(error.name==='AbortError'?'Kết nối quá lâu. Vui lòng thử lại.':error.message);}
}
async function start(){
  errorBox.hidden=true;
  try{
    catalog=await fetchJSON('./study-data/quiz-summary-catalog.json',VERSION);
    if(!Array.isArray(catalog.sets) || !catalog.sets.length)throw new Error('Danh mục chưa có bộ câu hỏi.');
    select.replaceChildren();
    for(const group of catalog.groups){const optgroup=document.createElement('optgroup');optgroup.label=group.title;for(const set of allSets().filter(s=>s.group===group.id)){const option=new Option(set.title+' · '+set.count+' '+(set.unit || 'câu'),set.id);optgroup.append(option);}select.append(optgroup);}
    const id=new URL(location.href).searchParams.get('set') || catalog.sets[0].id;await loadSet(id,false);
  }catch(error){setError(error.name==='AbortError'?'Kết nối quá lâu. Vui lòng thử lại.':error.message);}
}
select.addEventListener('change',()=>loadSet(select.value));
search.addEventListener('input',()=>{limit=PAGE_SIZE;render();});
more.addEventListener('click',()=>{limit+=PAGE_SIZE;render();});
document.getElementById('qs-retry').addEventListener('click',()=>catalog?loadSet(select.value,false):start());
window.addEventListener('popstate',()=>{if(catalog)loadSet(new URL(location.href).searchParams.get('set') || catalog.sets[0].id,false);});
const header=document.querySelector('.qs-header');
const measure=()=>document.documentElement.style.setProperty('--qs-header-height',header.offsetHeight+'px');measure();
if('ResizeObserver' in window)new ResizeObserver(measure).observe(header);
start();
