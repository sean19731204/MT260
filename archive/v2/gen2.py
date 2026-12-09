"""文湖線模型車 Sculta 腳本產生器（第二版：車頭依效果圖重做）。
座標：X=車長（車頭朝 -X），Y=車寬，Z=高；單位 mm。
車身底 z=300、車頂 z=2858（車頭圖總高 2858、下巴高 489、長 1500、寬 2690、拱形開口 1420）。"""
import math
from functools import lru_cache

L, NOSE = 13040, 1500
ZB, ZT, HW = 300, 2858, 1345
CHIN = 489          # 車頭最前緣高度（車頭圖 489）
OUT = "/tmp/claude-0/s/202601757051/scratchpad/train/wenhu2.sculta"

# ---------------- 斷面 ----------------
def shoulder():
    pts = []
    for i in range(1, 9):
        a = math.radians(90 * i / 9)
        pts.append((870 + 475 * math.cos(a) ** 0.8, 2200 + 658 * math.sin(a)))
    return pts

def mirror(right):
    return right + [(-y, z) for (y, z) in reversed(right)]

BODY = mirror([(1270, ZB), (1325, 650), (1345, 1150), (1345, 2200)] + shoulder() + [(870, ZT)])
# 車頭斷面往下延伸到 z=0（白色下裙）
NOSEP = mirror([(1235, 0), (1285, 300), (1325, 650), (1345, 1150), (1345, 2200)] + shoulder() + [(870, ZT)])

def pip(poly, y, z):
    c = False
    n = len(poly)
    for i in range(n):
        y1, z1 = poly[i]; y2, z2 = poly[(i + 1) % n]
        if (z1 > z) != (z2 > z):
            if y < y1 + (z - z1) * (y2 - y1) / (z2 - z1):
                c = not c
    return c

def sdist(poly, y, z):
    m = 1e18
    n = len(poly)
    for i in range(n):
        y1, z1 = poly[i]; y2, z2 = poly[(i + 1) % n]
        dy, dz = y2 - y1, z2 - z1
        t = max(0, min(1, ((y - y1) * dy + (z - z1) * dz) / (dy * dy + dz * dz)))
        m = min(m, math.hypot(y - y1 - t * dy, z - z1 - t * dz))
    return -m if pip(poly, y, z) else m

def offset(poly, d):
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    s = 1 if area > 0 else -1
    out = []
    for i in range(n):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % n]
        def nrm(a, b):
            dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1
            return (s * dy / l, -s * dx / l)
        n1, n2 = nrm(p0, p1), nrm(p1, p2)
        nx, ny = n1[0] + n2[0], n1[1] + n2[1]; l = math.hypot(nx, ny) or 1
        nx, ny = nx / l, ny / l
        k = d / max(nx * n1[0] + ny * n1[1], 0.3)
        out.append((p1[0] + nx * k, p1[1] + ny * k))
    return out

# ---------------- 車頭曲面：前緣 X = f(y, z) ----------------
def x_front(z):
    """側視輪廓：z=489 最前（x=-1500），往上以大傾角後掠至車頂，往下微內收。"""
    if z <= CHIN:
        return -NOSE + 70 * ((CHIN - z) / CHIN) ** 1.6
    x = -NOSE + 0.60 * math.sqrt((z - CHIN) ** 2 + 260 ** 2) - 0.60 * 260
    if z > 2450:
        x += 380 * ((z - 2450) / (ZT - 2450)) ** 2   # 車頂前緣圓角
    return x

def plan_off(y):
    """平面：前端幾近平直，兩角 R=320 圓角，再加些微弧度。"""
    a, R = abs(y), 320
    o = 70 * (a / HW) ** 2
    if a > HW - R:
        u = min(a - (HW - R), R)
        o += R - math.sqrt(R * R - u * u)
    return o

def soft(X):
    """讓曲面平順接到 x=0 的車身接合處。"""
    return X if X <= -450 else -450 * math.exp(-(X + 450) / 450)

def X_front(y, z):
    return soft(x_front(z) + plan_off(y))

N_RAY = 128
CZ = CHIN + 10

def stations():
    xs = []
    n = 44
    for i in range(n):
        t = i / (n - 1)
        xs.append(-(NOSE - 1) * (1 - math.cos(t * math.pi / 2)) ** 0.9 if i < n - 1 else -(NOSE - 1))
    return xs

