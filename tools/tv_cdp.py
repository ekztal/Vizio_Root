"""Minimal Chrome DevTools Protocol client for the TV."""
import base64
import hashlib
import json
import os
import socket
import struct
import time
import urllib.request
from pathlib import Path

TV = os.environ.get('VIZIO_TV', '192.168.1.17')
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class CDP:
    def __init__(self, url):
        assert url.startswith('ws://'), url
        hostport = url.split('://', 1)[1].split('/', 1)[0]
        host, port = hostport.split(':')
        port = int(port)
        path = '/' + url.split('://', 1)[1].split('/', 1)[1]
        self.sock = socket.create_connection((host, port), timeout=10)
        self.buf = b''
        key = base64.b64encode(os.urandom(16)).decode()
        req = ('GET %s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
               'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n' % (path, hostport, key))
        self.sock.sendall(req.encode())
        while b'\r\n\r\n' not in self.buf:
            self.buf += self.sock.recv(4096)
        head, self.buf = self.buf.split(b'\r\n\r\n', 1)
        if b' 101 ' not in head.split(b'\r\n')[0]:
            raise RuntimeError('ws handshake failed: %r' % head[:200])
        self.seq = 0
    def _exact(self, n):
        while len(self.buf) < n:
            c = self.sock.recv(max(4096, n - len(self.buf)))
            if not c:
                raise EOFError
            self.buf += c
        v, self.buf = self.buf[:n], self.buf[n:]
        return v
    def send(self, payload, opcode=1):
        if isinstance(payload, str):
            payload = payload.encode()
        mask = os.urandom(4)
        size = len(payload)
        h = bytes([0x80 | opcode, 0x80 | (size if size < 126 else 126 if size < 65536 else 127)])
        if size >= 126:
            h += struct.pack('!H' if size < 65536 else '!Q', size)
        self.sock.sendall(h + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))
    def recv(self):
        msg = b''
        while True:
            b1, b2 = self._exact(2)
            size = b2 & 127
            if size >= 126:
                size = struct.unpack('!H' if size == 126 else '!Q', self._exact(2 if size == 126 else 8))[0]
            mask = self._exact(4) if b2 & 128 else None
            data = self._exact(size)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            op = b1 & 15
            if op == 8:
                raise EOFError('closed')
            if op == 9:
                self.send(data, 10); continue
            if op == 10:
                continue
            msg += data
            if b1 & 128:
                return json.loads(msg)
    def call(self, method, params=None, timeout=60):
        self.seq += 1
        ident = self.seq
        self.send(json.dumps({'id': ident, 'method': method, 'params': params or {}}))
        end = time.time() + timeout
        while time.time() < end:
            self.sock.settimeout(max(0.5, end - time.time()))
            try:
                m = self.recv()
            except socket.timeout:
                continue
            if m.get('id') == ident:
                if 'error' in m:
                    raise RuntimeError('%s -> %s' % (method, json.dumps(m['error'])))
                return m.get('result', {})
        raise TimeoutError(method)
    def evaluate(self, expr, timeout_ms=60000, await_promise=True):
        r = self.call('Runtime.evaluate', {'expression': expr, 'awaitPromise': await_promise,
                                           'returnByValue': True, 'timeout': timeout_ms},
                      timeout=timeout_ms / 1000 + 20)
        if 'exceptionDetails' in r:
            raise RuntimeError('JS exception: ' + json.dumps(r['exceptionDetails'])[:800])
        return r.get('result', {}).get('value')
    def close(self):
        try:
            self.send(b'', 8)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


def get(path, port):
    with OPENER.open('http://%s:%d%s' % (TV, port, path), timeout=6) as r:
        return json.load(r)


def targets(port):
    return get('/json/list', port)


if __name__ == '__main__':
    port = int((Path(__file__).resolve().parent / '.debug-port').read_text().strip())
    print(json.dumps([{'title': t.get('title'), 'url': t.get('url'), 'type': t.get('type')}
                      for t in targets(port)], indent=1))
