// Guest keys stay compatible with the original app. Private records exist in
// memory only while signed in. Drive tokens never go to the Python server.
let profile=null, loginPending=false
const isRecord=k=>k==='scoring'||/^paper:\d{1,16}$/.test(k)
const records={
  keys:()=>profile?[...profile.data.keys()]:Object.keys(localStorage).filter(isRecord),
  getItem:k=>profile?profile.data.get(k):localStorage.getItem(k),
  setItem(k,value){
    if(!profile)return localStorage.setItem(k,value)
    if(profile.data.get(k)===value)return
    profile.data.set(k,value)
    scheduleSave(k)
  },
  removeItem(k){
    if(!profile)return localStorage.removeItem(k)
    profile.data.delete(k)
    scheduleSave(k)
  }
}
function accountStatus(){
  const p=profile
  $('#account').innerHTML=icon('circle-user-round')+`<span>${p?esc(p.name):'Sign in'}</span>`
  $('#account').title=p?.name||'Sign in'
  const bar=$('#syncBar')
  bar.hidden=!p
  if(p){
    bar.classList.toggle('problem',!!p.error)
    bar.innerHTML=`${p.kind==='drive'?'Google Drive':p.kind==='file'?'Encrypted file':'Private profile'} · ${p.error?esc(p.error):p.dirty.size?'Saving…':p.kind==='drive'?'Synced':p.kind==='file'?'Saved to file':'Saved on this browser'} ${p.error?'<button onclick="accountBox()">Resolve</button>':''}`
  }else bar.textContent=''
  renderIcons()
}
function scheduleSave(k){
  const p=profile
  p.dirty.add(k)
  clearTimeout(p.delay)
  p.delay=setTimeout(flushAccount,p.kind==='drive'?1000:180)
  accountStatus()
}
async function flushAccount(){
  const p=profile
  if(!p)return true
  if(p.saving)return p.saving
  clearTimeout(p.delay)
  if(!p.dirty.size)return true
  p.saving=(async()=>{
    try{
      p.error=''
      while(p.dirty.size){
        const snapshot=new Map(p.data), changed=[...p.dirty]
        if(p.kind==='drive'){
          for(const key of changed){
            await driveWrite(p,key,snapshot.get(key))
            if(snapshot.get(key)===p.data.get(key))p.dirty.delete(key)
          }
        }else{
          const blob=await seal(p,snapshot)
          if(p.kind==='file')await writeProfileFile(p.handle,blob,p.last)
          else{
            if(localStorage.getItem(p.storageKey)!==p.last)throw Error('Profile changed in another tab. Download a backup before leaving.')
            localStorage.setItem(p.storageKey,blob)
          }
          p.last=blob
          changed.forEach(k=>{if(snapshot.get(k)===p.data.get(k))p.dirty.delete(k)})
        }
      }
      return true
    }catch(e){
      p.error=e.name==='QuotaExceededError'?'Browser storage full. Download a backup.':e.message
      return false
    }finally{p.saving=null;accountStatus()}
  })()
  return p.saving
}
window.addEventListener('beforeunload',e=>{
  if(profile?.dirty.size){e.preventDefault();e.returnValue=''}
})
document.addEventListener('visibilitychange',()=>{if(document.hidden)flushAccount()})
function switchProfile(next){
  const pendingReview=!!next&&!!$('#review')
  if(profile)clearTimeout(profile.delay)
  profile=next?{...next,dirty:new Set(),error:''}:null
  if(!pendingReview){t=undefined;raw='';missed=[]}
  modal.innerHTML=''
  main.innerHTML=''
  accountStatus()
  if(pendingReview)review()
  else dashboard()
}
async function signOut(discard=false){
  if(!discard&&!await flushAccount())return accountBox()
  switchProfile(null)
}
function accountBox(){
  if(loginPending)return
  const p=profile
  if(p){
    const guestCount=Object.keys(localStorage).filter(k=>/^paper:\d+$/.test(k)&&!p.data.has(k)).length
    popup('Your account',`<h3>${esc(p.name)}</h3><p>${p.kind==='drive'?'Your private Google Drive app folder':p.kind==='file'?'Password-protected profile file':'Password-protected on this device'} · ${records.keys().filter(k=>k!=='scoring').length} attempts</p>
    ${p.error?`<p class="warning">${esc(p.error)} Changes are pending. Keep this tab open.</p>`:''}
    <div class="stack">
    ${p.kind==='drive'?'<button class="outline" onclick="googleLogin(true)">Reconnect to Google</button>':''}
    ${guestCount?`<button class="outline" onclick="importGuest()">Copy ${guestCount} guest attempts into my account</button>`:''}
    <button class="outline" onclick="backupBox()">Download encrypted backup</button>
    ${p.error?'<button onclick="flushAccount().then(accountBox)">Retry save</button><button class="bad" onclick="confirmDiscard()">Discard pending changes…</button>':''}
    </div>`,`<button onclick="modal.close()">Close</button><button class="primary" onclick="signOut()">Save & sign out</button>`)
    return
  }
  const client=clientId()
  popup('Sign in to PaperPrep',`<p>You’re using guest mode. Sign in for a separate history. You can copy guest attempts later.</p>
  <div class="stack">
    ${window.desktopSession?`<button class="outline" onclick="receiveHistory()">Import browser history & accounts</button>
    <small>Google sign-in requires a standard browser. For Drive sync here, use an encrypted profile file in your Drive folder.</small>`:window.mobileRead&&!window.webEdition?'<small>Android works offline. Transfer your history with an encrypted backup using the system file picker, including Drive if available.</small>':`<button class="outline" onclick="${client?'googleLogin()':'googleSetup()'}">${icon('cloud')} ${client?'Continue with Google':'Set up Google Drive'}</button>
    <small>Use your own Google Drive for test content, answers, settings and progress. No Gmail or other Drive files are read.</small>`}
    ${(!window.mobileRead||window.webEdition)&&window.showSaveFilePicker?`<hr><strong>Google Drive for desktop</strong>
    <small>Save an encrypted profile in your synced Drive folder. No Google API setup. Open it on one device at a time.</small>
    <div class="row"><button class="outline" onclick="fileProfile(true)">Create profile file</button><button class="outline" onclick="fileProfile(false)">Open file</button></div>`:''}
    <hr><strong>Local account</strong>
    <small>Free, password-protected and saved ${window.desktopSession||window.mobileRead?'in this app':'in this browser'}. No Google setup required.</small>
    <button class="primary" onclick="localBox(false)">Sign in locally</button>
    <button class="outline" onclick="localBox(true)">Create free account</button>
    <button onclick="restoreBox()">Restore an encrypted backup</button>
    ${client&&!window.desktopSession?'<button onclick="googleSetup()">Google connection settings</button>':''}
  </div><p id="loginError" class="bad" role="alert"></p>`,'<button onclick="modal.close()">Continue as guest</button>')
}
async function writeProfileFile(handle,blob,previous){
  if(await (await handle.getFile()).text()!==previous)throw Error('File changed elsewhere. Download a backup before leaving.')
  const stream=await handle.createWritable()
  try{await stream.write(blob);await stream.close()}
  catch(e){await stream.abort().catch(()=>{});throw e}
}
async function fileProfile(create){
  const options={types:[{description:'PaperPrep profile',accept:{'application/octet-stream':['.paperprep']}}]}
  try{
    const handle=create?await showSaveFilePicker({...options,suggestedName:'My progress.paperprep'}):(await showOpenFilePicker(options))[0]
    if(await handle.requestPermission({mode:'readwrite'})!=='granted')throw Error('Choose a file with read and write permission.')
    const previous=await (await handle.getFile()).text()
    if(create&&previous)throw Error('Choose a new file name. To use an existing profile, select Open file.')
    popup(create?'Create encrypted file':'Open profile file',`<p>${esc(handle.name)}</p><form class="stack" id="fileLogin">
      ${passwordField('File password · 8+ characters')}
      ${create?'<label>Confirm password<input type="password" name="repeat" autocomplete="new-password" required></label>':''}
      <small>Keep your password safe. PaperPrep cannot reset it. Let your desktop app finish syncing before opening this file elsewhere.</small>
      <p id="fileError" class="bad"></p></form>`,
      '<button onclick="accountBox()">Back</button><button class="primary" form="fileLogin">Continue</button>')
    $('#fileLogin').onsubmit=async e=>{
      e.preventDefault()
      const form=e.target,pass=form.elements.password.value,error=$('#fileError')
      if(create&&pass!==form.elements.repeat.value)return error.textContent='Passwords do not match.'
      const button=$('[form="fileLogin"]');button.disabled=true
      try{
        let credentials,last=previous
        if(create){
          const salt=crypto.getRandomValues(new Uint8Array(16))
          credentials={key:await profileKey(pass,salt),salt,data:new Map()}
          last=await seal(credentials,credentials.data)
          await writeProfileFile(handle,last,previous)
        }else credentials=await unlock(pass,previous)
        if(modal.open&&form.isConnected)switchProfile({...credentials,kind:'file',handle,last,name:handle.name.replace(/\.paperprep$/i,'')})
      }catch{error.textContent='Check your file password and write permissions.'}
      finally{button.disabled=false}
    }
  }catch(e){if(e.name!=='AbortError')popup('File unavailable',esc(e.message))}
}
function confirmDiscard(){
  popup('Discard unsaved changes?','Your last successful save will remain. Pending changes will be lost.', '<button onclick="accountBox()">Back</button><button class="bad" onclick="signOut(true)">Discard & sign out</button>')
}
function importGuest(){
  popup('Copy guest history?',`<p>Only copy tests that belong to you. This includes question text, images and answers. Guest copies will remain on this browser.</p>`,
    '<button onclick="accountBox()">Cancel</button><button class="primary" onclick="copyGuest()">Copy attempts</button>')
}
function copyGuest(){
  for(const k of Object.keys(localStorage)){
    if(/^paper:\d+$/.test(k)&&!profile.data.has(k))records.setItem(k,localStorage.getItem(k))
  }
  flushAccount();dashboard()
}

