import unittest
from io import BytesIO
from zipfile import ZipFile

import pymupdf
from app import app
from papers import parse


PAPER = """1. What is the capital of India?
A) Mumbai
B) New Delhi
C) Kolkata
D) Chennai
2. What is 5 plus 5?
A) Ten
B) Twelve
C) Eight
D) Six
"""


class TestPapers(unittest.TestCase):
    def test_passage_ranges(self):
        passage = 'The morning was cold. '*600+'\n\nA. Patel waited beside the river.'
        data=parse('Directions (1-2): Read the following passage.\n'+passage+
                   '\n1. When?\nA. Morning B. Night\n2. Who?\nA. Ali B. Patel\n'
                   '3. Other?\nA. Yes B. No\nPassage II\nA dog ran.\n'
                   '4. Which animal?\nA. Dog B. Cat\nSection: Maths\n5. Two?\nA. 2 B. 3\n'
                   'Answer key: 1-A 2-B 3-B 4-A 5-A')
        self.assertEqual([q.get('passage') for q in data['questions']],[0,0,None,1,None])
        self.assertEqual(data['passages'][0].count('morning'),600)
        self.assertEqual(data['questions'][2]['choices'],['Yes','No'])
        self.assertEqual([q['correct'] for q in data['questions']],[0,1,1,0,0])

    def test_long_question(self):
        stem='Consider these facts. '*500+'Which conclusion follows?'
        q=parse('1. '+stem+'\nA. Yes B. No\nAnswer: B')['questions'][0]
        self.assertEqual(q['text'],stem)
        self.assertEqual(q['correct'],1)

    def test_automatic_subjects(self):
        from subjects import assign
        qs=assign(parse('1. What is the atomic number of copper?\nA. 29 B. 30\n'
                        '2. Which gas do green leaves absorb?\nA. Carbon dioxide B. Oxygen\n'
                        '3. Solve for x: 3x = 12\nA. 3 B. 4'))['questions']
        self.assertEqual([q['section'] for q in qs],['Chemistry','Biology','Mathematics'])
        self.assertTrue(all(q['inferred'] for q in qs))
        qs=assign(parse('Section A - Science\n1. Which organelle?\nA. A B. B\n'
                        'MATHS\n2. What is 2+2?\nA. 4 B. 5'))['questions']
        self.assertEqual([q['section'] for q in qs],['Science','Mathematics'])

    def test_subjects(self):
        data=parse('Subject: Science\n1. Atom?\nA. Yes B. No\nSection: Maths\n2. Two?\nA. 2 B. 3')
        self.assertEqual([q['section'] for q in data['questions']],['Science','Maths'])
        self.assertEqual(data['questions'][0]['choices'],['Yes','No'])

    def test_auto_layouts(self):
        cases = [
            ('Question No. 1: Pick a pet\nOption A: Cat\nOption B: Dog\nAnswer: Dog', [1]),
            ('First?\n• No\n✓ Yes\nNext?\n• Test\n• Real\nAnswer: B', [1,1]),
            ('Q1. What?\n1. Red\n2. Blue\n3. Green\nAnswer: (2)',[1]),
            ('1. Which?\nA) Hi\nB) Bye\n2. Who?\n(A) Tiger (B) Cat\nKey: 1-A 2-B',[0,1]),
            ('Which colour?\nRed\nBlue\nAnswer: Blue',[1]),
            ('1. Which?\nA) Hi ✓\nB) Bye ✓',[None]),
        ]
        for paper,answers in cases:
            with self.subTest(paper=paper):
                self.assertEqual([q['correct'] for q in parse(paper)['questions']],answers)

    def test_cbt(self):
        text = 'Q.1 Find the median\n20-40  2\n40-60  4\nAns    A. 30\nB. 45\nC. 60\nD. 75'
        q = parse(text)['questions'][0]
        self.assertIsNone(q['correct'])
        self.assertIn('40-60',q['text'])
        pdf = pymupdf.open()
        page = pdf.new_page()
        page.insert_text((30,50),'Q.1')
        page.insert_text((70,50),'Which is even?')
        page.insert_text((30,80),'Ans')
        page.insert_text((80,80),'A. Three',color=(1,0,0))
        page.insert_text((80,100),'B. Four',color=(0,1,0))
        response = app.test_client().post('/read', headers={'X-PaperPrep':'local'},
                data={'paper':(BytesIO(pdf.tobytes()),'cbt.pdf')})
        q = response.json['questions'][0]
        self.assertEqual(q['choices'],['Three','Four'])
        self.assertEqual(q['correct'],1)

    def test_keys(self):
        for key in ['Answer Key\n1-B 2-A', 'Answer Key\n1-B2-A', 'Answers\n1 2\nB A',
                    'Answer Key\n1\nB\n2\nA', 'Solutions\n1. (B) Delhi\n2. (A) Ten']:
            with self.subTest(key=key):
                qs = parse(PAPER+key)['questions']
                self.assertEqual([q['correct'] for q in qs], [1,0])
                self.assertEqual(qs[-1]['choices'][-1], 'Six')

    def test_inline(self):
        qs = parse('Q.1 2+2?\nA) 3 B) 4 C) 5 D) 6\nAnswer: 4\n'
                   'Q.2 Which?\n(1) Dog (2) Cat\nSolution: Option 1\n'
                   'Q.3 Which?\nA. Red B. Blue')['questions']
        self.assertEqual([q['correct'] for q in qs], [1,0,None])

    def test_files(self):
        text = PAPER+'Answer Key\n1-B 2-A'
        docx = BytesIO()
        with ZipFile(docx,'w') as z:
            body = ''.join(f'<w:p><w:r><w:t>{line}</w:t></w:r></w:p>' for line in text.splitlines())
            z.writestr('word/document.xml',f'<w:document xmlns:w="urn:word">{body}</w:document>')
        pdf = pymupdf.open()
        page = pdf.new_page()
        page.insert_text((45,45),text,fontsize=17)
        image = page.get_pixmap(matrix=pymupdf.Matrix(2,2)).tobytes()
        scan = pymupdf.open()
        scan.new_page().insert_image(page.rect,stream=image)
        client = app.test_client()
        for name,data in [('test.pdf',pdf.tobytes()),('scan.pdf',scan.tobytes()),
                          ('test.docx',docx.getvalue()),('photo.png',image)]:
            with self.subTest(name=name):
                response = client.post('/read', headers={'X-PaperPrep':'local'},
                                       data={'paper':(BytesIO(data),name)})
                self.assertEqual(response.status_code,200)
                qs = response.json['questions']
                self.assertEqual([q['correct'] for q in qs], [1,0])
                self.assertEqual(qs[0]['choices'][1],'New Delhi')
