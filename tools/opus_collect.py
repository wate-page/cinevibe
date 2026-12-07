#!/usr/bin/env python3
"""Collect 'CVN|key|nchunks|packets|i|b64|END|' pieces from javascript_tool result files and rebuild WAVs.
Usage: opus_collect.py TOOL_RESULTS_DIR OUTDIR [since_epoch_ms]"""
import json, glob, re, base64, struct, sys, os, subprocess
TR, OUT = sys.argv[1], sys.argv[2]; since = int(sys.argv[3]) if len(sys.argv) > 3 else 0
os.makedirs(OUT, exist_ok=True)
T = []
for i in range(256):
    c = i << 24
    for _ in range(8): c = ((c << 1) ^ 0x04C11DB7) & 0xffffffff if c & 0x80000000 else (c << 1) & 0xffffffff
    T.append(c)
def crc(d):
    c = 0
    for b in d: c = ((c << 8) & 0xffffffff) ^ T[((c >> 24) ^ b) & 0xff]
    return c
def page(pk, gran, serial, seq, ht):
    segs = []
    for p in pk:
        n = len(p)
        while n >= 255: segs.append(255); n -= 255
        segs.append(n)
    h = b'OggS' + bytes([0, ht]) + struct.pack('<qIII', gran, serial, seq, 0) + bytes([len(segs)]) + bytes(segs)
    body = b''.join(pk); c = crc(h + body)
    return h[:22] + struct.pack('<I', c) + h[26:] + body
pieces = {}; last = ''
for f in sorted(glob.glob(os.path.join(TR, 'mcp-remote-devices-Claude_Browser__javascript_tool-*.txt'))):
    m = re.search(r'-(\d{13})-', f)
    if m and int(m.group(1)) < since: continue
    try: txt = ''.join(x.get('text', '') for x in json.load(open(f)))
    except Exception: continue
    for k, n, pk, i, b in re.findall(r'CVN\|([^|]+)\|(\d+)\|(\d+)\|(\d+)\|([A-Za-z0-9+/=]*)\|END\|', txt):
        pieces.setdefault(k, {'n': int(n), 'packets': int(pk), 'parts': {}})['parts'][int(i)] = b
    m2 = re.findall(r'LEFT\|(\d+)\|BUSY\|(\w+)', txt)
    if m2: last = m2[-1]
done = []
for k, v in sorted(pieces.items()):
    if len(v['parts']) < v['n']: print(k, 'incomplete', sorted(v['parts']), '/', v['n']); continue
    wav = os.path.join(OUT, k + '.wav')
    raw = base64.b64decode(''.join(v['parts'][i] for i in range(v['n'])))
    pk = []; o = 0
    while o < len(raw):
        L = raw[o] | (raw[o + 1] << 8); o += 2; pk.append(raw[o:o + L]); o += L
    if len(pk) != v['packets']: print(k, 'packet mismatch', len(pk), v['packets']); continue
    if os.path.exists(wav): done.append(k); continue
    serial = 0x4356 + (abs(hash(k)) & 0xffff)
    head = b'OpusHead' + bytes([1, 1]) + struct.pack('<HIhB', 312, 24000, 0, 0)
    tags = b'OpusTags' + struct.pack('<I', 2) + b'cv' + struct.pack('<I', 0)
    out = [page([head], 0, serial, 0, 2), page([tags], 0, serial, 1, 0)]; seq = 2; gran = 0
    for i in range(0, len(pk), 50):
        g = pk[i:i + 50]; gran += 960 * len(g)
        out.append(page(g, gran, serial, seq, 4 if i + 50 >= len(pk) else 0)); seq += 1
    ogg = wav[:-4] + '.ogg'; open(ogg, 'wb').write(b''.join(out))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ogg, '-ar', '24000', '-ac', '1', wav], check=True)
    done.append(k)
print('done', len(done), sorted(done)); print('page status LEFT/BUSY:', last)