const encodeText=new TextEncoder()
function b64(bytes){
  let str=''
  for(let i=0;i<bytes.length;i+=32768)str+=String.fromCharCode(...bytes.subarray(i,i+32768))
  return btoa(str)
}
const un64=x=>Uint8Array.from(atob(x),c=>c.charCodeAt(0))
async function profileKey(password,salt){
  const base=await crypto.subtle.importKey('raw',encodeText.encode(password),'PBKDF2',false,['deriveKey'])
  return crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:600000,hash:'SHA-256'},base,
    {name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
async function seal(p,data){
  const iv=crypto.getRandomValues(new Uint8Array(12))
  const plaintext=encodeText.encode(JSON.stringify([...data]))
  const cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv},p.key,plaintext)
  return JSON.stringify({format:'paperprep-1',salt:b64(p.salt),iv:b64(iv),data:b64(new Uint8Array(cipher))})
}
function validateRecord(key,raw){
  const v=JSON.parse(raw)
  if(!isRecord(key)||!v||typeof v!=='object')throw Error('Invalid profile data.')
  if(key!=='scoring'&&(!Number.isSafeInteger(v.id)||key!=='paper:'+v.id||!Array.isArray(v.questions)||!v.questions.length||!v.answers||!v.flags||!v.visited))throw Error('Invalid attempt.')
  for(const k of ['minutes','points','penalty','font','i','done','switched']){
    if(v[k]!=null&&!Number.isFinite(v[k]))throw Error('Invalid number in saved data.')
  }
  for(const g of v.groups||[]){
    if(![g.first,g.pos,g.count].every(Number.isSafeInteger))throw Error('Invalid section.')
  }
  for(const q of v.questions||[]){
    if(!Array.isArray(q.choices)||typeof q.text!=='string'||(q.passage!=null&&!Number.isSafeInteger(q.passage)))throw Error('Invalid saved question.')
  }
  return raw
}
async function unlock(password,blob){
  const box=JSON.parse(blob)
  if(box.format!=='paperprep-1')throw Error('Unsupported backup.')
  const salt=un64(box.salt),key=await profileKey(password,salt)
  const plain=await crypto.subtle.decrypt({name:'AES-GCM',iv:un64(box.iv)},key,un64(box.data))
  const data=new Map(JSON.parse(new TextDecoder().decode(plain)))
  for(const [k,v] of data)validateRecord(k,v)
  return {salt,key,data}
}
const passwordField=(label='Password')=>`<label>${label}<input name="password" type="password" required minlength="8" autocomplete="current-password"></label>`
function localBox(create,restore=false){
  popup(restore?'Restore local profile':create?'Create local account':'Local sign-in',`<form class="stack" id="localForm">
  ${restore?'<label>Encrypted backup<input type="file" name="backup" required accept=".paperprep"></label>':''}
  <label>${restore?'New local username':'Username'}<input name="username" required maxlength="50" autocomplete="username"></label>
  ${passwordField(restore?'Backup password':'Password · 8+ characters')}
  ${create&&!restore?'<label>Confirm password<input name="confirm" type="password" autocomplete="new-password" required></label>':''}
  <small>${create?'There is no password reset. Keep an encrypted backup.':window.desktopSession?'For an older browser account, use Import browser history & accounts first.':'Use the same device and app where you created your account.'}</small>
  <p class="bad" role="alert" id="localError"></p></form>`,
  `<button onclick="accountBox()">Back</button><button class="primary" form="localForm">${restore?'Restore':create?'Create account':'Sign in'}</button>`)
  $('#localForm').onsubmit=async e=>{
    e.preventDefault()
    const form=e.target,values=Object.fromEntries(new FormData(form)),name=values.username.trim()
    const storageKey='private:'+name.toLowerCase(),last=localStorage.getItem(storageKey)
    const error=$('#localError')
    if(!name)return error.textContent='Enter a username.'
    if(create&&last)return error.textContent='Choose a different local username.'
    if(create&&!restore&&values.password!==values.confirm)return error.textContent='Passwords do not match.'
    if(!create&&!last)return error.textContent='Check your local username and password.'
    const button=$('[form="localForm"]');button.disabled=true
    try{
      let credentials
      if(create&&!restore){
        const salt=crypto.getRandomValues(new Uint8Array(16))
        credentials={salt,key:await profileKey(values.password,salt),data:new Map()}
      }else credentials=await unlock(values.password,restore?await values.backup.text():last)
      if(!modal.open||!form.isConnected)return
      const blob=create?await seal(credentials,credentials.data):last
      if(create)localStorage.setItem(storageKey,blob)
      switchProfile({...credentials,kind:'local',storageKey,name,last:blob})
    }catch(err){error.textContent=err.name==='QuotaExceededError'?'Not enough browser space.':'Check your password or backup file.'}
    finally{button.disabled=false}
  }
}
function restoreBox(){localBox(true,true)}

