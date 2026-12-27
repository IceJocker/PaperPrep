const $=s=>document.querySelector(s), main=$('main'), modal=$('dialog')
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`)
const icon=name=>`<i data-lucide="${name}"></i>`
const letter=i=>String.fromCharCode(65+i)
const stemHTML=q=>q.picture?graphic(q.picture,q.text,'question-img'):formatted(q.text)
const optionHTML=(q,j)=>q.optionImages?.[j]&&q.choices[j]==='[Image]'?graphic(q.optionImages[j],`Option ${letter(j)}`,'answer-img'):formatted(q.choices[j])
const renderIcons=()=>lucide.createIcons()
const defaults=()=>JSON.parse(records.getItem('scoring')||'{"points":1,"penalty":0,"minutes":0}')
let t, raw='', missed=[], timer, generation=0
function page(html,lib=false){
  generation++
  clearInterval(timer)
  modal.close()
  $('#create').classList.toggle('active',!lib)
  $('#tests').classList.toggle('active',lib===true)
  $('#progress').classList.toggle('active',lib==='dashboard')
  main.innerHTML=html
  if(window.desktopSession){
    if($('#time')){
      const button=document.createElement('button')
      button.className='outline'
      button.id='fullscreen'
      button.onclick=toggleExamScreen
      $('.bar .push').after(button)
      screenLabel()
    }else if(document.fullscreenElement)document.exitFullscreen()
  }
  renderIcons()
  scrollTo(0,0)
}
function screenLabel(){
  const button=$('#fullscreen')
  if(button)button.textContent=document.fullscreenElement?'Exit fullscreen':'Fullscreen'
}
function toggleExamScreen(){
  if(document.fullscreenElement)document.exitFullscreen()
  else document.documentElement.requestFullscreen()
}
document.addEventListener('fullscreenchange',screenLabel)
document.addEventListener('keydown',e=>{
  if(!window.desktopSession||modal.open||!$('#time'))return
  if(e.key==='F11'||(e.key==='Escape'&&document.fullscreenElement)){
    e.preventDefault()
    if(!e.repeat)toggleExamScreen()
  }
})
function popup(title,html,footer='<button class="primary" onclick="modal.close()">Got it</button>'){
  modal.innerHTML=`<div class="row spread"><h2>${title}</h2><button aria-label="Close" onclick="modal.close()">${icon('x')}</button></div>${html}<div class="row actions spread">${footer}</div>`
  renderIcons()
  modal.showModal()
}
function home(){
  page($('#landing').innerHTML)
  const drop=$('#drop')
  drop.ondragover=e=>{e.preventDefault();drop.classList.add('drag')}
  drop.ondragleave=()=>drop.classList.remove('drag')
  drop.ondrop=e=>{e.preventDefault();drop.classList.remove('drag');upload(e.dataTransfer.files[0])}
}
function helpBox(){
  popup('How it works',`<p><strong>1. Upload a paper</strong><br>Use PDF, DOCX, ODT, RTF, TXT, JPG, PNG or WebP. Clear English scans and single-column layouts work best. Use numbered questions and labeled options:</p>
  <pre>1. What is 4 × 3?\nA) 7  B) 12  C) 16  D) 24\nAnswer: B</pre>
  <p>Or end the paper with “Answer Key” followed by pairs like 1-B, 2-C. Supported CBT PDFs can also use green and red answer choices. Check formulas, diagrams and scans carefully.</p>
  <p><strong>2. Review and practice</strong><br>Check the question count and edit any errors. Answers are saved as you choose them. Skip moves forward; flag questions to revisit them.</p>
  <p><strong>3. Submit for results</strong><br>Only questions with known answers are scored. Attempts stay in this browser under My tests.</p>
  <p><strong>Reading comprehension</strong><br>Use “Passage (Questions 1–3)” above the text, then list the numbered questions. You can also attach a passage during review.</p>
  <button class="outline" onclick="demo(true)">Try a passage sample</button>`)
}
const subject=q=>q.section?.trim()||'General'
const subjects=qs=>[...new Set(qs.map(subject))]
const groupedByDefault=(s,qs)=>s.mode==='sections'||(s.grouped??subjects(qs).length>1)
function settings(retake=false,afterUpload=false){
  const s=defaults(), qs=($('#review')||$('#time')||retake||$('.results'))?t.questions:[]
  const names=subjects(qs)
  const minutes=(name,value)=>`<input name="${name}" type="number" required min="0" max="720" step="1" value="${Number(value)||0}">`
  popup('Customize test',`${afterUpload?`<p class="pill">${qs.length} questions · ${qs.filter(q=>q.correct!=null).length} answers detected · ${names.length} ${names.length===1?'subject':'subjects'}</p>`:'<p>Applies to new attempts. Skipped questions score zero.</p>'}
  <form class="stack" id="rules">
  <h3>Marking scheme</h3>
  <div class="marking">
  <label>Positive marks<input name="points" type="number" required min=".001" max="100" step="any" value="${s.points}"></label>
  <label>Negative marks<input name="penalty" type="number" required min="0" max="100" step="any" value="${s.penalty}"></label></div>
  <small>Enter the amount to deduct for each wrong answer. Use 0 for no penalty.</small>
  <label class="toggle">Separate questions by subject<input name="grouped" type="checkbox" ${groupedByDefault(s,qs)?'checked':''}></label>
  ${names.length?`<section class="subject-list">
  <div class="row spread"><strong>Detected subjects</strong>${$('#review')?'<button type="button" id="adjust">Adjust</button>':''}</div>
  <div id="counts"></div>
  ${qs.some(q=>q.inferred)?'<small>Some subjects were inferred. Check individual questions during review.</small>':''}
  <div id="renames" hidden><small>Rename a subject or enter the same name to combine groups.</small>
  ${names.map((n,i)=>`<label>${esc(n)}<input name="rename${i}" maxlength="100" value="${esc(n)}"></label>`).join('')}</div></section>`:''}
  <label>Timer<select name="mode">
  <option value="none">Untimed</option><option value="all">One timer for the entire test</option>
  <option value="sections">Individual subject timers</option></select></label>
  <label id="total">Test duration (minutes)${minutes('minutes',s.minutes||60)}</label>
  <div id="limits" class="stack"><small>Minutes per subject · 0 means untimed. Only the current subject counts down. When its time runs out, it locks and the next available subject opens.</small>
  <div id="durations" class="stack"></div></div>
  </form>`,`<button class="outline" onclick="modal.close()">${afterUpload?'Keep defaults':'Cancel'}</button><button class="primary" form="rules">${retake?'Start retake':afterUpload?'Save & review':'Save settings'}</button>`)
  const form=$('#rules'), fields=form.elements
  fields.mode.value=s.mode||(s.minutes?'all':'none')
  const times=new Map(Object.entries(s.limits||{}))
  let mapped=[],adjusted=[]
  function refreshSubjects(){
    adjusted.forEach((name,i)=>times.set(name,+fields['limit'+i].value))
    const unique=new Map()
    mapped=names.map((n,i)=>{
      const value=fields['rename'+i].value.trim()||n,key=value.toLowerCase()
      if(!unique.has(key))unique.set(key,value)
      return unique.get(key)
    })
    adjusted=[...unique.values()]
    const counts=adjusted.map(n=>qs.filter(q=>mapped[names.indexOf(subject(q))]===n).length)
    if($('#counts'))$('#counts').innerHTML=adjusted.map((n,i)=>`<div>${esc(n)}<b>${counts[i]}</b></div>`).join('')
    $('#durations').innerHTML=adjusted.map((n,i)=>`<label class="limit">${esc(n)} (${counts[i]})${minutes('limit'+i,times.get(n)??times.get(names[mapped.indexOf(n)]))}</label>`).join('')||'<p>Upload a paper to set individual times in Customize test.</p>'
    sync()
  }
  if($('#adjust')){
    $('#adjust').onclick=()=>{
      $('#renames').hidden=!$('#renames').hidden
      $('#adjust').textContent=$('#renames').hidden?'Adjust':'Done'
    }
    $('#renames').oninput=refreshSubjects
  }
  function sync(){
    const mode=fields.mode.value
    if(mode==='sections')fields.grouped.checked=true
    $('#total').hidden=mode!=='all'
    fields.minutes.disabled=mode!=='all'
    fields.minutes.min=1
    $('#limits').hidden=mode!=='sections'
    $('#limits').querySelectorAll('input').forEach(el=>el.disabled=mode!=='sections')
  }
  fields.mode.onchange=sync
  fields.grouped.onchange=()=>{
    if(!fields.grouped.checked&&fields.mode.value==='sections')fields.mode.value='none'
    sync()
  }
  refreshSubjects()
  form.onsubmit=e=>{
    e.preventDefault()
    const mode=fields.mode.value
    const limits={...s.limits,...Object.fromEntries(adjusted.map((n,i)=>[n,+fields['limit'+i].value]))}
    if($('#review'))for(const q of qs){
      const name=mapped[names.indexOf(subject(q))]
      if(name!==subject(q)){q.section=name;q.inferred=false;q.manualSubject=true}
    }
    records.setItem('scoring',JSON.stringify({points:+fields.points.value,penalty:+fields.penalty.value,minutes:mode==='all'?+fields.minutes.value:0,mode,grouped:fields.grouped.checked,limits}))
    modal.close()
    if(retake)start()
    else if($('#review'))review()
  }
}
async function upload(file,text){
  if(!file && text===undefined)return
  if(file?.size>25*1024*1024){home();return popup('File too large','Choose a file up to 25 MB.')}
  const name=file?file.name.replace(/\.[^.]*$/,''):t.name
  const body=new FormData(), headers={'X-PaperPrep':'local'}
  if(file)body.append('paper',file)
  else headers['Content-Type']='application/json'
  page(`<section class="card" style="text-align:center"><div class="spinner"></div><h2>Reading ${esc(name)}…</h2><p>Scanning for questions, options and answers. Longer scans may take a few minutes.</p><button style="margin:20px auto" onclick="home()">Cancel</button></section>`)
  const current=generation
  try{
    const data=window.mobileRead?await mobileRead(file,text,current):await (await fetch('/read',{method:'POST',headers,body:file?body:JSON.stringify({text})})).json()
    if(current!==generation)return
    if(data.error)throw new Error(data.error)
    if(!file){
      const old=new Map(t.questions.map(q=>[q.number,q]))
      for(const q of data.questions){
        const prev=old.get(q.number)
        if(!prev)continue
        if(q.text===prev.text)q.picture=prev.picture
        if(q.passage==null&&prev.passage!=null&&q.text===prev.text&&t.passages?.[prev.passage]){
          const passage=t.passages[prev.passage]
          if(!data.passages.includes(passage))data.passages.push(passage)
          q.passage=data.passages.indexOf(passage)
        }
        q.optionImages=prev.optionImages
        if(prev.manualSubject||(!prev.inferred&&q.inferred&&q.text===prev.text)){
          q.section=prev.section;q.inferred=false;q.manualSubject=prev.manualSubject
        }
      }
    }
    raw=data.text;missed=data.missed;t={name,questions:data.questions,passages:data.passages||[]}
    review()
    if(file && t.questions.length)settings(false,true)
  }catch(e){if(current===generation){home();popup('Import failed',esc(e.message))}}
}
async function demo(reading=false){
  const id=generation
  try{
    const res=await fetch(reading?'./reading.txt':'./sample.txt')
    if(id===generation)upload(new File([await res.text()],reading?'Reading comprehension.txt':'General aptitude.txt'))
  }catch{popup('Sample unavailable','Please restart PaperPrep.')}
}
function passageCard(q,i,editable=false){
  const id=q.passage
  if(id==null||!t.passages?.[id])return ''
  const first=i===0||t.questions[i-1].passage!==id
  return `<details class="passage-preview" ${editable&&first?'open':''}><summary>Passage ${id+1} · ${t.questions.filter(x=>x.passage===id).length} linked questions</summary>
    <div class="reading-text">${esc(t.passages[id])}</div>
    ${editable?`<button class="outline" onclick="editPassage(${id})">Edit passage & range</button>`:''}</details>`
}
function editPassage(id=null){
  const qs=t.questions,existing=id!=null
  const start=existing?qs.findIndex(q=>q.passage===id):0
  const end=existing?qs.findLastIndex(q=>q.passage===id):qs.length-1
  const list=index=>qs.map((q,i)=>`<option value="${i}" ${i===index?'selected':''}>${i+1}. ${esc(q.text.slice(0,32))}</option>`).join('')
  popup(existing?'Edit passage':'Add a passage',`<form class="stack" id="passageForm">
    <label>Reading passage<textarea rows="10" name="text" required>${esc(t.passages[id])}</textarea></label>
    <label>First question<select name="first">${list(start)}</select></label>
    <label>Last question<select name="last">${list(end)}</select></label>
    <small>The passage will appear with every question in this range. Each question can have one passage.</small><p id="passageError" class="bad"></p></form>`,
    `${existing?`<button class="bad" onclick="unlink(${id});review()">Remove passage</button>`:''}<button form="passageForm" class="primary">Save passage</button>`)
  $('#passageForm').onsubmit=e=>{
    e.preventDefault()
    const {text,first,last}=Object.fromEntries(new FormData(e.target))
    if(!text.trim()||+first>+last)return $('#passageError').textContent='Enter a passage and a valid question range.'
    if(qs.slice(+first,+last+1).some(q=>q.passage!=null&&q.passage!==id))return $('#passageError').textContent='This range overlaps another passage. Adjust its range first.'
    if(existing)unlink(id)
    else id=t.passages.length
    t.passages[id]=text.trim()
    for(const q of qs.slice(+first,+last+1)){
      q.passage=id
      if(q.inferred&&!q.manualSubject)q.section='Reading Comprehension'
    }
    review()
  }
}
function unlink(id){
  for(const q of t.questions)if(q.passage===id)delete q.passage
  t.passages[id]=''
}
function readingPane(q){
  return `<section class="card reading-pane"><div class="row spread"><h3>Passage ${q.passage+1}</h3>
    <div class="row"><button aria-label="Smaller text" onclick="fontSize(-2)">A−</button><button aria-label="Larger text" onclick="fontSize(2)">A+</button></div></div>
    <div tabindex="0" aria-label="Reading passage" class="reading-text" style="font-size:${t.font||18}px" onscroll="t.readingPositions[${q.passage}]=this.scrollTop">${esc(t.passages[q.passage])}</div></section>`
}
function fontSize(change){
  t.font=Math.min(32,Math.max(14,(t.font||18)+change))
  $('.reading-pane .reading-text').style.fontSize=t.font+'px'
  save()
}
function review(){
  const qs=t.questions, count=qs.length, known=qs.filter(q=>q.correct!=null).length,s=defaults()
  const passageCount=new Set(qs.filter(q=>q.passage!=null).map(q=>q.passage)).size
  const subjectCount=subjects(qs).length
  page(`<div id="review" class="row bar spread"><h2>Review your paper</h2><button onclick="home()">Choose another file</button></div>
  <div class="card stack"><label>Test name<input value="${esc(t.name)}" oninput="t.name=this.value"></label>
  <div class="row"><span class="pill">${count} questions</span><span class="pill">${known} answers detected</span><button class="push" onclick="source()">${icon('file-pen-line')}Edit extracted text</button></div>
  ${count?`<div class="row"><button class="outline" onclick="editPassage()">${icon('book-open')} Add passage</button><small>${passageCount} ${passageCount===1?'passage':'passages'} detected</small></div>`:''}
  ${!count?'<p class="warning">No multiple-choice questions detected. Check the extracted text or add questions manually.</p>':
  `<p>Check the count and options against the original paper. Answer keys stay hidden until you edit a question or submit.</p>`}
  ${missed.length?`<p class="warning">Could not identify options for: ${missed.slice(0,30).join(', ')}. Check the extracted text.</p>`:''}
  ${count>known?`<p class="warning">${count-known} without an answer key. Add missing answers using Edit or leave them ungraded.</p>`:''}
  <div class="row"><button class="outline" onclick="settings()">${icon('sliders-horizontal')} Customize test</button>
  <small>+${s.points} / −${s.penalty} · ${groupedByDefault(s,qs)?subjectCount+(subjectCount===1?' subject':' subjects'):'Single list'} · ${s.mode==='sections'?'Subject timers':s.minutes?s.minutes+' min':'Untimed'}</small>
  <div class="push"></div>
  <button class="primary" ${count?'':'disabled'} onclick="start()">Start test ${icon('arrow-right')}</button></div></div>
  ${qs.map((q,i)=>`<div class="card"><div class="row"><strong>Question ${esc(q.number)}</strong><small>${esc(q.section)}${q.inferred?' · Auto':''}</small>${q.correct==null?'<small>Missing answer</small>':''}<button class="push" onclick="edit(${i})">${icon('pencil')}Edit</button></div>
  ${passageCard(q,i,true)}${q.picture?zoomButton(i):''}<div class="stem">${stemHTML(q)}</div>${q.choices.map((c,j)=>`<p>${letter(j)}. ${optionHTML(q,j)}</p>`).join('')}</div>`).join('')}
  <button class="outline" onclick="edit(${count})">${icon('plus')}Add question</button>`)
}
function source(){
  popup('Edit extracted text',`<p>Use “1. Question” followed by “A) First B) Second” and optionally “Answer: A”. Re-reading replaces manual edits.</p><textarea class="source">${esc(raw)}</textarea>`,
    '<button class="primary" onclick="upload(null,$(\'.source\').value)">Read again</button>')
}
function edit(i){
  const q=t.questions[i]||{text:'',choices:['','','',''],number:i+1}
  popup(`Question ${esc(q.number)}`,`<form id="edit" class="stack"><label>Subject<input name="section" list="subjects" value="${esc(q.section)}" placeholder="General"><datalist id="subjects">${subjects(t.questions).map(n=>`<option value="${esc(n)}"></option>`).join('')}</datalist></label><label>Question<textarea name="stem" required>${esc(q.text)}</textarea></label>
  <label>Options (one per line, 2–6)<textarea rows="6" name="choices" required>${esc(q.choices.map(c=>c.replace(/\s*\n\s*/g,' ')).join('\n'))}</textarea></label>
  <label>Correct option<select name="key"><option value="">Ungraded</option>${[0,1,2,3,4,5].map(j=>`<option value="${j}" ${q.correct===j?'selected':''}>${letter(j)}</option>`).join('')}</select></label>
  <label>Explanation<textarea name="explanation">${esc(q.explanation)}</textarea></label><p class="bad" id="error"></p></form>`,
  `${t.questions[i]?`<button class="bad" onclick="t.questions.splice(${i},1);review()">Remove question</button>`:''}<button form="edit" class="primary">Save question</button>`)
  $('#edit').onsubmit=e=>{
    e.preventDefault()
    const {stem,choices,key,explanation}=Object.fromEntries(new FormData(e.target))
    const opts=choices.trim().split('\n').map(c=>c.trim())
    if(!stem.trim()||opts.some(c=>!c)||opts.length<2||opts.length>6||+key>=opts.length)return $('#error').textContent='Check the question, options and answer.'
    const section=e.target.elements.section.value.trim()
    t.questions[i]={...q,section,manualSubject:true,inferred:false,text:stem,picture:stem===q.text?q.picture:null,choices:opts,correct:key===''?null:+key,explanation}
    const y=scrollY;review();scrollTo(0,y)
  }
}
function save(){
  try{records.setItem('paper:'+t.id,JSON.stringify(t))}
  catch{popup('Storage full','This attempt could not be saved. Remove old tests to free up browser space.')}
}
function start(){
  if(t.questions.some(q=>!q.text||q.choices.some(c=>!c)))return popup('Check your paper','Edit any blank questions or options before starting.')
  const s=defaults(), original=t.originalOrder?t.originalOrder.map(i=>t.questions[i]):t.questions
  s.grouped=groupedByDefault(s,original)
  const order=original.map((_,i)=>i),names=subjects(original)
  if(s.grouped)order.sort((a,b)=>names.indexOf(subject(original[a]))-names.indexOf(subject(original[b])))
  const questions=order.map(i=>original[i])
  const groups=s.grouped?names.map(name=>{
    const first=questions.findIndex(q=>subject(q)===name)
    const ms=s.mode==='sections'?Number(s.limits?.[name])*60000:0
    return {name,first,pos:first,count:questions.filter(q=>subject(q)===name).length,left:ms||null}
  }):null
  t={questions,passages:t.passages||[],readingPositions:{},originalOrder:original.map((_,i)=>order.indexOf(i)),groups,name:t.name.trim()||'Practice test',...s,id:Date.now(),answers:{},flags:{},visited:{},i:0}
  t.switched=t.id
  exam()
}
const groupAt=(test,i)=>test.groups?.find(g=>i>=g.first&&i<g.first+g.count)
const remaining=(test,g,now=Date.now())=>g?.left==null?Infinity:Math.max(0,g.left-(groupAt(test,test.i)===g?now-test.switched:0))
function checkTime(){
  const now=Date.now()
  if(t.minutes&&now>=t.id+t.minutes*60000){finish();return false}
  const g=groupAt(t,t.i)
  if(remaining(t,g,now)>0)return true
  g.left=0
  const next=t.groups.find(x=>x.first>g.first&&remaining(t,x)>0)||t.groups.find(x=>remaining(t,x)>0)
  if(!next){finish();return false}
  t.i=next.pos;t.switched=now
  exam()
  $('.section-note').textContent=`Time is up for ${g.name}. That section is now locked.`
  return false
}
function clock(){
  if(!checkTime())return
  const elapsed=Math.floor((Date.now()-t.id)/1000)
  const left=remaining(t,groupAt(t,t.i))
  const sec=Number.isFinite(left)?Math.ceil(left/1000):t.minutes?t.minutes*60-elapsed:elapsed
  $('#time').textContent=`${String(Math.floor(sec/60)).padStart(2,'0')}:${String(sec%60).padStart(2,'0')}`
}
function go(i){
  if(!checkTime())return
  const current=groupAt(t,t.i),next=groupAt(t,i)
  if(current!==next){
    if(remaining(t,next)<=0)return
    const now=Date.now()
    if(current.left!=null)current.left=remaining(t,current,now)
    t.switched=now
  }
  t.i=i
  exam()
}
function choose(j){if(checkTime()){t.answers[t.i]=j;exam(true)}}
function adjacent(dir){
  for(let j=t.i+dir;j>=0&&j<t.questions.length;j+=dir)if(remaining(t,groupAt(t,j))>0)return j
  return -1
}
function exam(keepPosition=false){
  if(!checkTime())return
  const y=keepPosition?scrollY:0
  const {questions:qs,answers:a,flags:f,i}=t,q=qs[i],n=qs.length
  const reading=q.passage!=null&&t.passages?.[q.passage]
  const current=groupAt(t,i),prev=adjacent(-1),next=adjacent(1)
  if(current)current.pos=i
  t.visited[i]=true
  page(`<div class="row bar"><h2>${esc(t.name)}</h2><div class="row push">${icon('timer')}${current?.left!=null?'Section left':t.minutes?'Time left':'Elapsed'} <strong id="time"></strong></div><button class="outline" onclick="library()">Save & exit</button></div>
  ${current?`<div class="subject-tabs">${t.groups.map(g=>`<button class="${g===current?'chosen':''}" ${remaining(t,g)<=0?'disabled':''} onclick="go(${g.pos})">${esc(g.name)} <small>${remaining(t,g)<=0?'Locked':`${Object.keys(a).filter(j=>a[j]!=null&&groupAt(t,+j)===g).length}/${g.count}`}</small></button>`).join('')}</div><p class="section-note" role="status"></p>`:''}
  <div class="split ${reading?'reading':''}">${reading?readingPane(q):''}<section class="card">
  <div class="row spread"><span class="pill">Question ${i+1} of ${n}</span><button class="${f[i]?'flag':''}" onclick="t.flags[t.i]=!t.flags[t.i];exam(true)">${icon('flag')}${f[i]?'Marked for review':'Mark for review'}</button></div>
  <div class="row spread"><small>+${t.points} / −${t.penalty}</small>${zoomButton(i)}</div><div class="stem">${stemHTML(q)}</div>
  ${q.choices.map((c,j)=>`<button aria-pressed="${a[i]===j}" class="option ${a[i]===j?'chosen':''}" onclick="choose(${j})"><span>${letter(j)}</span>${optionHTML(q,j)}</button>`).join('')}
  <button class="muted" ${a[i]==null?'disabled':''} onclick="choose(null)">Clear response</button>
  <div class="row actions"><button ${prev<0?'disabled':''} onclick="go(${prev})">${icon('chevron-left')}Previous</button>
  <button class="push" onclick="skip()">Skip</button>
  <button class="primary" onclick="${next>=0?`go(${next})`:'submitBox()'}">${next>=0?'Save & next':'Finish test'} ${icon('arrow-right')}</button></div></section>
  <aside class="card stack"><h3>Question palette</h3>
  <div class="palette">${qs.map((q,j)=>groupAt(t,j)!==current?'':`<button class="${i===j?'current':''} ${a[j]!=null?'answered':''} ${f[j]?'flag':''} ${t.visited[j]?'':'muted'}" onclick="go(${j})">${j+1}</button>`).join('')}</div>
  <div class="row"><span class="pill">${Object.values(a).filter(x=>x!=null).length} answered</span><span class="pill flag">${Object.values(f).filter(Boolean).length} marked</span></div>
  <small>Selections save automatically.${t.minutes||current?.left!=null?' The active timer keeps running after exit.':''}</small>
  <button class="primary" onclick="submitBox()">Submit test</button></aside></div>`,true)
  save()
  $('.current').scrollIntoView({block:'nearest'})
  if(reading)$('.reading-pane .reading-text').scrollTop=t.readingPositions[q.passage]||0
  scrollTo(0,y)
  timer=setInterval(clock,1000);clock()
}
function skip(){
  if(!checkTime())return
  t.answers[t.i]=null
  const next=adjacent(1)
  if(next>=0)go(next)
  else{exam();if(!t.done)submitBox()}
}
function submitBox(){
  const answered=Object.values(t.answers).filter(x=>x!=null).length
  popup('Submit test?',`<p>${answered} answered · ${t.questions.length-answered} unanswered · ${Object.values(t.flags).filter(Boolean).length} marked for review</p>Once submitted, this attempt can’t be changed.`,
  '<button onclick="modal.close()">Keep practicing</button><button class="primary" onclick="finish()">Submit test</button>')
}
function finish(){t.done=Date.now();results();save();flushAccount()}
function score(test){
  let correct=0,wrong=0,graded=0,skipped=0
  test.questions.forEach((q,i)=>{
    const a=test.answers[i]
    if(a==null)skipped++
    if(q.correct==null)return
    graded++
    if(a===q.correct)correct++
    else if(a!=null)wrong++
  })
  const round=n=>+n.toFixed(2)
  return {correct,wrong,graded,skipped,label:graded?`${round(correct*test.points-wrong*test.penalty)} / ${round(graded*test.points)}`:'Ungraded'}
}
function results(){
  const s=score(t)
  page(`<div class="row bar spread results"><h2>Test results</h2><button onclick="dashboard()">View dashboard ${icon('arrow-right')}</button></div>
  <section class="hero"><div class="stack"><h3>${esc(t.name)}</h3><h1><em>${s.label}</em></h1>
  <div>${s.correct} correct · ${s.wrong} incorrect · ${s.skipped} skipped</div>
  <p>${s.graded} of ${t.questions.length} questions had a key. Only these count toward your score.</p><button class="primary" onclick="settings(true)">Customize & retake</button></div><img src="./paper.svg" alt=""></section>
  <h2 style="margin:26px 0">Answer review</h2>
  ${t.questions.map((q,i)=>{
    const a=t.answers[i],answer=j=>j==null?'—':`${letter(j)}. ${optionHTML(q,j)}`
    return `<section class="card stack">${passageCard(q,i)}${q.picture?zoomButton(i):''}<strong>${i+1}. ${stemHTML(q)}</strong>
    <div class="${a==null||q.correct==null?'muted':a===q.correct?'pill':'bad'}">Your answer: ${a==null?'Skipped':answer(a)}</div>
    <div>Correct answer: ${q.correct==null?'Unknown':answer(q.correct)}</div><p>${esc(q.explanation)}</p></section>`
  }).join('')}`,true)
}
function openTest(id){
  t=JSON.parse(records.getItem('paper:'+id))
  if(!t)return library()
  t.done?results():exam()
}
function allTests(){
  const tests=records.keys().filter(k=>/^paper:\d+$/.test(k)).map(k=>JSON.parse(records.getItem(k))).sort((a,b)=>b.id-a.id)
  for(const test of tests){
    if(!test.done&&((test.minutes&&Date.now()>=test.id+test.minutes*60000)||test.groups?.every(g=>remaining(test,g)<=0))){
      test.done=test.minutes?test.id+test.minutes*60000:Date.now()
      records.setItem('paper:'+test.id,JSON.stringify(test))
    }
  }
  return tests
}
function library(){
  if($('.reading-pane'))save()
  flushAccount()
  const tests=allTests()
  page(`<div class="row bar spread"><h2>My tests</h2><button class="primary" onclick="home()">${icon('plus')}Create test</button></div>
  ${tests.map(test=>{
    return `<div class="card row"><div><h3>${esc(test.name)}</h3><p>${new Date(test.id).toLocaleString()} · ${test.questions.length} questions</p></div>
    <span class="pill push">${test.done?score(test).label:'In progress'}</span>
    <button class="outline" onclick="openTest(${test.id})">${test.done?'View results':'Resume'}</button><button aria-label="Delete test" onclick="removeTest(${test.id})">${icon('trash-2')}</button></div>`
  }).join('')||'<div class="card stack"><h3>No tests yet</h3><p>Start a test to save your progress here on this browser.</p><button class="outline" onclick="demo()">Try sample test</button></div>'}`,true)
}
function removeTest(id){
  popup('Delete this attempt?','Your answers for this attempt will be permanently removed from this profile.',`<button onclick="modal.close()">Cancel</button><button class="bad" onclick="records.removeItem('paper:${id}');library()">Delete</button>`)
}
dashboard()
