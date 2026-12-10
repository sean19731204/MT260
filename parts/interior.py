"""車廂內裝（負責：interior 工作代理）。零件前綴：interior_

參考施工圖：
- refs/P1_平面配置圖.jpg（車廂平面、方管結構與門窗/座椅分佈）
- refs/P3_立面圖A.jpg（A-1/A-3 兩側 180° 對稱立面、A-2 橫斷面淨高 2140 與設備定位）
- refs/P4_燈具配置圖.jpg（車廂燈組 200×10795×H50、門側邊照明 50×50×H1000、間接照明 36×H18）
- refs/P5_設備配置圖_車窗座椅滅火器.jpg（座椅封板、滅火器箱 220×560 上蓋 210×100×H10、緊急通話器 68×70×213）
- refs/P6_設備配置圖_顯示器.jpg（到站顯示器 1250×193 嵌入 72、海報顯示器 301×512 嵌入 55）

座標：X=車長（0..13040，車頭朝 -X）、Y=車寬（±1345）、Z=高（車底 300、車頂 2858）；單位 mm。
"""
import math
from common import L, BODY, fmt, offset, side_region, rrect
from parts.livery import WINDOWS, WIN_Z0, WIN_Z1, DWIN_Z0, DWIN_Z1, door_windows

# ---------------- 內部淨空邊界常數（依 P1–P3 與 livery offset(BODY,-80) 內腔定案對齊） ----------------
X_IN0, X_IN1 = 85.0, L - 85.0       # 車廂前後端內腔 X（livery 內腔 80..12960，保留 5 mm 避共面）
Z_FLOOR = 400.0                     # 室內地板上表面 Z（車底 300 + 底框 100；+935 = 1335 對齊側窗下緣）
FLOOR_THK = 18.0                    # 地板實體厚度（z = 382..400，位於 livery 內底面 z=380 之上）
H_INT = 2140.0                      # P3 A-2 室內淨高（天花板平頂下緣 z = 2540）
Z_CEIL = Z_FLOOR + H_INT            # 2540.0
Y_FLOOR_HALF = 1196.0               # 地板半寬（livery z=380 處內壁 1201.6，保留餘隙）
Y_WALL = 1262.0                     # 窗腰區內壁基準 |Y|（livery z=1152..2198 內壁 1265.0，保留 3 mm）
Y_SEAT_BACK = 1235.0                # 座椅靠牆背緣 |Y|（z=772..1215 內壁 >=1249.8）
Y_BASE_BACK = 1198.0                # 座椅底座貼牆背緣 |Y|（z=400 處內壁 1204.7）
DOORS = [(2682.0, 4182.0), (8858.0, 10358.0)]

# ---------------- 材質定義 ----------------
MAT_FLOOR = 'mat("int_floor", color=(0.72,0.73,0.74), roughness=0.75)'
MAT_SILL = 'mat("int_sill", color=(0.48,0.50,0.52), metallic=0.6, roughness=0.4)'
MAT_WALL = 'mat("int_wall", color=(0.88,0.89,0.90), roughness=0.55)'
# 一般座椅：淺藍 Pantone 3115 C（sRGB #00C1D5 → 線性 0.000, 0.533, 0.665）
MAT_SEAT = 'mat("int_seat", color=(0.0,0.533,0.665), roughness=0.42)'
# 博愛座：深藍 RAL 5013 鈷藍（sRGB #1E213D → 線性 0.013, 0.015, 0.047）
MAT_SEAT_PRI = 'mat("int_seat_priority", color=(0.013,0.015,0.047), roughness=0.42)'
MAT_SEAT_BASE = 'mat("int_seat_base", color=(0.76,0.77,0.78), roughness=0.5)'
# 欄杆、立桿、扶手：RAL 1018 鋅黃（sRGB #F8F32B → 線性 0.939, 0.896, 0.024），橡膠防滑包覆（霧面、非金屬）
MAT_POLE = 'mat("int_pole", color=(0.939,0.896,0.024), metallic=0.0, roughness=0.82)'
# 門把、拉環吊帶：維持不鏽鋼
MAT_STEEL_TRIM = 'mat("int_steel_trim", color=(0.78,0.80,0.82), metallic=0.9, roughness=0.22)'
MAT_STRAP = 'mat("int_strap", color=(0.10,0.52,0.88), roughness=0.4)'
MAT_LIGHT = 'mat("int_light", color=(1.0,0.99,0.96), emissive=(0.95,0.96,1.0), emissive_strength=2.0, roughness=0.2)'
MAT_DISP_FRAME = 'mat("int_disp_frame", color=(0.12,0.13,0.15), metallic=0.3, roughness=0.35)'
MAT_PIS_SCR = 'mat("int_pis_screen", color=(0.08,0.10,0.12), emissive=(0.95,0.55,0.12), emissive_strength=1.2, roughness=0.25)'
MAT_POSTER_SCR = 'mat("int_poster_screen", color=(0.85,0.90,0.96), emissive=(0.55,0.72,0.90), emissive_strength=0.6, roughness=0.25)'
MAT_EXT_BOX = 'mat("int_ext_box", color=(0.74,0.75,0.76), roughness=0.5)'
MAT_EXT_RED = 'mat("int_ext_red", color=(0.82,0.08,0.06), metallic=0.2, roughness=0.35)'
MAT_EXT_DARK = 'mat("int_ext_dark", color=(0.12,0.12,0.13), roughness=0.45)'
MAT_INTERCOM = 'mat("int_intercom", color=(0.72,0.74,0.76), metallic=0.8, roughness=0.3)'
MAT_DOOR_LED = 'mat("int_door_led", color=(0.25,1.0,0.45), emissive=(0.2,1.0,0.4), emissive_strength=2.5, roughness=0.3)'
MAT_PART_GLASS = 'mat("int_part_glass", color=(0.80,0.92,0.88), metallic=0.1, roughness=0.05, alpha=0.30)'
MAT_DOOR_PANEL = 'mat("int_door_panel", color=(0.80,0.81,0.82), metallic=0.75, roughness=0.32)'
MAT_DOOR_BOARD = 'mat("int_door_board", color=(0.07,0.06,0.06), metallic=0.2, roughness=0.3)'
MAT_WIN_RUBBER = 'mat("int_win_rubber", color=(0.05,0.05,0.06), roughness=0.6)'
MAT_AC = 'mat("int_ac", color=(0.93,0.94,0.95), roughness=0.35)'
MAT_AC_LED = 'mat("int_ac_led", color=(0.1,0.3,0.9), emissive=(0.1,0.3,1.0), emissive_strength=1.5)'
MAT_ALARM = 'mat("int_alarm", color=(0.80,0.06,0.05), metallic=0.2, roughness=0.35)'
MAT_PIS_FRAME = 'mat("int_pis_frame", color=(0.86,0.87,0.88), metallic=0.3, roughness=0.35)'
MAT_RED_BTN = 'mat("int_red_btn", color=(0.90,0.06,0.05), emissive=(0.50,0.02,0.02), emissive_strength=0.4, roughness=0.3)'


