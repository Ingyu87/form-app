import {types, question, initial, parseDraft, ready, privateInfo, lines} from './draft.js';

const $ = id => document.getElementById(id);
const node = (tag, text, css='') => {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (css) element.className = css;
  return element;
};
const action = (caption, fn) => { const b = node('button', caption); b.onclick = fn; return b; };
const mobile = matchMedia('(max-width:740px)');
const {login, google, ai} = document.body.dataset;
let auth = {signedIn: login === '1', googleReady: google === '1', aiReady: ai === '1'};
let draft = initial(true), active = 0, modified = false, pending = false, isPreview = false;
let finished = false, fileSeq = 0;
const current = () => draft.questions[active];
const privacyMessage = '이름·학교·학번·전화번호·주소 등 개인정보로 보이는 부분을 지워 주세요.';
const moveTo = id => { if (mobile.matches) $(id).scrollIntoView({block:'start'}); };
function notice(message, bad=false, link='') {
  $('message').textContent = message;
  $('notice').classList.toggle('bad', bad);
  $('notice').hidden = !message;
  $('editorLink').hidden = !/^https:\/\/docs\.google\.com\/forms\/d\/[\w-]+\/edit$/.test(link);
  if (!$('editorLink').hidden) $('editorLink').href = link;
}
$('dismiss').onclick = () => notice('');
function change() {
  modified = true;
  $('isSample').hidden = true;
  $('reviewed').checked = false;
  finished = false;
  notice('');
  progress();
}
function progress() {
  const count = draft.questions.length;
  const mandatory = draft.questions.filter(q=>q.required).length;
  $('progress').textContent = count+'문항 · 필수 '+mandatory+'개';
}
function updateButtons() {
  const {googleReady, signedIn, aiReady} = auth;
  $('login').hidden = signedIn;
  $('login').textContent = googleReady ? 'Google 연결 ↗' : 'Google 연결 안내';
  $('login').setAttribute('aria-disabled',String(!googleReady));
  $('logout').hidden = !signedIn;
  $('aiHelp').textContent = !aiReady ? '지금은 직접 편집할 수 있어요. 원문에서 질문과 보기를 복사해 문항에 붙여 넣으세요.'
    : !signedIn ? 'Google 계정을 연결하면 GPT로 발췌문을 정리할 수 있어요. 직접 편집할 때는 로그인할 필요가 없어요.'
    : '발췌문은 12,000자까지 보낼 수 있어요. 정리한 문항을 사용하기 전에 원문과 대조하세요.';
  $('aiCheck').hidden = !aiReady || !signedIn;
  $('analyze').hidden = !aiReady;
  $('analyze').disabled = !signedIn || !$('consent').checked || !$('excerpt').value.trim() || pending;
  $('reviewHelp').textContent = !googleReady ? 'Google 연결 전에는 위의 파일 저장을 눌러 설문지를 보관하세요.'
    : !signedIn ? '위에서 Google 계정을 연결하세요. 편집 창은 닫지 마세요.'
    : '제목·설명·문항만 Google에 보내 응답을 받지 않는 초안을 만듭니다. 공개 여부는 Google 설문지에서 결정하세요.';
  $('create').disabled = !signedIn || !$('reviewed').checked || pending || finished;
  $('create').textContent = finished ? '초안 링크를 확인하세요' : 'Google 설문지 초안 만들기';
}
$('login').onclick = event => {
  if (!auth.googleReady) {
    event.preventDefault();
    notice('Google 계정 연결은 아직 준비 중이에요. 설문지를 먼저 편집하고 파일로 저장해 두세요.');
  }
};
async function sync() {
  try {
    const response = await fetch('/api/status', {cache:'no-store'});
    if (!response.ok) return;
    const next = await response.json();
    if (next.signedIn !== auth.signedIn) {
      $('consent').checked = $('reviewed').checked = false;
      notice(next.signedIn ? 'Google 계정을 연결했습니다. 문항을 확인하세요.' : '계정 연결이 끝났어요. 편집한 내용은 이 창에 남아 있어요.');
    }
    auth = next;
    updateButtons();
  } catch { /* 오프라인에서도 편집을 유지한다. */ }
}
window.addEventListener('focus', sync);
async function post(path, data) {
  const response = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json','X-Survey-Action':'editor'},
    body:JSON.stringify(data),signal:AbortSignal.timeout(57000)});
  if (response.status===401) await sync();
  if (response.status===413) throw new Error('내용이 너무 길어요. 문항 수나 글자 수를 줄여 주세요.');
  const body = await response.json();
  if (!response.ok) {
    const err = new Error(body.error || '요청을 마치지 못했어요. 잠시 후 다시 시도하세요.');
    err.editUrl = body.editUrl;
    throw err;
  }
  return body;
}
function failure(err, other) {
  notice(err.constructor===Error ? err.message : other, true, err.editUrl);
}
$('logout').onclick = async () => {
  try { await post('/logout',{}); await sync(); }
  catch { notice('로그아웃을 확인하지 못했어요. 인터넷 연결을 확인하세요.',true); }
};
function lock(active, msg='') {
  pending = active;
  for (const el of document.querySelectorAll('header, .workspace')) el.inert = active;
  if (msg) notice(msg);
  updateButtons();
}
function sourceChange() {
  $('consent').checked = false;
  $('count').textContent = $('excerpt').value.length.toLocaleString('ko-KR')+'자';
  updateButtons();
}
$('excerpt').oninput = () => { fileSeq++; sourceChange(); };
$('consent').onchange = $('reviewed').onchange = updateButtons;
$('clear').onclick = () => {
  if ($('excerpt').value && !confirm('발췌문을 비울까요? 편집 중인 설문지는 그대로 남습니다.')) return;
  fileSeq++;
  $('excerpt').value = '';
  $('filename').textContent = 'PDF 또는 텍스트 열기';
  sourceChange();
};
$('trim').onclick = () => {
  const t = $('excerpt');
  if (t.selectionStart===t.selectionEnd) { t.focus(); return notice('발췌문에서 사용할 부분을 먼저 선택하세요.',true); }
  const part = t.value.slice(t.selectionStart,t.selectionEnd);
  if (!confirm('선택한 '+part.length+'자만 남길까요? 나머지 글은 발췌문에서 지워집니다.')) return;
  fileSeq++; t.value = part; sourceChange(); notice('');
};
async function readPdf(file, seq) {
  const lib = await import('./pdf/pdf.mjs');
  lib.GlobalWorkerOptions.workerSrc = '/static/pdf/pdf.worker.mjs';
  const data = new Uint8Array(await file.arrayBuffer());
  const task = lib.getDocument({data, isEvalSupported:false, cMapUrl:'/static/pdf/cmaps/', cMapPacked:true});
  task.onPassword = () => task.destroy();
  const pdf = await task.promise;
  const pages = [];
  try {
    if (pdf.numPages>100) throw new Error('100쪽 이하의 PDF를 열어 주세요. 필요한 쪽만 따로 저장할 수 있어요.');
    for (let n=1; n<=pdf.numPages; n++) {
      if (seq!==fileSeq) return '';
      notice('기기에서 PDF를 읽고 있어요. '+n+' / '+pdf.numPages+'쪽');
      const page = await pdf.getPage(n);
      const content = await page.getTextContent();
      pages.push(content.items.map(x=>(x.str||'')+(x.hasEOL?'\n':' ')).join('').trim());
      page.cleanup();
    }
  } finally { await pdf.destroy(); }
  if (!pages.some(Boolean)) throw new Error('텍스트가 없는 PDF입니다. 스캔본은 글자를 인식한 뒤 붙여 넣어 주세요.');
  return pages.join('\n\n');
}
async function openSource(file) {
  if (!file || pending) return;
  if (file.size>20*1024*1024 || !/\.(pdf|txt)$/i.test(file.name)) return notice('20MB 이하의 PDF나 TXT를 선택하세요.',true);
  if ($('excerpt').value && !confirm('기존 발췌문을 새 파일로 바꿀까요? 편집 중인 설문지는 그대로 남습니다.')) return;
  const seq = ++fileSeq;
  try {
    const content = /\.pdf$/i.test(file.name) ? await readPdf(file,seq) : await file.text();
    if (seq!==fileSeq) return;
    if (!content.trim() || content.length>500000) throw new Error('내용이 없거나 너무 길어요. 50만 자 이하의 글을 넣어 주세요.');
    $('excerpt').value = content;
    $('filename').textContent = file.name;
    sourceChange();
    notice('원문을 읽었습니다. 표의 순서와 빠진 글자를 확인하세요. 필요한 부분만 남겨 주세요.');
  } catch(err) {
    if (seq===fileSeq) failure(err,'파일을 읽지 못했어요. 잠금이 없는 PDF를 열거나 글을 붙여 넣어 주세요.');
  }
}
$('pick').onclick = () => $('file').click();
$('file').onchange = event => { openSource(event.target.files[0]); event.target.value=''; };
$('pick').ondragover = e => { e.preventDefault(); $('pick').classList.add('drag'); };
$('pick').ondragleave = () => $('pick').classList.remove('drag');
$('pick').ondrop = e => { e.preventDefault(); $('pick').classList.remove('drag'); openSource(e.dataTransfer.files[0]); };
document.addEventListener('dragover', e => { if(e.dataTransfer.types.includes('Files')) e.preventDefault(); });
document.addEventListener('drop', e => { if(e.dataTransfer.types.includes('Files')) e.preventDefault(); });

