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
from common import L, fmt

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
MAT_SEAT = 'mat("int_seat", color=(0.12,0.46,0.78), roughness=0.42)'
MAT_SEAT_PRI = 'mat("int_seat_priority", color=(0.06,0.22,0.52), roughness=0.42)'
MAT_SEAT_BASE = 'mat("int_seat_base", color=(0.76,0.77,0.78), roughness=0.5)'
MAT_POLE = 'mat("int_pole", color=(0.78,0.80,0.82), metallic=0.9, roughness=0.22)'
MAT_STRAP = 'mat("int_strap", color=(0.85,0.86,0.87), roughness=0.55)'
MAT_LIGHT = 'mat("int_light", color=(1.0,0.99,0.96), emissive=(0.95,0.96,1.0), emissive_strength=2.0, roughness=0.2)'
MAT_DISP_FRAME = 'mat("int_disp_frame", color=(0.12,0.13,0.15), metallic=0.3, roughness=0.35)'
MAT_PIS_SCR = 'mat("int_pis_screen", color=(0.08,0.10,0.12), emissive=(0.95,0.55,0.12), emissive_strength=1.2, roughness=0.25)'
MAT_POSTER_SCR = 'mat("int_poster_screen", color=(0.85,0.90,0.96), emissive=(0.55,0.72,0.90), emissive_strength=0.6, roughness=0.25)'
MAT_EXT_BOX = 'mat("int_ext_box", color=(0.74,0.75,0.76), roughness=0.5)'
MAT_EXT_RED = 'mat("int_ext_red", color=(0.82,0.08,0.06), metallic=0.2, roughness=0.35)'
MAT_EXT_DARK = 'mat("int_ext_dark", color=(0.12,0.12,0.13), roughness=0.45)'
MAT_INTERCOM = 'mat("int_intercom", color=(0.72,0.74,0.76), metallic=0.8, roughness=0.3)'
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
        (y_front, Z_FLOOR + 372.0),
        (y_back, Z_FLOOR + 372.0),
        (y_back, Z_FLOOR + 815.0),
        (y_back_top_in, Z_FLOOR + 815.0),
        (y_back_bot_in, Z_FLOOR + 429.0),
        (y_front + 18.0, Z_FLOOR + 429.0),
        (y_front, Z_FLOOR + 412.0),
    ]
    return [(sgn * y, z) for (y, z) in pts]


def _seat_side_panel_yz(sgn):
    """座椅兩端側封板輪廓（P5：座椅外掛後封上側板，下緣順應車壁收窄避免穿透內殼）。"""
    y_front = Y_SEAT_BACK - 490.0  # 745
    y_kick = Y_SEAT_BACK - 430.0   # 805
    pts = [
        (y_kick, Z_FLOOR),
        (Y_BASE_BACK, Z_FLOOR),
        (1240.0, Z_FLOOR + 260.0),      # z=660 處內壁 1245.2
        (1252.0, Z_FLOOR + 835.0),      # z=1235 處內壁 1265.0
        (Y_SEAT_BACK - 105.0, Z_FLOOR + 835.0),
        (y_front, Z_FLOOR + 435.0),
        (y_front, Z_FLOOR + 355.0),
    ]
    return [(sgn * y, z) for (y, z) in pts]


