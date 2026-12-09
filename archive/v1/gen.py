"""產生文湖線模型車 Sculta 腳本。座標：X=車長(車頭朝 -X)，Y=車寬，Z=高。單位 mm。
車身底 z=300，車頂 z=2858（車頭圖總高 2858）；軌面 z=-550。"""
import math

L = 13040          # 車廂長 (P1/P2)
NOSE = 1500        # 車頭長 (車頭圖 1500)
ZB, ZT = 300, 2858 # 車身底/頂
HW = 1345          # 半寬 (2690/2)

def body_half():
    """右半斷面 (y,z)，由底部中心往上。"""
    pts = [(0, ZB), (1270, ZB), (1325, 650), (1345, 1150), (1345, 2200)]
    # 肩部圓弧：中心 (870, 2200) 半徑 (475, 658)
    for i in range(1, 9):
        a = math.radians(90 * i / 9)
        pts.append((870 + 475 * math.cos(a) ** 0.8, 2200 + 658 * math.sin(a) ** 1.0))
    pts.append((870, ZT))
    pts.append((0, ZT))
    return pts

def full_profile(half):
    right = half[1:-1]
    left = [(-y, z) for (y, z) in reversed(right)]
    return right + left  # 逆時針不重要，閉合多邊形

def offset(poly, d):
    """多邊形往外偏移 d (簡單 miter)。"""
    n = len(poly)
    # 判斷方向
    area = sum(poly[i][0]*poly[(i+1)%n][1]-poly[(i+1)%n][0]*poly[i][1] for i in range(n))
    s = 1 if area > 0 else -1
    out = []
    for i in range(n):
        p0, p1, p2 = poly[i-1], poly[i], poly[(i+1) % n]
        def nrm(a, b):
            dx, dy = b[0]-a[0], b[1]-a[1]; l = math.hypot(dx, dy) or 1
            return (s*dy/l, -s*dx/l)
        n1, n2 = nrm(p0, p1), nrm(p1, p2)
        nx, ny = n1[0]+n2[0], n1[1]+n2[1]; l = math.hypot(nx, ny) or 1
        nx, ny = nx/l, ny/l
        cosh = nx*n1[0]+ny*n1[1]
        k = d / max(cosh, 0.3)
        out.append((p1[0]+nx*k, p1[1]+ny*k))
    return out

BASE = full_profile(body_half())

def section(hw, zb, zt):
    return [(y * hw, zb + (z - ZB) / (ZT - ZB) * (zt - zb)) for (y, z) in BASE]

# 車頭斷面站：(距車身接合處距離, 寬比例, 底, 頂)
STATIONS = [
    (0,    1.00, 300, 2858),
    (250,  1.00, 270, 2840),
    (500,  0.995, 220, 2700),
    (750,  0.985, 160, 2450),
    (1000, 0.97, 100, 2120),
    (1200, 0.95, 50, 1780),
    (1350, 0.92, 20, 1420),
    (1450, 0.87, 0, 1120),
    (1500, 0.80, 0, 900),
]

def fmt(pts):
    return "[" + ",".join(f"({a:.1f},{b:.1f})" for a, b in pts) + "]"

def loft_sections(d=0.0):
    secs = []
    for (s, k, zb, zt) in STATIONS:
        poly = section(k, zb, zt)
        if d:
            poly = offset(poly, d)
        # loft 截面座標 (x=高度z, y=寬度y)，loft 方向 z = 往前距離
        secs.append((s + (d if s == STATIONS[-1][0] else 0), [(z, y) for (y, z) in poly]))
    return "loft([" + ",".join(f"({s:.1f},{fmt(p)})" for s, p in secs) + "], segs=64) | rot(0,-90,0)"

def body_extrude(d=0.0, x0=0, x1=L):
    poly = BASE if not d else offset(BASE, d)
    # extrude2d 點 (z, y)，沿 z 擠出後 rot(0,-90,0)：X=-z
    return f"extrude2d({fmt([(z, y) for (y, z) in poly])}, {-x1}, {-x0}) | rot(0,-90,0)"

def side_region(poly_xz, y=1700):
    """側視 (x,z) 多邊形，橫貫車寬。"""
    return f"extrude2d({fmt(poly_xz)}, {-y}, {y}) | rot(90,0,0)"

