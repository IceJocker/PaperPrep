"""Local subject detection: printed headings, strong cues, then semantic similarity."""
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Each string is both a set of topic cues and a reference for the sentence encoder.
TOPICS = {
    'Reasoning': ['odd one out, next term, number series, next in the series, letter cluster, coding, code language, coded as, syllogism, alphabetical order',
                  'seating arrangement, blood relation, family relationships, directions, logical conclusions, analogy, reasoning, missing number'],
    'English': ['grammar, synonym, antonym, idiom, tense, passive voice, active voice, spelling, preposition, adjective, adverb, punctuation, vocabulary',
                'reading comprehension, English language, passage, poetry, literature, sentence correction, plural'],
    'Physics': ['acceleration, newton, velocity, gravity, force, kinetic energy, work done, momentum, displacement, speed of light, SI unit',
                'electric current, ohm, voltage, resistance, magnetic field, capacitance, wavelength, sound waves, focal length, refraction, refractive index, heat'],
    'Chemistry': ['atomic number, atomic mass, molecule, chemical, periodic table, covalent, ionic, valency, isotope, electron, element',
                  'acid, alkali, pH, oxidation, hydrocarbon, electrolysis, salts, compounds, metals, organic chemistry'],
    'Biology': ['cells, cell, organelle, mitochondria, tissues, photosynthesis, chlorophyll, DNA, RNA, chromosomes, reproduction, bacteria, ecosystem',
                'human body, blood, heart, brain, lungs, kidneys, digestion, enzymes, vitamins, hormones, respiration, diseases, plants, animals'],
    'Computer Science': ['CPU, RAM, computer, hardware, operating system, IP address, network, database, SQL, programming, data structures, algorithm, Python, Java, HTML'],
    'Mathematics': ['average speed, profit, loss, ratio, compound interest, simple interest, percentage, arithmetic, probability, median, statistics, LCM, HCF',
                    'algebra, equation, derivative, integral, solve for, simplify, square root, sin, cos, trigonometry, geometry, triangle, radius, area of, perimeter'],
    'Current Affairs': ['recently, appointed, won the, olympics, world cup, awards, news, sports tournament, international summit, current affairs'],
    'General Knowledge': ['history, battle of, independence, constitution, parliament, president of, prime minister, national anthem, government, governor',
                          'geography, capital of, river, continent, largest state, mountain, countries, monuments, economy, culture'],
}
NAMES = {name.casefold(): name for name in [*TOPICS,'General Science','General Awareness',
    'General Intelligence and Reasoning','Science','Geography','History','Economics','Civics',
    'Social Science','Botany','Zoology','Accountancy','Quantitative Aptitude','General English']}
NAMES.update(maths='Mathematics',math='Mathematics',gk='General Knowledge')
HINTS = {name:re.compile(r'\b(?:'+'|'.join(map(re.escape,', '.join(values).split(', ')))+r')\b',re.I)
         for name,values in TOPICS.items()}


def canonical(value):
    value=re.sub(r'\s+',' ',value).strip(' :-–—')
    value=re.sub(r'(?i)\s*\(\d+\s*(?:marks?|questions?)\)$','',value)
    return NAMES.get(value.casefold(),value)


def normalize_headings(text):
    lines=text.splitlines()
    for i,line in enumerate(lines):
        value=line.strip(' \t#*_')
        title=re.fullmatch(r'(?i)(?:section|part|subject)\b(?:\s*[-:]?\s*(?:[a-z]|\d+|[ivx]+)\b)?\s*[:.()–—-]+\s*(.{1,90})',value)
        if title:
            lines[i]='Section: '+title[1].strip(' ()')
        elif canonical(value) in NAMES.values():
            following=next((x.strip() for x in lines[i+1:i+5] if x.strip()),'')
            if re.match(r'(?i)^(?:q(?:uestion)?[. :#-]*)?[\[(]?\d+',following):
                lines[i]='Section: '+canonical(value)
    return '\n'.join(lines)


@lru_cache(maxsize=1)
def encoder():
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tokenizer=Tokenizer.from_file(str(ROOT/'tokenizer.json'))
    tokenizer.enable_padding()
    tokenizer.enable_truncation(max_length=128)
    config=ort.SessionOptions()
    config.intra_op_num_threads=2
    session=ort.InferenceSession(str(ROOT/'subjects.onnx'),config,providers=['CPUExecutionProvider'])

    def embed(texts):
        vectors=[]
        for start in range(0,len(texts),12):
            batch=tokenizer.encode_batch(texts[start:start+12])
            ids=np.array([x.ids for x in batch],dtype=np.int64)
            mask=np.array([x.attention_mask for x in batch],dtype=np.int64)
            out=session.run(None,{'input_ids':ids,'attention_mask':mask,'token_type_ids':np.zeros_like(ids)})[0]
            pooled=(out*mask[:,:,None]).sum(axis=1)/mask.sum(axis=1,keepdims=True)
            vectors.extend(pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-9))
        return np.array(vectors)
    labels=[name for name,examples in TOPICS.items() for _ in examples]
    refs=embed([name+': '+example for name,examples in TOPICS.items() for example in examples])
    return embed,labels,refs


def assign(data):
    pending=[]
    named={}
    for q in data['questions']:
        name=canonical(q.get('section',''))
        if name and not re.fullmatch(r'(?i)(?:general|[a-z]|\d+|[ivx]+)',name):
            q['section']=named.setdefault(name.casefold(),name)
            continue
        if 'passage' in q:
            q.update(section='Reading Comprehension', inferred=True)
            continue
        stem=q['text'].lower()
        label=next((key for key,pattern in HINTS.items() if pattern.search(stem)),None)
        if not label and re.search(r'\d\s*(?:[+×÷*/−-]|plus|minus|times|divided by)\s*\d|\d[xyz]?\s*=|[xyz]\s*[+\-=]|\d\s*%',stem):
            label='Mathematics'
        q['section']=label or 'Unclassified'
        q['inferred']=True
        if not label and stem and stem!='[image]':
            pending.append(q)
    if pending:
        try:
            embed,labels,refs=encoder()
            scores=embed([q['text']+' '+' '.join(q['choices']) for q in pending])@refs.T
            for q,row in zip(pending,scores):
                top=int(row.argmax())
                second=max(v for v,label in zip(row,labels) if label!=labels[top])
                if row[top]>=.22 and row[top]-second>=.025:
                    q['section']=labels[top]
        except Exception as exc:
            print('Subject model unavailable; retaining keyword matches:',exc)
    return data