def _add_seat_unit(out, tag, sgn, x0, x1, priority_sides):
    """建立一組座椅（含踢腳封板、背後 9mm 補板、兩端側板、一般座與博愛座分色）。
    priority_sides: 集合，可含 'L'（x0 端 1 座為深藍博愛座）、'R'（x1 端 1 座為深藍博愛座）。
    """
    panel_t = 28.0
    ix0, ix1 = x0 + panel_t, x1 - panel_t
    span = ix1 - ix0

    # 1. 底座踢腳封板（dz = 0..372，後緣控制在 Y_BASE_BACK=1198 內以避開下收車壁）
    base_y0 = Y_SEAT_BACK - 420.0   # 815
    base_y1 = Y_BASE_BACK           # 1198
    base_d = base_y1 - base_y0      # 383 mm
    base_yc = sgn * (base_y0 + base_y1) / 2.0
    out.append(
        f"interior_seat_base_{tag} = box({span:.1f}, {base_d:.1f}, 372.0, "
        f"at=({(ix0 + ix1) / 2.0:.1f}, {base_yc:.1f}, {Z_FLOOR + 186.0:.1f})) | {MAT_SEAT_BASE}"
    )

    # 2. 背後 9mm 封板（P5：木作 9mm 補座椅斜差，位於 z=772..1217，y=1235..1245 < 1249.8）
    shim_yc = sgn * (Y_SEAT_BACK + 5.0)
    out.append(
        f"interior_seat_shim_{tag} = box({span:.1f}, 10.0, 445.0, "
        f"at=({(ix0 + ix1) / 2.0:.1f}, {shim_yc:.1f}, {Z_FLOOR + 595.0:.1f})) | {MAT_SEAT_BASE}"
    )

    # 3. 座椅本體分段（深藍博愛座與亮藍一般座）
    n_seats = 6 if span > 2000.0 else 2
    seat_w = span / n_seats
    prof = _seat_profile_yz(sgn)
    gap = 4.0  # 分色座間細縫，避免共面
    segs = []
    if 'L' in priority_sides and 'R' in priority_sides and n_seats >= 3:
        segs.append(("priL", ix0, ix0 + seat_w - gap / 2, MAT_SEAT_PRI))
        segs.append(("main", ix0 + seat_w + gap / 2, ix1 - seat_w - gap / 2, MAT_SEAT))
        segs.append(("priR", ix1 - seat_w + gap / 2, ix1, MAT_SEAT_PRI))
    elif 'L' in priority_sides and n_seats >= 2:
        segs.append(("priL", ix0, ix0 + seat_w - gap / 2, MAT_SEAT_PRI))
        segs.append(("main", ix0 + seat_w + gap / 2, ix1, MAT_SEAT))
    elif 'R' in priority_sides and n_seats >= 2:
        segs.append(("main", ix0, ix1 - seat_w - gap / 2, MAT_SEAT))
        segs.append(("priR", ix1 - seat_w + gap / 2, ix1, MAT_SEAT_PRI))
    else:
        segs.append(("main", ix0, ix1, MAT_SEAT))

    for sub, sx0, sx1, mat in segs:
        out.append(f"interior_seat_{tag}_{sub} = {_extrude_x(prof, sx0, sx1)} | {mat}")

    # 4. 兩端側封板（P5）
    sp = _seat_side_panel_yz(sgn)
    out.append(f"interior_seat_side_{tag}_L = {_extrude_x(sp, x0, ix0)} | {MAT_SEAT_BASE}")
    out.append(f"interior_seat_side_{tag}_R = {_extrude_x(sp, ix1, x1)} | {MAT_SEAT_BASE}")


