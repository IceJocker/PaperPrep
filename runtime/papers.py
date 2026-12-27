import re
from subjects import normalize_headings
from passages import isolate, link

QUESTION = re.compile(r'(?im)^[ \t]*(?P<prefix>q(?:uestion)?[. :#-]*)?(?P<number>\d{1,4})(?:(?:\.(?!\d)|[):\-।])+[ \t]*|[ \t]+(?(prefix)(?=\S)|(?=[A-Z])))')
OPTION = re.compile(r'(?i)(?<!\S)(?:\(([a-f1-6])\)|\[([a-f1-6])\]|([a-f1-6])[.):](?!\d))\s*')
ANSWER = re.compile(r'(?i)\b(?:(?:correct\s+)?ans(?:wer)?|correct option|solution|sol)\b\s*(?:is\b)?\s*[:.=\-–]*\s*(?:option\s*)?[\[(]?([a-f1-6])\b')
KEY = re.compile(r'(?im)^[ \t]*(?:answer[ \t]*keys?|answers|solutions|correct answers|key)[ \t]*[:\-]?[ \t]*(?=\d|q\.?\s*\d|[a-f]\b|$)')
PAIR = re.compile(r'(?i)(?<!\w)(?:q\.?\s*)?(\d{1,4})(?:\s*[.:)\-–=]+\s*|\s+)(?:ans(?:wer)?\s*[:.-]?\s*)?[\[(]?([a-f1-6])\b')


def index(label):
    return int(label)-1 if label.isdigit() else ord(label.upper())-65


def options(chunk):
    groups = []
    for m in OPTION.finditer(chunk):
        label = next(x for x in m.groups() if x)
        if index(label) == 0:
            groups.append([label.isdigit(), [m]])
        elif groups and groups[-1][0] == label.isdigit() and index(label) == len(groups[-1][1]):
            groups[-1][1].append(m)
    return max((g[1] for g in groups), key=len, default=[])


TICK = re.compile(r'[✓✔☑✅]\ufe0f?|\[\s*[xX]\s*\]|\(\s*correct\s*\)',re.I)
SYMBOL = re.compile(r'^[•●○◯▪◉☐□‣]\s*|^[-–]\s+')