for (const [value,label] of Object.entries(types)) $('type').add(new Option(label,value));
$('title').oninput = e => { draft.surveyTitle=e.target.value; change(); };
$('description').oninput = e => { draft.surveyDescription=e.target.value; change(); };
$('number').oninput = e => { current().questionNumber=e.target.value; change(); };
$('question').oninput = e => { current().questionText=e.target.value; change(); };
$('required').onchange = e => { current().required=e.target.checked; change(); };
$('type').onchange = e => { current().questionType=e.target.value; change(); fields(); };
function area(key, label, hint) {
  const block = node('label', label);
  const text = node('textarea');
  text.rows=3; text.value=current()[key].join('\n'); text.placeholder=hint;
  text.oninput=()=>{ current()[key]=text.value.split('\n'); change(); };
  block.append(text);
  return block;
}
function fields() {
  const q=current(), kind=q.questionType;
  const region=$('fields'); region.replaceChildren();
  if (kind.endsWith('_GRID')) {
    const pair=node('div',undefined,'two');
    pair.append(area('rows','행 · 질문마다 한 줄','예) 자료가 이해하기 쉬웠다.'),area('columns','열 · 보기마다 한 줄','예) 그렇다\n보통이다\n아니다'));
    const choices=node('div',undefined,'choices');
    choices.append(node('span','숫자 보기','hint'));
    for (const n of [3,5,7]) choices.append(action(n+'열',()=>{
      if (lines(q.columns).length && !confirm('기존 열을 1부터 '+n+'까지 숫자로 바꿀까요?')) return;
      q.columns=Array.from({length:n},(_,i)=>String(i+1)); change(); fields();
    }));
    choices.append(node('span',kind==='CHECKBOX_GRID'?'행마다 여러 개 선택':'행마다 하나 선택','hint'));
    region.append(pair,choices);
  } else if (['MULTIPLE_CHOICE','CHECKBOX','DROPDOWN'].includes(kind)) {
    region.append(area('options','보기 · 한 줄에 하나씩','보기 1\n보기 2'));
    if (kind!=='DROPDOWN') {
      const label=node('label',undefined,'check'), input=node('input');
      input.type='checkbox'; input.checked=q.hasOtherOption;
      input.onchange=()=>{q.hasOtherOption=input.checked; change();};
      label.append(input,'기타 직접 입력 허용'); region.append(label);
    }
  } else if (kind==='LINEAR_SCALE') {
    const scale=node('div',undefined,'scale');
    for (const [key,text,range] of [['min','시작',[0,1]],['max','끝',[2,3,4,5,6,7,8,9,10]],['minLabel','왼쪽 설명'],['maxLabel','오른쪽 설명']]) {
      const label=node('label',text), input=node(range?'select':'input');
      if (range) for (const n of range) input.add(new Option(n,n));
      else input.maxLength=300;
      input.value=q.linearScale[key];
      input.oninput=()=>{q.linearScale[key]=range?Number(input.value):input.value; change();};
      label.append(input); scale.append(label);
    }
    region.append(scale);
  } else {
    region.append(node('p', kind==='ESSAY' ? '여러 줄로 답하는 문항입니다.' : '한 줄로 짧게 답하는 문항입니다.','hint'));
  }
}
function select(index) {
  active=index;
  const q=current();
  $('position').textContent=(index+1)+' / '+draft.questions.length+' 문항';
  $('up').disabled=index===0; $('down').disabled=index===draft.questions.length-1;
  $('add').disabled=$('copy').disabled=draft.questions.length>=100;
  $('numbers').replaceChildren(...draft.questions.map((item,i)=>{
    const btn=action(i+1,()=>select(i));
    btn.title=item.questionText || '새 문항';
    btn.setAttribute('aria-label',(i+1)+'번째 문항');
    btn.setAttribute('aria-current',String(i===index));
    return btn;
  }));
  const target=$('numbers').children[index];
  $('numbers').scrollTop=target.offsetTop-$('numbers').firstChild.offsetTop;
  $('number').value=q.questionNumber; $('question').value=q.questionText;
  $('required').checked=q.required; $('type').value=q.questionType; fields(); progress();
}
function insert(copy) {
  const q=copy ? structuredClone(current()) : question();
  q.questionNumber='';
  draft.questions.splice(active+1,0,q);
  change();select(active+1);$('question').focus();
}
$('add').onclick=()=>insert(false); $('copy').onclick=()=>insert(true);
$('remove').onclick=()=>{
  if (!confirm((active+1)+'번째 문항을 삭제할까요?')) return;
  draft.questions.splice(active,1);
  if (!draft.questions.length) draft.questions.push(question());
  change(); select(Math.min(active,draft.questions.length-1));
};
function move(delta) {
  const [q]=draft.questions.splice(active,1);
  draft.questions.splice(active+delta,0,q);change();select(active+delta);
}
$('up').onclick=()=>move(-1); $('down').onclick=()=>move(1);


