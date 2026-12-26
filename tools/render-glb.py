#!/usr/bin/env python3
"""Минимальный софтверный рендер GLB (z-buffer + Блинн-Фонг) — только stdlib.

    python3 tools/render-glb.py model.glb out.png --yaw 35 --pitch 12 --dist 3.2 --w 900 --h 1200
"""
import sys, json, struct, math, zlib

def load_glb(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'glTF', 'not a GLB'
    off, js, bin_ = 12, None, b''
    while off < len(b):
        ln, ty = struct.unpack('<II', b[off:off+8])
        data = b[off+8:off+8+ln]
        if ty == 0x4E4F534A: js = json.loads(data.decode('utf-8').rstrip())
        elif ty == 0x004E4942: bin_ = data
        off += 8 + ln
    return js, bin_

def accessor(js, bin_, idx):
    a = js['accessors'][idx]
    bv = js['bufferViews'][a['bufferView']]
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    n = a['count']
    ctype = a['componentType']; typ = a['type']
    ncomp = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[typ]
    fmt = {5126:'f', 5125:'I', 5123:'H', 5121:'B'}[ctype]
    size = struct.calcsize(fmt)
    stride = bv.get('byteStride') or ncomp*size
    out = []
    for i in range(n):
        o = start + i*stride
        vals = struct.unpack_from('<'+fmt*ncomp, bin_, o)
        out.append(vals if ncomp > 1 else vals[0])
    return out

def render(glb, png, yaw, pitch, dist, W, H, target=(0,0,0), zoom=1.0, bg=(18,20,28), ss=1, **kwargs):
    W0, H0 = W, H
    W, H = W*ss, H*ss
    js, bin_ = load_glb(glb)
    prims = []
    for p in js['meshes'][0]['primitives']:
        pos = accessor(js, bin_, p['attributes']['POSITION'])
        nrm = accessor(js, bin_, p['attributes']['NORMAL'])
        idx = accessor(js, bin_, p['indices'])
        m = js['materials'][p['material']]
        col = m['pbrMetallicRoughness'].get('baseColorFactor', [1,1,1,1])
        met = m['pbrMetallicRoughness'].get('metallicFactor', 0)
        rough = m['pbrMetallicRoughness'].get('roughnessFactor', 0.5)
        emi = m.get('emissiveFactor', [0,0,0])
        prims.append((pos, nrm, idx, col, met, rough, emi))
    # авто-подгонка кадра: центр и радиус по всем вершинам
    allp = [v for pr in prims for v in pr[0]]
    xs = [v[0] for v in allp]; ys = [v[1] for v in allp]; zs = [v[2] for v in allp]
    ctr = ((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, (min(zs)+max(zs))/2)
    rad = max(((v[0]-ctr[0])**2 + (v[1]-ctr[1])**2 + (v[2]-ctr[2])**2) ** 0.5 for v in allp)
    cy, cp = math.radians(yaw), math.radians(pitch)
    def transform(v):
        x, y, z = v[0]-ctr[0], v[1]-ctr[1], v[2]-ctr[2]
        # поворот вокруг Y
        x, z = x*math.cos(cy) + z*math.sin(cy), -x*math.sin(cy) + z*math.cos(cy)
        # поворот вокруг X
        y, z = y*math.cos(cp) - z*math.sin(cp), y*math.sin(cp) + z*math.cos(cp)
        return x, y, z
    # фон: вертикальный градиент
    img = [[None]*W for _ in range(H)]
    for yy in range(H):
        t = yy/max(1,H-1)
        c = (int(38 - 26*t), int(44 - 30*t), int(60 - 42*t))
        for xx in range(W):
            img[yy][xx] = c
    zb = [[-1e30]*W for _ in range(H)]
    scale = (min(W, H) * 0.5 * 0.92 / rad) * zoom
    D = max(1.05 * rad, rad * max(1.05, dist))   # положение камеры (в единицах модели)
    f = scale * D
    cx, cyc = W/2, H/2
    lights = [(0.35,-0.55,-0.75),( -0.6,0.35,-0.45)]
    lights = [tuple(c/math.sqrt(sum(q*q for q in l)) for c in l) for l in lights]
    ids = bool(kwargs.get('ids'))
    for pi, (pos, nrm, idx, col, met, rough, emi) in enumerate(prims):
        if ids:
            col = [((pi*53) % 7)/7.0, ((pi*97) % 11)/11.0, ((pi*31) % 13)/13.0, 1.0]
            met = 0.0; rough = 1.0; emi = [0,0,0]
        tp = [transform(p) for p in pos]
        tn = [transform(n) for n in nrm]
        for t in range(0, len(idx), 3):
            i0, i1, i2 = idx[t], idx[t+1], idx[t+2]
            a, b, c = tp[i0], tp[i1], tp[i2]
            def proj(v):
                w = D - v[2]
                if w < 1e-6: w = 1e-6
                k = f / w
                # третья компонента: 1/w (перспективно-корректная, линейна в экранных координатах)
                return (cx + k*v[0], cyc - k*v[1], 1.0/w)
            pa = proj(a); pb = proj(b); pc = proj(c)
            minx = max(0, int(min(pa[0], pb[0], pc[0]))); maxx = min(W-1, int(max(pa[0], pb[0], pc[0]))+1)
            miny = max(0, int(min(pa[1], pb[1], pc[1]))); maxy = min(H-1, int(max(pa[1], pb[1], pc[1]))+1)
            if minx > maxx or miny > maxy: continue
            den = (pb[1]-pc[1])*(pa[0]-pc[0]) + (pc[0]-pb[0])*(pa[1]-pc[1])
            if abs(den) < 1e-12: continue
            # усреднённая нормаль для плоской заливки
            n0 = tn[i0]; n1 = tn[i1]; n2 = tn[i2]
            nx = (n0[0]+n1[0]+n2[0])/3; ny = (n0[1]+n1[1]+n2[1])/3; nz = (n0[2]+n1[2]+n2[2])/3
            nl = math.sqrt(nx*nx+ny*ny+nz*nz) or 1.0
            nx, ny, nz = nx/nl, ny/nl, nz/nl
            # освещение
            d = 0.0
            for l in lights:
                d += max(0.0, -(nx*l[0]+ny*l[1]+nz*l[2]))
            d = min(1.0, d*0.80 + 0.14)
            spec = 0.0
            for l in lights:
                hx, hy, hz = l[0], l[1], l[2]-1.0
                hl = math.sqrt(hx*hx+hy*hy+hz*hz) or 1.0
                s = max(0.0, -(nx*hx+ny*hy+nz*hz)/hl)
                spec += (s ** (8 + 90*(1-rough)))
            spec = min(1.0, spec*(0.10 + 0.55*met))
            r = min(1.0, col[0]*d + spec*0.9 + emi[0])
            g = min(1.0, col[1]*d + spec*0.9 + emi[1])
            bl = min(1.0, col[2]*d + spec*0.95 + emi[2])
            # насыщенность + контраст (мягкий базовый тонмаппинг)
            gray = 0.299*r + 0.587*g + 0.114*bl
            r = min(1.0, max(0.0, gray + (r-gray)*1.30))
            g = min(1.0, max(0.0, gray + (g-gray)*1.30))
            bl = min(1.0, max(0.0, gray + (bl-gray)*1.30))
            def tm(c):
                c = c ** 0.4545
                c = 0.5 + (c - 0.5) * 1.06
                return int(255 * min(1.0, max(0.0, c)))
            shade = (tm(r), tm(g), tm(bl))
            for py in range(miny, maxy+1):
                yy = py + 0.5
                for px in range(minx, maxx+1):
                    xx = px + 0.5
                    w1 = ((pb[1]-pc[1])*(xx-pc[0]) + (pc[0]-pb[0])*(yy-pc[1]))/den
                    w2 = ((pc[1]-pa[1])*(xx-pc[0]) + (pa[0]-pc[0])*(yy-pc[1]))/den
                    w3 = 1 - w1 - w2
                    if w1 < -0.002 or w2 < -0.002 or w3 < -0.002: continue
                    z = w1*pa[2] + w2*pb[2] + w3*pc[2]
                    if z > zb[py][px]:
                        zb[py][px] = z; img[py][px] = shade
    if ss > 1:
        small = []
        for yy in range(0, H, ss):
            row = []
            for xx in range(0, W, ss):
                acc = [0,0,0]
                for dy in range(ss):
                    for dx in range(ss):
                        c = img[yy+dy][xx+dx]
                        acc[0]+=c[0]; acc[1]+=c[1]; acc[2]+=c[2]
                n = ss*ss
                row.append((acc[0]//n, acc[1]//n, acc[2]//n))
            small.append(row)
        img = small
        W, H = W0, H0
    raw = bytearray()
    for row in img:
        raw.append(0)
        for c in row: raw.extend(bytes(c))
    def chunk(t,d):
        c = t+d
        return struct.pack('>I', len(d)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)
    png_bytes = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) \
        + chunk(b'IDAT', zlib.compress(bytes(raw), 6)) + chunk(b'IEND', b'')
    open(png, 'wb').write(png_bytes)
    print(f'{png}: {W}x{H}, треугольников {sum(len(p[2]) for p in prims)//3}, {len(png_bytes)} байт')

if __name__ == '__main__':
    args = sys.argv[1:]
    glb = args[0]; out = args[1]
    kw = {}
    for a in args[2:]:
        if a.startswith('--'):
            k, v = a[2:].split('=')
            kw[k] = float(v) if k in ('yaw','pitch','dist','zoom') else int(v)
    render(glb, out, kw.get('yaw',35), kw.get('pitch',12), kw.get('dist',3.0),
           kw.get('w',900), kw.get('h',1200), zoom=kw.get('zoom',1.0), ss=kw.get('ss',1),
           ids=kw.get('ids',0))