async function desktopClose(){
  if(await flushAccount())return chrome.webview.postMessage('saved')
  chrome.webview.postMessage('pending')
  accountBox()
}

const transferable=k=>isRecord(k)||/^private:.{1,50}$/u.test(k)
async function receiveHistory(){
  const move=action=>fetch('/transfer/'+action,{method:'POST',headers:{'X-Desktop':window.desktopSession}})
  popup('Import from browser','<p id="pair">Preparing transfer…</p>','<button onclick="modal.close()">Cancel</button>')
  const label=$('#pair')
  try{
    const {code}=await (await move('start')).json()
    label.innerHTML=`In the browser you used for PaperPrep, visit <strong>http://127.0.0.1:5055/#copy</strong> and enter this code within three minutes:<br><br><strong style="font-size:24px;letter-spacing:3px">${esc(code)}</strong><br><br>Keep this window open. Existing accounts and attempts here will be skipped.`
    while(modal.open&&label.isConnected){
      await new Promise(resolve=>setTimeout(resolve,900))
      if(!modal.open||!label.isConnected)break
      const reply=await move('take')
      if(reply.status===204){label.textContent='Code expired. Start the import again.';return}
      const {records:items}=await reply.json()
      if(!items)continue
      if(!modal.open||!label.isConnected)return
      const added=[]
      try{
        for(const [key,value] of Object.entries(items)){
          if(!transferable(key)||localStorage.getItem(key)!==null)continue
          const data=JSON.parse(value)
          if(!data||typeof data!=='object'||(key.startsWith('paper:')&&!Array.isArray(data.questions)))throw Error()
          localStorage.setItem(key,value)
          added.push(key)
        }
      }catch(e){added.forEach(k=>localStorage.removeItem(k));throw e}
      dashboard()
      popup('Import complete',`<p>Copied ${added.filter(k=>k.startsWith('paper:')).length} guest attempts and ${added.filter(k=>k.startsWith('private:')).length} local accounts. Sign in with your original password to see private history.</p>`)
      return
    }
  }catch{label.textContent='Import failed. Check available storage or restore an encrypted backup.'}
}
window.addEventListener('hashchange',copyToDesktop)
window.addEventListener('load',copyToDesktop)
function copyToDesktop(){
  if(location.hash!=='#copy'||window.desktopSession||window.mobileRead)return
  const keys=Object.keys(localStorage).filter(transferable)
  if(!keys.length)return popup('No saved data','<p>Open this address in the browser profile you used for PaperPrep.</p>')
  popup('Copy to PaperPrep desktop',`<p>Copy ${keys.filter(k=>k.startsWith('paper:')).length} guest attempts, settings and ${keys.filter(k=>k.startsWith('private:')).length} encrypted local accounts on this PC. Originals stay here.</p>
  <form id="pairForm" class="stack"><label>Code from your desktop app<input required name="code" maxlength="10" autocomplete="off"></label><p id="pairError"></p></form>`,
  '<button onclick="modal.close()">Cancel</button><button form="pairForm" class="primary">Copy to desktop</button>')
  $('#pairForm').onsubmit=async e=>{
    e.preventDefault()
    const code=e.target.elements.code.value.trim().toLowerCase()
    const items=Object.fromEntries(keys.map(k=>[k,localStorage.getItem(k)]))
    try{
      const response=await fetch('/transfer/send',{method:'POST',headers:{'Content-Type':'application/json','X-Code':code},body:JSON.stringify(items)})
      if(!response.ok)throw Error()
      popup('Sent to desktop','<p>Return to the desktop app to check the import.</p>')
    }catch{if($('#pairError'))$('#pairError').textContent='Check your code and keep the desktop import window open.'}
  }
}
function backupBox(){
  popup('Encrypted backup',`<form id="backupForm" class="stack">${passwordField('Set a backup password · 8+ characters')}<small>Keep this password. Use Restore on another browser to create a local profile.</small></form>`,
   '<button onclick="accountBox()">Back</button><button form="backupForm" class="primary">Download</button>')
  $('#backupForm').onsubmit=async e=>{
    e.preventDefault()
    const salt=crypto.getRandomValues(new Uint8Array(16)), data=new Map(profile.data)
    const key=await profileKey(e.target.elements.password.value,salt)
    const encrypted=await seal({key,salt},data)
    if(window.PaperPrepFiles){PaperPrepFiles.save(encrypted);modal.close();return}
    const url=URL.createObjectURL(new Blob([encrypted],{type:'application/octet-stream'}))
    const a=document.createElement('a');a.href=url;a.download='PaperPrep-'+new Date().toISOString().slice(0,10)+'.paperprep';a.click()
    setTimeout(()=>URL.revokeObjectURL(url),30000)
    modal.close()
  }
}

