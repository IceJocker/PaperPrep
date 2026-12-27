"""Isolate reading material before parsing option labels and answer keys."""
import re

INTRO = re.compile(
    r'(?i)^(?:(?:directions?|instructions?)\b.*?\b(?:passage|extract|paragraph|text|story|poem|comprehension|case study)\b'
    r'|(?:read|study)\b.{0,90}?\b(?:passage|paragraph|extract|text|story|poem|case study)\b'
    r'|(?:unseen\s+|reading\s+)?(?:passage|paragraph|comprehension|case study|extract)\b'
    r'|(?:questions?|q\.?)\s*\d+\s*(?:to|[-–—])\s*\d+.*?(?:passage|paragraph|extract|text))')
RANGE = re.compile(r'(?i)(?:q(?:uestions?)?\.?\s*(?:nos?\.?)?\s*)?(\d{1,4})\s*(?:to|[-–—])\s*(?:q\.?)?(\d{1,4})\b')
NUMBER = re.compile(r'(?i)^(?:q(?:uestion)?[. :#-]*(?:no\.?\s*)?)?[\[(]?(\d{1,4})(?:[\]).:\-]|\s+(?=[a-z]))')
BOUNDARY = re.compile(r'(?i)^(?:section|subject)\s*[:–-]|^end of (?:passage|comprehension|questions)\b')


def isolate(text):
    lines=[line.strip() for line in text.splitlines()]
    # A prose introduction without a heading can still be shared reading material.
    first=next((i for i,s in enumerate(lines) if NUMBER.match(s)),len(lines))
    start=max((i+1 for i,s in enumerate(lines[:first]) if BOUNDARY.match(s)),default=0)
    preface=' '.join(lines[start:first])
    if (first<len(lines) and len(preface.split())>=50 and len(re.findall(r'[.!?]',preface))>=2
            and not any(INTRO.match(s) for s in lines[:first])
            and not re.search(r'(?i)instructions|negative mark|exam duration|total marks',preface)):
        lines.insert(start,'Passage')
    readings,output=[],[]
    i=0
    while i<len(lines):
        title=lines[i]
        intro=INTRO.match(title)
        if not intro:
            output.append(title)
            i+=1
            continue
        limits=RANGE.search(title[:150])
        content=[]
        # Retain prose that starts directly after the heading.
        inline=re.split(r':\s*|(?<=\.)\s+(?=[A-Z])',title,maxsplit=1)
        if len(inline)>1 and not INTRO.match(inline[1]):
            content.append(inline[1])
        elif len(title)>160:
            content.append(title)
        j=i+1
        while j<len(lines):
            line=lines[j]
            if BOUNDARY.match(line):
                break
            match=NUMBER.match(line)
            if match and (len(match[1])<4 or line.lower().startswith('q')):
                break
            if re.match(r'(?i)^(?:questions?|q)\s*[:.-]\s*\S',line):
                break
            if line.endswith('?') and j+1<len(lines) and re.match(r'(?i)^\(?a[.)]',lines[j+1]):
                break
            if re.match(r'(?i)^(?:questions?\b|answer the following|based on (?:the|this) passage\b)',line) and (RANGE.search(line) or line.endswith(':')):
                limits=RANGE.search(line) or limits
            elif not content and INTRO.match(line):
                limits=RANGE.search(line) or limits
            else:
                content.append(line)
            j+=1
        passage=re.sub(r'\n{3,}','\n\n','\n'.join(content)).strip()
        if not passage or j==len(lines):
            output.append(title)
            i+=1
            continue
        output.append(f'@@READING:{len(readings)}@@')
        readings.append((passage,tuple(map(int,limits.groups())) if limits else None))
        i=j
    return '\n'.join(output),readings


def link(body, readings, positions, result):
    """Associate by location, not just number: sections may restart numbering."""
    boundaries=list(re.finditer(r'(?im)^@@READING:(\d+)@@$|^(?:section|subject)\s*[:–-]|^end of (?:passage|comprehension|questions)\b',body))
    cursor=0
    active=None
    for pos,q in zip(positions,result):
        while cursor<len(boundaries) and boundaries[cursor].start()<pos:
            index=boundaries[cursor][1]
            active=int(index) if index and int(index)<len(readings) else None
            cursor+=1
        if active is None:
            continue
        bounds=readings[active][1]
        if not bounds or bounds[0]<=int(q['number'])<=bounds[1]:
            q['passage']=active
    return [text for text,_ in readings]
