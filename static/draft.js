export const types={
 MULTIPLE_CHOICE:'객관식 · 하나 선택', CHECKBOX:'체크박스 · 여러 개 선택', DROPDOWN:'드롭다운',
 SHORT_ANSWER:'단답형', ESSAY:'장문형', LINEAR_SCALE:'선형 척도',
 MULTIPLE_CHOICE_GRID:'객관식 그리드', CHECKBOX_GRID:'체크박스 그리드'
};
export const privateInfo=/[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|(?<!\d)(?:0(?:1[016789]|2|[3-6]\d)|\+82[ -]?10)[ .-]?\d{3,4}[ .-]?\d{4}(?!\d)|\d{6}[-\s]?[1-8]\d{6}|(?:성명|이름|학생명|학번|연락처|주소)\s*[:：]\s*[가-힣A-Za-z0-9]{2,}|\d+\s*학년\s*\d+\s*반\s*\d+\s*번|[가-힣]{2,}(?:초등학교|중학교|고등학교)/;
export const lines=values=>values.map(x=>x.trim()).filter(Boolean);
export const question=()=>({
  questionNumber:'',questionText:'',questionType:'MULTIPLE_CHOICE',required:false,hasOtherOption:false,
  options:[],rows:[],columns:[],linearScale:{min:1,max:5,minLabel:'',maxLabel:''}
});
export function initial(sample) {
  if (!sample) return {surveyTitle:'',surveyDescription:'',questions:[question()]};
  return {
    surveyTitle:'우리 반 독서 활동 돌아보기',
    surveyDescription:'책을 함께 읽으며 느낀 점을 알려 주세요. 다음 독서 시간에 참고할게요.',
    questions:[
      {...question(), questionNumber:'1',questionText:'가장 즐거웠던 독서 활동은 무엇인가요?',required:true,
        options:['짝과 번갈아 읽기','인상 깊은 장면 그리기','모둠에서 이야기 나누기'],hasOtherOption:true},
      {...question(), questionNumber:'2',questionText:'독서 시간에 어떻게 참여했나요?',questionType:'MULTIPLE_CHOICE_GRID',
        rows:['내 생각을 이야기했어요.','친구의 의견을 들었어요.'],columns:['아직 어려워요','가끔 해요','자주 해요'],required:true},
      {...question(), questionNumber:'3',questionText:'다음에 해 보고 싶은 활동을 적어 주세요.',questionType:'ESSAY'}
    ]
  };
}
export function parseDraft(raw) {
  const invalid=()=>{ throw new Error('파일 형식을 확인하세요. 이 편집실에서 저장한 JSON 파일을 열 수 있어요.'); };
  function text(value='',limit=300) {
    if (typeof value!=='string'||value.length>limit) invalid();
    return value;
  }
  function list(value=[]) {
    if (!Array.isArray(value)||value.length>200) invalid();
    return value.map(v=>text(v,10000));
  }
  function flag(value=false) {
    if (typeof value!=='boolean') invalid();
    return value;
  }
  if (!raw || !Array.isArray(raw.questions)||!raw.questions.length||raw.questions.length>100) invalid();
  return {surveyTitle:text(raw.surveyTitle,150),surveyDescription:text(raw.surveyDescription,3000),questions:raw.questions.map(item=>{
    if (!item || !Object.hasOwn(types,item.questionType)) invalid();
    const s=item.linearScale||question().linearScale;
    if (![0,1].includes(s.min)||!Number.isInteger(s.max)||s.max<2||s.max>10) invalid();
    return {questionNumber:text(item.questionNumber,32),questionText:text(item.questionText,2000),
      questionType:item.questionType,required:flag(item.required),hasOtherOption:flag(item.hasOtherOption),
      options:list(item.options),rows:list(item.rows),columns:list(item.columns),
      linearScale:{min:s.min,max:s.max,minLabel:text(s.minLabel),maxLabel:text(s.maxLabel)}};
  })};
}
export function ready(draft) {
  if (!draft.surveyTitle.trim()) throw new Error('설문 제목을 입력하세요.');
  const result={surveyTitle:draft.surveyTitle.trim(),surveyDescription:draft.surveyDescription.trim(),questions:[]};
  draft.questions.forEach((q,i)=>{
    function fail(msg) {
      const err=new Error((i+1)+'번째 문항을 확인하세요. '+msg);
      err.index=i; throw err;
    }
    function group(source,label,min=1) {
      const items=lines(source);
      if (items.length<min||items.length>50) fail(label+' 항목은 '+min+'개부터 50개까지 넣어 주세요.');
      if (items.some(x=>x.length>300)) fail(label+' 하나를 300자 안으로 줄여 주세요.');
      if (new Set(items).size!==items.length) fail(label+'에 중복된 항목이 있어요.');
      return items;
    }
    const type=q.questionType;
    const item={questionNumber:q.questionNumber.trim(),questionText:q.questionText.trim(),questionType:type,required:q.required,hasOtherOption:false};
    if (!item.questionText) fail('질문을 입력하세요.');
    if (type.endsWith('_GRID')) {
      item.rows=group(q.rows,'행'); item.columns=group(q.columns,'열',2);
    } else if (['MULTIPLE_CHOICE','CHECKBOX','DROPDOWN'].includes(type)) {
      item.options=group(q.options,'보기');
      item.hasOtherOption=type!=='DROPDOWN' && q.hasOtherOption;
      if (item.hasOtherOption && item.options.some(x=>/^기타(?:\s*[:：()]|\s*직접\s*입력)*$/.test(x))) fail('보기에서 ‘기타’를 지우고 직접 입력만 선택하세요.');
    } else if (type==='LINEAR_SCALE') {
      item.linearScale={...q.linearScale,minLabel:q.linearScale.minLabel.trim(),maxLabel:q.linearScale.maxLabel.trim()};
    }
    result.questions.push(item);
  });
  if (privateInfo.test(JSON.stringify(result))) throw new Error('이름·학교·학번·연락처·주소 등 개인정보로 보이는 부분을 지워 주세요.');
  return result;
}