@lru_cache(None)
def nose_sections(d=0.0):
    secs = []
    for xs in stations():
        xs_d = xs - d * (abs(xs) / NOSE)      # 膨脹版前端也往前推 d
        poly = []
        for k in range(N_RAY):
            th = 2 * math.pi * k / N_RAY
            cy, cz = math.cos(th), math.sin(th)
            def inside(t):
                y, z = t * cy, CZ + t * cz
                return sdist(NOSEP, y, z) <= d and X_front(y, z) - d <= xs_d and z >= -d
            lo, hi = 0.0, 3500.0
            if not inside(0.5):
                poly.append((0.5 * cy, CZ + 0.5 * cz)); continue
            for _ in range(28):
                mid = (lo + hi) / 2
                if inside(mid): lo = mid
                else: hi = mid
            poly.append((max(lo, 0.5) * cy, CZ + max(lo, 0.5) * cz))
        secs.append((-xs_d, poly))
    return secs

def fmt(pts):
    return "[" + ",".join(f"({a:.1f},{b:.1f})" for a, b in pts) + "]"

def nose_loft(d=0.0):
    secs = nose_sections(round(d, 2))
    body = ",".join(f"({s:.1f},{fmt([(z, y) for (y, z) in p])})" for s, p in secs)
    return f"loft([{body}], segs=64) | rot(0,-90,0)"

def body_extrude(d=0.0, x0=0, x1=L):
    poly = BODY if not d else offset(BODY, d)
    return f"extrude2d({fmt([(z, y) for (y, z) in poly])}, {-x1}, {-x0}) | rot(0,-90,0)"

def side_region(poly_xz, y0=-1800, y1=1800):
    # extrude2d 沿 z 擠出後 rot(90,0,0)：(x,y,z)->(x,-z,y)
    return f"extrude2d({fmt(poly_xz)}, {-y1}, {-y0}) | rot(90,0,0)"

def front_region(poly_yz, x0=-NOSE - 200, x1=-40):
    return f"extrude2d({fmt([(z, y) for (y, z) in poly_yz])}, {-x1}, {-x0}) | rot(0,-90,0)"

def rrect(x0, x1, z0, z1, r, n=5):
    pts = []
    for cx, cz, a0 in [(x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)]:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts

def rtrap(yb, yt, z0, z1, r, n=6):
    """上寬下窄的圓角梯形（正視 y,z）。"""
    pts = []
    corners = [(yb, z0, -90), (yt, z1, 0), (-yt, z1, 90), (-yb, z0, 180)]
    for (y, z, a0) in corners:
        cy = y - r if y > 0 else y + r
        cz = z + r if z == z0 else z - r
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return pts

def strip(path, w):
    """沿折線做寬 w 的帶狀多邊形。"""
    left, right = [], []
    for i, (y, z) in enumerate(path):
        a = path[max(i - 1, 0)]; b = path[min(i + 1, len(path) - 1)]
        dy, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dy, dz)
        ny, nz = -dz / l * w / 2, dy / l * w / 2
        left.append((y + ny, z + nz)); right.append((y - ny, z - nz))
    return left + list(reversed(right))

# ---------------- 腳本 ----------------
out = ['units("mm")']
A = out.append

WHITE = 'mat("white_paint", color=(0.95,0.96,0.97), metallic=0.1, roughness=0.3)'
BLACK = 'mat("black_band", color=(0.06,0.07,0.09), metallic=0.4, roughness=0.25)'
GLASS = 'mat("glass", color=(0.16,0.20,0.27), metallic=0.7, roughness=0.06)'
WSGLASS = 'mat("windshield", color=(0.12,0.14,0.20), metallic=0.8, roughness=0.04)'
BLUE = 'mat("blue_stripe", color=(0.0,0.28,1.0), emissive=(0.0,0.2,0.85), emissive_strength=0.7, roughness=0.3)'
DOOR = 'mat("door", color=(0.22,0.23,0.25), metallic=0.5, roughness=0.35)'
ROOF = 'mat("roof", color=(0.30,0.32,0.35), metallic=0.3, roughness=0.5)'
UNDER = 'mat("underframe", color=(0.10,0.10,0.11), metallic=0.4, roughness=0.6)'
HOUSING = 'mat("lamp_housing", color=(0.16,0.20,0.28), metallic=0.9, roughness=0.15)'
LAMP = 'mat("lamp", color=(1,1,1), emissive=(0.85,0.92,1.0), emissive_strength=4)'
STEEL = 'mat("steel", color=(0.45,0.46,0.48), metallic=0.9, roughness=0.35)'
CONC = 'mat("concrete", color=(0.80,0.78,0.74), roughness=0.9)'
TIRE = 'mat("tire", color=(0.08,0.08,0.08), roughness=0.9)'

# 拱形開口（寬 1420）
arch = [(-710, -60), (710, -60)] + [(710 * math.cos(math.radians(a)), 260 + 230 * math.sin(math.radians(a))) for a in range(0, 181, 15)] + [(-710, -60)]
arch = arch[:-1]
A(f"_arch = {front_region(arch, x0=-NOSE - 200, x1=-NOSE + 520)}")
A(f"body = {body_extrude()} | {WHITE} | smooth(40)")
A(f"nose = {nose_loft()} | cut(_arch) | {WHITE} | smooth(40)")