def normalize(text):
    """Infer common line layouts before splitting stems, choices and keys."""
    text = text.translate(str.maketrans('：．）（ＡＢＣＤ',':.)(ABCD'))
    text = re.sub(r'(?im)^\s*(?:q(?:uestion)?\s*(?:no\.?|number)\s*[:.#-]?\s*|\[(?=\d+\]))(\d+)\]?[.:\-)]?\s*',r'Q.\1. ',text)
    text = re.sub(r'(?im)^([ \t]*)\((\d+)\)\s+',r'\1\2) ',text)
    text = re.sub(r'(?im)^([ \t]*)Q\s*[:\-]\s*(?!\d)',r'\1Question: ',text)
    text = re.sub(r'(?im)^[ \t]*Ans[.:]?\s+(?=(?:A[.)]|\(A\)|\[A\])\s)', '', text)
    text = re.sub(r'(?im)^(?:[ \t]*)(?:options?|choices)\s*:\s*(?=[(A1])','',text)
    text = re.sub(r'(?im)^(?:[ \t]*)option\s+([A-F1-6])\s*[:.)\-]\s*',r'\1) ',text)
    text = re.sub(r'(?im)^[ \t]*([A-F])\s+[-–]\s+',r'\1) ',text)
    text = re.sub(r'(?im)^(?:[ \t]*)(?:correct\s+)?answer\s+is\s+', 'Answer: ',text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    out = []
    serial = 0
    for i,line in enumerate(lines):
        # Place a leading tick inside its option so it cannot attach to the previous one.
        tick = TICK.match(line)
        if tick:
            line = line[tick.end():].strip()
        line = re.sub(r'^[✗✘❌×]\s*(?=[(A-F1-6])','',line)
        if re.match(r'(?i)^question\s*:',line):
            serial += 1
            line = f'Q.{serial}. '+line.split(':',1)[1].strip()
        elif line.endswith('?') and not QUESTION.match(line) and not OPTION.match(line) and i+1<len(lines):
            following = TICK.sub('',lines[i+1]).strip()
            if (OPTION.match(following) or SYMBOL.match(following) or TICK.match(lines[i+1]) or not out) and (not out or OPTION.match(out[-1]) or SYMBOL.match(out[-1]) or ANSWER.search(out[-1]) or not any(QUESTION.match(x) for x in out)):
                serial += 1
                line = f'Q.{serial}. '+line
        if SYMBOL.match(line) or (tick and not OPTION.match(line)):
            line = '• '+SYMBOL.sub('',line)
        if tick:
            line += ' ✓'
        out.append(line)
    # A bullet run is an option list only when at least two items are consecutive.
    for m in re.finditer(r'1{2,6}', ''.join('1' if x.startswith('• ') else '0' for x in out)):
        for i in range(m.start(),m.end()):
            out[i] = chr(65+i-m.start())+') '+out[i][2:]
    return '\n'.join(out)


def parse(text):
    text = text.replace('\r', '').replace('\xa0', ' ').replace('ﬁ', 'fi').replace('ﬂ', 'fl')
    pieces = KEY.split(text, maxsplit=1)
    body,readings = isolate(normalize_headings(pieces[0]))
    body = normalize(body)
    keys = {}
    if len(pieces) > 1:
        lines = [line.strip() for line in pieces[1].splitlines() if line.strip()]
        # Word tables can put each key and its value in a separate paragraph.
        if lines and all(re.fullmatch(r'\d{1,4}|[A-Fa-f]',x) for x in lines):
            if all(x.isdigit() for x in lines[::2]) and len(lines)%2==0:
                keys.update(zip(lines[::2], lines[1::2]))
            else:
                keys.update(zip([x for x in lines if x.isdigit()], [x for x in lines if x.isalpha()]))
        for i, line in enumerate(lines):
            # OCR may remove the space between consecutive key pairs, e.g. 1-B2-A.
            line=re.sub(r'(?i)(\d[.:\-)]\s*[a-f])(?=\d{1,4}[.:\-)])',r'\1 ',line)
            if re.fullmatch(r'(?:[A-Fa-f][ ,;|]+)+[A-Fa-f]',line) and i==0:
                keys.update((str(j+1),x) for j,x in enumerate(re.findall('[A-Fa-f]',line)))
                continue
            cells = line.split()
            if len(cells) >= 2 and all(x.isdigit() for x in cells) and i+1 < len(lines):
                labels = lines[i+1].split()
                if len(labels) == len(cells) and all(re.fullmatch('[A-Fa-f]', x) for x in labels):
                    keys.update(zip(cells, labels))
                    continue
            keys.update(PAIR.findall(line))
    # Some CBT exports put "Ans" beside the first option on every question.
    # Explicit Q. markers also distinguish questions from table rows like 20-40.
    matches = list(QUESTION.finditer(body))
    explicit = [m for m in matches if m['prefix']]
    if explicit and all(len(options(body[m.end():explicit[i+1].start() if i+1<len(explicit) else None]))>=2 for i,m in enumerate(explicit)):
        matches = explicit
    result, missed, positions = [], [], []
    headings = list(re.finditer(r'(?im)^(?:Section|Subject)\s*[:–-]\s*([^\n]+)',body))
    heading_index = 0
    section = ''
    i = 0
    while i < len(matches):
        m = matches[i]
        while heading_index<len(headings) and headings[heading_index].start()<m.start():
            section = headings[heading_index][1].strip()
            heading_index += 1
        n = m['number']
        i += 1
        # Distinguish numeric choices on separate lines from question numbers.
        if i+1 < len(matches) and matches[i]['number'] == '1' and matches[i+1]['number'] == '2' and not options(body[m.end():matches[i].start()]):
            for k in range(1, 7):
                if i >= len(matches) or matches[i]['number'] != str(k):
                    break
                i += 1
        chunk = body[m.end():matches[i].start() if i < len(matches) else len(body)].strip()
        chunk = re.split(r'(?im)^\s*(?:(?:Section|Subject)\s*[:–-]|@@READING:\d+@@|End of (?:passage|comprehension|questions)\b)', chunk, maxsplit=1)[0]
        answer = ANSWER.search(chunk)
        label = answer[1] if answer else keys.get(n)
        explanation = ''
        if answer:
            explanation = chunk[answer.end():].lstrip(').]: \n-')
            chunk = chunk[:answer.start()]
        solution = re.search(r'(?i)\b(?:explanation|solution|ans(?:wer)?)\s*[:\-]', chunk)
        if solution:
            explanation = chunk[solution.end():].strip() or explanation
            chunk = chunk[:solution.start()]
        marks = options(chunk)
        if len(marks)<2 and '?' in chunk:
            # Unlabelled short answers on separate lines after a complete question.
            stem,rest = chunk.rsplit('?',1)
            rows = rest.strip().splitlines()
            if 2<=len(rows)<=6 and all(0<len(row)<100 for row in rows):
                chunk = stem+'?\n'+'\n'.join(chr(65+j)+') '+row for j,row in enumerate(rows))
                marks = options(chunk)
        if len(marks) < 2:
            missed.append(n)
            continue
        choices = [chunk[x.end():marks[j+1].start() if j+1<len(marks) else None].strip() for j,x in enumerate(marks)]
        marked = [j for j,c in enumerate(choices) if TICK.search(c)]
        choices = [TICK.sub('',c).strip() for c in choices]
        stem = chunk[:marks[0].start()].strip()
        positions.append(m.start())
        if not label and explanation:
            value = explanation.splitlines()[0].strip().casefold().rstrip('.')
            hits = [j for j,c in enumerate(choices) if c.casefold().rstrip('.')==value]
            if len(hits)==1:
                label = str(hits[0]+1)
        if answer and label.isdigit() and re.match(r'(?i)(?:correct )?ans(?:wer)?\s*[:=]\s*\d',answer[0]):
            # A literal numeric answer may be the value, not an option index.
            values = [j for j,c in enumerate(choices) if c==label]
            if len(values)==1 and any(x.isalpha() for x in marks[0][0]):
                label = str(values[0]+1)
        correct = index(label) if label and index(label)<len(choices) else None
        if marked:
            correct = marked[0] if len(marked)==1 and correct in (None,marked[0]) else None
        result.append(dict(number=n, text=stem, choices=choices, correct=correct, explanation=explanation, section=section))
    return dict(questions=result, missed=missed, passages=link(body,readings,positions,result))
