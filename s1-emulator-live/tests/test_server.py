"""Offline HTTP/browser contract tests. FakeSession never starts QEMU."""
from __future__ import annotations

import http.client
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import HTML, MAX_BODY_BYTES, create_server


class FakeSession:
    def __init__(self):
        self.state = 'running'
        self.error = None
        self.frame = {}
        self.calls = []
        self.key_entered = threading.Event()
        self.key_finish = threading.Event()
        self.block_key = False

    def status(self):
        return {'state': self.state, 'error': self.error, 'frame': self.frame,
                'case': 'live-001', 'frame_count': 1, 'frame_age_ms': 20}

    def key(self, key, *, hold_ms=160):
        self.calls.append(('key', key))
        self.hold_ms = hold_ms
        if self.block_key:
            self.key_entered.set()
            if not self.key_finish.wait(3):
                raise RuntimeError('fake key timeout')
        return {'ok': True, 'key': key}

    def release_inputs(self):
        self.calls.append(('release',))
        return {'released': True}

    def set_switch(self, switch_id, on):
        self.calls.append(('switch', switch_id, on))
        return {'switch': switch_id, 'on': on}

    def set_dial(self, dial_id, position):
        self.calls.append(('dial', dial_id, position))
        return {'dial': dial_id, 'position': position}

    def auto_setup(self):
        self.calls.append(('auto_setup',))
        return {'started': True}

    def __getattr__(self, name):
        if name not in ('start', 'pause', 'resume', 'stop', 'screenshot'):
            raise AttributeError(name)
        def action():
            self.calls.append((name,))
            return {'ok': True, 'screenshot': 'fake.png'}
        return action


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server('127.0.0.1', 0, FakeSession())
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.authority = f'127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(3)

    def setUp(self):
        self.session = FakeSession()
        self.server.session = self.session
        self.server.screenshot = None
        self.server.uart_point = None
        self.server.uart_time = None

    def request(self, method='GET', path='/api/status', body=None, headers=None):
        payload = json.dumps(body or {}) if body is None or isinstance(body, dict) else body
        fields = {'Host': self.authority}
        if method == 'POST':
            fields.update({'Origin': 'http://' + self.authority, 'Content-Type': 'application/json'})
        fields.update(headers or {})
        fields = {k: v for k, v in fields.items() if v is not None}
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=4)
        try:
            connection.request(method, path, payload if method == 'POST' else None, fields)
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_page_status_and_security_headers(self):
        status, headers, body = self.request(path='/')
        self.assertEqual(status, 200)
        text = body.decode()
        self.assertIn('LUMIX S1', text)
        self.assertIn('GPU080 真实帧发布表面', text)
        self.assertEqual(headers['X-Frame-Options'], 'DENY')
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertNotIn('Access-Control-Allow-Origin', headers)
        self.assertEqual(json.loads(self.request()[2])['case'], 'live-001')

    def test_host_rebinding_and_wrong_ports_rejected(self):
        for host in ('evil.example', f'evil.example:{self.server.server_port}',
                     '127.0.0.1:1', self.authority + '.evil.example', 'localhost'):
            with self.subTest(host=host):
                self.assertEqual(self.request(headers={'Host': host})[0], 403)
        self.assertEqual(self.session.calls, [])

    def test_loopback_alias_origin_must_match_host(self):
        host = f'localhost:{self.server.server_port}'
        self.assertEqual(self.request(headers={'Host': host})[0], 200)
        self.assertEqual(self.request('POST', '/api/release', headers={'Host': host})[0], 403)
        self.assertEqual(self.request('POST', '/api/release', headers={
            'Host': host, 'Origin': 'http://' + host})[0], 200)

    def test_cross_origin_mutations_never_reach_session(self):
        for origin in ('null', 'https://' + self.authority, 'http://evil.example', None,
                       'http://' + self.authority + '.evil.example'):
            with self.subTest(origin=origin):
                self.assertEqual(self.request('POST', '/api/start', headers={'Origin': origin})[0], 403)
        self.assertEqual(self.session.calls, [])

    def test_cross_site_get_and_post_rejected(self):
        for method in ('GET', 'POST'):
            for site in ('cross-site', 'same-site'):
                self.assertEqual(self.request(method, headers={'Sec-Fetch-Site': site})[0], 403)
        self.assertEqual(self.request(headers={'Origin': 'http://evil.example'})[0], 403)
        self.assertEqual(self.session.calls, [])

    def test_allowed_keys_use_session_key(self):
        all_keys = ('enter', 'up', 'down', 'left', 'right', 'shutter_half', 'shutter_full',
                    'rec', 'wb', 'iso', 'ev', 'q_menu', 'disp', 'back', 'delete', 'play', 'lvf',
                    'af_on', 'fn1', 'fn2', 'fn3', 'fn4')
        for key in all_keys:
            self.assertEqual(self.request('POST', '/api/key', {'key': key})[0], 200)
        self.assertEqual(self.session.calls, [('key', k) for k in all_keys])

    def test_switches_dials_and_auto_setup_endpoints(self):
        self.assertEqual(self.request('POST', '/api/switch', {'switch': 'lock', 'on': True})[0], 200)
        self.assertEqual(self.request('POST', '/api/switch', {'switch': 'lens_release', 'on': False})[0], 200)
        self.assertEqual(self.request('POST', '/api/switch', {'switch': 'bad', 'on': True})[0], 400)
        self.assertEqual(self.request('POST', '/api/switch', {'switch': 'lock', 'on': 1})[0], 400)
        self.assertEqual(self.request('POST', '/api/dial', {'dial': 'mode', 'position': 'm'})[0], 200)
        self.assertEqual(self.request('POST', '/api/dial', {'dial': 'drive', 'position': 'burst'})[0], 200)
        self.assertEqual(self.request('POST', '/api/dial', {'dial': 'mode'})[0], 400)
        self.assertEqual(self.request('POST', '/api/auto-setup')[0], 200)
        self.assertEqual(self.request('POST', '/api/auto-setup', {'extra': 1})[0], 400)
        self.assertEqual(self.session.calls, [
            ('switch', 'lock', True), ('switch', 'lens_release', False),
            ('dial', 'mode', 'm'), ('dial', 'drive', 'burst'), ('auto_setup',),
        ])

    def test_invalid_keys_and_shapes_rejected(self):
        for body in ({}, {'key': 'escape'}, {'key': []}, {'key': 'enter', 'down': True}, '[]', 'null', '{'):
            self.assertEqual(self.request('POST', '/api/key', body)[0], 400)
        self.assertEqual(self.session.calls, [])

    def test_explicit_bounded_pulse_duration(self):
        self.assertEqual(self.request('POST', '/api/key', {'key': 'enter', 'hold_ms': 3000})[0], 200)
        self.assertEqual(self.session.hold_ms, 3000)
        self.session.calls.clear()
        for value in (True, None, 159, 5001, 1000.5, '3000'):
            with self.subTest(value=value):
                self.assertEqual(self.request('POST', '/api/key', {'key': 'enter', 'hold_ms': value})[0], 400)
        self.assertEqual(self.session.calls, [])

    def test_input_rejected_outside_running_or_on_error(self):
        for state in ('idle', 'starting', 'paused', 'stopping', 'stopped', 'error'):
            self.session.state = state
            self.assertEqual(self.request('POST', '/api/key', {'key': 'up'})[0], 409)
        self.session.state, self.session.error = 'running', 'GPU fault'
        self.assertEqual(self.request('POST', '/api/key', {'key': 'up'})[0], 409)
        self.assertEqual(self.session.calls, [])

    def test_release_allowed_even_when_paused_or_error(self):
        for state in ('idle', 'paused', 'error', 'stopped'):
            self.session.state = state
            self.assertEqual(self.request('POST', '/api/release')[0], 200)
        self.assertEqual(self.session.calls, [('release',)] * 4)

    def test_actions_and_no_get_mutation(self):
        for name in ('start', 'pause', 'resume', 'stop', 'screenshot'):
            self.assertEqual(self.request(path='/api/' + name)[0], 404)
            self.assertEqual(self.request('POST', '/api/' + name)[0], 200)
        self.assertEqual(self.session.calls, [(name,) for name in ('start', 'pause', 'resume', 'stop', 'screenshot')])

    def test_restart_stops_then_starts_and_rejects_busy(self):
        self.session.state = 'idle'
        self.assertEqual(self.request('POST', '/api/restart')[0], 409)
        self.assertEqual(self.session.calls, [])
        self.session.state = 'paused'
        with self.server.action_lock:
            self.assertEqual(self.request('POST', '/api/restart')[0], 409)
            self.assertEqual(self.request('POST', '/api/release')[0], 200)
        self.assertEqual(self.request('POST', '/api/restart')[0], 200)
        self.assertEqual(self.session.calls, [('release',), ('stop',), ('start',)])

    def test_status_log_summaries_are_bounded_and_uart_is_count_only(self):
        self.session.record_lock = threading.Lock()
        self.session.case = 'live-001'
        self.session.receipts = [
            {'kind': 'started', 'at': 1},
            {'kind': 'pause', 'at': 2},
            {'kind': 'fault', 'at': 3, 'error': 'test fault'},
        ] + [{'kind': 'frame', 'at': 4, 'seq': i, 'batch': i} for i in range(45)]
        self.session.peer = SimpleNamespace(records=[{'raw': 'must-not-leak'}] * 3)
        result = self.request()
        logs = json.loads(result[2])['web']['logs']
        self.assertEqual(len(logs['gpu']), 40)
        self.assertIn('seq=44', logs['gpu'][-1]['text'])
        self.assertIn('已记录 3 条', logs['uart'][0]['text'])
        self.assertNotIn(b'must-not-leak', result[2])
        self.assertIn('test fault', logs['exceptions'][0]['text'])
        self.assertEqual(len(logs['boot']), 1)
        self.assertEqual(len(logs['ipc']), 1)
        self.session.peer = None
        self.assertEqual(json.loads(self.request()[2])['web']['logs']['uart'], logs['uart'])

    def test_screenshot_download_is_only_the_server_generated_file(self):
        self.assertEqual(self.request(path='/api/screenshot')[0], 404)
        with tempfile.TemporaryDirectory() as directory:
            self.session.output = Path(directory)
            image = self.session.output / 'screenshot-123.png'
            image.write_bytes(b'fake-image')
            self.session.screenshot = lambda: {'screenshot': str(image)}
            self.assertEqual(self.request('POST', '/api/screenshot')[0], 200)
            status, headers, body = self.request(path='/api/screenshot')
            self.assertEqual((status, body), (200, image.read_bytes()))
            self.assertEqual(headers['Content-Disposition'], 'attachment; filename="screenshot-123.png"')
            self.assertEqual(self.request('POST', '/api/screenshot', {'path': str(image)})[0], 400)

    def test_body_limits_and_content_type(self):
        self.assertEqual(self.request('POST', '/api/start', 'x' * (MAX_BODY_BYTES + 1))[0], 400)
        self.assertEqual(self.request('POST', '/api/start', headers={'Content-Type': 'text/plain'})[0], 400)
        self.assertEqual(self.request('POST', '/api/start', {'unexpected': 1})[0], 400)
        self.assertEqual(self.request('POST', '/api/start', headers={'Content-Length': '-1'})[0], 400)
        self.assertEqual(self.request('POST', '/api/start', headers={'Transfer-Encoding': 'chunked'})[0], 400)
        self.assertEqual(self.session.calls, [])

    def test_frame_comes_from_session_and_missing_is_404(self):
        self.assertEqual(self.request(path='/api/frame')[0], 404)
        with tempfile.TemporaryDirectory() as directory:
            png = Path(directory) / 'frame.png'
            png.write_bytes(b'\x89PNG\r\n\x1a\nverified-test-frame')
            self.session.frame = {'png': str(png)}
            self.assertEqual(self.request(path='/api/frame?case=live-002')[0], 404)
            status, headers, raw = self.request(path='/api/frame?case=live-001&n=1')
            self.assertEqual((status, headers['Content-Type'], raw), (200, 'image/png', png.read_bytes()))

    def test_concurrent_key_does_not_queue(self):
        self.session.block_key = True
        result = []
        worker = threading.Thread(target=lambda: result.append(self.request('POST', '/api/key', {'key': 'enter'})[0]))
        worker.start()
        try:
            self.assertTrue(self.session.key_entered.wait(2))
            self.assertEqual(self.request('POST', '/api/key', {'key': 'right'})[0], 409)
            self.assertEqual(self.request('POST', '/api/release')[0], 200)
        finally:
            self.session.key_finish.set()
            worker.join(3)
        self.assertEqual(result, [200])
        self.assertEqual(self.session.calls, [('key', 'enter'), ('release',)])

    def test_non_loopback_bind_rejected(self):
        for host in ('0.0.0.0', '::', '192.168.1.2', 'evil.example', '127.0.0.2'):
            with self.subTest(host=host), self.assertRaises(ValueError):
                create_server(host, 0, None)

    @unittest.skipUnless(shutil.which('node'), 'Node required for browser script contract test')
    def test_browser_poll_input_and_release_contract(self):
        script = HTML.split('<script>', 1)[1].split('</script>', 1)[0]
        harness = r'''
const vm=require('node:vm'), assert=require('node:assert/strict');
const calls=[], timers=new Map(), events={}, elements=new Map();let timerId=0;
let status={state:'running',case:'live-001',frame_count:1,frame_age_ms:25,frame:{png:'frame.png',batch:10},backend:'gpu080'};
function makeEl(extra={}){
  const attrs=new Map(), classes=new Set();
  return Object.assign({
    textContent:'', innerHTML:'', value:'650', disabled:false, hidden:false, naturalWidth:1600, naturalHeight:1200,
    addEventListener(){}, removeAttribute(k){attrs.delete(k);},
    setAttribute(k,v){attrs.set(k,String(v));}, getAttribute(k){return attrs.get(k)??null;},
    classList:{add(c){classes.add(c);}, remove(c){classes.delete(c);}, toggle(c,on){on?classes.add(c):classes.delete(c);}},
  }, extra);
}
function element(id){const k=id.replace(/^#/,''); if(!elements.has(k))elements.set(k,makeEl()); return elements.get(k);}
const pads=['up','down','left','right','enter','shutter_half'].map(key=>makeEl({dataset:{key}}));
const buttons=['start','pause','restart','stop','screenshot','auto-setup'].map(action=>makeEl({dataset:{action}}));
const switches=['lock','lens_release'].map(sw=>makeEl({dataset:{switch:sw}}));
const dials=[{dial:'mode',pos:'p'},{dial:'drive',pos:'single'}].map(d=>makeEl({dataset:d}));
const logs=['boot','gpu','input','uart','exceptions'].map(l=>makeEl({dataset:{log:l}}));
const document={hidden:false, getElementById:element, querySelector:s=>{
  const m=s.match(/\[data-key="([^"]+)"\]/); return m ? pads.find(p=>p.dataset.key===m[1])||null : element(s);
}, querySelectorAll:s=>{
  if(s==='[data-key]') return pads;
  if(s==='[data-action]') return buttons;
  if(s==='[data-switch]') return switches;
  if(s==='[data-dial]') return dials;
  if(s==='[data-switch],[data-dial]') return [...switches,...dials];
  if(s==='[data-log]') return logs;
  return [];
}, addEventListener:(name,fn)=>events[name]=fn};
const ctx=vm.createContext({document,window:{addEventListener:(name,fn)=>events[name]=fn},
 navigator:{sendBeacon:(url)=>{calls.push(url);return true;}},Blob:class{},encodeURIComponent,
 setTimeout:(fn)=>{const id=++timerId;timers.set(id,fn);return id;},clearTimeout:id=>timers.delete(id),
 fetch:async(url)=>{calls.push(url);return {ok:true,json:async()=>url==='/api/status'?status:{ok:true}};}});
vm.runInContext(process.argv[1],ctx);
const settle=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 await settle();assert.equal(timers.size,1);
 await vm.runInContext("runAction('pause')",ctx);await vm.runInContext("runAction('resume')",ctx);
 assert.equal(timers.size,1,'actions must not spawn polling chains');
 events.pageshow();assert.equal(timers.size,1);
 const event={key:'Enter',code:'Enter',repeat:false,preventDefault(){}};
 events.keydown(event);events.keydown(event);await settle();
 assert.equal(calls.filter(x=>x==='/api/key').length,1,'duplicate physical keydown');
 events.keyup(event);events.keydown({...event,repeat:true});await settle();
 assert.equal(calls.filter(x=>x==='/api/key').length,1,'repeat suppression');
 events.keydown({...event,key:'ArrowUp',code:'ArrowUp'});await settle();
 assert.equal(calls.filter(x=>x==='/api/key').length,2);
 events.blur();assert.ok(pads.every(b=>b.disabled));
 events.keydown({...event,key:'ArrowRight',code:'ArrowRight'});await settle();
 assert.equal(calls.filter(x=>x==='/api/key').length,2,'blurred page cannot send keys');
 events.focus();document.hidden=true;events.visibilitychange();events.pagehide();
 assert.equal(calls.filter(x=>x==='/api/release').length,3);assert.equal(timers.size,0);
 document.hidden=false;status={...status,state:'paused'};events.pageshow();await settle();
 assert.equal(timers.size,1);assert.ok(pads.every(b=>b.disabled));
 events.keydown(event);await settle();assert.equal(calls.filter(x=>x==='/api/key').length,2);
 assert.match(element('lcd-status').textContent,/保留帧/);
 status={...status,state:'running',error:'GPU fault'};
 const [id,fn]=timers.entries().next().value;timers.delete(id);fn();await settle();
 assert.ok(pads.every(b=>b.disabled));assert.match(element('lcd-status').textContent,/故障.*旧帧/);
 assert.equal(timers.size,1);console.log('browser contracts passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
'''
        result = subprocess.run(['node', '-e', harness, script], text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
