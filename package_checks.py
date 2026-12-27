"""Exercise bundled readers in disposable contexts without a running source server."""
from pathlib import Path
from urllib.parse import urlparse
from io import BytesIO
from zipfile import ZipFile
import argparse
import json
import mimetypes
import subprocess
import sys
import pymupdf
from playwright.sync_api import sync_playwright
from test_papers import PAPER

ROOT=Path(__file__).resolve().parent
DIST=ROOT/'dist'


def samples():
    text=PAPER+'Answer Key\n1-B 2-A'
    yield 'test.txt', text.encode()
    docx=BytesIO()
    with ZipFile(docx,'w') as z:
        body=''.join(f'<w:p><w:r><w:t>{line}</w:t></w:r></w:p>' for line in text.splitlines())
        z.writestr('word/document.xml',f'<w:document xmlns:w="urn:word">{body}</w:document>')
    yield 'test.docx',docx.getvalue()
    pdf=pymupdf.open()
    page=pdf.new_page()
    page.insert_text((45,45),text,fontsize=17)
    yield 'test.pdf',pdf.tobytes()
    img=page.get_pixmap(matrix=pymupdf.Matrix(2,2)).tobytes()
    yield 'test.png',img
    scan=pymupdf.open()
    scan.new_page().insert_image(page.rect,stream=img)
    yield 'scan.pdf',scan.tobytes()


def check(args):
    mobile=args.platform=='android'
    apk=ZipFile(DIST/'PaperPrep.apk') if mobile else None
    origin='https://appassets.androidplatform.net/' if mobile else 'http://127.0.0.1:15055/'
    def route(request):
        url=request.request.url
        if not url.startswith(origin):
            print('External request blocked:',url)
            request.abort()
            return
        path=urlparse(url).path.lstrip('/') or 'index.html'
        mime={'.wasm':'application/wasm','.js':'text/javascript','.mjs':'text/javascript','.py':'text/plain'}.get(Path(path).suffix,mimetypes.guess_type(path)[0])
        try:
            request.fulfill(body=apk.read('assets/'+path),content_type=mime or 'application/octet-stream')
        except KeyError:
            print('Missing:',path)
            request.fulfill(status=404,body='')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome')
        p=browser.new_page(viewport={'width':390 if mobile else 1366,'height':825},is_mobile=mobile,has_touch=mobile)
        if mobile:
            p.route('**/*',route)
        p.on('pageerror',lambda e:print('Page error:',ascii(str(e))[:400]))
        p.on('console',lambda m:print('Console:',ascii(m.text)[:300]) if m.type=='error' else None)
        p.goto(origin)
        p.wait_for_selector('#progress.active')
        assert p.evaluate('typeof mobileRead==="function"')==mobile
        def upload(name,data):
            p.evaluate('home()')
            p.set_input_files('#file',{'name':name,'mimeType':mimetypes.guess_type(name)[0] or 'application/octet-stream','buffer':data})
            p.wait_for_function("document.querySelector('dialog').open||document.querySelector('#review')",timeout=90000)
            if not p.locator('#rules').count():
                raise RuntimeError(ascii(p.locator('body').inner_text())[:1000])
            p.evaluate('modal.close()')
            info=p.evaluate("""()=>({count:t.questions.length,keys:t.questions.map(x=>x.correct),subjects:subjects(t.questions),
              blank:t.questions.filter(q=>!q.text||q.choices.some(x=>!x)).map(x=>x.number),
              options:t.questions.reduce((n,q)=>n+q.choices.length,0)})""")
            print(name,ascii(info)[:690],flush=True)
            return info
        problems=[]
        for name,data in samples():
            row=upload(name,data)
            if row['keys']!=[1,0] or row['options']!=8 or row['blank']:
                problems.append(name)
                print(ascii(p.evaluate('raw.slice(0,500)')))
        if problems:upload(*next(samples()))
        p.evaluate('start();choose(1);go(1);choose(0);finish()')
        assert p.locator('main h1').inner_text()=='2 / 2'
        p.reload()
        assert p.locator('.metric b').first.inner_text()=='100%'
        if args.pdf:
            info=upload('RRB.pdf',Path(args.pdf).read_bytes())
            if args.reference:
                ref=json.loads(Path(args.reference).read_text())
                diff=[n for n,(a,b) in enumerate(zip(info['keys'],ref['keys']),1) if a!=b]
                print('Differences',diff)
                if diff or info['blank'] or info['options']!=400:
                    print(ascii(p.evaluate('t.questions.filter(q=>!q.text||q.choices.some(x=>!x)||q.correct==null).map(q=>[q.number,q.text.slice(0,60),q.choices.map(c=>c.slice(0,12))]).slice(0,10)')))
                assert not diff and info['count']==100 and not info['blank'] and info['options']==400
                assert info['subjects']==ref['subjects'] and all(k in range(4) for k in ref['keys'])
                attempt=p.evaluate("""keys=>{
                  start()
                  for(let i=0;i<100;i++){
                    if(i)go(i)
                    if(t.i!==i||modal.open)throw Error('Navigation or storage failure: '+i)
                    document.querySelectorAll('.option')[keys[t.originalOrder.indexOf(i)]].click()
                  }
                  submitBox()
                  document.querySelector('dialog .primary').click()
                  return t.id
                }""",ref['keys'])
                assert p.locator('main h1').inner_text()=='100 / 100'
                p.reload()
                assert p.locator('.metric b').first.inner_text()=='100%'
                p.evaluate('id=>openTest(id)',attempt)
                assert p.locator('main h1').inner_text()=='100 / 100'
                assert p.locator('main section.card.stack').count()==100
                print('100 answers scored, saved and reopened: 100 / 100')
            if args.save_reference:Path(args.save_reference).write_text(json.dumps(info))
        assert not problems,problems
        browser.close()
    if apk:apk.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('platform',choices=['android','windows'])
    parser.add_argument('--pdf')
    parser.add_argument('--reference')
    parser.add_argument('--save-reference')
    args=parser.parse_args()
    proc=None
    try:
        if args.platform=='windows':
            proc=subprocess.Popen([DIST/'PaperPrep.exe','--serve-only'])
            from urllib3 import PoolManager,Retry
            result=PoolManager().request('GET','http://127.0.0.1:15055/',retries=Retry(connect=7,total=7,backoff_factor=.15))
            assert result.status==200
        check(args)
    finally:
        if proc and proc.poll() is None:
            subprocess.run(['taskkill','/F','/T','/PID',str(proc.pid)],capture_output=True)
