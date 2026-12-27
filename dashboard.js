const percent=(a,b)=>b?100*a/b:null
const prettyRate=value=>value==null?'—':`${+value.toFixed(1)}%`
const dayLabel=when=>new Date(when).toLocaleDateString(undefined,{day:'numeric',month:'short',year:'numeric'})
function elapsedLabel(ms){
  if(!ms)return '—'
  const secs=Math.round(ms/1000)
  return secs>=3600?`${Math.floor(secs/3600)}h ${Math.floor(secs/60)%60}m`:secs>=60?`${Math.floor(secs/60)}m ${secs%60}s`:`${secs}s`
}
function changeLabel(current,previous){
  if(current==null||previous==null)return 'Needs two graded attempts'
  const d=+(current-previous).toFixed(1)
  return `${d>0?'+':''}${d} percentage points`
}
function summarize(tests){
  let right=0,wrong=0,skipped=0,unknown=0,attempted=0,total=0,elapsed=0
  const topics=new Map(),history=[]
  for(const test of tests){
    const s=score(test)
    const duration=Math.max(0,Math.min(test.done-test.id,test.minutes?test.minutes*60000:Infinity))
    elapsed+=duration
    const accuracy=percent(s.correct,s.correct+s.wrong)
    const marks=s.correct*test.points-s.wrong*test.penalty
    history.push({test,accuracy,duration,...s,net:percent(marks,s.graded*test.points)})
    test.questions.forEach((q,i)=>{
      const name=subject(q)
      if(!topics.has(name))topics.set(name,{name,right:0,wrong:0,skipped:0,unknown:0})
      const row=topics.get(name),a=test.answers[i]
      total++
      if(a==null){row.skipped++;skipped++}
      else attempted++
      if(q.correct==null){unknown++;row.unknown++;return}
      if(a==null)return
      if(a===q.correct){right++;row.right++}
      else{wrong++;row.wrong++}
    })
  }
  const byTopic=[...topics.values()].map(row=>({...row,accuracy:percent(row.right,row.wrong+row.right)}))
  byTopic.sort((a,b)=>(a.accuracy??101)-(b.accuracy??101)||b.wrong-a.wrong)
  return {history,byTopic,accuracy:percent(right,right+wrong),attemptRate:percent(attempted,total),
    right,wrong,skipped,unknown,total,attempted,elapsed}
}
function trendChart(graded){
  const rows=graded.slice(-12)
  if(rows.length<2)return `<div class="blank-chart">${icon('trending-up')}<p>Complete two tests with graded answers to see your accuracy trend.</p></div>`
  const points=rows.map((r,i)=>[40+i*488/(rows.length-1),165-r.accuracy*1.44])
  const line=points.map(p=>p.join(',')).join(' ')
  return `<svg class="trend" viewBox="0 0 552 200" role="img" aria-label="Accuracy from oldest to most recent: ${rows.map(r=>prettyRate(r.accuracy)).join(', ')}">
    <defs><linearGradient id="fade" x2="0" y2="1"><stop stop-color="#48c596" stop-opacity=".32"/><stop offset="1" stop-color="#48c596" stop-opacity=".02"/></linearGradient></defs>
    ${[0,25,50,75,100].map(n=>`<path d="M40 ${165-n*1.44}h488" stroke="#dfeae5" stroke-dasharray="4 4"/><text x="30" y="${169-n*1.44}" text-anchor="end">${n}%</text>`).join('')}
    <polygon points="40,165 ${line} 528,165" fill="url(#fade)"/>
    <polyline points="${line}" fill="none" stroke="#07855e" stroke-width="3" stroke-linejoin="round"/>
    ${points.map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="5" fill="white" stroke="#07855e" stroke-width="3"><title>${esc(rows[i].test.name)} · ${prettyRate(rows[i].accuracy)}</title></circle>`).join('')}
    <text x="40" y="190">${dayLabel(rows[0].test.done)}</text><text x="528" y="190" text-anchor="end">${dayLabel(rows.at(-1).test.done)}</text></svg>`
}
function dashboard(){
  if($('.reading-pane'))save()
  const attempts=allTests()
  const finished=attempts.filter(x=>x.done).sort((a,b)=>a.done-b.done)
  const names=[...new Set(finished.map(x=>x.name))].sort()
  const pending=attempts.length-finished.length
  page(`<section class="dash">
    <div class="row spread bar"><div><h2>Performance dashboard</h2><p>${profile?esc(profile.name):'Guest · This browser only'}</p></div>
    <button class="outline" onclick="library()">${icon('library-big')}My tests${pending?' · '+pending+' in progress':''}</button></div>
    ${finished.length?`<div class="row filters"><label>Paper<select id="paperFilter"><option value="">All papers</option>${names.map((name,i)=>`<option value="${i}">${esc(name)}</option>`).join('')}</select></label>
    <label>Period<select id="period"><option value="0">All time</option><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option></select></label></div><div id="stats"></div>`:
    `<section class="hero welcome"><div><h1>${pending?'Continue your<br><em>practice test.</em>':'Start your first<br><em>practice test.</em>'}</h1>
    <p>${pending?'Your saved answers are waiting in My tests.':'Turn a question paper into an interactive exam.'}<br>Submit a test to see your progress here.</p>
    <div class="row"><button class="primary" onclick="${pending?'library()':'home()'}">${icon(pending?'play':'upload')}${pending?'Resume a test':'Create a test'}</button>
    <button class="outline" onclick="demo()">Try sample test</button></div></div><img src="./paper.svg" alt=""></section>
    ${statsHTML(summarize([]))}`}
    ${window.webEdition?`<footer class="row spread" style="margin:24px 0;font-size:14px"><span>Papers are processed in your browser.</span>
    <a href="https://github.com/IceJocker/PaperPrep/releases/latest" target="_blank" rel="noopener" style="color:#087e59">Download for Windows or Android ↗</a></footer>`:''}
    </section>`,'dashboard')
  if(!finished.length)return
  function refresh(){
    const key=$('#paperFilter').value,days=Number($('#period').value)
    const filtered=finished.filter(x=>(!key||x.name===names[+key])&&(!days||x.done>=Date.now()-days*86400000))
    $('#stats').innerHTML=filtered.length?statsHTML(summarize(filtered)):'<section class="card">No completed tests match these filters.</section>'
    renderIcons()
  }
  $('#paperFilter').onchange=refresh;$('#period').onchange=refresh;refresh()
}
function statsHTML(s){
  const rows=s.history,graded=rows.filter(r=>r.accuracy!=null)
  const latest=graded.at(-1),previous=graded.at(-2)
  const weak=s.byTopic.find(row=>row.wrong)
  const metric=(label,value,detail,symbol)=>`<div class="card metric"><div>${icon(symbol)}${label}</div><b>${value}</b><small>${detail}</small></div>`
  const overview=`<div class="metrics">
    ${metric('Accuracy',prettyRate(s.accuracy),`${s.right} correct · ${s.wrong} wrong`,'target')}
    ${metric('Attempt rate',prettyRate(s.attemptRate),`${s.attempted} of ${s.total} questions`,'list-checks')}
    ${metric('Tests completed',rows.length,`${s.skipped} skipped · ${s.unknown} ungraded`,'clipboard-check')}
    ${metric('Avg. elapsed time',elapsedLabel(s.elapsed/rows.length),'Includes breaks before submission','timer')}
    </div>
    <div class="chart-grid"><section class="card"><h3>Accuracy trend</h3><p>${graded.length?`Last ${Math.min(graded.length,12)} graded attempt${graded.length===1?'':'s'}`:'Based on answered questions with a key'}</p>${trendChart(graded)}</section>
    <section class="card compare"><h3>Latest vs previous</h3>
    <b>${prettyRate(latest?.accuracy)}</b><p>${changeLabel(latest?.accuracy,previous?.accuracy)}</p>
    <div class="row spread"><span>Previous accuracy</span><strong>${prettyRate(previous?.accuracy)}</strong></div>
    <div class="row spread"><span>Best accuracy</span><strong>${graded.length?prettyRate(Math.max(...graded.map(r=>r.accuracy))):'—'}</strong></div>
    <small>Filter by paper to compare repeat attempts on the same test.</small></section></div>`
  if(!rows.length)return overview
  return overview+`<section class="card"><h3>Subject performance</h3>
    ${weak?`<p class="tip">${icon('lightbulb')}<span>Review <strong>${esc(weak.name)}</strong> first. You missed ${weak.wrong} of ${weak.wrong+weak.right} graded answers here.</span></p>`:''}
    <div class="scroll-table"><table><thead><tr><th>Subject</th><th>Accuracy</th><th>Correct</th><th>Wrong</th><th>Skipped</th></tr></thead><tbody>
    ${s.byTopic.map(r=>`<tr><td>${esc(r.name)}</td><td><div class="meter"><i style="width:${r.accuracy||0}%"></i></div>${prettyRate(r.accuracy)}</td><td>${r.right}</td><td>${r.wrong}</td><td>${r.skipped}</td></tr>`).join('')}</tbody></table></div>
    <small>Accuracy counts answered questions with a key. Skipped and ungraded questions can overlap.</small></section>
    <section class="card"><h3>Attempt history</h3><p>Open a test to review answers and explanations.</p>
    <div class="scroll-table"><table><thead><tr><th>Paper</th><th>Score</th><th>Net %</th><th>Accuracy</th><th>Time</th></tr></thead><tbody>
    ${[...rows].reverse().map(r=>`<tr><td><button onclick="openTest(${r.test.id})">${esc(r.test.name)}</button><small>${esc(new Date(r.test.done).toLocaleString())}</small></td><td>${r.label}</td><td>${prettyRate(r.net)}</td><td>${prettyRate(r.accuracy)}</td><td>${elapsedLabel(r.duration)}</td></tr>`).join('')}</tbody></table></div>
    <small>Net % includes deductions and uses all questions with a known answer.</small></section>`
}