def skin(name, d, region, mat, parts=("body", "nose")):
    for p in parts:
        src = body_extrude(d) if p == "body" else nose_loft(d)
        A(f"_r = {region}")
        A(f"{name}_{p} = {src} | intersect(_r) | {mat} | smooth(40)")

# ---- 車頭正面 ----
# 黑色面罩：上緣包覆整個車頂前緣，兩側沿 A 柱斜下，到大燈外側再收向中央
mask_edge = [(1175, 3000), (1215, 2000), (1070, 860), (820, 760), (0, 735)]
mask = mask_edge + [(-y, z) for (y, z) in reversed(mask_edge)]
skin("mask", 8, front_region(mask), BLACK, parts=("nose",))

# 擋風玻璃（上寬下窄圓角梯形）
skin("windshield", 16, front_region(rtrap(903, 1043, 1283, 2547, 241)), WSGLASS, parts=("nose",))
# 頂部目的地顯示器
skin("destination", 18, front_region(rrect(-430, 430, 2575, 2700, 30)), 'mat("dest_display", color=(0.2,0.22,0.25), emissive=(0.1,0.15,0.25), emissive_strength=0.3)', parts=("nose",))

# 藍色眉毛燈：沿面罩外緣斜下，再沿下緣收向中央（中央細線）
for sgn, nm in [(1, "R"), (-1, "L")]:
    path = [(sgn * (y + 60), z - 30) for (y, z) in [(1180, 1800), (1070, 860), (820, 760)]]
    skin(f"brow{nm}", 14, front_region(strip(path, 95)), BLUE, parts=("nose",))
skin("browC", 14, front_region(strip([(-800, 722), (-400, 702), (0, 695), (400, 702), (800, 722)], 34)), BLUE, parts=("nose",))

# 大燈：斜置燈殼 + 雙圓燈
for sgn, nm in [(1, "R"), (-1, "L")]:
    hp = [(sgn * 540, 850), (sgn * 975, 850), (sgn * 1075, 1250), (sgn * 800, 1250)]
    skin(f"housing{nm}", 12, front_region(hp), HOUSING, parts=("nose",))
    for k, yy in enumerate([725, 895]):
        A(f"_r = cyl(80, 1400, axis=x, segs=32, at=({-NOSE + 500}, {sgn * yy}, 1010))")
        A(f"lamp{nm}{k} = {nose_loft(22)} | intersect(_r) | {LAMP}")

# 標誌：依台北捷運標誌描出兩道 S 形色帶（圖片座標 px，y 向下），再換算到車頭正面
def _qb(p0, c, p1, n=6):
    return [((1-t)**2*p0[0]+2*(1-t)*t*c[0]+t*t*p1[0], (1-t)**2*p0[1]+2*(1-t)*t*c[1]+t*t*p1[1]) for t in [i/n for i in range(1, n+1)]]
def logo_shape():
    pts = [(243, 233), (283, 196)]
    pts += _qb((283, 196), (290, 190), (302, 190))
    pts += [(325, 190)] + _qb((325, 190), (342, 190), (352, 178))
    pts += [(385, 120)] + _qb((385, 120), (395, 107), (412, 107))
    pts += [(570, 107), (530, 144)] + _qb((530, 144), (523, 150), (510, 150))
    pts += [(490, 150)] + _qb((490, 150), (474, 150), (464, 162))
    pts += [(425, 221)] + _qb((425, 221), (415, 233), (398, 233))
    return pts
LS, LCX, LCY, LZ = 0.95, 455, 212, 1055   # 0.8 mm/px → 標誌寬約 340 mm
def logo_yz(dx, dy):
    return [(LOGO_FLIP * (px + dx - LCX) * LS, LZ - (py + dy - LCY) * LS) for (px, py) in logo_shape()]
LOGO_FLIP = -1
A(f"_r = {front_region(logo_yz(0, 0))}")
A(f"logo_g = {nose_loft(20)} | intersect(_r) | mat(\"logo_green\", color=(0.02,0.04,0.02), roughness=0.6, emissive=(0.26,0.69,0.23), emissive_strength=1)")
A(f"_r = {front_region(logo_yz(97, 85))}")
A(f"logo_b = {nose_loft(20)} | intersect(_r) | mat(\"logo_blue\", color=(0.0,0.02,0.04), roughness=0.6, emissive=(0.0,0.47,0.70), emissive_strength=1)")