def front_region(poly_yz, x0=-NOSE-100, x1=-150):
    """正視 (y,z) 多邊形，沿 X 擠出。"""
    return f"extrude2d({fmt([(z, y) for (y, z) in poly_yz])}, {-x1}, {-x0}) | rot(0,-90,0)"

def rrect(x0, x1, z0, z1, r, n=4):
    pts = []
    for cx, cz, a0 in [(x1-r, z0+r, -90), (x1-r, z1-r, 0), (x0+r, z1-r, 90), (x0+r, z0+r, 180)]:
        for i in range(n+1):
            a = math.radians(a0 + 90*i/n)
            pts.append((cx + r*math.cos(a), cz + r*math.sin(a)))
    return pts

out = ['units("mm")']
A = out.append

# ---------- 材質 ----------
WHITE = 'mat("white_paint", color=(0.95,0.96,0.97), metallic=0.1, roughness=0.35)'
BLACK = 'mat("black_band", color=(0.07,0.08,0.10), metallic=0.3, roughness=0.3)'
GLASS = 'mat("glass", color=(0.20,0.26,0.34), metallic=0.6, roughness=0.08)'
BLUE = 'mat("blue_stripe", color=(0.05,0.35,0.95), emissive=(0.05,0.3,0.9), emissive_strength=0.6, roughness=0.3)'
DOOR = 'mat("door", color=(0.20,0.21,0.23), metallic=0.5, roughness=0.35)'
ROOF = 'mat("roof", color=(0.35,0.37,0.40), metallic=0.3, roughness=0.5)'
UNDER = 'mat("underframe", color=(0.10,0.10,0.11), metallic=0.4, roughness=0.6)'
LAMP = 'mat("lamp", color=(1,1,1), emissive=(1,1,1), emissive_strength=3)'
STEEL = 'mat("steel", color=(0.55,0.56,0.58), metallic=0.9, roughness=0.3)'
CONC = 'mat("concrete", color=(0.78,0.76,0.72), roughness=0.9)'

# ---------- 車身與車頭 ----------
A(f"body = {body_extrude()} | {WHITE} | smooth(40)")
_arch = [(-710, -50), (710, -50), (710, 300)] + [(560*math.cos(math.radians(a)) , 300+150*math.sin(math.radians(a))) for a in range(0, 181, 20)][1:-1] + [(-710, 300)]
_arch = [(-710, -50), (710, -50), (710, 300)] + [(710*math.cos(math.radians(a)), 300 + 160*math.sin(math.radians(a))) for a in range(20, 161, 20)] + [(-710, 300)]
A(f"_arch = {front_region(_arch, x0=-NOSE-100, x1=-NOSE+380)}")
A(f"nose = {loft_sections()} | cut(_arch) | {WHITE} | smooth(40)")

# 偏移殼（貼皮用）
def skin(name, d, region, mat, parts=("body", "nose")):
    for p in parts:
        src = body_extrude(d) if p == "body" else loft_sections(d)
        A(f"_r = {region}")
        A(f"{name}_{p} = {src} | intersect(_r) | {mat} | smooth(40)")

# 側面黑色窗帶（含駕駛室後方 V 形下折）
band = [(-1300, 2000), (-700, 1150), (300, 1150), (700, 980), (1100, 1150),
        (L+50, 1150), (L+50, 2420), (-200, 2420), (-500, 2700)]
skin("band", 6, side_region(band), BLACK)

# 藍色飾條（沿窗帶下緣）
blue = [(-1350, 1950), (-750, 1110), (290, 1110), (700, 935), (1110, 1110), (L+50, 1110),
        (L+50, 1165), (1090, 1165), (700, 995), (310, 1165), (-680, 1165), (-1270, 2000)]
skin("stripe", 12, side_region(blue), BLUE)

# 車頂灰色帶
skin("roof", 8, f"box({L+NOSE+200}, 2000, 400, at=({(L-NOSE)/2}, 0, {ZT}))", ROOF, parts=("body",))

# 側窗（P2：兩端 1000 寬、中央 1800 寬，窗底 935）
WZ0, WZ1 = 300 + 1030, 300 + 1800
wins = [(602, 1602), (5620, 7420), (L-1602, L-602)]
for i, (x0, x1) in enumerate(wins):
    skin(f"win{i}", 14, side_region(rrect(x0, x1, WZ0, WZ1, 110)), GLASS, parts=("body",))

