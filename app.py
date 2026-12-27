from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from threading import Lock
import sys
import webbrowser

import pymupdf
import tesserocr
from defusedxml import ElementTree
from flask import Flask, request, send_from_directory, abort
from PIL import Image, ImageOps
from striprtf.striprtf import rtf_to_text
from papers import parse
from subjects import assign
from cbt_pdf import read_cbt, marked_text, color

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=None)
app.config.update(MAX_CONTENT_LENGTH=26*1024**2, TRUSTED_HOSTS=['localhost','127.0.0.1'])
lock = Lock()


@app.get('/')
@app.get('/<name>')
def files(name='index.html'):
    if name not in ('index.html','style.css','app.js','visuals.js','accounts.js','dashboard.js','dashboard.css','google-config.js','icons.js','inter.woff2','paper.svg','sample.txt','reading.txt'):
        abort(404)
    return send_from_directory(ROOT, name)


def extract(data, ext):
    if ext in ('txt','rtf'):
        try:
            text = data.decode('utf-8-sig')
        except UnicodeError:
            text = data.decode('cp1252', errors='replace')
        return rtf_to_text(text) if ext=='rtf' else text
    if ext in ('docx','odt'):
        with ZipFile(BytesIO(data)) as z:
            entry = z.getinfo('word/document.xml' if ext=='docx' else 'content.xml')
            if entry.file_size > 30_000_000:
                raise ValueError
            xml = ElementTree.fromstring(z.read(entry))
            lines = []
            numbering = 0
            for p in xml.findall('.//{*}p'):
                if ext=='odt':
                    lines.append(''.join(p.itertext()))
                    continue
                line = ''.join((node.text or '') if node.tag.endswith('}t') else ' ' if node.tag.endswith(('}tab','}br')) else '' for node in p.iter())
                ink = p.find('.//{*}color')
                if ink is not None:
                    value = next((v for k,v in ink.attrib.items() if k.endswith('}val')), '')
                    if len(value)==6 and all(c in '0123456789abcdefABCDEF' for c in value) and color({'color':int(value,16)})=='green':
                        line += ' ✓'
                level = p.find('.//{*}ilvl')
                if level is not None:
                    if '0' in level.attrib.values():
                        numbering += 1
                        choice = 0
                        line = f'{numbering}. {line}'
                    elif numbering:
                        line = f'{chr(65+choice)}) {line}'
                        choice += 1
                lines.append(line)
            return '\n'.join(lines)
    with tesserocr.PyTessBaseAPI(path=str(ROOT),lang='eng',psm=tesserocr.PSM.SINGLE_BLOCK) as api:
        if ext=='pdf':
            pages = []
            with pymupdf.open(stream=data, filetype='pdf') as doc:
                structured = read_cbt(doc)
                if structured:
                    return structured
                for page in doc:
                    text = marked_text(page,page.get_text('text', sort=True))
                    if len(text.strip()) < 35 and page.get_images():
                        pix = page.get_pixmap(matrix=pymupdf.Matrix(min(3,3200/max(page.rect)), min(3,3200/max(page.rect))), colorspace=pymupdf.csGRAY)
                        api.SetImage(Image.frombytes('L',(pix.width,pix.height),pix.samples))
                        text = api.GetUTF8Text()
                    pages.append(text)
            return '\n'.join(pages)
        with Image.open(BytesIO(data)) as img:
            img.thumbnail((3600,3600))
            api.SetImage(ImageOps.exif_transpose(img).convert('RGB'))
            return api.GetUTF8Text()


@app.post('/read')
def scan():
    if request.headers.get('X-PaperPrep') != 'local':
        abort(403)
    if request.is_json:
        text = request.json['text']
    else:
        file = request.files['paper']
        ext = file.filename.split('.')[-1].lower()
        if ext not in 'pdf txt rtf docx odt png jpg jpeg webp'.split():
            return {'error':'Unsupported format. Save older Word files as DOCX or PDF.'},400
        try:
            with lock:
                text = extract(file.read(),ext)
                if isinstance(text,dict):
                    return assign(text)
        except Exception:
            app.logger.exception('Import failed')
            return {'error':'Could not read this file. Try a clear, unlocked PDF or a DOCX file.'},400
    if len(text)>600000:
        return {'error':'Please split this paper into smaller sections.'},400
    return assign(dict(text=text, **parse(text)))


if __name__=='__main__':
    if '--open' in sys.argv:
        webbrowser.open('http://127.0.0.1:5055/')
    app.run(port=5055)