# ---- 側面 ----
# 車身黑色窗帶（駕駛室後方 V 形下折）
band = [(-10, 1000), (300, 1000), (650, 860), (1000, 1150), (L + 50, 1150), (L + 50, 2420), (-10, 2420)]
skin("band", 6, side_region(band), BLACK, parts=("body",))
stripe = [(-10, 960), (300, 960), (650, 815), (1000, 1110), (L + 50, 1110), (L + 50, 1160), (1000, 1160), (650, 870), (300, 1010), (-10, 1010)]
skin("stripe", 12, side_region(stripe), BLUE, parts=("body",))

# 車頭兩側黑色區（只取外側 |y|>1240，留出眉燈外的白色臉頰）
for sgn, nm in [(1, "R"), (-1, "L")]:
    ys = (1240, 1800) if sgn > 0 else (-1800, -1240)
    def corner_x(z):
        return X_front(HW - 5, z)
    zs = [1000 + 1420 * i / 12 for i in range(13)]
    cb = [(corner_x(z) + 200, z) for z in zs] + [(5, 2420), (5, 1000)]
    skin(f"cabband{nm}", 6, side_region(cb, *ys), BLACK, parts=("nose",))
    skin(f"cabstripe{nm}", 12, side_region([(corner_x(960)+120, 960), (5, 960), (5, 1010), (corner_x(1010)+120, 1010)], *ys), BLUE, parts=("nose",))
    # 側面三角窗：前緣與 A 柱平行
    def corner_x(z):
        return X_front(HW - 5, z)
    tri = [(corner_x(1450) + 140, 1450), (-140, 1450), (-140, 2330), (corner_x(2330) + 140, 2330)]
    skin(f"triwin{nm}", 14, side_region(tri, *ys), GLASS, parts=("nose",))

# 車頂灰色帶
skin("roof", 8, f"box({L + 200}, 2360, 400, at=({L / 2}, 0, {ZT}))", ROOF, parts=("body",))

# 側窗（P2）
WZ0, WZ1 = 1330, 2100
for i, (x0, x1) in enumerate([(602, 1602), (5620, 7420), (L - 1602, L - 602)]):
    skin(f"win{i}", 14, side_region(rrect(x0, x1, WZ0, WZ1, 110)), GLASS, parts=("body",))

# 車門（P1：距端 2682、寬 1500）
for i, (x0, x1) in enumerate([(2682, 4182), (L - 4182, L - 2682)]):
    skin(f"door{i}", 12, side_region([(x0, 330), (x1, 330), (x1, 2300), (x0, 2300)]), DOOR, parts=("body",))
    mid = (x0 + x1) / 2
    for j, cx in enumerate([mid - 300, mid + 300]):
        skin(f"dwin{i}{j}", 18, side_region(rrect(cx - 110, cx + 110, 1350, 2150, 100)), GLASS, parts=("body",))
    skin(f"dseam{i}", 18, side_region([(mid - 8, 330), (mid + 8, 330), (mid + 8, 2300), (mid - 8, 2300)]), BLACK, parts=("body",))

# 車頂空調機組（P2）
for i, xc in enumerate([716 + 222 + 1095, L - 716 - 222 - 1095]):
    A(f"ac{i} = {side_region([(xc - 1317, 0), (xc + 1317, 0), (xc + 1095, 140), (xc - 1095, 140)], -800, 800)} | move(0,0,{ZT - 20}) | {ROOF}")

# 底盤、連結器、轉向架（膠輪）
A(f"underframe = box({L - 400}, 2400, 450, at=({L / 2 + 100}, 0, 100)) | {UNDER}")
A(f"coupler = box(700, 380, 240, at=({-NOSE + 620}, 0, 170)) | {STEEL}")
A(f"coupler_head = box(160, 520, 300, at=({-NOSE + 300}, 0, 170)) | {STEEL}")
RAIL = -550
for i, bx in enumerate([2000, L - 2000]):
    A(f"bogie{i} = box(2600, 2100, 300, at=({bx}, 0, -200)) | {UNDER}")
    for j, dx in enumerate([-700, 700]):
        A(f"wheels{i}{j} = cyl(350, 2300, axis=y, segs=40, at=({bx + dx}, 0, {RAIL + 350})) | {TIRE}")

# 高架軌道
A(f"deck = box({L + NOSE + 6000}, 3600, 300, at=({(L - NOSE) / 2}, 0, {RAIL - 450})) | {CONC}")
for i, yy in enumerate([-1000, 1000]):
    A(f"guide{i} = box({L + NOSE + 6000}, 380, 150, at=({(L - NOSE) / 2}, {yy}, {RAIL - 75})) | {CONC}")
for i, yy in enumerate([-1650, 1650]):
    A(f"rail{i} = box({L + NOSE + 6000}, 120, 260, at=({(L - NOSE) / 2}, {yy}, {RAIL - 170})) | {STEEL}")

open(OUT, "w").write("\n".join(out) + "\n")
print(len(out), "lines")
