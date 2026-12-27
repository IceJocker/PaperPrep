// Same-origin assets packaged in the APK. No network access is required.
let pythonReady
new MutationObserver(()=>{
  const active=document.querySelector('.subject-tabs .chosen')
  if(active)active.parentElement.scrollLeft=active.offsetLeft-active.parentElement.offsetLeft
}).observe(document.querySelector('main'),{childList:true})
async function initPython(){
  const py=await loadPyodide({indexURL:new URL('./runtime/',location.href).href})
  await Promise.all(['papers','subjects','passages','striprtf','reader'].map(async name=>{
    const src=await fetch('./runtime/'+name+'.py')
    if(!src.ok)throw Error('Missing reader module: '+name)
    py.FS.writeFile(name+'.py',await src.text())
  }))
  py.runPython('from reader import read_mobile')
  return py
}
function androidBack(){
  if(modal.open){modal.close();return true}
  if($('#time')){library();return true}
  if(!$('.dash')){dashboard();return true}
  return false
}
function cropImage(canvas,x,y,width,height){
  const out=document.createElement('canvas')
  out.width=Math.max(1,width);out.height=Math.max(1,height)
  out.getContext('2d').drawImage(canvas,-x,-y)
  return out.toDataURL('image/png').split(',')[1]
}
function layoutRows(items,view){
  const parts=items.filter(v=>v.str?.trim()).map(v=>{
    const [x,y]=view.convertToViewportPoint(v.transform[4],v.transform[5])
    return {x,y,h:v.height*view.scale,w:v.width*view.scale,text:v.str.trim()}
  }).sort((a,b)=>a.y-b.y||a.x-b.x)
  const rows=[]
  for(const word of parts){
    let row=rows.at(-1)
    if(!row||Math.abs(row.y-word.y)>Math.max(3,word.h*.48)){
      row={y:word.y,parts:[]};rows.push(row)
    }
    row.parts.push(word)
  }
  for(const row of rows){
    row.parts.sort((a,b)=>a.x-b.x)
    row.text=row.parts.map((w,i)=>{
      const last=row.parts[i-1]
      const raised=last&&w.h<last.h*.9&&w.y<last.y-last.h*.15
      return (last&&w.x>last.x+last.w+2?' ':'')+(raised?`^{${w.text}}`:w.text)
    }).join('')
  }
  return rows
}
function choiceColour(ctx,item){
  const h=Math.max(8,Math.round(item.h))
  const pixels=ctx.getImageData(item.x,item.y-h,Math.max(12,h),h+3).data
  let green=0,red=0
  for(let k=0;k<pixels.length;k+=4){
    const [r,g,b]=[pixels[k],pixels[k+1],pixels[k+2]]
    if(g>Math.max(r,b)+32)green++
    if(r>Math.max(g,b)+32)red++
  }
  return green>3&&green>red?'green':red>3&&red>green?'red':''
}
function markedPage(rows,canvas,pics){
  const ctx=canvas.getContext('2d')
  const keys=[]
  const heads=rows.map((r,i)=>/^Q\.\s*\d+\b/i.test(r.text)?i:-1).filter(i=>i>=0)
  heads.forEach((start,i)=>{
    const end=heads[i+1]??rows.length
    const group=rows.slice(start,end),head=group[0],num=head.text.match(/\d+/)[0]
    const opts=group.flatMap(r=>r.parts).filter(w=>/^[A-F]\.(?:\s|$)/.test(w.text))
    if(opts.length<2||!opts.every((v,j)=>v.text[0]===String.fromCharCode(65+j)))return
    const colors=opts.map(w=>choiceColour(ctx,w))
    if(colors.filter(c=>c==='green').length===1&&colors.every(Boolean))keys.push(`${num}-${String.fromCharCode(65+colors.indexOf('green'))}`)
    const left=head.parts[0].x+head.parts[0].w+4,top=head.y-head.parts[0].h-5
    const bottom=opts[0].y-opts[0].h-3
    const empty=/^Q\.\s*\d+$/i.test(head.text)
    const pic={optionImages:[]}
    if(empty||bottom-top>head.parts[0].h*5){
      pic.picture=cropImage(canvas,left,top,canvas.width-left-32,bottom-top)
      if(empty)head.text+=' [Image]'
    }
    for(const [j,o] of opts.entries()){
      const row=group.find(r=>r.parts.includes(o))
      if(o.text.length!==2||row.parts.at(-1)!==o)continue
      const h=Math.min(o.h*3.2,opts[j+1]?opts[j+1].y-o.y:o.y-opts[j-1].y)
      const x=o.x+o.w+2
      pic.optionImages[j]=cropImage(canvas,x,o.y-o.h*.36-h*.48,canvas.width-x-30,h*.96)
      row.text+=' [Image]'
    }
    if(pic.picture||pic.optionImages.length)pics[num]=pic
  })
  return keys
}
async function readPdf(file,ocr,progress,pics){
  const pdf=await import('./runtime/pdf.min.mjs')
  pdf.GlobalWorkerOptions.workerSrc=new URL('./runtime/pdf.worker.min.mjs',location.href).href
  const doc=await pdf.getDocument({data:await file.arrayBuffer(),isEvalSupported:false,
    cMapUrl:new URL('./runtime/cmaps/',location.href).href,cMapPacked:true,
    standardFontDataUrl:new URL('./runtime/standard_fonts/',location.href).href}).promise
  const pages=[],keys=[]
  try{
    for(let n=1;n<=doc.numPages;n++){
      progress(`Reading page ${n} of ${doc.numPages}`)
      const page=await doc.getPage(n),size=page.getViewport({scale:1})
      const view=page.getViewport({scale:Math.min(3,2400/Math.max(size.width,size.height))})
      const rows=layoutRows((await page.getTextContent()).items,view)
      let text=rows.map(r=>r.text).join('\n')
      const marked=/^Ans\s*(?:\n\s*)?A\./im.test(text)&&/^Q\.\d+/im.test(text)
      if(text.length<30&&keys.length){page.cleanup();continue}
      if(marked||text.length<30){
        const canvas=document.createElement('canvas')
        canvas.width=Math.ceil(view.width);canvas.height=Math.ceil(view.height)
        await page.render({canvasContext:canvas.getContext('2d',{willReadFrequently:true}),viewport:view}).promise
        if(marked){
          keys.push(...markedPage(rows,canvas,pics))
          text=rows.map(r=>r.text).join('\n')
        }else text=await ocr(canvas)
        canvas.width=canvas.height=1
      }
      pages.push(text)
      page.cleanup()
    }
    if(keys.length)pages.push('Answer Key\n'+keys.join(' '))
    return pages.join('\n')
  }finally{await doc.destroy()}
}
async function mobileRead(file,text,current){
  const ext=file?.name.split('.').pop().toLowerCase()||'txt'
  const pics={}
  let worker
  function progress(message){
    if(generation!==current)throw Error('Cancelled')
    const label=$('main p')
    if(label)label.textContent=message
  }
  async function ocr(input){
    progress('Reading printed text on this device…')
    const base=new URL('./runtime/',location.href).href
    worker??=await Tesseract.createWorker('eng',1,{workerPath:base+'worker.min.js',corePath:base+'tesseract-core-lstm.wasm.js',
      langPath:base.slice(0,-1),workerBlobURL:false,gzip:false,cacheMethod:'none'})
    return (await worker.recognize(input)).data.text
  }
  try{
    progress('Preparing the offline document reader…')
    pythonReady??=initPython()
    const py=await pythonReady
    if(file){
      if(ext==='pdf')text=await readPdf(file,ocr,progress,pics)
      else if(['png','jpg','jpeg','webp'].includes(ext))text=await ocr(file)
      else if(['docx','odt'].includes(ext))py.FS.writeFile('/document',new Uint8Array(await file.arrayBuffer()))
      else if(['txt','rtf'].includes(ext))text=await file.text()
      else throw Error('Choose a PDF, DOCX, ODT, text file or image.')
    }
    progress('Detecting subjects, questions and choices…')
    const parse=py.globals.get('read_mobile')
    try{
      const result=JSON.parse(parse(text||'',ext))
      for(const q of result.questions||[])if(pics[q.number])Object.assign(q,pics[q.number])
      return result
    }finally{
      parse.destroy()
      if(py.FS.analyzePath('/document').exists)py.FS.unlink('/document')
    }
  }finally{if(worker)await worker.terminate()}
}
