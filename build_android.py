"""Assemble the offline web runtime, compile the Android activity and sign the APK."""
from pathlib import Path
import os
import secrets
import shutil
import subprocess
import tarfile
import zipfile
import striprtf.striprtf
from packaging_tools import ROOT, BUILD, DIST, WEB, NOTICES, icon

CACHE=Path(os.environ['TEMP'])/'opencode'
OUT=BUILD/'android'
ASSETS=OUT/'assets'
MOBILE=ROOT/'android'
VENDOR=ASSETS/'runtime'


def run(*args):
    subprocess.run([str(x) for x in args],check=True)


def fetch(name,url):
    file=CACHE/name
    if not file.exists():
        run('curl.exe','-fLsS',url,'-o',str(file)+'.part')
        Path(str(file)+'.part').replace(file)
    return file


def npm(short,name,version,keep,folders=()):
    source=fetch(short+'.tgz',f'https://registry.npmjs.org/{name}/-/{name}-{version}.tgz')
    with tarfile.open(source) as archive:
        for entry in archive:
            path=entry.name.removeprefix('package/')
            if not entry.isfile() or '..' in path or path.startswith('/'):
                continue
            if path in keep or path.startswith(folders):
                target=VENDOR/(path if '/' in path and path.startswith(folders) else Path(path).name)
                if target.name.startswith('LICENSE') and target.parent==VENDOR:
                    target=target.with_name(name+'-LICENSE.txt')
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(archive.extractfile(entry).read())


def assets():
    CACHE.mkdir(parents=True,exist_ok=True)
    if ASSETS.exists():
        shutil.rmtree(ASSETS)
    VENDOR.mkdir(parents=True)
    for file in WEB+NOTICES:
        shutil.copy(ROOT/file,ASSETS)
    html=(ASSETS/'index.html').read_text('utf8')
    scripts='<script src="/runtime/pyodide.js"></script><script src="/runtime/tesseract.min.js"></script><script src="/mobile.js"></script>'
    html=html.replace('<script src="/app.js">',scripts+'<script src="/app.js">')
    html=html.replace('<header>','<link rel="stylesheet" href="/mobile.css"><header>')
    html=html.replace('Drop your question paper here','Choose a question paper').replace('or select a file from your computer','Read a file or photo on your phone')
    html=html.replace('Browse files','Select file')
    html=html.replace('Max 25 MB','Up to 25 MB')
    (ASSETS/'index.html').write_text(html,encoding='utf8')
    shutil.copy(MOBILE/'mobile.js',ASSETS)
    shutil.copy(MOBILE/'mobile.css',ASSETS)
    for file in ['papers.py','subjects.py','passages.py','eng.traineddata']:
        shutil.copy(ROOT/file,VENDOR)
    shutil.copy(MOBILE/'reader.py',VENDOR)
    shutil.copy(striprtf.striprtf.__file__,VENDOR)
    npm('pyodide','pyodide','0.27.7',['pyodide.js','pyodide.asm.js','pyodide.asm.wasm','pyodide-lock.json','python_stdlib.zip'])
    npm('pdfjs','pdfjs-dist','4.10.38',['legacy/build/pdf.min.mjs','legacy/build/pdf.worker.min.mjs','LICENSE'],('cmaps/','standard_fonts/'))
    npm('tesseract','tesseract.js','6.0.1',['dist/worker.min.js','dist/tesseract.min.js','LICENSE.md'])
    npm('core','tesseract.js-core','6.0.0',['tesseract-core-lstm.wasm.js','LICENSE'])
    shutil.copy(fetch('Pyodide-LICENSE.txt','https://raw.githubusercontent.com/pyodide/pyodide/0.27.7/LICENSE'),VENDOR)


def toolchain(folder,marker,filename,url):
    dest=CACHE/folder
    found=list(dest.glob('*/'+marker))
    if not found:
        with zipfile.ZipFile(fetch(filename,url)) as z:
            z.extractall(dest)
        found=list(dest.glob('*/'+marker))
    return found[0].parent


def apk():
    sdk='https://dl.google.com/android/repository/'
    java=toolchain('java17','bin/javac.exe','jdk17.zip','https://aka.ms/download-jdk/microsoft-jdk-17-windows-x64.zip')
    tools=toolchain('android-build','aapt2.exe','build-tools.zip',sdk+'build-tools_r35_windows.zip')
    platform=toolchain('android-platform','android.jar','platform.zip',sdk+'platform-35_r02.zip')/'android.jar'
    icon()
    DIST.mkdir(exist_ok=True)
    classes=OUT/'classes'
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir()
    res=OUT/'res'/'drawable'
    res.mkdir(parents=True,exist_ok=True)
    shutil.copy(BUILD/'paperprep.png',res)
    run(java/'javac.exe','--release','8','-encoding','UTF-8','-classpath',platform,'-d',classes,MOBILE/'MainActivity.java')
    run(java/'java.exe','-cp',tools/'lib/d8.jar','com.android.tools.r8.D8','--release','--min-api','26',
        '--lib',platform,'--output',OUT,*classes.rglob('*.class'))
    run(tools/'aapt2.exe','compile','--dir',OUT/'res','-o',OUT/'resources.zip')
    unsigned=OUT/'unsigned.apk'
    run(tools/'aapt2.exe','link','-o',unsigned,'-I',platform,'--manifest',MOBILE/'AndroidManifest.xml',OUT/'resources.zip')
    with zipfile.ZipFile(unsigned,'a',zipfile.ZIP_DEFLATED) as z:
        z.write(OUT/'classes.dex','classes.dex')
        for file in ASSETS.rglob('*'):
            if file.is_file():
                z.write(file,file.relative_to(OUT).as_posix())
    run(tools/'zipalign.exe','-f','4',unsigned,OUT/'aligned.apk')
    signing=Path(os.environ['LOCALAPPDATA'])/'PaperPrep'/'signing'
    signing.mkdir(parents=True,exist_ok=True)
    store=signing/'paperprep.p12'
    password=signing/'password.txt'
    if not store.exists():
        if not password.exists():
            password.write_text(secrets.token_urlsafe(32),encoding='ascii')
        run(java/'keytool.exe','-genkeypair','-keystore',store,'-storetype','PKCS12','-alias','paperprep',
            '-storepass:file',password,'-keyalg','RSA','-keysize','3072','-validity','10000','-dname','CN=PaperPrep Android')
    signed=DIST/'PaperPrep.apk'
    signer=[java/'java.exe','-jar',tools/'lib/apksigner.jar']
    run(*signer,'sign','--ks',store,'--ks-pass','file:'+str(password),'--v4-signing-enabled','false','--out',signed,OUT/'aligned.apk')
    run(*signer,'verify','--verbose',signed)
    run(tools/'zipalign.exe','-c','4',signed)


if __name__=='__main__':
    assets()
    apk()
