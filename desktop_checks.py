"""Exercise the packaged Windows window with disposable WebView2 and Chrome data."""
import os
import subprocess
import tempfile
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def launch(pw,folder):
    env=dict(os.environ,WEBVIEW2_USER_DATA_FOLDER=str(folder),
             WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS='--remote-debugging-port=0')
    if folder.exists():
        for path in folder.rglob('DevToolsActivePort'):path.unlink()
    proc=subprocess.Popen(['dist/PaperPrep.exe'],env=env)
    try:
        deadline=time.monotonic()+30
        while not (port:=next(folder.rglob('DevToolsActivePort'),None)):
            if proc.poll() is not None or time.monotonic()>deadline:
                print(proc.poll(),list(folder.glob('*')))
                raise RuntimeError('Desktop WebView2 did not start')
            time.sleep(.15)
        browser=pw.chromium.connect_over_cdp('http://127.0.0.1:'+port.read_text().splitlines()[0])
        p=browser.contexts[0].pages[0]
        p.wait_for_selector('#progress.active',timeout=10000)
        assert p.evaluate('!!window.desktopSession')
        return proc,p
    except Exception:
        stop(proc)
        raise


def stop(proc):
    if proc.poll() is None:
        subprocess.run(['taskkill','/T','/F','/PID',str(proc.pid)],capture_output=True)


def close(proc):
    subprocess.run(['powershell','-NoProfile','-Command',
        f"Get-CimInstance Win32_Process -Filter 'Name=\"PaperPrepWindow.exe\"' | Where-Object {{(Get-Process -Id $_.ParentProcessId).Id -in (Get-CimInstance Win32_Process -Filter 'ParentProcessId={proc.pid}').ProcessId}} | ForEach-Object {{(Get-Process -Id $_.ProcessId).CloseMainWindow()}}"],check=True)
    proc.wait(timeout=12)


def login(page,create=False):
    page.click('#account')
    page.get_by_text('Create free account' if create else 'Sign in locally',exact=True).click()
    page.fill('[name=username]','Sample')
    page.fill('[name=password]','disposable-123')
    if create:page.fill('[name=confirm]','disposable-123')
    page.click('[form=localForm]')
    expect(page.locator('#account')).to_have_text('Sample')


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, sync_playwright() as pw:
    folder=Path(tmp)/'webview'
    proc,p=launch(pw,folder)
    try:
        assert p.evaluate('localStorage.length')==0
        chrome=pw.chromium.launch(channel='chrome')
        source=chrome.new_page()
        source.goto('http://127.0.0.1:5055/')
        login(source,True)
        p.click('#account')
        p.get_by_text('Import browser history & accounts').click()
        code=p.locator('#pair strong').last.inner_text()
        source.goto('http://127.0.0.1:5055/#copy')
        source.fill('[name=code]',code)
        source.click('[form=pairForm]')
        expect(p.locator('dialog')).to_contain_text('Import complete')
        chrome.close()
        p.click('dialog .primary')
        login(p)
        print('Imported encrypted local account and signed in')
        p.evaluate('demo()')
        p.get_by_text('Keep defaults',exact=True).click()
        p.get_by_text('Start test',exact=True).click()
        p.click('#fullscreen')
        expect(p.locator('#fullscreen')).to_have_text('Exit fullscreen')
        p.keyboard.press('Escape')
        expect(p.locator('#fullscreen')).to_have_text('Fullscreen')
        print('Fullscreen and Escape passed')
        p.locator('.option').first.click()
        close(proc)
        proc,p=launch(pw,folder)
        login(p)
        p.click('#tests')
        p.get_by_text('Resume',exact=True).click()
        expect(p.locator('.chosen.option')).to_have_count(1)
        print('Save, close, reopen and resume passed')
        close(proc)
    finally:
        stop(proc)
