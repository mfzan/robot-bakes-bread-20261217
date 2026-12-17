# Earnest flour-dusted robot proudly presenting a lopsided loaf: huge dome, tiny nub.
import math, os, struct, zlib

S = 2
W = 1024 * S
buf = bytearray(W * W * 3)

def _span(y, x0, x1, col):
    if y < 0 or y >= W:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        _span(yy, x * S, (x + w) * S, col)

def ell(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = ((yy / S - cy) / ry) ** 2
        if t >= 1:
            continue
        dx = rx * math.sqrt(1 - t)
        _span(yy, (cx - dx) * S, (cx + dx) * S, col)

def ring(cx, cy, r, wdt, col):
    ro, ri = r + wdt / 2, r - wdt / 2
    for yy in range(int((cy - ro) * S), int((cy + ro) * S) + 1):
        dy = yy / S - cy
        if abs(dy) >= ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            _span(yy, (cx - dxo) * S, (cx - dxi) * S, col)
            _span(yy, (cx + dxi) * S, (cx + dxo) * S, col)
        else:
            _span(yy, (cx - dxo) * S, (cx + dxo) * S, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * S, xs[i + 1] * S, col)

def line(x1, y1, x2, y2, wdt, col):
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1
    px, py = -dy / n * wdt / 2, dx / n * wdt / 2
    poly([(x1 + px, y1 + py), (x2 + px, y2 + py), (x2 - px, y2 - py), (x1 - px, y1 - py)], col)
    ell(x1, y1, wdt / 2, wdt / 2, col)
    ell(x2, y2, wdt / 2, wdt / 2, col)

def arc(cx, cy, r, a0, a1, wdt, col, ry=None):
    steps = max(12, int(abs(a1 - a0) * r / 6))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + (ry or r) * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], wdt, col)
        prev = p

def bez(p0, p1, p2, p3, wdt, col):
    prev = p0
    for i in range(1, 41):
        t = i / 40; u = 1 - t
        p = (u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
             u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1])
        line(prev[0], prev[1], p[0], p[1], wdt, col)
        prev = p

def heart(cx, cy, size, col, tilt=0.0, bend=0.0):
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
        # crooked: left lobe swells, tip bends sideways
        if x < 0:
            x *= 1.35; y *= 1.08
        else:
            x *= 0.72
        x += bend * max(0.0, -y) / 17.0
        a = math.radians(tilt)
        xr = x * math.cos(a) - (-y) * math.sin(a)
        yr = x * math.sin(a) + (-y) * math.cos(a)
        pts.append((cx + xr * size / 17.0, cy + yr * size / 17.0))
    poly(pts, col)

def star(cx, cy, r, col):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    poly(pts, col)

def save(path):
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3; r1 = r0 + W * 3; o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j] = (buf[i0] + buf[i0+3] + buf[i1] + buf[i1+3]) // 4
            out[j+1] = (buf[i0+1] + buf[i0+4] + buf[i1+1] + buf[i1+4]) // 4
            out[j+2] = (buf[i0+2] + buf[i0+5] + buf[i1+2] + buf[i1+5]) // 4
    raw = b''.join(b'\x00' + bytes(out[y*3072:(y+1)*3072]) for y in range(1024))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    os.chmod(path, 0o644)

# --- Earnest robot, flour-dusted, proud of a lopsided loaf ---
CREAM=(248,238,214); MINT=(178,216,196); TILE=(150,198,178); DARK=(52,58,64)
STEEL=(205,216,222); DSTEEL=(128,144,154); TEAL=(42,140,150); CORAL=(226,92,70)
CRUST=(196,122,54); DCRUST=(158,90,38); CRUMB=(248,222,168); FLOUR=(255,252,246)
GLOW=(255,166,60); DGLOW=(214,102,36); PINK=(244,160,140)

rect(0,0,1024,1024,CREAM)
rect(0,0,1024,760,MINT)
for gx in range(0,1025,128):
    line(gx,0,gx,760,5,TILE)
for gy in range(0,761,128):
    line(0,gy,1024,gy,5,TILE)
# oven arch with glow, behind robot
ell(512,470,330,360,(84,72,66)); rect(182,470,660,330,(84,72,66))
ell(512,490,272,300,DGLOW); rect(240,490,544,270,DGLOW)
ell(512,540,205,215,GLOW); rect(307,540,410,200,GLOW)
ell(512,600,130,130,(255,206,110))
# hanging utensils
line(105,90,105,215,10,DSTEEL); ell(105,255,34,46,STEEL)
line(920,90,920,230,10,DSTEEL); poly([(892,230),(948,230),(938,320),(902,320)],STEEL)
line(920,265,920,310,6,DSTEEL)