def _add_handstrap_group(out, name, positions, z_rail, axis_along_x=True):
    """以 union 合併同排拉環為單一合法封閉零件群組（或逐一組合吊帶＋握把）。
    每個拉環：吊帶 16×8×135 + 實心梯形圓角/矩形握把外框（四條明確重疊 4mm 的邊框，確保 watertight）。
    """
    # 注意：Sculta 的 union 若對不相交體合併，測試是否 watertight；為確保極致乾淨與速度，
    # 每個拉環由吊帶 + 握把（extrude2d 一體封閉或 4 條重疊 box），此處先用獨立小零件命名或分群。
    # 實作上以吊帶 + 梯形中空握把（4 邊明確重疊 4 mm）union 成單一拉環，每拉環 1 個具名實體，
    # 60 個簡單 union 速度極快且零布林風險。
    for idx, (x, y) in enumerate(positions):
        z_top = z_rail - 8.0
        z_strap_c = z_top - 62.0          # 吊帶長 132 mm (z_top+4 .. z_top-128)
        z_ring_top = z_top - 122.0        # 與吊帶重疊 6 mm
        z_ring_bot = z_ring_top - 102.0   # 握把高 102 mm（總垂長 ~232 mm，底高 dz≈1698）
        z_ring_mid = (z_ring_top + z_ring_bot) / 2.0
        w_ring = 96.0                     # 握把寬 96 mm
        bar_t = 16.0                      # 握把截面厚 16 mm
        if axis_along_x:
            # 握把平展於 XZ 平面（與縱向扶手平行）
            s_strap = f"box(18, 8, 136, at=({x:.1f}, {y:.1f}, {z_strap_c:.1f}))"
            s_top = f"box({w_ring:.1f}, {bar_t:.1f}, {bar_t:.1f}, at=({x:.1f}, {y:.1f}, {z_ring_top:.1f}))"
            s_bot = f"box({w_ring:.1f}, {bar_t:.1f}, {bar_t:.1f}, at=({x:.1f}, {y:.1f}, {z_ring_bot:.1f}))"
            s_l = f"box({bar_t:.1f}, {bar_t:.1f}, 110, at=({x - (w_ring - bar_t) / 2.0:.1f}, {y:.1f}, {z_ring_mid:.1f}))"
            s_r = f"box({bar_t:.1f}, {bar_t:.1f}, 110, at=({x + (w_ring - bar_t) / 2.0:.1f}, {y:.1f}, {z_ring_mid:.1f}))"
        else:
            # 握把平展於 YZ 平面（與門區橫向扶手平行）
            s_strap = f"box(8, 18, 136, at=({x:.1f}, {y:.1f}, {z_strap_c:.1f}))"
            s_top = f"box({bar_t:.1f}, {w_ring:.1f}, {bar_t:.1f}, at=({x:.1f}, {y:.1f}, {z_ring_top:.1f}))"
            s_bot = f"box({bar_t:.1f}, {w_ring:.1f}, {bar_t:.1f}, at=({x:.1f}, {y:.1f}, {z_ring_bot:.1f}))"
            s_l = f"box({bar_t:.1f}, {bar_t:.1f}, 110, at=({x:.1f}, {y - (w_ring - bar_t) / 2.0:.1f}, {z_ring_mid:.1f}))"
            s_r = f"box({bar_t:.1f}, {bar_t:.1f}, 110, at=({x:.1f}, {y + (w_ring - bar_t) / 2.0:.1f}, {z_ring_mid:.1f}))"
        out.append(f"_st0 = {s_strap}")
        out.append(f"_st1 = {s_top}")
        out.append(f"_st2 = {s_bot}")
        out.append(f"_st3 = {s_l}")
        out.append(f"_st4 = {s_r}")
        out.append(f"{name}_{idx} = _st0 | union(_st1) | union(_st2) | union(_st3) | union(_st4) | {MAT_STRAP}")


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
    # 3. 座椅（P3、P5：中央 6 人座長椅 ×2 + 端部 2 人座短椅 ×2，180° 對稱）
    # =========================================================================
    # 兩側中央 6 人座長椅（x = 4945..8095，總長 3150 mm，兩端各 1 深藍博愛座）
    for sgn, sn in [(1, "R"), (-1, "L")]:
        _add_seat_unit(out, f"mid_{sn}", sgn, 4945.0, 8095.0, {'L', 'R'})

    # 端部 2 人座短椅（180° 對稱：+Y 側在後端窗下，-Y 側在前端窗下，靠門側為博愛座）
    _add_seat_unit(out, "end_R", 1, 11360.0, 12480.0, {'L'})
    _add_seat_unit(out, "end_L", -1, 560.0, 1680.0, {'R'})

    # 無座椅端區（輪椅/站立區）靠牆水平靠背扶手（+Y 前端窗下、-Y 後端窗下）
    for sgn, sn, wx0, wx1 in [(1, "R", 620.0, 1620.0), (-1, "L", 11420.0, 12420.0)]:
        wy = sgn * (Y_WALL - 55.0)
        wz = Z_FLOOR + 850.0
        out.append(f"interior_wc_rail_{sn} = cyl(16, {wx1 - wx0:.1f}, axis=x, segs=16, at=({(wx0 + wx1) / 2.0:.1f}, {wy:.1f}, {wz:.1f})) | {MAT_POLE}")
        for bi, bx in enumerate([wx0 + 60.0, wx1 - 60.0]):
            out.append(f"interior_wc_brk_{sn}{bi} = cyl(12, 58.0, axis=y, segs=12, at=({bx:.1f}, {sgn * (Y_WALL - 29.0):.1f}, {wz:.1f})) | {MAT_POLE}")

    # =========================================================================
    # 4. 扶手與拉環（P1、P3：縱向水平桿、門區橫桿、垂直立桿、拉環）
    # =========================================================================
    y_rail = 620.0
    z_rail = Z_FLOOR + 1930.0       # 2330.0
    rail_x0, rail_x1 = 450.0, L - 450.0
    hang_h = Z_CEIL - z_rail + 10.0  # 220 mm，嵌入平頂板內 10 mm

    for sgn, sn in [(1, "R"), (-1, "L")]:
        # 縱向水平扶手桿（貫穿車廂）
        out.append(
            f"interior_rail_long_{sn} = cyl(16, {rail_x1 - rail_x0:.1f}, axis=x, segs=18, "
            f"at=({(rail_x0 + rail_x1) / 2.0:.1f}, {sgn * y_rail:.1f}, {z_rail:.1f})) | {MAT_POLE}"
        )
        # 縱向扶手桿頂部垂直吊掛支撐柱（沿車長分佈）
        for hi, hx in enumerate([520.0, 1750.0, 2600.0, 4260.0, 6520.0, 8780.0, 10440.0, 11290.0, 12520.0]):
            out.append(
                f"interior_rail_hang_{sn}{hi} = cyl(13, {hang_h:.1f}, axis=z, segs=12, "
                f"at=({hx:.1f}, {sgn * y_rail:.1f}, {z_rail + hang_h / 2.0 - 5.0:.1f})) | {MAT_POLE}"
            )

    # 門區橫向扶手桿（每門 2 根，連結左右縱向扶手桿）
    door_cross_xs = []
    for di, (dx0, dx1) in enumerate(DOORS):
        dm = (dx0 + dx1) / 2.0
        for ci, cx in enumerate([dm - 420.0, dm + 420.0]):
            door_cross_xs.append(cx)
            out.append(
                f"interior_rail_door_{di}{ci} = cyl(15, {y_rail * 2.0:.1f}, axis=y, segs=16, "
                f"at=({cx:.1f}, 0, {z_rail:.1f})) | {MAT_POLE}"
            )

    # 垂直立桿（中央長椅 4 根/側 + 短椅 2 根/側，位於座椅前緣 |y|=740）
    y_pole = 740.0
    pole_h = H_INT + 6.0  # 從地板面貫穿至平頂
    pole_z_mid = Z_FLOOR + pole_h / 2.0
    for sgn, sn in [(1, "R"), (-1, "L")]:
        pole_xs = [4960.0, 5880.0, 7160.0, 8080.0]
        if sgn > 0:
            pole_xs += [11375.0, 12465.0]
        else:
            pole_xs += [575.0, 1665.0]
        for pi, px in enumerate(pole_xs):
            out.append(
                f"interior_pole_v_{sn}{pi} = cyl(17, {pole_h:.1f}, axis=z, segs=16, "
                f"at=({px:.1f}, {sgn * y_pole:.1f}, {pole_z_mid:.1f})) | {MAT_POLE}"
            )
            # 上段短橫桿連結至縱向扶手桿（|y| = 620..740）
            out.append(
                f"interior_pole_top_{sn}{pi} = cyl(14, {y_pole - y_rail + 16.0:.1f}, axis=y, segs=12, "
                f"at=({px:.1f}, {sgn * (y_pole + y_rail) / 2.0:.1f}, {z_rail:.1f})) | {MAT_POLE}"
            )
        # 座椅兩端側板上緣加設連接至牆壁之斜/橫護桿（dz = 835）
        end_pole_xs = [4960.0, 8080.0] + ([11375.0, 12465.0] if sgn > 0 else [575.0, 1665.0])
        for ei, px in enumerate(end_pole_xs):
            out.append(
                f"interior_pole_arm_{sn}{ei} = cyl(15, {Y_WALL - y_pole:.1f}, axis=y, segs=12, "
                f"at=({px:.1f}, {sgn * (Y_WALL + y_pole) / 2.0:.1f}, {Z_FLOOR + 835.0:.1f})) | {MAT_POLE}"
            )

    # 拉環（沿兩側縱向扶手桿 + 門區橫桿排列）
    long_strap_xs = (
        [680.0, 1030.0, 1380.0, 1730.0, 2080.0, 2430.0]
        + [4620.0, 4970.0, 5320.0, 5670.0, 6020.0, 6370.0, 6720.0, 7070.0, 7420.0, 7770.0, 8120.0, 8470.0]
        + [10610.0, 10960.0, 11310.0, 11660.0, 12010.0, 12360.0]
    )
    for sgn, sn in [(1, "R"), (-1, "L")]:
        pts = [(x, sgn * y_rail) for x in long_strap_xs]
        _add_handstrap_group(out, f"interior_strap_{sn}", pts, z_rail, axis_along_x=True)

    door_strap_pts = [(cx, yy) for cx in door_cross_xs for yy in (-320.0, 0.0, 320.0)]
    _add_handstrap_group(out, "interior_strap_D", door_strap_pts, z_rail, axis_along_x=False)

    # =========================================================================
    # 5. 燈具（P4：車廂燈組、門側邊照明、間接照明）
    # =========================================================================
    # 5a. 車廂燈組：200 × 10795 × H50，x = 1122.5 .. 11917.5，|y| = 663.5 .. 863.5
    for sgn, sn in [(1, "R"), (-1, "L")]:
        out.append(
            f"interior_light_main_{sn} = box(10795.0, 200.0, 50.0, "
            f"at=({L / 2.0:.1f}, {sgn * 763.5:.1f}, {Z_CEIL + 20.0:.1f})) | {MAT_LIGHT}"
        )

    # 5b. 門側邊照明：50 × 50 × H1000，底距地板 650 mm（z = Z_FLOOR+650 .. +1650）
    # 位於兩車門開口左右兩側門柱（距開口緣 30 mm，貼合內壁 |y|=1208..1258 < 1260.9，完全在內腔內）
    door_light_xs = [2627.0, 4237.0, 8803.0, 10413.0]
    for sgn, sn in [(1, "R"), (-1, "L")]:
        for li, lx in enumerate(door_light_xs):
            out.append(
                f"interior_light_door_{sn}{li} = box(50.0, 50.0, 1000.0, "
                f"at=({lx:.1f}, {sgn * (Y_WALL - 29.0):.1f}, {Z_FLOOR + 650.0 + 500.0:.1f})) | {MAT_LIGHT}"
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
            out.append(f"interior_pis_{sn}{pi} = {_extrude_x(frame_yz, px0, px1)} | {MAT_DISP_FRAME}")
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
    # 9. 緊急通話器（P5：68 × 70 × 213；P3 底距地板 1100，180° 對稱）
    # =========================================================================
    ic_specs = [
        (1, "R", 10613.0),          # P3 A-1：10579..10647
        (-1, "L", L - 10613.0),     # P3 A-3（180° 對稱）：2393..2461
    ]
    ic_zc = Z_FLOOR + 1100.0 + 213.0 / 2.0  # 1606.5 (1500..1713)
    for sgn, sn, icx in ic_specs:
        # 機體 68 × 70 × 213（|y| = 1192..1262，貼齊內壁 1265 零穿透）
        icy = sgn * (Y_WALL - 70.0 / 2.0)
        out.append(
            f"interior_intercom_{sn} = box(68.0, 70.0, 213.0, "
            f"at=({icx:.1f}, {icy:.1f}, {ic_zc:.1f})) | {MAT_INTERCOM}"
        )
        # 紅色通話按鈕
        out.append(
            f"interior_intercom_btn_{sn} = cyl(14.0, 10.0, axis=y, segs=16, "
            f"at=({icx:.1f}, {sgn * (Y_WALL - 70.0 - 4.0):.1f}, {ic_zc - 38.0:.1f})) | {MAT_RED_BTN}"
        )

    return out