function previewCard(item, index) {
  const block=node('article',undefined,'previewItem');
  const heading=node('div',undefined,'pair');
  const prefix=item.questionNumber ? item.questionNumber+(/[.)]$/.test(item.questionNumber)?' ':'. ') : '';
  heading.append(node('strong',prefix+item.questionText+(item.required?' *':'')),action('수정',()=>{view(false);select(index);$('question').focus();}));
  block.append(heading,node('p',types[item.questionType]+(item.required?' · 필수 응답':''),'hint'));
  if (item.columns) {
    const scroll=node('div',undefined,'scroll'), table=node('table');
    const head=node('tr'); head.append(node('th','항목'),...item.columns.map(c=>node('th',c)));
    table.append(head);
    for (const r of item.rows) {
      const row=node('tr');
      row.append(node('th',r),...item.columns.map(()=>node('td',item.questionType==='CHECKBOX_GRID'?'□':'○')));
      table.append(row);
    }
    scroll.append(table); block.append(scroll);
  } else if (item.options) {
    const glyph=item.questionType==='CHECKBOX'?'□ ':item.questionType==='DROPDOWN'?'· ':'○ ';
    for (const text of item.options) block.append(node('p',glyph+text));
    if (item.hasOtherOption) block.append(node('p',glyph+'기타 __________________'));
  } else if (item.linearScale) {
    const s=item.linearScale;
    block.append(node('p',s.minLabel+'   '+Array.from({length:s.max-s.min+1},(_,i)=>i+s.min).join('  ·  ')+'   '+s.maxLabel));
  } else block.append(node('p',item.questionType==='ESSAY'?'긴 답변을 적는 칸':'짧은 답변을 적는 칸','hint'));
  return block;
}
function view(preview) {
  if (preview) {
    try {
      const data=ready(draft);
      $('previewBody').replaceChildren(node('h3',data.surveyTitle),node('p',data.surveyDescription),...data.questions.map(previewCard));
      $('previewBody').scrollTop=0;
    } catch (err) {
      view(false);
      if (Number.isInteger(err.index)) select(err.index);
      notice(err.message,true); moveTo('paper'); return;
    }
  }
  isPreview=preview;
  $('editing').hidden=preview; $('review').hidden=!preview;
  $('preview').setAttribute('aria-pressed',String(preview)); $('edit').setAttribute('aria-pressed',String(!preview));
  $('reviewed').checked=false;
  if (preview && mobile.matches) $('sourcePanel').open=false;
  updateButtons();
}
$('preview').onclick=$('goPreview').onclick=()=>{view(true);moveTo('paper');};
$('edit').onclick=()=>view(false);
function replace(next,sample=false,dirty=false) {
  draft=next; modified=dirty; finished=false;
  $('title').value=draft.surveyTitle; $('description').value=draft.surveyDescription;
  $('isSample').hidden=!sample;
  $('reviewed').checked=$('consent').checked=false;
  select(0);view(false);notice('');
}
function canReplace() {
  return !modified || confirm('저장하지 않은 편집 내용은 사라집니다. 설문지를 바꿀까요?');
}
$('sample').onclick=()=>{ if(canReplace()) replace(initial(true),true); };
$('fresh').onclick=()=>{
  if(!canReplace()) return;
  replace(initial(false));
  $('title').focus();
};
$('save').onclick=()=>{
  const data=JSON.stringify(draft,null,2);
  if (privateInfo.test(data)) return notice(privacyMessage,true);
  try { parseDraft(draft); } catch { return notice('보기 개수와 글자 수를 줄인 뒤 다시 저장하세요.',true); }
  const blob=new Blob([data],{type:'application/json'});
  if(blob.size>2000000) return notice('설문지가 너무 커요. 문항 수를 줄이세요.',true);
  const anchor=node('a');anchor.href=URL.createObjectURL(blob);
  anchor.download=(draft.surveyTitle || '설문지').replace(/[\\/:*?"<>|]/g,'_').slice(0,70)+'.json';
  anchor.click();setTimeout(()=>URL.revokeObjectURL(anchor.href),1500);
  modified=false; notice('설문지 파일을 내려받습니다. 원문과 발췌문은 저장하지 않아요. 불러오기를 누르면 이어서 편집할 수 있어요.');
};
$('load').onclick=()=>$('json').click();
$('json').onchange=async e=>{
  const file=e.target.files[0]; e.target.value='';
  if (!file || !canReplace()) return;
  if (file.size>2000000) return notice('2MB 이하의 설문지 파일을 선택하세요.',true);
  try {
    const next=parseDraft(JSON.parse(await file.text()));
    if (privateInfo.test(JSON.stringify(next))) return notice(privacyMessage,true);
    replace(next); notice('저장해 둔 설문지를 열었습니다.');
  } catch(err) { failure(err,'설문지 파일을 읽지 못했어요. JSON 파일을 확인하세요.'); }
};
$('analyze').onclick=async()=>{
  const excerpt=$('excerpt').value.trim();
  if (pending || !auth.signedIn || !auth.aiReady || !$('consent').checked || !excerpt) return;
  if (excerpt.length>12000) return notice('12,000자까지 보낼 수 있어요. 필요한 부분만 선택하세요.',true);
  if (privateInfo.test(excerpt)) return notice(privacyMessage,true);
  if (!canReplace()) return;
  fileSeq++;
  lock(true,'발췌문을 문항으로 정리하고 있어요.');
  try {
    const result=await post('/api/analyze-pdf',{excerpt,confirmed:true});
    replace(parseDraft(result),false,true);
    notice('문항 '+draft.questions.length+'개를 정리했어요. 원문과 보기·열 수·필수 표시를 대조하세요.');
    moveTo('paper');
  } catch(err) { failure(err,'AI 분석을 마치지 못했어요. 원문과 설문지는 그대로 남아 있어요.'); }
  finally { $('consent').checked=false; lock(false); }
};
$('create').onclick=async()=>{
  if (pending || !auth.signedIn || !isPreview || !$('reviewed').checked || finished) return;
  let data;
  try {data=ready(draft);} catch(err) {return notice(err.message,true);}
  if (!confirm('내 Google 계정에 새 설문지 초안을 만들까요? 아직 응답을 받지 않습니다.')) return;
  lock(true,'Google 설문지 초안을 만들고 있어요. 창을 닫지 마세요.');
  try {
    const result=await post('/api/create-form',{...data,reviewed:true});
    finished=true;
    notice('내 드라이브에 저장했습니다. 설문지를 열어 공개 설정을 확인하세요.',false,result.editUrl);
  } catch(err) {
    finished=Boolean(err.editUrl);
    failure(err,'저장 여부를 확인하지 못했어요. 다시 만들기 전에 Google 드라이브를 확인하세요.');
  } finally { $('reviewed').checked=false;lock(false); }
};
window.addEventListener('beforeunload',e=>{if(modified||pending){e.preventDefault();e.returnValue='';}});
$('sourcePanel').open=!mobile.matches;
replace(initial(true),true); sourceChange();