def _extrude_x(poly_yz, x0, x1):
    """將 YZ 平面多邊形沿 X 軸從 x0 擠出至 x1（與 common.body_extrude 相同座標轉換）。"""
    pts = [(z, y) for (y, z) in poly_yz]
    # 確保多邊形為正向繞序（面積 > 0），避免法線反轉
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    if area < 0:
        pts = list(reversed(pts))
    return f"extrude2d({fmt(pts)}, {-x1:.2f}, {-x0:.2f}) | rot(0,-90,0)"


def _seat_profile_yz(sgn):
    """單側縱向座椅 L 型坐墊＋微傾椅背斷面（YZ 平面，依 P3/P5）。
    座面頂 dz=429，座面下緣 dz=372，椅背頂 dz=815；總深 480 mm（y=755..1235）。
    """
    y_back = Y_SEAT_BACK        # 1235（靠內壁）
    y_front = y_back - 480.0    # 755（前緣）
    y_back_top_in = y_back - 55.0   # 1180（椅背頂前緣）
    y_back_bot_in = y_back - 115.0  # 1120（椅背底微前傾折點）
    pts = [
        (y_front, Z_FLOOR + 380.0),
        (y_back, Z_FLOOR + 380.0),
        (y_back, Z_FLOOR + 870.0),
        (y_back - 50.0, Z_FLOOR + 870.0),
        (y_back - 85.0, Z_FLOOR + 448.0),
        (y_front + 18.0, Z_FLOOR + 448.0),
        (y_front, Z_FLOOR + 428.0),
    ]
    return [(sgn * y, z) for (y, z) in pts]


def _shell(d_out, d_in, x0, x1):
    """沿車身內壁的薄殼（offset(BODY, d)；d 為負值代表往車內），供門內板、窗框貼皮使用。"""
    outer = [(z, y) for (y, z) in offset(BODY, d_out)]
    inner = [(z, y) for (y, z) in offset(BODY, d_in)]
    return f"extrude2d({fmt(outer)}, {-x1:.1f}, {-x0:.1f}, holes=[{fmt(inner)}]) | rot(0,-90,0)"


def _side(poly_xz, sgn):
    """側視 (x,z) 區域，只取單側（sgn=+1 → +Y，-1 → -Y）。"""
    return side_region(poly_xz, 0, 1800) if sgn > 0 else side_region(poly_xz, -1800, 0)


def _ring_xz(outer, inner, y0, y1):
    """側視平面上的環形（含內洞），沿 Y 擠出 y0..y1。"""
    return f"extrude2d({fmt(outer)}, {-y1:.1f}, {-y0:.1f}, holes=[{fmt(inner)}]) | rot(90,0,0)"


def _ring_yz(outer, inner, x0, x1):
    """正視平面上的環形（含內洞），沿 X 擠出 x0..x1。"""
    o = [(z, y) for (y, z) in outer]
    i = [(z, y) for (y, z) in inner]
    return f"extrude2d({fmt(o)}, {-x1:.1f}, {-x0:.1f}, holes=[{fmt(i)}]) | rot(0,-90,0)"


# 拉環握把（梯形環：上窄下寬，高 110、底寬 112、截面 18）
_GRIP_OUT = [(-22.0, 0.0), (22.0, 0.0), (56.0, -110.0), (-56.0, -110.0)]
_GRIP_IN = [(-10.0, -20.0), (10.0, -20.0), (35.0, -92.0), (-35.0, -92.0)]


