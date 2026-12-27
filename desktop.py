"""Windows desktop entry point. WebView2 and the local reader share a lifetime."""
import ctypes
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from flask import request, abort
from werkzeug.serving import make_server
from app import app, ROOT


def transfer():
    # Keep a single short-lived copy in memory, accessible only to the app.
    key = secrets.token_urlsafe()
    state = {}
    lock = threading.Lock()

    @app.post('/transfer/<action>')
    def move(action):
        if request.origin != 'http://127.0.0.1:5055':
            abort(403)
        with lock:
            if action == 'send':
                if time.monotonic() >= state.get('until',0) or not state.get('code') or request.headers.get('X-Code') != state['code']:
                    abort(403)
                state['data'] = request.get_json()
                del state['code']
                return '',204
            if request.headers.get('X-Desktop') != key:
                abort(403)
            if action == 'start':
                state.clear()
                state.update(code=secrets.token_hex(5),until=time.monotonic()+180)
                return {'code':state['code']}
            if action == 'take' and time.monotonic()<state.get('until',0):
                return {'records':state.pop('data',None)}
            state.clear()
            return '',204
    return key


def run():
    if sys.stdout is None:
        sys.stdout=open(os.devnull,'w')
    if sys.stderr is None:
        sys.stderr=open(os.devnull,'w')
    test='--serve-only' in sys.argv
    port=15055 if test else 5055
    if not test:
        user=ctypes.windll.user32
        hwnd=user.FindWindowW(None,'PaperPrep')
        if hwnd:
            if user.IsIconic(hwnd):
                user.ShowWindow(hwnd,9)
            user.SetForegroundWindow(hwnd)
            return
        key=transfer()
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1',port))==0:
            if not test:
                user.MessageBoxW(None,'Close the earlier PaperPrep launcher or other service using port 5055 and try again.','PaperPrep',16)
            return
    server=make_server('127.0.0.1',port,app,threaded=True)
    if test:
        server.serve_forever()
        return
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=ROOT if getattr(sys,'frozen',False) else ROOT/'build'
    try:
        subprocess.run([base/'PaperPrepWindow.exe'],env=dict(os.environ,PP_SESSION=key))
    finally:
        server.shutdown()
        server.server_close()


if __name__=='__main__':
    run()
