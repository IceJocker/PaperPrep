"""Build the static browser edition under build/pages for GitHub Pages."""
import importlib.metadata
import shutil
from build_android import assets, ASSETS, BUILD, ROOT


def pages():
    assets()
    site=BUILD/'pages'
    if site.exists():
        for item in site.iterdir():
            if item.name!='.git':
                shutil.rmtree(item) if item.is_dir() else item.unlink()
    shutil.copytree(ASSETS,site,dirs_exist_ok=True)
    (site/'.nojekyll').touch()
    for name in ('index.html','app.js','dashboard.js','mobile.js'):
        file=site/name
        text=file.read_text('utf8')
        if name=='index.html':
            text=(ROOT/name).read_text('utf8').replace('<script src="/app.js">',
                '<script src="/runtime/pyodide.js"></script><script src="/runtime/tesseract.min.js"></script>'
                '<script>window.webEdition=true</script><script src="/mobile.js"></script><script src="/app.js">')
            text=text.replace('<header>','<meta name="description" content="Practice timed exams with your own PDFs, scans and Word files. Papers are processed in your browser."><header>')
        for asset in ['runtime/','sample.txt','reading.txt','paper.svg']:
            text=text.replace("'/"+asset,"'./"+asset)
        text=text.replace('src="/','src="./').replace('href="/','href="./')
        file.write_text(text,encoding='utf8')
    (site/'mobile.css').unlink()
    for entry in importlib.metadata.files('striprtf'):
        if entry.name=='LICENSE':
            shutil.copy(entry.locate(),site/'runtime/striprtf-LICENSE.txt')


if __name__=='__main__':
    pages()
