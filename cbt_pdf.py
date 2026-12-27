"""Read CBT result PDFs that print a colored answer list beside an Ans label."""
import base64
import re
import pymupdf
from passages import INTRO, isolate, link


def color(span):
    rgb = span['color']
    r,g,b = rgb >> 16, (rgb >> 8) & 255, rgb & 255
    if g > max(r,b)+35:
        return 'green'
    if r > max(g,b)+35:
        return 'red'


def marked_text(page, text):
    """Carry green choice marks through plain-text extraction in other layouts."""
    text = restore_exponents(page,text)
    pattern = re.compile(r'^\s*(?:\([A-F1-6]\)|[A-F1-6][.)])\s+',re.I)
    options = [s for b in page.get_text('dict',flags=pymupdf.TEXTFLAGS_TEXT)['blocks']
               for line in b.get('lines',[]) for s in line['spans'] if pattern.match(s['text'])]
    if not any(color(s)=='red' for s in options):
        return text
    for span in options:
        value = span['text'].strip()
        if color(span)=='green' and len(value)>3 and text.count(value)==1:
            text = text.replace(value,value+' ✓',1)
    return text


def restore_exponents(page,text):
    for block in page.get_text('dict',flags=pymupdf.TEXTFLAGS_TEXT)['blocks']:
        for line in block.get('lines',[]):
            spans=line['spans']
            if not any(s['flags']&1 for s in spans):
                continue
            before=''.join(s['text'] for s in spans).strip()
            after=''.join('^{'+s['text']+'}' if s['flags']&1 else s['text'] for s in spans).strip()
            if before and before in text:
                text=text.replace(before,after,1)
    return text


def crop(page, rect):
    rect = pymupdf.Rect(rect) & page.rect
    scale = min(3, 1700/max(rect.width,rect.height,1))
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),clip=rect,colorspace=pymupdf.csGRAY)
    return base64.b64encode(pix.tobytes('png')).decode('ascii')


def read_cbt(doc):
    questions, missed, source = [], [], []
    pages=[]
    section = ''
    for page in doc:
        text = restore_exponents(page,page.get_text(sort=True))
        pages.append(text)
        if not re.search(r'(?im)^\s*Ans\s+A\.',text):
            continue
        spans = [s for block in page.get_text('dict',flags=pymupdf.TEXTFLAGS_TEXT)['blocks']
                 for line in block.get('lines',[]) for s in line['spans']]
        markers = [s for s in spans if re.fullmatch(r'Q\.\s*\d+',s['text'].strip())]
        markers.sort(key=lambda s:s['bbox'][1])
        images = [img['bbox'] for img in page.get_image_info()]
        headers = list(re.finditer(r'(?im)^\s*Section\s*:\s*(.+)$',text))
        for i,marker in enumerate(markers):
            number = marker['text'].strip()[2:].strip()
            top = marker['bbox'][1]
            end = markers[i+1]['bbox'][1] if i+1<len(markers) else page.rect.height
            group = [s for s in spans if top-2 <= s['bbox'][1] < end-2]
            ans = next((s for s in group if s['text'].strip()=='Ans'),None)
            labels = [s for s in group if re.match(r'^[A-F]\.',s['text'].strip()) and color(s)]
            labels.sort(key=lambda s:s['bbox'][1])
            if not ans or len(labels)<2 or any(s['text'].strip()[0]!=chr(65+j) for j,s in enumerate(labels)):
                missed.append(number)
                continue
            position = re.search(rf'(?m)^[ \t]*Q\.\s*{number}\b',text)
            if not position:
                missed.append(number)
                continue
            for h in headers:
                if h.start()<position.start():
                    section=h[1].strip()
            stem = re.split(r'(?m)^\s*Ans\s+A\.',text[position.end():],maxsplit=1)[0].strip()
            stem = '\n'.join(line.strip() for line in stem.splitlines())
            bottom = ans['bbox'][1]
            left = marker['bbox'][2]+2
            figures = [r for r in images if r[0]>=left and top-3<=r[1]<bottom-2]
            maths = any(s['flags']&1 and s['bbox'][1]<bottom for s in group)
            picture = None
            if figures or maths or re.search(r'(?m)^\d+-\d+\s+\d+',stem):
                # Keep exponents, tables and embedded diagrams in their original positions.
                picture = crop(page,(left,top-3,page.rect.width-20,bottom-1))
            choices, option_images = [], []
            for j,label in enumerate(labels):
                y = label['bbox'][1]
                limit = labels[j+1]['bbox'][1] if j+1<len(labels) else end
                parts = [s for s in group if y-1<=s['bbox'][1]<limit-1 and s['color']==label['color']]
                value = ''.join(s['text'] for s in parts).strip()[2:].strip()
                pic = None
                if not value:
                    rect = next((r for r in images if r[0]>=label['bbox'][0]+5 and r[1]<=y+8 and r[3]>=y),None)
                    if rect:
                        pic = crop(page,rect)
                        value = '[Image]'
                choices.append(value)
                option_images.append(pic)
            colors = [color(s) for s in labels]
            correct = colors.index('green') if colors.count('green')==1 and colors.count('red')==len(colors)-1 else None
            stem = stem or ('[Image]' if picture else '')
            questions.append(dict(number=number,text=stem,choices=choices,correct=correct,explanation='',
                                  picture=picture,optionImages=option_images,section=section))
            source.append(f'Q.{number} {stem}')
            source.extend(f'{chr(65+j)}. {c}' for j,c in enumerate(choices))
            if correct is not None:
                source.append(f'Answer: {chr(65+correct)}')
        if headers:
            section=headers[-1][1].strip()
    if questions:
        data=dict(text='\n'.join(source),questions=questions,missed=missed)
        if any(INTRO.match(line.strip()) for text in pages for line in text.splitlines()):
            body,readings=isolate('\n'.join(pages))
            markers=iter(re.finditer(r'(?im)^Q\.\s*(\d+)\b',body))
            positions=[]
            for q in questions:
                match=next((m for m in markers if m[1]==q['number']),None)
                if not match:
                    break
                positions.append(match.start())
            data['passages']=link(body,readings,positions,questions)
        return data
