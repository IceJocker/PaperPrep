"""Run with `py browser_checks.py` after installing playwright and Chrome.
Uses a separate localhost port and disposable browser contexts. No real Google
accounts, Drive files, or existing PaperPrep history are used.
"""
import os
from pathlib import Path
import tempfile
import threading
import unittest
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server, WSGIRequestHandler
from app import app


class QuietHandler(WSGIRequestHandler):
    def log_request(self, *args, **kwargs):
        pass


class BrowserChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server('127.0.0.1', 0, app, threaded=True, request_handler=QuietHandler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)
        cls.url = f'http://127.0.0.1:{cls.server.server_port}/'
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser = cls.pw.chromium.launch(channel=os.getenv('PAPERPREP_BROWSER', 'chrome'))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.context = self.browser.new_context(viewport={'width': 1366, 'height': 800})
        self.addCleanup(self.context.close)
        self.p = self.context.new_page()
        self.p.set_default_timeout(5000)
        self.errors = []
        self.p.on('pageerror', lambda e: self.errors.append(str(e)))
        self.p.goto(self.url)
        expect(self.p.locator('#progress')).to_have_class('active')

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.p.get_by_role('button', name=name, exact=True).click()

    def account(self):
        self.p.locator('#account').click()

    def enter(self, name='Alex', password='temporary-test', create=False):
        self.account()
        self.click('Create free account' if create else 'Sign in locally')
        self.p.fill('[name=username]', name)
        self.p.fill('[name=password]', password)
        if create:
            self.p.fill('[name=confirm]', password)
        self.p.click('[form=localForm]')

    def logout(self):
        self.account()
        self.click('Save & sign out')
        expect(self.p.locator('#account')).to_have_text('Sign in')

    def sample(self, file='sample.txt'):
        self.p.click('#create')
        self.p.set_input_files('#file', Path(__file__).parent/file)
        expect(self.p.locator('#rules')).to_be_visible()

    def submit(self):
        self.click('Submit test')
        self.p.locator('dialog .primary').click()
        expect(self.p.locator('.results')).to_be_visible()

    def test_login_backup_restore_and_isolation(self):
        p=self.p
        self.enter(create=True)
        expect(p.locator('#account')).to_have_text('Alex')
        self.sample()
        p.fill('[name=points]','2')
        p.fill('[name=penalty]','0.5')
        p.uncheck('[name=grouped]')
        self.click('Save & review')
        self.click('Start test')
        p.locator('.option').nth(2).click()
        self.click('Mark for review')
        self.click('Save & next')
        p.locator('.option').first.click()
        self.click('Save & exit')
        self.logout()
        p.click('#tests')
        expect(p.locator('main')).to_contain_text('No tests yet')
        self.assertFalse(p.evaluate("Object.keys(localStorage).some(k=>k.startsWith('paper:'))"))
        self.enter(password='different-test')
        expect(p.locator('#localError')).to_contain_text('Check')
        p.keyboard.press('Escape')
        self.enter('Alex',create=True)
        expect(p.locator('#localError')).to_contain_text('different')
        p.keyboard.press('Escape')
        self.enter('Other',create=True)
        expect(p.locator('#account')).to_have_text('Other')
        p.click('#tests')
        expect(p.locator('main')).to_contain_text('No tests yet')
        self.logout()
        p.reload()
        self.enter()
        expect(p.locator('#account')).to_have_text('Alex')
        p.click('#tests')
        self.click('Resume')
        expect(p.locator('.option.chosen')).to_have_count(1)
        expect(p.locator('.palette .flag')).to_have_count(1)
        self.submit()
        expect(p.locator('main h1')).to_have_text('1.5 / 10')
        self.click('View dashboard')
        expect(p.locator('.metric b').first).to_have_text('50%')
        expect(p.locator('.metric b').nth(1)).to_have_text('40%')
        self.account()
        self.click('Download encrypted backup')
        p.fill('[name=password]','backup-test-only')
        with tempfile.TemporaryDirectory() as directory:
            with p.expect_download() as download:
                self.click('Download')
            file=Path(directory)/'check.paperprep'
            download.value.save_as(file)
            self.assertNotIn('Mitochondrion',file.read_text())
            self.logout()
            self.account()
            self.click('Restore an encrypted backup')
            p.set_input_files('[name=backup]',file)
            p.fill('[name=username]','Restored')
            p.fill('[name=password]','backup-test-only')
            self.click('Restore')
            expect(p.locator('#account')).to_have_text('Restored')
            expect(p.locator('.metric b').first).to_have_text('50%')
            p.click('#tests')
            self.click('Delete test')
            self.click('Delete')
            expect(p.locator('main')).to_contain_text('No tests yet')
            self.logout()
            self.enter()
            expect(p.locator('.metric b').first).to_have_text('50%')

    def test_guest_import_and_retake(self):
        p=self.p
        self.sample('reading.txt')
        self.click('Keep defaults')
        self.click('Start test')
        self.click('Larger text')
        expect(p.locator('.reading-text')).to_have_css('font-size','20px')
        p.locator('.option').nth(1).click()
        self.click('Save & next')
        self.click('Skip')
        self.submit()
        self.enter(create=True)
        expect(p.locator('#account')).to_have_text('Alex')
        self.account()
        self.click('Copy 1 guest attempts into my account')
        self.click('Copy attempts')
        expect(p.locator('.metric b').first).to_have_text('100%')
        p.click('#tests')
        self.click('View results')
        self.click('Customize & retake')
        self.click('Start retake')
        p.locator('.option').first.click()
        self.submit()
        p.click('#progress')
        expect(p.locator('.trend circle')).to_have_count(2)
        expect(p.locator('.compare')).to_contain_text('-100 percentage points')
        p.select_option('#period','7')
        p.select_option('#paperFilter','0')
        expect(p.locator('.metric b').nth(2)).to_have_text('2')
        self.logout()
        expect(p.locator('.metric b').nth(2)).to_have_text('1')

    def test_timers_and_reclassification(self):
        p=self.p
        self.sample()
        self.click('Adjust')
        p.fill('[name=rename1]','Chemistry')
        expect(p.locator('#counts b')).to_have_count(3)
        p.select_option('[name=mode]','sections')
        for i in range(3):
            p.fill(f'[name=limit{i}]','1')
        self.click('Save & review')
        self.click('Start test')
        expect(p.locator('.subject-tabs button')).to_have_count(3)
        p.evaluate('t.switched-=61000;clock()')
        expect(p.locator('.subject-tabs button').first).to_be_disabled()
        p.evaluate('t.switched-=61000;clock();t.switched-=61000;clock()')
        expect(p.locator('.results')).to_be_visible()
        self.click('Customize & retake')
        p.select_option('[name=mode]','all')
        p.fill('[name=minutes]','1')
        self.click('Start retake')
        p.evaluate('const originalNow=Date.now; Date.now=()=>t.id+61000; clock(); Date.now=originalNow')
        expect(p.locator('.results')).to_be_visible()

    def test_private_file_with_browser_sandbox(self):
        # Real file IO in Chrome's private test directory; native picker substituted.
        p=self.p
        p.evaluate("""async () => {
          const dir=await navigator.storage.getDirectory()
          const file=await dir.getFileHandle('QA.paperprep',{create:true})
          window.showSaveFilePicker=async()=>file
          window.showOpenFilePicker=async()=>[file]
        }""")
        self.account()
        self.click('Create profile file')
        p.fill('[name=password]','file-test-only')
        p.fill('[name=repeat]','file-test-only')
        self.click('Continue')
        expect(p.locator('#account')).to_have_text('QA')
        p.click('.settings')
        p.fill('[name=points]','4')
        self.click('Save settings')
        self.logout()
        self.account()
        self.click('Open file')
        p.fill('[name=password]','file-test-only')
        self.click('Continue')
        expect(p.locator('#account')).to_have_text('QA')
        p.click('.settings')
        expect(p.locator('[name=points]')).to_have_value('4')

    def test_google_setup(self):
        self.account()
        self.click('Set up Google Drive')
        self.p.fill('[name=client]','not-a-client')
        self.click('Save client ID')
        expect(self.p.locator('#clientError')).to_contain_text('full Google')

    def test_two_tab_save_conflict(self):
        first=self.p
        self.enter(create=True)
        expect(first.locator('#account')).to_have_text('Alex')
        second=self.context.new_page()
        second.set_default_timeout(5000)
        second.goto(self.url)
        self.p=second
        self.enter()
        expect(second.locator('#account')).to_have_text('Alex')
        for page,marks in [(first,'5'),(second,'3')]:
            page.click('.settings')
            page.fill('[name=points]',marks)
            page.click('[form=rules]')
            page.evaluate('flushAccount()')
        expect(second.locator('#syncBar')).to_contain_text('changed in another tab')
        self.account()
        self.click('Discard pending changes…')
        self.click('Discard & sign out')
        self.enter()
        expect(second.locator('#account')).to_have_text('Alex')
        second.click('.settings')
        expect(second.locator('[name=points]')).to_have_value('5')

    def test_upload_errors_editing_and_ungraded(self):
        p=self.p
        p.set_viewport_size({'width':460,'height':860})
        p.click('#create')
        p.set_input_files('#file',{'name':'blank.txt','mimeType':'text/plain','buffer':b'Unrecognized page'})
        expect(p.locator('#review')).to_be_visible()
        expect(p.get_by_role('button',name='Start test')).to_be_disabled()
        self.click('Edit extracted text')
        p.fill('textarea.source','1. Two plus two?\nA. 3 B. 4\n2. What is 10 + 1?\nA. 11 B. 12')
        self.click('Read again')
        expect(p.locator('.warning')).to_contain_text('2 without an answer key')
        p.get_by_role('button',name='Edit',exact=True).first.click()
        p.select_option('[name=key]','1')
        self.click('Save question')
        self.click('Start test')
        self.click('Enlarge')
        self.click('+ Larger')
        self.click('Done')
        p.locator('.option').nth(1).click()
        self.click('Clear response')
        expect(p.locator('.chosen.option')).to_have_count(0)
        p.locator('.option').nth(1).click()
        self.click('Save & next')
        p.locator('.option').first.click()
        self.submit()
        expect(p.locator('main h1')).to_have_text('1 / 1')
        p.click('#progress')
        expect(p.locator('.metric b').first).to_have_text('100%')
        expect(p.locator('.metrics')).to_contain_text('1 ungraded')

    def test_invalid_document(self):
        p=self.p
        p.click('#create')
        p.set_input_files('#file',{'name':'invalid.doc','mimeType':'application/msword','buffer':b'wrong format'})
        expect(p.locator('dialog')).to_contain_text('Unsupported format')
        self.click('Got it')
        expect(p.locator('#file')).to_be_attached()

    def test_drive_simulation(self):
        p=self.p
        # Substitute both Google Identity Services and the Drive API. No network
        # calls leave the test context, including on an OAuth error.
        p.route('https://**/*',lambda route:route.abort())
        p.evaluate("""() => {
          window.PAPERPREP_CLIENT_ID='123-test.apps.googleusercontent.com'
          window.fake={id:'first',expired:false,denied:true,files:new Map(),n:0}
          window.google={accounts:{oauth2:{initTokenClient:options=>({
            requestAccessToken:()=>options.callback({scope:fake.denied?'email':options.scope,access_token:'test-only-token'})
          })}}}
          const original=window.fetch
          window.fetch=async(url,options={})=>{
            if(!url.startsWith('https://www.googleapis.com/'))return original(url,options)
            if(options.headers.Authorization!=='Bearer test-only-token')throw Error('Missing token')
            if(url.endsWith('/userinfo'))return Response.json({email_verified:true,email:fake.id+'@example.invalid',sub:fake.id})
            if(fake.expired)return new Response(null,{status:401})
            const path=new URL(url),id=path.pathname.split('/').pop()
            const row=fake.files.get(id)
            if(options.method==='POST'){
              const parts=options.body.split('\\r\\n'),metadata=JSON.parse(parts[3])
              if(metadata.parents[0]!=='appDataFolder')throw Error('Expected private folder')
              const file={id:String(++fake.n),version:'1',name:metadata.name,content:parts[7]}
              fake.files.set(file.id,file)
              return Response.json(file)
            }
            if(options.method==='PATCH'){
              row.content=options.body;row.version=String(+row.version+1)
              return Response.json(row)
            }
            if(options.method==='DELETE'){
              fake.files.delete(id)
              return new Response(null,{status:204})
            }
            if(path.searchParams.get('spaces')==='appDataFolder')return Response.json({files:[...fake.files.values()]})
            if(path.searchParams.has('alt'))return new Response(row.content)
            return Response.json({version:row.version})
          }
        }""")
        self.account()
        self.click('Continue with Google')
        expect(p.locator('dialog')).to_contain_text('Allow access')
        self.click('Back to account')
        p.evaluate('fake.denied=false')
        self.click('Continue with Google')
        expect(p.locator('#account')).to_have_text('first@example.invalid')
        self.sample()
        self.click('Keep defaults')
        self.click('Start test')
        p.locator('.option').first.click()
        self.click('Save & exit')
        expect(p.locator('#syncBar')).to_contain_text('Synced')
        self.logout()
        self.assertNotIn('test-only-token',p.evaluate('JSON.stringify(localStorage)'))
        self.account()
        self.click('Continue with Google')
        p.click('#tests')
        self.click('Resume')
        expect(p.locator('.chosen.option')).to_have_count(1)
        p.evaluate('fake.expired=true')
        self.submit()
        expect(p.locator('#syncBar')).to_contain_text('Session expired')
        p.evaluate("fake.expired=false;fake.id='second'")
        self.account()
        self.click('Reconnect to Google')
        expect(p.locator('dialog')).to_contain_text('same Google account')
        self.click('Back to account')
        p.evaluate("fake.id='first'")
        self.click('Reconnect to Google')
        expect(p.locator('#syncBar')).to_contain_text('Synced')
        p.click('#tests')
        self.click('Delete test')
        self.click('Delete')
        expect(p.locator('#syncBar')).to_contain_text('Synced')
        self.assertEqual(p.evaluate('fake.files.size'),0)


if __name__=='__main__':
    unittest.main(verbosity=2)
