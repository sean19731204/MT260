"""車頭曲面（負責：nose 工作代理）。零件前綴：nose_

做法：用「前緣曲面 X = X_front(y, z)」描述車頭，再沿 X 取 44 個斷面，
每個斷面以 128 條射線求邊界，最後 loft 成實體。
其他模組會 import 本檔的 nose_loft()、X_front()，修改時請保持這兩個函式的介面不變。
"""
import math
from functools import lru_cache
from common import NOSE, ZT, HW, CHIN, ARCH_W, NOSEP, WHITE, UNDER, sdist, qbez, fmt, front_region, offset

# ---------------- 側視、平面輪廓 ----------------
def x_front(z):
    """側視輪廓：z=489 最前（x=-1500），往上大傾角微弧後掠至車頂，往下斜切內收至車底。"""
    if z <= CHIN:
        t = CHIN - z
        return -NOSE + 0.65 * (math.sqrt(t * t + 40 ** 2) - 40)
    dz = z - CHIN
    u = dz / (ZT - CHIN)
    x = -NOSE + 0.39 * (math.sqrt(dz * dz + 28 ** 2) - 28) + 335 * (u ** 2.45)
    if z > 2250:
        x += 200 * ((z - 2250) / (ZT - 2250)) ** 2.3   # 車頂前緣平滑圓角（單調凸曲線，無反曲）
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
    return X if X <= -100 else -100 * math.exp(-(X + 100) / 100)

def X_front(y, z):
    """車頭前緣曲面：在 (y, z) 位置，車頭表面的 X 座標。"""
    return soft(x_front(z) + plan_off(y))

# ---------------- 斷面與 loft ----------------
N_RAY = 128
CZ = CHIN

def stations():
    """沿 X 取 48 個斷面，前後端以余弦分佈加密，確保鼻尖與下巴過渡平滑。"""
    n = 48
    xs = []
    for i in range(n):
        t = i / (n - 1)
        xs.append(-(NOSE - 1) * 0.5 * (1 - math.cos(t * math.pi)) if i < n - 1 else -(NOSE - 1))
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

def nose_loft(d=0.0):
    """車頭實體（d>0 為往外膨脹 d mm 的貼皮基底）。"""
    secs = nose_sections(round(d, 2))
    body = ",".join(f"({s:.1f},{fmt([(z, y) for (y, z) in p])})" for s, p in secs)
    return f"loft([{body}], segs=64) | rot(0,-90,0)"

# 車頭內部空間（無人駕駛前方觀景區）：殼厚 60 mm，地板 z=470（高於拱頂），後端留 40 mm 背牆
CAB_Z0, CAB_Z1 = 470, 2790
PASSAGE = (645, 400, 2275)          # 通往客室的開口：半寬、下緣、上緣（對齊客室端牆開口）


@lru_cache(None)
def cab_sections(wall=60.0, z0=CAB_Z0, z1=CAB_Z1 - 50, x_first=-1360.0, x_last=-40.0, n=26):
    """車頭內部空間斷面：距外表面 wall mm、地板 z0、頂 z1；以 (0, 600) 為射線中心求邊界。"""
    cy0, cz0 = 0.0, 600.0
    secs = []
    for i in range(n):
        t = i / (n - 1)
        xs = x_first + (x_last - x_first) * 0.5 * (1 - math.cos(t * math.pi))
        poly = []
        for k in range(N_RAY):
            th = 2 * math.pi * k / N_RAY
            cy, cz = math.cos(th), math.sin(th)
            def inside(r):
                y, z = cy0 + r * cy, cz0 + r * cz
                return (z0 <= z <= z1 and sdist(NOSEP, y, z) <= -wall and X_front(y, z) + wall <= xs)
            lo, hi = 0.0, 3000.0
            for _ in range(26):
                mid = (lo + hi) / 2
                if inside(mid): lo = mid
                else: hi = mid
            poly.append((cy0 + lo * cy, cz0 + lo * cz))
        secs.append((-xs, poly))
    return secs


def cab_void(grow=0.0):
    """車頭內部挖空體＋通往客室的通道＋擋風玻璃開口（字串運算式，供各模組 cut 使用）。
    grow>0 時整體放大 grow mm：給車頭貼皮使用，讓貼皮內面藏在白色車殼裡，避免共面閃爍。"""
    body = ",".join(f"({s:.1f},{fmt([(z, y) for (y, z) in p])})" for s, p in cab_sections(wall=60.0 - grow))
    cav = f"loft([{body}], segs=64) | rot(0,-90,0)"
    hw, z0, z1 = PASSAGE
    pas = f"box({160 + grow}, {2 * hw + 2 * grow}, {z1 - z0 + 2 * grow}, at=(-20, 0, {(z0 + z1) / 2}))"
    from parts.front import windshield_poly          # 延後匯入避免循環
    ws = windshield_poly() if not grow else offset(windshield_poly(), grow)
    win = front_region(ws, x0=-NOSE - 200, x1=-300)   # 擋風玻璃開口（只穿過前壁）
    return f"{cav} | union({pas}) | union({win})"


def build():
    # 下方拱形開口（依渲染圖加大）：底寬 1420、近直立側壁、平頂高 440 mm；內側加深色內襯呈現機構暗部
    hw = ARCH_W / 2
    right_arch = [(hw, 0)] + qbez((hw, 0), (640, 427), (390, 436), n=10) + [(0, 440)]
    arch_top = right_arch + [(-y, z) for (y, z) in reversed(right_arch[:-1])]
    arch = [(-hw, -60), (hw, -60)] + arch_top
    x_back = -NOSE + 520
    return [
        f"_arch = {front_region(arch, x0=-NOSE - 200, x1=x_back)}",
        f"_cabvoid = {cab_void()}",
        f"nose_shell = {nose_loft()} | cut(_arch) | cut(_cabvoid) | {WHITE} | smooth(40)",
        # 深色內襯：拱形開口內 14 mm 厚的頂、側壁與背牆
        f"_ao = {front_region(arch, x0=-NOSE - 200, x1=x_back + 2)}",
        f"_ai = {front_region(offset(arch, -14), x0=-NOSE - 250, x1=x_back - 12)}",
        f"nose_arch_liner = {nose_loft()} | intersect(_ao) | cut(_ai) | {UNDER}",
    ]
