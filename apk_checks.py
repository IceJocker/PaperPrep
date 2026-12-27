"""Offline mobile UI tests using the signed APK's assets in touch-enabled Chromium."""
import json
import mimetypes
import unittest
from urllib.parse import urlparse
from zipfile import ZipFile
from playwright.sync_api import expect, sync_playwright
import browser_checks
from package_checks import DIST


class AndroidAssets(unittest.TestCase):
    url='https://appassets.androidplatform.net/'
    shared=browser_checks.BrowserChecks
    click=shared.click
    account=shared.account
    enter=shared.enter
    logout=shared.logout
    sample=shared.sample
    submit=shared.submit
    tearDown=shared.tearDown
    test_login_backup_restore_and_isolation=shared.test_login_backup_restore_and_isolation
    test_guest_import_and_retake=shared.test_guest_import_and_retake
    test_timers_and_reclassification=shared.test_timers_and_reclassification
    test_upload_errors_editing_and_ungraded=shared.test_upload_errors_editing_and_ungraded
    test_two_tab_save_conflict=shared.test_two_tab_save_conflict

    @classmethod
    def setUpClass(cls):
        cls.apk=ZipFile(DIST/'PaperPrep.apk')
        cls.addClassCleanup(cls.apk.close)
        assert cls.apk.testzip() is None
        cls.pw=sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser=cls.pw.chromium.launch(channel='chrome')
        cls.addClassCleanup(cls.browser.close)

    def route(self,route):
        url=route.request.url
        if not url.startswith(self.url):
            self.errors.append('External request: '+url)
            return route.abort()
        name=urlparse(url).path.lstrip('/') or 'index.html'
        mime={'.js':'text/javascript','.mjs':'text/javascript','.wasm':'application/wasm',
              '.py':'text/plain'}.get('.'+name.split('.')[-1],mimetypes.guess_type(name)[0])
        try:
            route.fulfill(body=self.apk.read('assets/'+name),content_type=mime or 'application/octet-stream')
        except KeyError:
            self.errors.append('Missing asset: '+name)
            route.fulfill(status=404,body='')

    def setUp(self):
        self.errors=[]
        self.context=self.browser.new_context(viewport={'width':360,'height':800},has_touch=True,is_mobile=True)
        self.addCleanup(self.context.close)
        self.context.route('**/*',self.route)
        self.context.on('weberror',lambda err:self.errors.append(str(err.error)))
        self.p=self.context.new_page()
        self.p.set_default_timeout(8000)
        self.p.goto(self.url)
        expect(self.p.locator('#progress')).to_have_class('active')
        self.assertTrue(self.p.evaluate("typeof mobileRead==='function'"))

    def test_back_and_rotation(self):
        p=self.p
        def fits():
            self.assertLessEqual(p.evaluate('document.documentElement.scrollWidth'),p.evaluate('innerWidth')+1)
        fits()
        p.tap('#account')
        expect(p.locator('dialog')).to_contain_text('Android works offline')
        self.assertTrue(p.evaluate('androidBack()'))
        p.tap('#create')
        p.tap('.sample button')
        self.click('Keep defaults')
        self.click('Start test')
        p.locator('.option').first.tap()
        for width,height in [(360,800),(800,360),(320,640),(412,915)]:
            p.set_viewport_size({'width':width,'height':height})
            fits()
            expect(p.locator('.chosen.option')).to_have_count(1)
        self.assertTrue(p.evaluate('androidBack()'))
        self.click('Resume')
        expect(p.locator('.chosen.option')).to_have_count(1)
        self.click('Save & exit')
        self.assertTrue(p.evaluate('androidBack()'))
        self.assertFalse(p.evaluate('androidBack()'))

    def test_backup_bridge(self):
        p=self.p
        p.evaluate('window.PaperPrepFiles={save:value=>window.saved=value}')
        self.enter(create=True)
        expect(p.locator('#account')).to_have_text('Alex')
        self.account()
        self.click('Download encrypted backup')
        p.fill('[name=password]','mobile-backup')
        self.click('Download')
        p.wait_for_function('!!window.saved')
        saved=p.evaluate('window.saved')
        self.assertTrue(saved.startswith('{"format":"paperprep-1"'))
        self.assertNotIn('mobile-backup',saved)
        self.assertTrue(json.loads(saved)['data'])
        self.logout()
        self.account()
        self.click('Restore an encrypted backup')
        p.set_input_files('[name=backup]',{'name':'copy.paperprep','mimeType':'application/octet-stream','buffer':saved.encode()})
        p.fill('[name=username]','Copy')
        p.fill('[name=password]','incorrect')
        self.click('Restore')
        expect(p.locator('#localError')).to_contain_text('Check')
        p.fill('[name=password]','mobile-backup')
        self.click('Restore')
        expect(p.locator('#account')).to_have_text('Copy')

    def test_bad_upload_and_recovery(self):
        p=self.p
        for name in ['invalid.pdf','invalid.docx','invalid.doc']:
            p.click('#create')
            p.set_input_files('#file',{'name':name,'mimeType':'application/octet-stream','buffer':b'broken'})
            expect(p.locator('dialog')).to_contain_text('Import failed')
            self.click('Got it')
        self.sample()
        self.click('Keep defaults')
        self.click('Start test')
        expect(p.locator('.option')).to_have_count(4)


if __name__=='__main__':
    unittest.main(verbosity=2)
