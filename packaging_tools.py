from pathlib import Path
from PIL import Image, ImageDraw
import subprocess
import sys
import hashlib
import os
import zipfile

ROOT=Path(__file__).resolve().parent
BUILD=ROOT/'build'
DIST=ROOT/'dist'
WEB='index.html style.css dashboard.css app.js accounts.js dashboard.js google-config.js visuals.js icons.js inter.woff2 paper.svg sample.txt reading.txt'.split()
NOTICES='Inter-LICENSE.txt Lucide-LICENSE.txt OCR-LICENSE.txt'.split()


def icon():
    BUILD.mkdir(exist_ok=True)
    im=Image.new('RGBA',(512,512),'#e0f6ec')
    pen=ImageDraw.Draw(im)
    pen.rounded_rectangle((86,102,370,438),radius=58,fill='#81dcb6')
    pen.rounded_rectangle((142,66,426,402),radius=58,fill='#087e59')
    pen.line([(202,230),(265,288),(370,170)],width=34,fill='white',joint='curve')
    im.save(BUILD/'paperprep.ico',sizes=[(n,n) for n in [16,24,32,48,64,128,256]])
    im.resize((192,192),Image.Resampling.LANCZOS).save(BUILD/'paperprep.png')


def host():
    icon()
    version='1.0.3537.50'
    archive=BUILD/'wv.zip'
    if not archive.exists():
        subprocess.run(['curl.exe','-fLsS',f'https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{version}/microsoft.web.webview2.{version}.nupkg','-o',archive],check=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!='5ea526bbd728adda0da4d31219267e96460494a427e4894c4e09d9f320f4b9aa':
        raise ValueError('Unexpected WebView2 package. Remove build/wv.zip and rebuild.')
    libs=['Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll']
    with zipfile.ZipFile(archive) as z:
        (BUILD/'WebView2-LICENSE.txt').write_bytes(z.read('LICENSE.txt'))
        for name in libs:
            (BUILD/name).write_bytes(z.read('lib/net462/'+name))
        (BUILD/'WebView2Loader.dll').write_bytes(z.read('runtimes/win-x64/native/WebView2Loader.dll'))
    compiler=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([compiler,'/nologo','/target:winexe','/platform:x64','/win32icon:paperprep.ico',
                    *['/reference:'+x for x in libs],ROOT/'PaperPrepWindow.cs'],cwd=BUILD,check=True)
    return libs+['WebView2Loader.dll','PaperPrepWindow.exe','WebView2-LICENSE.txt']


def windows():
    binaries=host()
    args=[sys.executable,'-m','PyInstaller','--noconfirm','--onefile','--windowed',
          '--icon',str(BUILD/'paperprep.ico'),'--name','PaperPrep','--specpath','build',
          '--log-level','WARN','--collect-binaries','onnxruntime','--collect-binaries','pymupdf',
          '--additional-hooks-dir',str(ROOT/'windows_hooks')]
    for file in WEB+NOTICES+['eng.traineddata','tokenizer.json','subjects.onnx','MiniLM-model-card.md']:
        args.extend(['--add-data',f'{ROOT/file};.'])
    for file in binaries:
        args.extend(['--add-data',f'{BUILD/file};.'])
    for mod in ['torch','tensorflow','transformers','huggingface_hub','pymupdf4llm',
                'pymupdf_layout','scipy','matplotlib','pandas','IPython','cv2','playwright','pytest']:
        args.extend(['--exclude-module',mod])
    subprocess.run(args+[str(ROOT/'desktop.py')],check=True,cwd=ROOT)


if __name__=='__main__':
    windows()
