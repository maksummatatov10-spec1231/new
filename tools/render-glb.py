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
    light = bool(kwargs.get('light'))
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
    allp = [v for pr in prims for v in pr[0]]
    xs = [v[0] for v in allp]; ys = [v[1] for v in allp]; zs = [v[2] for v in allp]
    ctr = ((min(xs)+max(xs))/2, (min(ys)+max(ys))/2, (min(zs)+max(zs))/2)
    rad = max(((v[0]-ctr[0])**2 + (v[1]-ctr[1])**2 + (v[2]-ctr[2])**2) ** 0.5 for v in allp)
    W0, H0 = W, H
    W, H = W*ss, H*ss
    cy, cp = math.radians(yaw), math.radians(pitch)
    sy, cyy, sp, cpp = math.sin(cy), math.cos(cy), math.sin(cp), math.cos(cp)
    def rot(v):
        x, y, z = v[0]-ctr[0], v[1]-ctr[1], v[2]-ctr[2]
        x, z = x*cyy + z*sy, -x*sy + z*cyy
        y, z = y*cpp - z*sp, y*sp + z*cpp
        return x, y, z
    scale = (min(W, H) * 0.5 * 0.92 / rad) * zoom
    D = rad * max(1.05, dist)
    f = scale * D
    cx, cyc = W/2, H/2
    # фон: радиальный градиент
    img = [[None]*W for _ in range(H)]
    for yy in range(H):
        dy = (yy - H*0.42) / (H*0.80)
        for xx in range(W):
            dx = (xx - W*0.5) / (W*0.80)
            t = min(1.0, (dx*dx + dy*dy)) ** 0.75
            if light:
                img[yy][xx] = (int(246 - 30*t), int(247 - 30*t), int(250 - 28*t))
            else:
                img[yy][xx] = (int(44 - 34*t), int(50 - 38*t), int(66 - 46*t))
    zb = [[0.0]*W for _ in range(H)]
    mid = [[-1]*W for _ in range(H)]
    lights = [(0.42,-0.62,-0.66), (-0.66,0.30,-0.68), (0.15,0.85,-0.20)]
    lights = [tuple(c/math.sqrt(sum(q*q for q in l)) for c in l) for l in lights]
    hvec = []
    for l in lights:
        hx, hy, hz = l[0], l[1], l[2]-1.0
        hl = math.sqrt(hx*hx+hy*hy+hz*hz) or 1.0
        hvec.append((hx/hl, hy/hl, hz/hl))
    eb = 1.75 if light else 1.0
    ids = bool(kwargs.get('ids'))
    for pi, (pos, nrm, idx, col, met, rough, emi) in enumerate(prims):
        if ids:
            col = [((pi*53) % 7)/7.0, ((pi*97) % 11)/11.0, ((pi*31) % 13)/13.0, 1.0]
            met = 0.0; rough = 1.0; emi = [0,0,0]
        tp = [rot(p) for p in pos]
        tn = [rot(n) for n in nrm]
        cr, cg, cb = col[0], col[1], col[2]
        er, eg, eb = emi[0], emi[1], emi[2]
        sexp = 6.0 + 130.0*(1.0-rough)
        sw = 0.02 + 0.92*met + 0.22*(1.0-met)*(1.0-rough)*(1.0-rough)
        amb = (0.34 if light else 0.10) + 0.10*(1.0-met)
        for t in range(0, len(idx), 3):
            i0, i1, i2 = idx[t], idx[t+1], idx[t+2]
            a, b, c = tp[i0], tp[i1], tp[i2]
            wa, wb, wc = D - a[2], D - b[2], D - c[2]
            if wa < 1e-6 or wb < 1e-6 or wc < 1e-6: continue
            ax, ay = cx + f*a[0]/wa, cyc - f*a[1]/wa
            bx, by = cx + f*b[0]/wb, cyc - f*b[1]/wb
            cxx, cy2 = cx + f*c[0]/wc, cyc - f*c[1]/wc
            minx = int(min(ax,bx,cxx)); maxx = int(max(ax,bx,cxx))+1
            miny = int(min(ay,by,cy2)); maxy = int(max(ay,by,cy2))+1
            if minx < 0: minx = 0
            if miny < 0: miny = 0
            if maxx > W-1: maxx = W-1
            if maxy > H-1: maxy = H-1
            if minx > maxx or miny > maxy: continue
            den = (by-cy2)*(ax-cxx) + (cxx-bx)*(ay-cy2)
            if abs(den) < 1e-12: continue
            iden = 1.0/den
            qa, qb, qc = 1.0/wa, 1.0/wb, 1.0/wc
            na, nb, nc = tn[i0], tn[i1], tn[i2]
            for py in range(miny, maxy+1):
                yy2 = py + 0.5
                zrow = zb[py]; irow = img[py]; mrow = mid[py]
                for px in range(minx, maxx+1):
                    xx2 = px + 0.5
                    l1 = ((by-cy2)*(xx2-cxx) + (cxx-bx)*(yy2-cy2))*iden
                    l2 = ((cy2-ay)*(xx2-cxx) + (ax-cxx)*(yy2-cy2))*iden
                    l3 = 1.0 - l1 - l2
                    if l1 < -0.003 or l2 < -0.003 or l3 < -0.003: continue
                    q = l1*qa + l2*qb + l3*qc
                    if q <= zrow[px]: continue
                    zrow[px] = q
                    mrow[px] = pi
                    nx = l1*na[0] + l2*nb[0] + l3*nc[0]
                    ny = l1*na[1] + l2*nb[1] + l3*nc[1]
                    nz = l1*na[2] + l2*nb[2] + l3*nc[2]
                    nl = math.sqrt(nx*nx+ny*ny+nz*nz) or 1.0
                    nx, ny, nz = nx/nl, ny/nl, nz/nl
                    # двустороннее освещение: нормаль всегда к камере
                    if nz < 0.0:
                        nx, ny, nz = -nx, -ny, -nz
                    d = amb
                    spec = 0.0
                    for li in range(3):
                        l = lights[li]
                        coss = -(nx*l[0]+ny*l[1]+nz*l[2])
                        if coss > 0.0:
                            d += coss*0.62
                            if sw > 0.07:
                                h = hvec[li]
                                sh = -(nx*h[0]+ny*h[1]+nz*h[2])
                                if sh > 0.0:
                                    spec += sh**sexp
                    if d > 1.0: d = 1.0
                    spec = spec*sw
                    # окружение: студийный градиент + софтбокс сверху-слева
                    rx = 2.0*nz*nx
                    ry = 2.0*nz*ny
                    rz = 2.0*nz*nz - 1.0
                    up = 0.5 + 0.5*ry
                    if up < 0.5:
                        t2 = up*2.0
                        envr = eb*(0.10 + 0.42*t2)
                        envg = eb*(0.10 + 0.40*t2)
                        envb = eb*(0.11 + 0.42*t2)
                    else:
                        t2 = (up-0.5)*2.0
                        envr = eb*(0.52 + 0.62*t2)
                        envg = eb*(0.50 + 0.72*t2)
                        envb = eb*(0.52 + 0.80*t2)
                    # софтбокс: направление (-0.35, 0.55, -0.76)
                    sb = rx*(-0.35) + ry*0.55 + rz*(-0.76)
                    if sb > 0.55:
                        k2 = (sb-0.55)/0.45
                        b2 = k2*k2*1.5
                        envr += b2
                        envg += b2
                        envb += b2*1.02
                    spec_total = spec
                    # Френель: отражение растёт на скользящих углах
                    nvn = nz if nz > 0.0 else 0.0
                    fr = 1.0 - nvn
                    fr = 0.04 + 0.96*fr*fr*fr*fr*fr
                    if met > 0.5:
                        r = cr*(d*0.45 + envr*1.05) + spec_total
                        g = cg*(d*0.45 + envg*1.05) + spec_total
                        bl = cb*(d*0.45 + envb*1.05) + spec_total
                    else:
                        r = cr*d + spec_total + fr*envr*0.72 + er
                        g = cg*d + spec_total + fr*envg*0.72 + eg
                        bl = cb*d + spec_total*1.02 + fr*envb*0.72 + eb
                    if r > 1.0: r = 1.0
                    if g > 1.0: g = 1.0
                    if bl > 1.0: bl = 1.0
                    gray = 0.299*r + 0.587*g + 0.114*bl
                    r = gray + (r-gray)*1.22
                    g = gray + (g-gray)*1.22
                    bl = gray + (bl-gray)*1.22
                    if r < 0.0: r = 0.0
                    if g < 0.0: g = 0.0
                    if bl < 0.0: bl = 0.0
                    if r > 1.0: r = 1.0
                    if g > 1.0: g = 1.0
                    if bl > 1.0: bl = 1.0
                    p1 = r**0.4545; p2 = g**0.4545; p3 = bl**0.4545
                    def tmn(v):
                        v = 255*(0.5+(v-0.5)*1.05)
                        return 255 if v > 255 else (0 if v < 0 else int(v))
                    irow[px] = (tmn(p1), tmn(p2), tmn(p3))
    # --- экранное AO по буферу глубины (контактные тени в стыках)
    import math as _m
    offs = []
    for rad2 in (3, 7, 12):
        for a in range(8):
            ang = 2*_m.pi*a/8 + rad2*0.7
            offs.append((int(rad2*_m.cos(ang)), int(rad2*_m.sin(ang)), rad2))
    for yy in range(H):
        for xx in range(W):
            q0 = zb[yy][xx]
            if q0 <= 0.0: continue
            d0 = 1.0/q0
            occ = 0.0
            cnt = 0.0
            for dx, dy, rad2 in offs:
                x2, y2 = xx+dx, yy+dy
                if x2 < 0 or y2 < 0 or x2 >= W or y2 >= H: continue
                cnt += 1.0
                q1 = zb[y2][x2]
                if q1 <= 0.0: continue
                d1 = 1.0/q1
                if d1 < d0 - 0.35:
                    w2 = 1.0 - (d0 - d1)/ (0.35 + rad2*0.55)
                    if w2 > 0.0:
                        occ += w2 if w2 < 1.0 else 1.0
            if occ > 0.0 and cnt > 0.0:
                k = 1.0 - 0.62*(occ/cnt)
                c = img[yy][xx]
                img[yy][xx] = (int(c[0]*k), int(c[1]*k), int(c[2]*k))
    # --- мягкая тень под телефоном + студийный градиент по силуэту
    mask = [[1 if zb[y][x] > 0.0 else 0 for x in range(W)] for y in range(H)]
    rad3 = max(3, int(10*ss))
    sh = [row[:] for row in mask]
    for _ in range(3):
        tmp = [[0]*W for _ in range(H)]
        for y in range(H):
            acc = 0; rowm = sh[y]; rowt = tmp[y]
            for x in range(W):
                acc += rowm[x]
                if x-rad3 >= 0: acc -= rowm[x-rad3]
                rowt[x] = acc
        b = [[0]*W for _ in range(H)]
        for x in range(W):
            acc = 0
            for y in range(H):
                acc += tmp[y][x]
                if y-rad3 >= 0: acc -= tmp[y-rad3][x]
                b[y][x] = acc
        den = (2*rad3+1)**2
        sh = [[1 if b[y][x] > den*0.18 else 0 for x in range(W)] for y in range(H)]
        # сохраняем силу
        for y in range(H):
            for x in range(W):
                sh[y][x] = b[y][x]/(den*1.0)
    ox, oy = int(4*ss), int(9*ss)
    for y in range(H):
        for x in range(W):
            if mask[y][x]: continue
            sy2 = y - oy; sx2 = x - ox
            a = 0.0
            if 0 <= sy2 < H and 0 <= sx2 < W:
                a = sh[sy2][sx2]
            if a > 0.02:
                c = img[y][x]
                k = 1.0 - 0.45*min(1.0, a)
                img[y][x] = (int(c[0]*k), int(c[1]*k), int(c[2]*k))
    # блик-«софтбокс» по стеклу: диагональная полоса
    import math as _mm
    ang = _mm.radians(float(kwargs.get('sheen_angle', 24)))
    ca, sa = _mm.cos(ang), _mm.sin(ang)
    for y in range(H):
        for x in range(W):
            if not mask[y][x]: continue
            cm = js['materials'][mid[y][x]]['name'] if mid[y][x] >= 0 else ''
            if cm.startswith('ribbon') or cm.startswith('icon') or cm == 'dock' or cm == 'black-plastic':
                continue
            dperp = (x - W*0.5)*(-sa) + (y - H*0.45)*ca
            sig = W*0.085
            t3 = dperp/sig
            if abs(t3) > 3.0: continue
            g3 = _mm.exp(-t3*t3*0.5) * float(kwargs.get('sheen', 0.30))
            c = img[y][x]
            img[y][x] = (min(255, int(c[0]*(1.0+g3) + 26*g3)),
                         min(255, int(c[1]*(1.0+g3) + 24*g3)),
                         min(255, int(c[2]*(1.0+g3) + 22*g3)))
    # студийный градиент по силуэту (верх-лево светлее)
    for y in range(H):
        for x in range(W):
            if not mask[y][x]: continue
            g2 = 0.90 + 0.16*(1.0 - (x/(W*1.0)))*0.5 + 0.12*(1.0 - y/(H*1.0))
            if g2 > 1.10: g2 = 1.10
            c = img[y][x]
            img[y][x] = (min(255, int(c[0]*g2)), min(255, int(c[1]*g2)), min(255, int(c[2]*g2)))
    if ss > 1:
        small = []
        for yy in range(0, H, ss):
            row = []
            for xx in range(0, W, ss):
                ar = ag = ab = 0
                for dy in range(ss):
                    ir = img[yy+dy]
                    for dx in range(ss):
                        c = ir[xx+dx]
                        ar += c[0]; ag += c[1]; ab += c[2]
                n = ss*ss
                row.append((ar//n, ag//n, ab//n))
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
           ids=kw.get('ids',0), light=kw.get('light',0),
           sheen=kw.get('sheen',0.30), sheen_angle=kw.get('sheen_angle',24))
