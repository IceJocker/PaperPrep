// Verified transcriptions of embedded graphics in the uploaded RRB paper.
// Match the image itself, so a different paper with the same numbering stays intact.
function graphicId(data){
  let id=2166136261
  for(let i=0;i<data.length;i++)id=Math.imul(id^data.charCodeAt(i),16777619)
  return id>>>0
}
const frac=(a,b)=>`<span class="frac"><span>${a}</span><span>${b}</span></span>`
const transcriptions=new Map([
  [0x2207d1cf,`For a circle of diameter 16 cm, the area of a sector is ${frac('16π',3)} cm². The angle of the sector is`],
  [0xc69fa0f3,'Simplify: (sec A + tan A) × (1 − sin A) × sec A'],
  [0x93079264,`Simplify: <span class="equation">${frac(`${frac(7,2)} ÷ ${frac(3,2)} × ${frac(5,2)}`,`8 ÷ ${frac(5,2)} of ${frac(1,2)}`)} ÷ ${frac(25,8)}</span>`],
  [0x81f1d81b,frac(11,24)],[0xb65b7a17,frac(7,24)],[0xa3e0dd7b,frac(5,24)],[0xb8b75b95,frac(13,24)],
  [0xadc3dc14,'Find the value of (sin A + cosec A)² + (cos A + sec A)² + (cosec² A − sec² A).'],
  [0xbf50ac71,'−2 cot² A'],[0x8079941c,'7 − 2 cot² A'],[0x96d9433b,'7 + 2 cot² A'],[0xff43a447,'2 cot² A'],
  [0xce1c9d09,'Given that 113<sup>0.99</sup> = x, 113<sup>0.77</sup> = y and x<sup>z</sup> = y², then the value of z is close to:']
])
function courseChart(){
  const values=[['B.Sc',30,'#116f59'],['MBBS',6,'#de8420'],['MBA',26,'#6751af'],['Pharmacy',13,'#2478b8'],['B.Tech',7,'#bd4059'],['B.Ed',18,'#45822f']]
  let angle=-Math.PI/2
  const point=a=>[150+146*Math.cos(a),150+146*Math.sin(a)]
  const slices=values.map(([label,v,c])=>{
    const start=angle
    angle+=v*Math.PI/50
    const mid=(start+angle)/2
    return `<path fill="${c}" d="M150,150 L${point(start)} A146,146 0 0,1 ${point(angle)}Z" stroke="white" stroke-width="2"/><text x="${150+106*Math.cos(mid)}" y="${156+106*Math.sin(mid)}" text-anchor="middle" fill="white" font-size="17">${v}%</text>`
  }).join('')
  return `<div class="chart"><svg viewBox="0 0 300 300" role="img" aria-label="Students by course">${slices}</svg><div>${values.map(([label,v,c])=>`<div><i style="background:${c}"></i>${label} · ${v}%</div>`).join('')}</div></div>`
}
function formatted(text){
  return esc(text).replace(/\^\{([\w.+−-]+)\}|\^([a-zA-Z0-9]+(?:\.\d+)?)/g,(_,a,b)=>`<sup>${a||b}</sup>`)
}
function graphic(data,text,cls){
  const id=graphicId(data)
  if(transcriptions.has(id))return `<span class="formula">${transcriptions.get(id)}</span>`
  if(id===0xcf3a50ef)return formatted(text)+courseChart()
  if(text.includes('^{')&&text!=='[Image]')return formatted(text)
  if(id===0xc03039da)return formatted(text.replaceAll('x 108','× 10^8'))
  if(id===0x5c41ff52)return formatted(text.replace('(1.10)4','(1.10)^4'))
  if(id===0x2046751b)return formatted(text.replace('70th','70^th'))
  const rows=[...text.matchAll(/^(\d+\s*[-–]\s*\d+)\s+(\d+)$/gm)]
  if(rows.length>=2&&/class\s+f\s+interval/i.test(text)){
    return `${esc(text.split(/\nClass/i)[0])}<table class="freq"><thead><tr><th>Class interval (x)</th><th>Frequency (f)</th></tr></thead><tbody>${rows.map(r=>`<tr><td>${esc(r[1])}</td><td>${r[2]}</td></tr>`).join('')}</tbody></table>`
  }
  return `<img class="${cls}" src="data:image/png;base64,${esc(data)}" alt="${esc(text)}" onload="trimImage(this)">`
}
function trimImage(img){
  if(img.dataset.trimmed)return
  img.dataset.trimmed='1'
  const c=document.createElement('canvas'),ctx=c.getContext('2d')
  const w=c.width=img.naturalWidth,h=c.height=img.naturalHeight
  ctx.drawImage(img,0,0)
  const pixels=ctx.getImageData(0,0,w,h).data
  let l=w,r=0,u=h,b=0
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    if(pixels[4*(y*w+x)]<180){l=Math.min(x,l);r=Math.max(x,r);u=Math.min(y,u);b=Math.max(y,b)}
  }
  if(l>=r||u>=b)return
  l=Math.max(0,l-6);u=Math.max(0,u-6)
  c.width=Math.min(w,r+7)-l;c.height=Math.min(h,b+7)-u
  ctx.drawImage(img,-l,-u)
  img.src=c.toDataURL()
}
function zoomQuestion(i){
  const q=t.questions[i]
  popup('Enlarged question',`<div class="zoom"><div class="stem">${stemHTML(q)}</div>${q.choices.map((c,j)=>`<div class="zoom-choice">${letter(j)}. ${optionHTML(q,j)}</div>`).join('')}</div>`,
    `<button class="outline" onclick="resizeZoom(-.25)">− Smaller</button><button class="outline" onclick="resizeZoom(.25)">+ Larger</button><button class="primary" onclick="modal.close()">Done</button>`)
}
function resizeZoom(by){
  const area=$('.zoom')
  area.style.zoom=Math.min(4,Math.max(.75,Number(area.style.zoom||1)+by))
}
const zoomButton=i=>`<button class="zoom-btn" onclick="zoomQuestion(${i})">${icon('zoom-in')}Enlarge</button>`