# 車門（P1：距端 2682，寬 1500，雙扇）
doors = [(2682, 4182), (L-4182, L-2682)]
for i, (x0, x1) in enumerate(doors):
    skin(f"door{i}", 12, side_region([(x0, 330), (x1, 330), (x1, 2300), (x0, 2300)]), DOOR, parts=("body",))
    mid = (x0 + x1) / 2
    for j, cx in enumerate([mid - 300, mid + 300]):
        skin(f"dwin{i}{j}", 18, side_region(rrect(cx-110, cx+110, 1350, 2150, 100)), GLASS, parts=("body",))

# 車頭三角窗（側面）
tri = [(-1050, 1700), (-400, 2650), (-120, 2650), (-120, 1500), (-700, 1500)]
skin("triwin", 14, side_region(tri), GLASS, parts=("nose",))

# 車頭黑色面罩（正視梯形）
mask = [(-950, 800), (950, 800), (1180, 2900), (-1180, 2900)]
skin("mask", 8, front_region(mask, x1=-60), BLACK, parts=("nose",))

# 擋風玻璃
ws = rrect(-820, 820, 1500, 2650, 220, n=6)
skin("windshield", 16, front_region(ws, x1=-150), GLASS, parts=("nose",))

# 藍色眉毛燈（沿面罩下緣外側）
for sgn, nm in [(1, "R"), (-1, "L")]:
    brow = [(sgn*1000, 720), (sgn*1250, 1700), (sgn*1180, 1700), (sgn*930, 780), (sgn*150, 780), (sgn*150, 720)]
    skin(f"brow{nm}", 14, front_region(brow, x1=-60), BLUE, parts=("nose",))

# 大燈（雙燈）
for sgn, nm in [(1, "R"), (-1, "L")]:
    for k, yy in enumerate([700, 860]):
        A(f"_r = cyl(75, 1200, axis=x, at=({-NOSE+400}, {sgn*yy}, 1000))")
        A(f"lamp{nm}{k} = {loft_sections(22)} | intersect(_r) | {LAMP}")

# 標誌（綠／藍平行四邊形）
A(f"_r = {front_region([(-120, 1180), (40, 1180), (110, 1250), (-50, 1250)], x1=-60)}")
A(f"logo_g = {loft_sections(20)} | intersect(_r) | mat(\"logo_green\", color=(0.45,0.75,0.15), emissive=(0.3,0.5,0.1))")
A(f"_r = {front_region([(-80, 1080), (80, 1080), (150, 1150), (-10, 1150)], x1=-60)}")
A(f"logo_b = {loft_sections(20)} | intersect(_r) | mat(\"logo_blue\", color=(0.1,0.35,0.85), emissive=(0.05,0.2,0.6))")

# 車頂空調機組（P2 兩端各 2190 長的梯形）
for i, xc in enumerate([716+222+1095, L-716-222-1095]):
    A(f"ac{i} = {side_region([(xc-1317, 0), (xc+1317, 0), (xc+1095, 140), (xc-1095, 140)], y=800)} | move(0,0,{ZT-20}) | {ROOF} | bevel(sharp, 30)")

# 底盤裙板與轉向架
A(f"underframe = box({L-600}, 2400, 450, at=({L/2}, 0, 100)) | {UNDER}")
A(f"coupler = box(500, 420, 260, at=({-NOSE+150}, 0, 120)) | {STEEL}")
RAIL = -550
for i, bx in enumerate([2000, L-2000]):
    A(f"bogie{i} = box(2600, 2100, 300, at=({bx}, 0, -200)) | {UNDER}")
    for j, dx in enumerate([-700, 700]):
        A(f"wheels{i}{j} = cyl(350, 2300, axis=y, segs=40, at=({bx+dx}, 0, {RAIL+350})) | mat(\"tire\", color=(0.08,0.08,0.08), roughness=0.9)")

# 軌道與高架橋面
A(f"deck = box({L+NOSE+4000}, 3600, 300, at=({(L-NOSE)/2}, 0, {RAIL-150-300})) | {CONC}")
for i, yy in enumerate([-1000, 1000]):
    A(f"guide{i} = box({L+NOSE+4000}, 380, 150, at=({(L-NOSE)/2}, {yy}, {RAIL-75})) | {STEEL}")

open("/tmp/claude-0/s/202601757051/scratchpad/train/wenhu.sculta", "w").write("\n".join(out) + "\n")
print(len(out), "lines")
