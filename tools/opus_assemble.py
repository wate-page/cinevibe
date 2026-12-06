import json, glob, re, base64, struct, sys, os, subprocess
TR_GLOB = os.environ.get('CV_TR', '/root/.claude/projects/*/*/tool-results/')
OUT = sys.argv[1]
chunks = {}
for f in glob.glob(TR_GLOB + 'mcp-remote-devices-Claude_Browser__javascript_tool-*.txt'):
    try: data = json.load(open(f))
    except Exception: continue
    for item in data:
        t = item.get('text', '')
        t = t.lstrip('"')
        m = re.match(r'CVO\|([^|]+)\|(\d+)\|([A-Za-z0-9+/=]*)\|END\|', t)
        if m: chunks.setdefault(m.group(1), {})[int(m.group(2))] = m.group(3)
meta = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
def crc32_ogg(data):
    crc = 0
    for b in data:
        crc ^= b << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xffffffff if crc & 0x80000000 else (crc << 1) & 0xffffffff
    return crc
import zlib
# fast table
T = []
for i in range(256):
    c = i << 24
    for _ in range(8): c = ((c << 1) ^ 0x04C11DB7) & 0xffffffff if c & 0x80000000 else (c << 1) & 0xffffffff
    T.append(c)
def crc(data):
    c = 0
    for b in data: c = ((c << 8) & 0xffffffff) ^ T[((c >> 24) ^ b) & 0xff]
    return c
def page(packets, granule, serial, seq, htype):
    segs = []
    for p in packets:
        n = len(p)
        while n >= 255: segs.append(255); n -= 255
        segs.append(n)
    hdr = b'OggS' + bytes([0, htype]) + struct.pack('<qIII', granule, serial, seq, 0) + bytes([len(segs)]) + bytes(segs)
    body = b''.join(packets)
    c = crc(hdr + body)
    hdr = hdr[:22] + struct.pack('<I', c) + hdr[26:]
    return hdr + body
only = set(os.environ.get('CV_KEYS','').split(',')) - {''}
for k, parts in chunks.items():
    if only and k not in only: continue
    want = meta.get(k)
    n = max(parts) + 1
    if any(i not in parts for i in range(n)): print(k, 'missing chunks', sorted(parts)); continue
    raw = base64.b64decode(''.join(parts[i] for i in range(n)))
    pk = []; o = 0
    while o < len(raw):
        L = raw[o] | (raw[o+1] << 8); o += 2; pk.append(raw[o:o+L]); o += L
    if want and want.get('packets') and want['packets'] != len(pk): print(k, 'packet mismatch', len(pk), want); continue
    sr = 24000
    serial = 0x43560000 + (hash(k) & 0xffff)
    head = b'OpusHead' + bytes([1, 1]) + struct.pack('<HIhB', 312, sr, 0, 0)
    tags = b'OpusTags' + struct.pack('<I', 2) + b'cv' + struct.pack('<I', 0)
    out = [page([head], 0, serial, 0, 2), page([tags], 0, serial, 1, 0)]
    seq = 2; gran = 0
    for i in range(0, len(pk), 50):
        grp = pk[i:i+50]
        gran += 960 * len(grp)   # 20 ms frames @48k granule
        last = i + 50 >= len(pk)
        out.append(page(grp, gran, serial, seq, 4 if last else 0)); seq += 1
    ogg = os.path.join(OUT, k + '.ogg'); open(ogg, 'wb').write(b''.join(out))
    wav = os.path.join(OUT, k + '.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', ogg, '-ar', '24000', '-ac', '1', wav], check=True)
    d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', wav], capture_output=True, text=True).stdout.strip()
    print(k, 'packets', len(pk), 'dur', d)
