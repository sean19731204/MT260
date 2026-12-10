"""共用常數與幾何工具（所有工作代理只能讀，不能改）。

座標：X=車長（車頭朝 -X，車身接合處 x=0），Y=車寬，Z=高；單位 mm。
車身底 z=300、車頂 z=2858；軌面 z=-550。
每個 parts/*.py 提供 build() -> list[str]，回傳 Sculta-Pipe 指令行；零件名稱一律加上模組前綴。
"""
import math

# ---------------- 主要尺寸（依 refs/ 施工圖） ----------------
L = 13040            # 車廂長（P1）
NOSE = 1500          # 車頭長（車頭外觀圖）
ZB, ZT = 300, 2858   # 車身底、車頂（車頭總高 2858）
HW = 1345            # 半寬（車寬 2690）
CHIN = 489           # 車頭下巴高（車頭外觀圖）
ARCH_W = 1420        # 連結器拱形開口寬（車頭外觀圖）
RAIL = -550          # 軌面高

# ---------------- 材質 ----------------
WHITE = 'mat("white_paint", color=(0.95,0.96,0.97), metallic=0.32, roughness=0.28)'   # 白色金屬烤漆
BLACK = 'mat("black_band", color=(0.06,0.07,0.09), metallic=0.4, roughness=0.25)'
GLASS = 'mat("glass", color=(0.16,0.20,0.27), metallic=0.7, roughness=0.06)'
WSGLASS = 'mat("windshield", color=(0.32,0.36,0.40), metallic=0.25, roughness=0.03, alpha=0.30)'   # 透明擋風玻璃（淺灰色調）
BLUE = 'mat("blue_stripe", color=(0.0,0.04,0.25), metallic=0.0, roughness=0.3, emissive=(0.0,0.30,1.0), emissive_strength=0.85)'   # 藍色腰帶 LED 燈條（發光）
DOOR = 'mat("door", color=(0.22,0.23,0.25), metallic=0.5, roughness=0.35)'
ROOF = 'mat("roof", color=(0.30,0.32,0.35), metallic=0.3, roughness=0.5)'
UNDER = 'mat("underframe", color=(0.10,0.10,0.11), metallic=0.4, roughness=0.6)'
HOUSING = 'mat("lamp_housing", color=(0.16,0.20,0.28), metallic=0.9, roughness=0.15)'
LAMP = 'mat("lamp", color=(1,1,1), emissive=(0.85,0.92,1.0), emissive_strength=4)'
STEEL = 'mat("steel", color=(0.45,0.46,0.48), metallic=0.9, roughness=0.35)'
CONC = 'mat("concrete", color=(0.80,0.78,0.74), roughness=0.9)'
TIRE = 'mat("tire", color=(0.08,0.08,0.08), roughness=0.9)'

# ---------------- 斷面 ----------------
def shoulder():
    """車頂肩部圓弧（右半，由側面往車頂）。"""
    pts = []
    for i in range(1, 9):
        a = math.radians(90 * i / 9)
        pts.append((870 + 475 * math.cos(a) ** 0.8, 2200 + 658 * math.sin(a)))
    return pts

def mirror(right):
    return right + [(-y, z) for (y, z) in reversed(right)]

# 車身斷面 (y, z)
BODY = mirror([(1270, ZB), (1325, 650), (1345, 1150), (1345, 2200)] + shoulder() + [(870, ZT)])
# 車頭斷面：往下延伸到 z=0（白色下裙）
NOSEP = mirror([(1235, 0), (1285, 300), (1325, 650), (1345, 1150), (1345, 2200)] + shoulder() + [(870, ZT)])

# ---------------- 2D 幾何 ----------------
def pip(poly, y, z):
    """點是否在多邊形內。"""
    c = False
    n = len(poly)
    for i in range(n):
        y1, z1 = poly[i]; y2, z2 = poly[(i + 1) % n]
        if (z1 > z) != (z2 > z):
            if y < y1 + (z - z1) * (y2 - y1) / (z2 - z1):
                c = not c
    return c

def sdist(poly, y, z):
    """到多邊形邊界的帶號距離（內負外正）。"""
    m = 1e18
    n = len(poly)
    for i in range(n):
        y1, z1 = poly[i]; y2, z2 = poly[(i + 1) % n]
        dy, dz = y2 - y1, z2 - z1
        t = max(0, min(1, ((y - y1) * dy + (z - z1) * dz) / (dy * dy + dz * dz)))
        m = min(m, math.hypot(y - y1 - t * dy, z - z1 - t * dz))
    return -m if pip(poly, y, z) else m

def offset(poly, d):
    """多邊形往外偏移 d（miter）。"""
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

def rrect(x0, x1, z0, z1, r, n=5):
    """圓角矩形。"""
    pts = []
    for cx, cz, a0 in [(x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)]:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts

def rtrap(yb, yt, z0, z1, r, n=6):
    """上寬下窄的圓角梯形（正視 y,z）。"""
    pts = []
    for (y, z, a0) in [(yb, z0, -90), (yt, z1, 0), (-yt, z1, 90), (-yb, z0, 180)]:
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

def qbez(p0, c, p1, n=6):
    """二次貝茲曲線取樣（不含起點）。"""
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]) for t in [i / n for i in range(1, n + 1)]]

# ---------------- Sculta 片段 ----------------
def fmt(pts):
    return "[" + ",".join(f"({a:.1f},{b:.1f})" for a, b in pts) + "]"

def body_extrude(d=0.0, x0=0, x1=L):
    """車身實體（d>0 為往外膨脹 d mm 的貼皮基底）。"""
    poly = BODY if not d else offset(BODY, d)
    return f"extrude2d({fmt([(z, y) for (y, z) in poly])}, {-x1}, {-x0}) | rot(0,-90,0)"

def side_region(poly_xz, y0=-1800, y1=1800):
    """側視 (x,z) 多邊形，沿 Y 擠出（y0..y1）。"""
    return f"extrude2d({fmt(poly_xz)}, {-y1}, {-y0}) | rot(90,0,0)"

def front_region(poly_yz, x0=-NOSE - 200, x1=-40):
    """正視 (y,z) 多邊形，沿 X 擠出（x0..x1）。"""
    return f"extrude2d({fmt([(z, y) for (y, z) in poly_yz])}, {-x1}, {-x0}) | rot(0,-90,0)"

def skin(lines, name, base, region, mat):
    """貼皮：膨脹後的基底實體與區域相交，得到貼在表面上的色塊。
    base 例：body_extrude(12) 或 nose.nose_loft(12)。"""
    lines.append(f"_r = {region}")
    lines.append(f"{name} = {base} | intersect(_r) | {mat} | smooth(40)")