def _add_strap(out, name, x, y, z_rail, face_x):
    """一個拉環：不鏽鋼吊帶＋藍色梯形握把。face_x=True 時握把平面為 XZ（側視可見三角形）。"""
    z_top = z_rail - 10.0
    out.append(f"{name}_stem = box(10, 10, 150, at=({x:.1f}, {y:.1f}, {z_top - 70.0:.1f})) | {MAT_STEEL_TRIM}")
    zg = z_top - 140.0
    if face_x:
        o = [(x + u, zg + v) for (u, v) in _GRIP_OUT]
        i = [(x + u, zg + v) for (u, v) in _GRIP_IN]
        out.append(f"{name} = {_ring_xz(o, i, y - 9.0, y + 9.0)} | {MAT_STRAP}")
    else:
        o = [(y + u, zg + v) for (u, v) in _GRIP_OUT]
        i = [(y + u, zg + v) for (u, v) in _GRIP_IN]
        out.append(f"{name} = {_ring_yz(o, i, x - 9.0, x + 9.0)} | {MAT_STRAP}")


def _add_bench(out, tag, sgn, x0, x1, pri=0):
    """懸臂式長椅（坐墊＋椅背一體，靠牆固定，下方淨空）。pri：靠車頭端（x0 側）深藍博愛座數。"""
    span = x1 - x0
    n = max(1, round(span / 525.0))
    seat_w = span / n
    prof = _seat_profile_yz(sgn)
    if pri:
        xm = x0 + seat_w * pri
        out.append(f"interior_seat_{tag}_pri = {_extrude_x(prof, x0, xm - 2.0)} | {MAT_SEAT_PRI}")
        out.append(f"interior_seat_{tag}_main = {_extrude_x(prof, xm + 2.0, x1)} | {MAT_SEAT}")
    else:
        out.append(f"interior_seat_{tag} = {_extrude_x(prof, x0, x1)} | {MAT_SEAT}")
    # 椅背後方 10 mm 補板與懸臂支架（貼牆，從正面看不到底座）
    out.append(
        f"interior_seat_shim_{tag} = box({span:.1f}, 10.0, 445.0, "
        f"at=({(x0 + x1) / 2.0:.1f}, {sgn * (Y_SEAT_BACK + 5.0):.1f}, {Z_FLOOR + 595.0:.1f})) | {MAT_SEAT_BASE}"
    )
    out.append(
        f"interior_seat_brk_{tag} = box({span - 40.0:.1f}, 60.0, 40.0, "
        f"at=({(x0 + x1) / 2.0:.1f}, {sgn * (Y_SEAT_BACK - 35.0):.1f}, {Z_FLOOR + 352.0:.1f})) | {MAT_SEAT_BASE}"
    )


def _add_partition(out, tag, sgn, xp):
    """端部長椅靠門側的玻璃隔屏（不鏽鋼框：走道側立柱上接縱向扶手、上緣橫桿接牆）。"""
    y_in, y_wall = 765.0, 1238.0
    z0, z1 = Z_FLOOR + 250.0, Z_FLOOR + 1500.0
    z_rail = Z_FLOOR + 1930.0
    out.append(
        f"interior_part_glass_{tag} = box(12.0, {y_wall - y_in - 20.0:.1f}, {z1 - z0 - 30.0:.1f}, "
        f"at=({xp:.1f}, {sgn * (y_in + y_wall) / 2.0:.1f}, {(z0 + z1) / 2.0:.1f})) | {MAT_PART_GLASS}"
    )
    out.append(
        f"interior_part_post_{tag} = cyl(17, {z_rail - z0 + 6.0:.1f}, axis=z, segs=16, "
        f"at=({xp:.1f}, {sgn * y_in:.1f}, {(z0 + z_rail) / 2.0:.1f})) | {MAT_POLE}"
    )
    out.append(
        f"interior_part_link_{tag} = cyl(14, {y_in - 620.0 + 16.0:.1f}, axis=y, segs=12, "
        f"at=({xp:.1f}, {sgn * (y_in + 620.0) / 2.0:.1f}, {z_rail:.1f})) | {MAT_POLE}"
    )
    out.append(
        f"interior_part_top_{tag} = cyl(15, {y_wall - y_in + 10.0:.1f}, axis=y, segs=12, "
        f"at=({xp:.1f}, {sgn * (y_in + y_wall) / 2.0:.1f}, {z1:.1f})) | {MAT_POLE}"
    )
    out.append(
        f"interior_part_foot_{tag} = box(60.0, 80.0, 40.0, at=({xp:.1f}, {sgn * y_in:.1f}, {z0 - 20.0:.1f})) | {MAT_SEAT_BASE}"
    )


