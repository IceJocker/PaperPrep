"""Local document extraction entry point in the embedded Python/WASM runtime."""
import io
import json
import zipfile
import xml.etree.ElementTree as ET
from papers import parse
from subjects import assign


def office(blob,ext):
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        entry=archive.getinfo('word/document.xml' if ext=='docx' else 'content.xml')
        if entry.file_size>30_000_000:
            raise ValueError('Please split this document into smaller sections.')
        raw=archive.read(entry)
        if b'<!DOCTYPE' in raw.upper():
            raise ValueError('Unsupported XML document.')
        root=ET.fromstring(raw)
        lines=[]
        n=choice=0
        for p in root.findall('.//{*}p'):
            if ext=='odt':
                lines.append(''.join(p.itertext()))
                continue
            line=''.join((node.text or '') if node.tag.endswith('}t') else ' ' if node.tag.endswith(('}tab','}br')) else '' for node in p.iter())
            level=p.find('.//{*}ilvl')
            if level is not None:
                if '0' in level.attrib.values():
                    n+=1
                    choice=0
                    line=f'{n}. {line}'
                elif n:
                    line=f'{chr(65+choice)}) {line}'
                    choice+=1
            ink=p.find('.//{*}color')
            if ink is not None:
                value=next((v for k,v in ink.attrib.items() if k.endswith('}val')),'')
                if len(value)==6 and all(c in '0123456789abcdefABCDEF' for c in value):
                    r,g,b=bytes.fromhex(value)
                    if g>max(r,b)+35:line+=' ✓'
            lines.append(line)
        return '\n'.join(lines)


def read_mobile(text,ext):
    if ext in ('docx','odt'):
        text=office(open('/document','rb').read(),ext)
    if ext=='rtf':
        from striprtf import rtf_to_text
        text=rtf_to_text(text)
    if len(text)>600000:
        return json.dumps({'error':'Please split this paper into smaller sections.'})
    return json.dumps(assign(dict(text=text,**parse(text))))
