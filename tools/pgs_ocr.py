import struct, sys, subprocess, json, os
from PIL import Image
def rle(data, w, h):
    px = bytearray(w*h); i = 0; x = y = 0
    while i < len(data) and y < h:
        b = data[i]; i += 1
        if b:
            px[y*w+x] = b; x += 1; continue
        b2 = data[i]; i += 1
        if b2 == 0: x = 0; y += 1; continue
        flag = b2 >> 6
        n = b2 & 0x3f
        if flag in (1, 3): n = (n << 8) | data[i]; i += 1
        col = 0
        if flag in (2, 3): col = data[i]; i += 1
        for _ in range(n):
            if x < w: px[y*w+x] = col
            x += 1
    return px
def parse(path):
    d = open(path, 'rb').read(); p = 0
    pal = {}; objs = {}; events = []; cur = None
    while p + 13 <= len(d):
        assert d[p:p+2] == b'PG', p
        pts = struct.unpack('>I', d[p+2:p+6])[0] / 90000
        st = d[p+10]; sl = struct.unpack('>H', d[p+11:p+13])[0]
        seg = d[p+13:p+13+sl]; p += 13 + sl
        if st == 0x16:  # PCS
            n = seg[10]
            comps = []
            for k in range(n):
                o = 11 + k*8
                oid = struct.unpack('>H', seg[o:o+2])[0]
                cx, cy = struct.unpack('>HH', seg[o+4:o+8])
                comps.append((oid, cx, cy))
            cur = {'t': pts, 'comps': comps}
        elif st == 0x14:
            for o in range(2, len(seg), 5):
                e, Y, Cr, Cb, A = seg[o:o+5]
                pal[e] = (Y, A)
        elif st == 0x15:
            oid = struct.unpack('>H', seg[0:2])[0]
            flag = seg[3]
            if flag & 0x80:
                w, h = struct.unpack('>HH', seg[7:11])
                objs[oid] = [w, h, bytearray(seg[11:])]
            else:
                objs[oid][2] += seg[4:]
        elif st == 0x80 and cur is not None:
            imgs = []
            for oid, cx, cy in cur['comps']:
                if oid in objs:
                    w, h, data = objs[oid]
                    px = rle(bytes(data), w, h)
                    im = Image.new('L', (w, h), 255)
                    lum = bytes(255 - (pal.get(v, (0, 0))[0] if pal.get(v, (0, 0))[1] > 128 else 0) for v in px)
                    im = Image.frombytes('L', (w, h), lum)
                    imgs.append((cy, im))
            events.append({'t': cur['t'], 'imgs': imgs}); cur = None
    return events
ev = parse(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
subs = []
for k, e in enumerate(ev):
    if not e['imgs']:
        if subs and subs[-1].get('end') is None: subs[-1]['end'] = e['t']
        continue
    if subs and subs[-1].get('end') is None: subs[-1]['end'] = e['t']
    e['imgs'].sort(key=lambda a: a[0])
    W = max(i.width for _, i in e['imgs']); H = sum(i.height for _, i in e['imgs'])
    canvas = Image.new('L', (W + 40, H + 40), 255); y = 20
    for _, i in e['imgs']: canvas.paste(i, (20, y)); y += i.height
    fn = os.path.join(out, f'{len(subs):04d}.png'); canvas.save(fn)
    subs.append({'i': len(subs), 'start': round(e['t'], 3), 'end': None, 'png': fn})
for s in subs:
    r = subprocess.run(['tesseract', s['png'], '-', '--psm', '6'], capture_output=True, text=True)
    s['text'] = ' '.join(r.stdout.split())
json.dump(subs, open(os.path.join(out, 'subs.json'), 'w'), indent=0)
print(len(subs))