# robot body + apron
poly([(350,560),(674,560),(725,860),(299,860)],TEAL)
poly([(395,600),(629,600),(660,860),(364,860)],CREAM)
line(420,600,400,520,18,CREAM); line(604,600,624,520,18,CREAM)
rect(395,600,234,24,(232,214,180))
# flour handprints on apron
def handprint(cx,cy,s):
    ell(cx,cy,26*s,30*s,FLOUR)
    for fx,fy in [(-30,-34),(-11,-44),(9,-46),(28,-36),(38,-8)]:
        ell(cx+fx*s,cy+fy*s,9*s,15*s,FLOUR)
handprint(458,672,0.85); handprint(578,695,0.7)
# neck + head
rect(472,505,80,60,DSTEEL)
ell(512,375,205,180,STEEL)
rect(307,375,410,120,STEEL)
ell(512,495,150,42,STEEL)
# ear dials + antenna
ell(300,400,34,48,DSTEEL); ell(300,400,15,22,CORAL)
ell(724,400,34,48,DSTEEL); ell(724,400,15,22,CORAL)
line(512,205,512,120,12,DSTEEL); ell(512,102,30,30,CORAL); ell(502,92,10,10,(255,190,170))
# face screen
ell(512,385,158,128,(38,52,64))
# proud happy eyes looking down at loaf
arc(445,375,38,180,360,15,(140,240,220),ry=34)
arc(580,375,38,180,360,15,(140,240,220),ry=34)
ell(445,392,13,13,(140,240,220)); ell(580,392,13,13,(140,240,220))
arc(512,425,52,15,165,14,(140,240,220),ry=40)   # big proud smile
ell(398,435,30,17,PINK); ell(626,435,30,17,PINK)
# flour dust on head
for fx,fy,fr in [(400,245,42),(480,218,34),(610,255,38),(350,320,26),(665,330,24)]:
    ell(fx,fy,fr,fr*0.55,FLOUR)
ell(512,232,60,22,FLOUR)
# arms reaching forward to the loaf
bez((360,640),(270,700),(225,760),(205,815),58,TEAL)
bez((664,640),(760,690),(815,750),(838,812),58,TEAL)

# counter
rect(0,880,1024,144,(150,104,64))
rect(0,880,1024,20,(176,128,80))
# flour pile + rolling pin
ell(130,905,95,30,FLOUR); ell(130,888,52,24,FLOUR)
line(770,925,950,905,34,(196,150,96)); line(735,930,775,925,16,(150,104,64)); line(945,906,985,900,16,(150,104,64))

# THE lopsided loaf: one huge dome, one tiny nub
ell(420,838,300,150,DCRUST)
ell(795,872,98,72,DCRUST)
ell(420,826,286,140,CRUST)
ell(795,864,86,63,CRUST)
ell(395,782,205,84,(214,146,74))
bez((250,770),(370,700),(505,705),(585,772),26,CRUMB)
bez((250,770),(370,700),(505,705),(585,772),11,(255,240,205))
bez((748,838),(792,812),(835,820),(855,848),14,CRUMB)
for fx,fy,fr in [(320,730,30),(540,728,24),(795,828,15)]:
    ell(fx,fy,fr,fr*0.5,FLOUR)
# hands gripping the loaf, fingers over crust
for hx,hy in [(160,845),(872,868)]:
    ell(hx,hy,52,46,STEEL)
    for fi in range(4):
        ell(hx-36+fi*24,hy-42,13,24,STEEL)
    ell(hx,hy,30,24,FLOUR)
# flour puffs
for px,py,pr in [(150,640,34),(195,600,24),(880,630,32),(845,585,22),(512,150,0)]:
    if pr: ell(px,py,pr,pr*0.75,FLOUR)
for dx,dy in [(240,560),(790,540),(300,905),(700,925)]:
    ell(dx,dy,9,9,FLOUR)

ell(255,640,8,8,FLOUR); ell(770,610,7,7,FLOUR)  # last flour motes in the air
# Final output: downsampled 1024x1024 PNG of the robot and lopsided loaf.
assert len(buf) == W * W * 3, "frame buffer size mismatch"
save('/output/entry.png')
