"""Check TV state and locate the current Conjure CDP port (dynamic)."""
import asyncio
import json
import os
import socket
import sys
import time
from pathlib import Path

TV = os.environ.get('VIZIO_TV', '192.168.1.17')
PORT_FILE = str(Path(__file__).resolve().parent / '.debug-port')


async def probe(port, timeout=0.35):
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(TV, port), timeout=timeout)
    except Exception:
        return None
    try:
        writer.write(b'GET /json/version HTTP/1.1\r\nHost: %s:%d\r\nConnection: close\r\n\r\n'
                     % (TV.encode(), port))
        await writer.drain()
        data = await asyncio.wait_for(reader.read(4096), timeout=0.6)
    except Exception:
        return None
    finally:
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass
    if b'Protocol-Version' in data:
        return {'port': port, 'head': data[:400].decode('utf-8', 'replace')}
    return None


async def scan(start, end, concurrency=400):
    sem = asyncio.Semaphore(concurrency)
    found = []

    async def bounded(p):
        async with sem:
            r = await probe(p)
            if r:
                found.append(r)

    await asyncio.gather(*[asyncio.create_task(bounded(p)) for p in range(start, end + 1)])
    return found


def tcp_open(port, timeout=1.0):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((TV, port))
        return True
    except Exception:
        return False
    finally:
        s.close()


def main():
    for p in (22, 2222, 7345, 8008, 8009, 7000):
        print('port', p, 'OPEN' if tcp_open(p) else 'closed')
    if len(sys.argv) > 1 and sys.argv[1] == 'scan':
        t0 = time.time()
        found = asyncio.run(scan(30000, 65535))
        print('found', json.dumps([f['port'] for f in found]), '%.1fs' % (time.time() - t0))
        if found:
            open(PORT_FILE, 'w').write(str(found[0]['port']) + '\n')
            print(found[0]['head'])
    else:
        try:
            cached = int(open(PORT_FILE).read().strip())
            print('cached port', cached, 'alive:', probe_sync(cached))
        except Exception as e:
            print('no cached port:', e)


def probe_sync(port):
    try:
        s = socket.create_connection((TV, port), timeout=2)
        s.sendall(b'GET /json/version HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n')
        d = s.recv(2048)
        s.close()
        return b'Protocol-Version' in d
    except Exception:
        return False


if __name__ == '__main__':
    main()