const clientId=()=>localStorage.getItem('drive-client')||window.PAPERPREP_CLIENT_ID
const driveScope='https://www.googleapis.com/auth/drive.appdata'
const driveRoot='https://www.googleapis.com/drive/v3/files'
const uploadRoot='https://www.googleapis.com/upload/drive/v3/files'
let googleScript
function googleSetup(){
  popup('Google Drive setup',`<p>One-time setup for a GitHub release or your own Google project. No server subscription is needed.</p>
    <ol class="instructions">
    <li>In <a href="https://console.cloud.google.com/apis/library/drive.googleapis.com" target="_blank" rel="noopener">Google Cloud</a>, create a project and enable Google Drive API.</li>
    <li>Set up Google Auth Platform for external users. Add your email as a test user while testing. Allow the Drive app data scope.</li>
    <li>Create a <a href="https://console.cloud.google.com/auth/clients" target="_blank" rel="noopener">Web application client</a>. Set its authorized JavaScript origin to <code>${esc(location.origin)}</code>.</li>
    </ol>
    <form id="clientForm" class="stack"><label>Public web client ID<input name="client" value="${esc(clientId())}" placeholder="…apps.googleusercontent.com" required></label>
    <small>Never enter a client secret. Use the same project on every device to find your history.</small><p id="clientError" class="bad"></p></form>`,
    '<button onclick="accountBox()">Back</button><button class="primary" form="clientForm">Save client ID</button>')
  $('#clientForm').onsubmit=e=>{
    e.preventDefault()
    const id=e.target.elements.client.value.trim()
    if(!/^\d+[-\w]*\.apps\.googleusercontent\.com$/.test(id))return $('#clientError').textContent='Enter the full Google OAuth web client ID.'
    localStorage.setItem('drive-client',id)
    accountBox()
  }
}
function loadGoogle(){
  if(window.google?.accounts?.oauth2)return Promise.resolve()
  if(!googleScript)googleScript=new Promise((resolve,reject)=>{
    const script=document.createElement('script')
    script.src='https://accounts.google.com/gsi/client'
    script.onload=resolve
    script.onerror=()=>{googleScript=null;reject(Error('Google sign-in could not load. Check your connection.'))}
    document.head.append(script)
  })
  return googleScript
}
async function googleLogin(reconnect=false){
  if(loginPending)return
  if(!window.google?.accounts?.oauth2){
    popup('Google sign-in','<p id="googleLoading">Loading Google sign-in…</p>','<button onclick="accountBox()">Back</button>')
    const notice=$('#googleLoading')
    try{
      await loadGoogle()
      if(notice.isConnected&&modal.open)popup('Google sign-in','<p>Choose your Google account to use its private PaperPrep folder. Allow Drive app data access when asked.</p>',
        `<button onclick="accountBox()">Back</button><button class="primary" onclick="googleLogin(${reconnect})">Continue with Google</button>`)
    }catch(e){if(notice.isConnected)notice.textContent=e.message}
    return
  }
  loginPending=true
  const before=profile
  const origin=modal.firstElementChild
  try{
    const response=await new Promise((resolve,reject)=>{
      const client=google.accounts.oauth2.initTokenClient({
        client_id:clientId(),scope:`openid email profile ${driveScope}`,include_granted_scopes:false,
        callback:r=>r.error?reject(Error('Google did not grant access. Check your project and permissions.')):resolve(r),
        error_callback:()=>reject(Error('Sign-in was closed or blocked. Open PaperPrep in Chrome or Edge and allow pop-ups.'))
      })
      client.requestAccessToken({prompt:'select_account'})
    })
    if(!response.access_token||!response.scope?.split(' ').includes(driveScope))throw Error('Allow access to PaperPrep’s Drive app data to sync.')
    const p={kind:'drive',token:response.access_token,data:new Map(),files:new Map()}
    const user=await cloudFetch(p,'https://www.googleapis.com/oauth2/v3/userinfo')
    if(!user.sub||!user.email_verified)throw Error('A verified Google account is required.')
    p.sub=user.sub;p.name=user.email
    if(profile!==before||!modal.open||!origin.isConnected)return
    if(reconnect){
      if(before?.sub!==p.sub)throw Error('Choose the same Google account to resume saving.')
      before.token=p.token
      await flushAccount()
      modal.close()
    }else{
      const msg=$('#loginError')||modal.querySelector('p')
      if(msg){msg.className='muted';msg.textContent='Loading your Drive history…'}
      await readDrive(p)
      if(!profile&&modal.open&&msg?.isConnected)switchProfile(p)
    }
  }catch(e){
    if(modal.open&&origin.isConnected)popup('Google sign-in',`<p>${esc(e.message)}</p>`,'<button class="primary" onclick="accountBox()">Back to account</button>')
  }finally{loginPending=false}
}
async function cloudFetch(p,url,options={},text=false){
  const res=await fetch(url,{...options,cache:'no-store',signal:AbortSignal.timeout(45000),
    headers:{...options.headers,Authorization:'Bearer '+p.token}})
  if(!res.ok){
    if(res.status===401)throw Error('Session expired. Reconnect to Google.')
    if(res.status===403)throw Error('Google denied access. Check Drive API permissions and storage space.')
    throw Error('Drive request failed ('+res.status+'). Try again.')
  }
  if(res.status===204)return null
  return text?res.text():res.json()
}
async function readDrive(p){
  let next=''
  do{
    const params=new URLSearchParams({spaces:'appDataFolder',q:"name contains 'paperprep-v1-' and trashed=false",fields:'nextPageToken,files(id,name,version)',pageSize:1000})
    if(next)params.set('pageToken',next)
    const list=await cloudFetch(p,driveRoot+'?'+params)
    for(const f of list.files||[]){
      const k=f.name.match(/^paperprep-v1-(scoring|paper:\d{1,16})\.json$/)?.[1]
      if(!k)continue
      if(p.files.has(k))throw Error('Two copies of the same Drive record were found. Stop editing on other devices before reconnecting.')
      p.files.set(k,f)
    }
    next=list.nextPageToken
  }while(next)
  const queue=[...p.files]
  await Promise.all(Array.from({length:4},async()=>{
    while(queue.length){
      const [key,f]=queue.pop()
      const raw=await cloudFetch(p,`${driveRoot}/${encodeURIComponent(f.id)}?alt=media`,{},true)
      p.data.set(key,validateRecord(key,raw))
    }
  }))
}
async function driveWrite(p,key,raw){
  const file=p.files.get(key)
  if(file){
    const id=encodeURIComponent(file.id)
    const current=await cloudFetch(p,`${driveRoot}/${id}?fields=version`)
    if(current.version!==file.version)throw Error('Another device changed this record. Back up your work and sign in again.')
    if(raw===undefined){
      await cloudFetch(p,`${driveRoot}/${id}`,{method:'DELETE'})
      p.files.delete(key)
    }else{
      const updated=await cloudFetch(p,`${uploadRoot}/${id}?uploadType=media&fields=id,version`,{
        method:'PATCH',headers:{'Content-Type':'application/json'},body:raw
      })
      p.files.set(key,updated)
    }
  }else if(raw!==undefined){
    const boundary='paperprep'+crypto.randomUUID()
    const metadata={name:`paperprep-v1-${key}.json`,parents:['appDataFolder'],mimeType:'application/json'}
    const body=[`--${boundary}`,'Content-Type: application/json; charset=UTF-8','',JSON.stringify(metadata),
      `--${boundary}`,'Content-Type: application/json; charset=UTF-8','',raw,`--${boundary}--`,''].join('\r\n')
    const created=await cloudFetch(p,uploadRoot+'?uploadType=multipart&fields=id,version',{
      method:'POST',headers:{'Content-Type':'multipart/related; boundary='+boundary},body
    })
    p.files.set(key,created)
  }
}