def build():
    out = []
    xc_mid = (X_IN0 + X_IN1) / 2.0
    len_in = X_IN1 - X_IN0

    # =========================================================================
    # 1. 地板與門檻防滑條（P3：地板上表面 Z_FLOOR=400）
    # =========================================================================
    out.append(
        f"interior_floor = box({len_in:.1f}, {Y_FLOOR_HALF * 2.0:.1f}, {FLOOR_THK:.1f}, "
        f"at=({xc_mid:.1f}, 0, {Z_FLOOR - FLOOR_THK / 2.0:.1f})) | {MAT_FLOOR}"
    )
    for sgn, sn in [(1, "R"), (-1, "L")]:
        for di, (dx0, dx1) in enumerate(DOORS):
            out.append(
                f"interior_sill_{sn}{di} = box({dx1 - dx0:.1f}, 90.0, 6.0, "
                f"at=({(dx0 + dx1) / 2.0:.1f}, {sgn * (Y_FLOOR_HALF - 45.0):.1f}, {Z_FLOOR + 3.0:.1f})) | {MAT_SILL}"
            )

    # =========================================================================
    # 2. 室內天花板平頂、44° 斜頂板（承載到站顯示器與間接照明）與前後端牆隔板
    # =========================================================================
    # 中央平頂板（寬 1327 mm，留出兩側各 200 mm 寬的主燈組嵌入溝槽，依 P4）
    out.append(
        f"interior_ceil_center = box({len_in:.1f}, 1327.0, 24.0, "
        f"at=({xc_mid:.1f}, 0, {Z_CEIL + 12.0:.1f})) | {MAT_WALL}"
    )
    # 兩側斜頂板（從主燈外緣 |y|=863.5, z=Z_CEIL 斜下至 |y|=1136.5, z=Z_FLOOR+1875）
    # 並往外延伸水平檐至 |y|=1210 形成間接照明溝槽上方遮板
    z_eave = Z_FLOOR + 1875.0   # 2275.0（對齊 P2/P3 門上緣）
    for sgn, sn in [(1, "R"), (-1, "L")]:
        cove = [
            (sgn * 863.5, Z_CEIL),
            (sgn * 1136.5, z_eave),
            (sgn * 1190.0, z_eave),
            (sgn * 1190.0, z_eave + 24.0),
            (sgn * 1146.5, z_eave + 24.0),
            (sgn * 880.0, Z_CEIL + 24.0),
            (sgn * 863.5, Z_CEIL + 24.0),
        ]
        out.append(f"interior_ceil_cove_{sn} = {_extrude_x(cove, X_IN0, X_IN1)} | {MAT_WALL}")

    # 前後端牆兩側隔板（依 P2 B-2 / P3 A-2，位於 x=185 / L-185，中央留出 1290 mm 寬端門通道）
    end_h = H_INT
    end_w = (1190.0 - 645.0)  # 每側寬 545 mm（|y| = 645..1190，低於全高內壁最小值 1195）
    for xi, xn in [(185.0, "F"), (L - 185.0, "B")]:
        for sgn, sn in [(1, "R"), (-1, "L")]:
            out.append(
                f"interior_endwall_{xn}{sn} = box(30.0, {end_w:.1f}, {end_h:.1f}, "
                f"at=({xi:.1f}, {sgn * (645.0 + end_w / 2.0):.1f}, {Z_FLOOR + end_h / 2.0:.1f})) | {MAT_WALL}"
            )
        # 端門門楣（中央上方 z = Z_FLOOR+2060 .. Z_CEIL）
        out.append(
            f"interior_endheader_{xn} = box(30.0, 1290.0, 80.0, "
            f"at=({xi:.1f}, 0, {Z_CEIL - 40.0:.1f})) | {MAT_WALL}"
        )

    # =========================================================================
    # 3. 座椅（依 2026 未來車展示效果圖：懸臂式長椅，無踢腳封板）
    #    司機左手側（-Y）：前端 3 人座、中央 6 人座、後端 3 人座
    #    司機右手側（+Y）：前端 3 人座、中央 6 人座、後端 2 張單人座
    #    中央長椅靠車頭端 2 座為深藍博愛座
    # =========================================================================
    for sgn, sn in [(1, "R"), (-1, "L")]:
        _add_bench(out, f"mid_{sn}", sgn, 4945.0, 8095.0, pri=2)
        _add_bench(out, f"front_{sn}", sgn, 215.0, 1740.0)
    _add_bench(out, "rear_L", -1, L - 1740.0, L - 215.0)
    _add_bench(out, "rear_R_0", 1, 11480.0, 12060.0)
    _add_bench(out, "rear_R_1", 1, 12085.0, 12665.0)

    # 端部長椅靠門側：玻璃隔屏＋不鏽鋼扶手框
    for sgn, sn, xp in [(1, "FR", 1752.0), (-1, "FL", 1752.0), (-1, "BL", L - 1752.0)]:
        _add_partition(out, sn, sgn, xp)

    # +Y 後端單人座旁靠牆水平扶手
    wz = Z_FLOOR + 820.0
    wx0, wx1 = 10570.0, 11410.0
    wy = Y_WALL - 55.0
    out.append(f"interior_wc_rail_R = cyl(16, {wx1 - wx0:.1f}, axis=x, segs=16, at=({(wx0 + wx1) / 2.0:.1f}, {wy:.1f}, {wz:.1f})) | {MAT_POLE}")
    for bi, bx in enumerate([wx0 + 30.0, wx1 - 30.0]):
        out.append(f"interior_wc_brk_R{bi} = cyl(12, 58.0, axis=y, segs=12, at=({bx:.1f}, {Y_WALL - 29.0:.1f}, {wz:.1f})) | {MAT_POLE}")

    # =========================================================================
    # 4. 扶手與拉環（縱向扶手在車門處斷開；藍色拉環）
    # =========================================================================
    y_rail = 620.0
    z_rail = Z_FLOOR + 1930.0       # 2330.0
    hang_h = Z_CEIL - z_rail + 10.0
    rail_segs = [(300.0, 2600.0), (4265.0, 8775.0), (10440.0, L - 300.0)]
    for sgn, sn in [(1, "R"), (-1, "L")]:
        for ri, (rx0, rx1) in enumerate(rail_segs):
            out.append(
                f"interior_rail_long_{sn}{ri} = cyl(16, {rx1 - rx0:.1f}, axis=x, segs=18, "
                f"at=({(rx0 + rx1) / 2.0:.1f}, {sgn * y_rail:.1f}, {z_rail:.1f})) | {MAT_POLE}"
            )
            for hi, hx in enumerate([rx0 + 60.0, (rx0 + rx1) / 2.0, rx1 - 60.0]):
                out.append(
                    f"interior_rail_hang_{sn}{ri}{hi} = cyl(13, {hang_h:.1f}, axis=z, segs=12, "
                    f"at=({hx:.1f}, {sgn * y_rail:.1f}, {z_rail + hang_h / 2.0 - 5.0:.1f})) | {MAT_POLE}"
                )

    # 門區橫向扶手桿（每門 2 根，各以 2 支吊柱固定於天花板）
    door_cross_xs = []
    for di, (dx0, dx1) in enumerate(DOORS):
        dm = (dx0 + dx1) / 2.0
        for ci, cx in enumerate([dm - 380.0, dm + 380.0]):
            door_cross_xs.append(cx)
            out.append(
                f"interior_rail_door_{di}{ci} = cyl(15, {y_rail * 2.0 + 32.0:.1f}, axis=y, segs=16, "
                f"at=({cx:.1f}, 0, {z_rail:.1f})) | {MAT_POLE}"
            )
            for hi, hy in enumerate([-500.0, 500.0]):
                out.append(
                    f"interior_rail_door_hang_{di}{ci}{hi} = cyl(12, {hang_h:.1f}, axis=z, segs=12, "
                    f"at=({cx:.1f}, {hy:.1f}, {z_rail + hang_h / 2.0 - 5.0:.1f})) | {MAT_POLE}"
                )

    # 拉環：縱向扶手上的握把與扶手垂直（側視呈細長狀），門區握把面向車側（側視呈三角形）
    long_strap_xs = (
        [400.0 + 262.0 * i for i in range(9)]
        + [4400.0 + 250.0 * i for i in range(18)]
        + [L - 400.0 - 262.0 * i for i in range(9)]
    )
    for sgn, sn in [(1, "R"), (-1, "L")]:
        for si, x in enumerate(long_strap_xs):
            _add_strap(out, f"interior_strap_{sn}{si}", x, sgn * y_rail, z_rail, face_x=False)
    si = 0
    for cx in door_cross_xs:
        for yy in (-320.0, 0.0, 320.0):
            _add_strap(out, f"interior_strap_D{si}", cx, yy, z_rail, face_x=True)
            si += 1

    # 中央長椅立桿：兩端立桿（上方彎向牆面）＋長椅三等分處 2 支落地立桿
    y_pole = 740.0
    pole_h = H_INT + 6.0
    pole_z_mid = Z_FLOOR + pole_h / 2.0
    bx0, bx1 = 4945.0, 8095.0
    for sgn, sn in [(1, "R"), (-1, "L")]:
        pole_xs = [bx0 + 15.0, bx0 + (bx1 - bx0) / 3.0, bx0 + 2.0 * (bx1 - bx0) / 3.0, bx1 - 15.0]
        for pi, px in enumerate(pole_xs):
            out.append(
                f"interior_pole_v_{sn}{pi} = cyl(17, {pole_h:.1f}, axis=z, segs=16, "
                f"at=({px:.1f}, {sgn * y_pole:.1f}, {pole_z_mid:.1f})) | {MAT_POLE}"
            )
            out.append(
                f"interior_pole_top_{sn}{pi} = cyl(14, {y_pole - y_rail + 16.0:.1f}, axis=y, segs=12, "
                f"at=({px:.1f}, {sgn * (y_pole + y_rail) / 2.0:.1f}, {z_rail:.1f})) | {MAT_POLE}"
            )
        for ei, px in enumerate([pole_xs[0], pole_xs[-1]]):
            out.append(
                f"interior_pole_arm_{sn}{ei} = cyl(15, {Y_WALL - y_pole:.1f}, axis=y, segs=12, "
                f"at=({px:.1f}, {sgn * (Y_WALL + y_pole) / 2.0:.1f}, {Z_FLOOR + 1000.0:.1f})) | {MAT_POLE}"
            )

    # 車門兩側靠牆直立扶手（距門緣 120 mm）
    for sgn, sn in [(1, "R"), (-1, "L")]:
        k = 0
        for dx0, dx1 in DOORS:
            for gx in (dx0 - 120.0, dx1 + 120.0):
                gy = sgn * (Y_WALL - 48.0)
                out.append(f"interior_grab_{sn}{k} = cyl(14, 1100.0, axis=z, segs=14, at=({gx:.1f}, {gy:.1f}, {Z_FLOOR + 1005.0:.1f})) | {MAT_POLE}")
                for bi, bz in enumerate((Z_FLOOR + 500.0, Z_FLOOR + 1510.0)):
                    out.append(f"interior_grab_brk_{sn}{k}{bi} = cyl(10, 50.0, axis=y, segs=10, at=({gx:.1f}, {sgn * (Y_WALL - 24.0):.1f}, {bz:.1f})) | {MAT_POLE}")
                k += 1

    # =========================================================================
    # 5. 燈具（P4：車廂燈組、門側邊照明、間接照明）
    # =========================================================================
    # 5a. 車廂燈組：200 × 10795 × H50，x = 1122.5 .. 11917.5，|y| = 663.5 .. 863.5
    for sgn, sn in [(1, "R"), (-1, "L")]:
        out.append(
            f"interior_light_main_{sn} = box(10795.0, 200.0, 50.0, "
            f"at=({L / 2.0:.1f}, {sgn * 763.5:.1f}, {Z_CEIL + 20.0:.1f})) | {MAT_LIGHT}"
        )

    # 5b. 車門側綠色指示燈條（僅前門前緣、後門後緣；底距地板 650、高 1000）
    for sgn, sn in [(1, "R"), (-1, "L")]:
        for li, lx in enumerate([DOORS[0][0] - 14.0, DOORS[1][1] + 14.0]):
            out.append(
                f"interior_light_door_{sn}{li} = box(22.0, 30.0, 1000.0, "
                f"at=({lx:.1f}, {sgn * (Y_WALL - 18.0):.1f}, {Z_FLOOR + 650.0 + 500.0:.1f})) | {MAT_DOOR_LED}"
            )

    # 5c. 車廂間接照明：寬 36 × H18，位於 |y| = 1136.5 .. 1172.5，沿非車門段配置
    indirect_segs = [(400.0, 2682.0), (4182.0, 8858.0), (10358.0, 12640.0)]
    for sgn, sn in [(1, "R"), (-1, "L")]:
        for si, (ix0, ix1) in enumerate(indirect_segs):
            out.append(
                f"interior_light_indirect_{sn}{si} = box({ix1 - ix0:.1f}, 36.0, 18.0, "
                f"at=({(ix0 + ix1) / 2.0:.1f}, {sgn * 1154.5:.1f}, {z_eave - 12.0:.1f})) | {MAT_LIGHT}"
            )

    # =========================================================================
    # 6. 到站顯示器（P6：正面 1250 × 193、嵌入 72，安裝於車門上方斜面）
    # =========================================================================
    # 斜頂面從 (y=863.5, z=Z_CEIL) 至 (y=1136.5, z=z_eave)，斜面方向向量 (dy=273, dz=-265)
    dy_s, dz_s = 273.0, -(Z_CEIL - z_eave)
    ls = math.hypot(dy_s, dz_s)
    ty, tz = dy_s / ls, dz_s / ls     # 沿斜面向外下方單位向量
    ny, nz = -tz, ty                  # 垂直斜面向外上方（嵌入方向，ny>0, nz>0）
    # 顯示器正面中心取斜面中段
    cy_pis = 1000.0
    cz_pis = (Z_CEIL + z_eave) / 2.0
    pis_xs = [(2806.0, 4056.0), (8984.0, 10234.0)]  # P3 尺寸鏈精確寬 1250 mm

    for sgn, sn in [(1, "R"), (-1, "L")]:
        # 外框主體（寬 193 沿斜面，深 72 往外嵌入，微凸出斜面 6 mm 便於辨識）
        half_h = 193.0 / 2.0
        d_in, d_out = -6.0, 66.0  # 總厚 72.0 mm
        frame_yz = [
            (sgn * (cy_pis - half_h * ty + d_in * ny), cz_pis - half_h * tz + d_in * nz),
            (sgn * (cy_pis + half_h * ty + d_in * ny), cz_pis + half_h * tz + d_in * nz),
            (sgn * (cy_pis + half_h * ty + d_out * ny), cz_pis + half_h * tz + d_out * nz),
            (sgn * (cy_pis - half_h * ty + d_out * ny), cz_pis - half_h * tz + d_out * nz),
        ]
        # 畫面發光區（P6：1209.6 × 156.24，厚 4 mm 貼於正面內側）
        sh_h = 156.0 / 2.0
        sd0, sd1 = -9.0, -5.0
        scr_yz = [
            (sgn * (cy_pis - sh_h * ty + sd0 * ny), cz_pis - sh_h * tz + sd0 * nz),
            (sgn * (cy_pis + sh_h * ty + sd0 * ny), cz_pis + sh_h * tz + sd0 * nz),
            (sgn * (cy_pis + sh_h * ty + sd1 * ny), cz_pis + sh_h * tz + sd1 * nz),
            (sgn * (cy_pis - sh_h * ty + sd1 * ny), cz_pis - sh_h * tz + sd1 * nz),
        ]
        for pi, (px0, px1) in enumerate(pis_xs):
            out.append(f"interior_pis_{sn}{pi} = {_extrude_x(frame_yz, px0, px1)} | {MAT_PIS_FRAME}")
            out.append(f"interior_pis_scr_{sn}{pi} = {_extrude_x(scr_yz, px0 + 20.0, px1 - 20.0)} | {MAT_PIS_SCR}")

    # =========================================================================
    # 7. 海報顯示器（P6：301 × 512、嵌入 55；P3 底距地板 1198）
    # =========================================================================
    poster_xs = [(4481.0, 4782.0), (8258.0, 8559.0)]  # P3 尺寸鏈精確寬 301 mm
    poster_zc = Z_FLOOR + 1198.0 + 512.0 / 2.0        # z = 1854.0 (1598..2110)
    for sgn, sn in [(1, "R"), (-1, "L")]:
        # 主體厚 55 mm（|y| = 1207..1262，貼齊內壁 1265 不穿模，螢幕面朝向走道）
        py_c = sgn * (Y_WALL - 55.0 / 2.0)
        sy_c = sgn * (Y_WALL - 55.0 - 2.0)
        for pi, (px0, px1) in enumerate(poster_xs):
            pxc = (px0 + px1) / 2.0
            out.append(
                f"interior_poster_{sn}{pi} = box(301.0, 55.0, 512.0, "
                f"at=({pxc:.1f}, {py_c:.1f}, {poster_zc:.1f})) | {MAT_DISP_FRAME}"
            )
            out.append(
                f"interior_poster_scr_{sn}{pi} = box(271.0, 4.0, 482.0, "
                f"at=({pxc:.1f}, {sy_c:.1f}, {poster_zc:.1f})) | {MAT_POSTER_SCR}"
            )

    # =========================================================================
    # 8. 滅火器箱（P5：220 × 560，上蓋 210 × 100 × H10；P3 底距地板 100，180° 對稱）
    # =========================================================================
    ext_specs = [
        (1, "R", 2061.0),           # P3 A-1：1951..2171
        (-1, "L", L - 2061.0),      # P3 A-3（180° 對稱）：10869..11089
    ]
    ext_z0 = Z_FLOOR + 100.0        # 500.0（此高度 livery 內壁 |y|=1220.4）
    ext_h = 560.0                   # 500..1060
    ext_y_wall = 1216.0             # 背板外緣 <= 1216 < 1220.4，全程零穿透
    for sgn, sn, exc in ext_specs:
        # 凹槽外殼（U 形背板＋左右側板＋底板，整體包絡精確 220 × 100 × 560，向走道突出至 ext_y_wall-100）
        ey_back = sgn * (ext_y_wall - 10.0)     # 背板中心（厚 20 mm）
        ey_mid = sgn * (ext_y_wall - 50.0)      # 整體 Y 中心（覆蓋 1116..1216）
        out.append(f"_eb0 = box(220.0, 20.0, {ext_h:.1f}, at=({exc:.1f}, {ey_back:.1f}, {ext_z0 + ext_h / 2.0:.1f}))")
        out.append(f"_eb1 = box(14.0, 100.0, {ext_h:.1f}, at=({exc - 103.0:.1f}, {ey_mid:.1f}, {ext_z0 + ext_h / 2.0:.1f}))")
        out.append(f"_eb2 = box(14.0, 100.0, {ext_h:.1f}, at=({exc + 103.0:.1f}, {ey_mid:.1f}, {ext_z0 + ext_h / 2.0:.1f}))")
        out.append(f"_eb3 = box(220.0, 100.0, 14.0, at=({exc:.1f}, {ey_mid:.1f}, {ext_z0 + 7.0:.1f}))")
        out.append(f"interior_ext_box_{sn} = _eb0 | union(_eb1) | union(_eb2) | union(_eb3) | {MAT_EXT_BOX}")

        # 滅火器上蓋（P5：210 × 100 × H10）
        out.append(
            f"interior_ext_lid_{sn} = box(210.0, 100.0, 10.0, "
            f"at=({exc:.1f}, {ey_mid:.1f}, {ext_z0 + ext_h - 5.0:.1f})) | {MAT_EXT_BOX}"
        )

        # 內部紅色滅火器瓶身＋閥頭（放於箱內底部上方，正面清楚可見）
        by = sgn * (ext_y_wall - 82.0)
        out.append(
            f"interior_ext_bottle_{sn} = cyl(60.0, 390.0, axis=z, segs=20, "
            f"at=({exc:.1f}, {by:.1f}, {ext_z0 + 16.0 + 195.0:.1f})) | {MAT_EXT_RED}"
        )
        out.append(
            f"interior_ext_valve_{sn} = cyl(24.0, 65.0, axis=z, segs=12, "
            f"at=({exc:.1f}, {by:.1f}, {ext_z0 + 16.0 + 390.0 + 30.0:.1f})) | {MAT_EXT_DARK}"
        )

    # =========================================================================
    # 9. 緊急通話器＋火警按鈕（效果圖：紅色底板 110×400、上方紅色小盒；P5 通話器 68×70×213）
    #    -Y 前門前側、+Y 前門前側、+Y 後門後側
    # =========================================================================
    for k, (sgn, icx) in enumerate([(-1, 2427.0), (1, 2427.0), (1, 10613.0)]):
        sn = f"{'R' if sgn > 0 else 'L'}{k}"
        out.append(
            f"interior_alarm_plate_{sn} = box(110.0, 14.0, 400.0, "
            f"at=({icx:.1f}, {sgn * (Y_WALL - 7.0):.1f}, {Z_FLOOR + 1300.0:.1f})) | {MAT_ALARM}"
        )
        out.append(
            f"interior_intercom_{sn} = box(68.0, 30.0, 213.0, "
            f"at=({icx:.1f}, {sgn * (Y_WALL - 28.0):.1f}, {Z_FLOOR + 1250.0:.1f})) | {MAT_INTERCOM}"
        )
        out.append(
            f"interior_intercom_btn_{sn} = cyl(14.0, 10.0, axis=y, segs=16, "
            f"at=({icx:.1f}, {sgn * (Y_WALL - 47.0):.1f}, {Z_FLOOR + 1420.0:.1f})) | {MAT_RED_BTN}"
        )
        out.append(
            f"interior_alarm_box_{sn} = box(100.0, 60.0, 100.0, "
            f"at=({icx:.1f}, {sgn * (Y_WALL - 30.0):.1f}, {Z_FLOOR + 1620.0:.1f})) | {MAT_ALARM}"
        )

    # =========================================================================
    # 10. 車門內側：司機左手側（-Y）為不鏽鋼門扇＋大窗；司機右手側（+Y）為黑色封板
    # =========================================================================
    dz0, dz1 = Z_FLOOR + 1.0, 2205.0
    for di, (dx0, dx1) in enumerate(DOORS):
        mid = (dx0 + dx1) / 2.0
        rect = [(dx0, dz0), (dx1, dz0), (dx1, dz1), (dx0, dz1)]
        # +Y 黑色封板
        out.append(f"_r = {_side(rect, 1)}")
        out.append(f"interior_door_board_{di} = {_shell(-78, -96, dx0, dx1)} | intersect(_r) | {MAT_DOOR_BOARD}")
        # -Y 門扇內板（挖出門窗）
        out.append(f"_r = {_side(rect, -1)}")
        ops = f"{_shell(-78, -94, dx0, dx1)} | intersect(_r)"
        for j, (wx0, wx1) in enumerate(door_windows(dx0, dx1)):
            out.append(f"_dw{j} = {side_region(rrect(wx0, wx1, DWIN_Z0, DWIN_Z1, 90), -1800, 0)}")
            ops += f" | cut(_dw{j})"
        out.append(f"interior_door_panel_{di} = {ops} | {MAT_DOOR_PANEL}")
        # 門窗黑色膠條、門縫、把手
        for j, (wx0, wx1) in enumerate(door_windows(dx0, dx1)):
            out.append(f"_ro = {side_region(rrect(wx0 - 30, wx1 + 30, DWIN_Z0 - 30, DWIN_Z1 + 30, 120), -1800, 0)}")
            out.append(f"_ri = {side_region(rrect(wx0, wx1, DWIN_Z0, DWIN_Z1, 90), -1800, 0)}")
            out.append(f"interior_door_rubber_{di}{j} = {_shell(-76, -104, dx0, dx1)} | intersect(_ro) | cut(_ri) | {MAT_WIN_RUBBER}")
        out.append(f"_r = {side_region([(mid - 9, dz0), (mid + 9, dz0), (mid + 9, dz1), (mid - 9, dz1)], -1800, 0)}")
        out.append(f"interior_door_seam_{di} = {_shell(-76, -100, dx0, dx1)} | intersect(_r) | {MAT_WIN_RUBBER}")
        for j, hx in enumerate((mid - 75.0, mid + 75.0)):
            out.append(f"interior_door_handle_{di}{j} = box(22.0, 18.0, 130.0, at=({hx:.1f}, {-(Y_WALL - 40.0):.1f}, {Z_FLOOR + 910.0:.1f})) | {MAT_STEEL_TRIM}")

    # =========================================================================
    # 11. 側窗內側黑色膠條窗框（寬 45 mm，兩側）
    # =========================================================================
    for wi, (wx0, wx1) in enumerate(WINDOWS):
        for sgn, sn in [(1, "R"), (-1, "L")]:
            ys = (0, 1800) if sgn > 0 else (-1800, 0)
            out.append(f"_ro = {side_region(rrect(wx0 - 45, wx1 + 45, WIN_Z0 - 45, WIN_Z1 + 45, 137), *ys)}")
            out.append(f"_ri = {side_region(rrect(wx0, wx1, WIN_Z0, WIN_Z1, 92), *ys)}")
            out.append(f"interior_win_rubber_{sn}{wi} = {_shell(-76, -106, wx0 - 60, wx1 + 60)} | intersect(_ro) | cut(_ri) | {MAT_WIN_RUBBER}")

    # =========================================================================
    # 12. 車頭端側牆壁掛式空調室內機（兩側各一，白色機身＋藍色指示燈）
    # =========================================================================
    for sgn, sn in [(1, "R"), (-1, "L")]:
        ax0, ax1 = 230.0, 900.0           # 沿車長 670 mm
        aw0, aw1 = 1030.0, 1258.0         # 由內壁往走道突出 228 mm
        az0, az1 = 1990.0, 2262.0         # 高 272 mm，頂緣低於檐板 2275
        out.append(
            f"interior_ac_{sn} = box({ax1 - ax0:.1f}, {aw1 - aw0:.1f}, {az1 - az0:.1f}, "
            f"at=({(ax0 + ax1) / 2.0:.1f}, {sgn * (aw0 + aw1) / 2.0:.1f}, {(az0 + az1) / 2.0:.1f})) | {MAT_AC}"
        )
        out.append(
            f"interior_ac_vent_{sn} = box({ax1 - ax0 - 60.0:.1f}, 8.0, 24.0, "
            f"at=({(ax0 + ax1) / 2.0:.1f}, {sgn * (aw0 - 2.0):.1f}, {az0 + 28.0:.1f})) | {MAT_EXT_DARK}"
        )
        out.append(
            f"interior_ac_led_{sn} = box(110.0, 6.0, 12.0, "
            f"at=({(ax0 + ax1) / 2.0 + 120.0:.1f}, {sgn * (aw0 - 2.0):.1f}, {az0 + 85.0:.1f})) | {MAT_AC_LED}"
        )

    # =========================================================================
    # 13. 車頭觀景區（無人駕駛，透過透明擋風玻璃可看到）：地板與前方控制台
    # =========================================================================
    out.append(f"interior_cab_floor = box(1245.0, 2200.0, 10.0, at=({(-1290.0 - 45.0) / 2.0:.1f}, 0, 476.0)) | {MAT_FLOOR}")
    out.append(f"interior_cab_console = box(300.0, 1600.0, 560.0, at=(-930.0, 0, 762.0)) | {MAT_DISP_FRAME}")
    out.append(f"interior_cab_console_top = box(310.0, 1610.0, 16.0, at=(-930.0, 0, 1050.0)) | {MAT_EXT_DARK}")
    return out
