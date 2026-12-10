"""車身與側面塗裝（負責：livery 工作代理）。零件前綴：livery_

範圍：中空白色車身殼（壁厚 80 mm、前後端牆厚 80 mm，貫穿側窗與門窗開口）、
側面黑色窗帶（車頭駕駛室後方 V 形下折）、上下藍色飾條、車頭側面黑區與圓角三角窗、
車頂灰帶、半透明側窗與 50 mm 膠條窗框、雙扇車門（含貫穿式半透明窄窗與門縫）、
車頂四面斜坡空調罩。

參考：refs/P1_平面配置圖.jpg、refs/P2_立面圖B.jpg、refs/效果圖.jpg、refs/車頭外觀圖.jpg
內裝淨空契約（與 interior 共用）：
- 內腔 X：80 .. 12960（前後端牆各 80 mm）
- 內腔斷面：offset(BODY, -80)（底 z=380、側壁 |y|=1265、內頂 z=2778）
- 所有外層塗裝貼皮皆為薄殼（不侵入內腔），窗洞貫穿並嵌半透明玻璃。
"""
import math
from common import (L, ZT, HW, BODY, NOSEP, WHITE, BLACK, BLUE, GLASS, DOOR, ROOF,
                    offset, fmt, body_extrude, side_region, front_region, rrect, skin)
from parts.nose import X_front

WALL_T = 80.0                                                 # 側壁與頂底壁厚（mm）
END_T = 80.0                                                  # 前後端牆厚（mm，對齊 P3）
WIN_Z0, WIN_Z1 = 1285, 1995                                   # 側窗淨玻上下緣（P2/P5：淨高 710、外框底距車底 935、外高 810）
DOOR_Z0, DOOR_Z1 = 330, 2205                                  # 車門上下緣（P2：門高 1875）
DWIN_Z0, DWIN_Z1 = 1220, 2065                                 # 車門大窗上下緣（依 2026 未來車展示內裝效果圖）
WINDOWS = [(602, 1602), (5620, 7420), (L - 1602, L - 602)]    # P2：兩端 1000、中央 1800
DOORS = [(2682, 4182), (L - 4182, L - 2682)]                  # P1：距車端 2682、寬 1500

# 半透明車窗玻璃（供外部透視車廂內裝）、立體膠條窗框與清晰可辨之車側三角窗玻璃
CLEAR_GLASS = 'mat("glass_clear", color=(0.14,0.20,0.28), metallic=0.15, roughness=0.06, alpha=0.30)'
WIN_FRAME = 'mat("win_frame", color=(0.12,0.13,0.15), metallic=0.25, roughness=0.45)'
TRIWIN_GLASS = 'mat("triwin_glass", color=(0.36,0.46,0.58), metallic=0.30, roughness=0.08)'


def door_windows(x0, x1):
    """雙扇門各一扇大窗（外側留 45、門縫側留 115 mm）；只在司機左手側（-Y）開窗，右手側為封板。"""
    mid = (x0 + x1) / 2
    return [(x0 + 45, mid - 115), (mid + 115, x1 - 45)]


def corner_x(z):
    """車頭側面 A 柱基準位置（車頭曲面在車側的 X）。"""
    return X_front(HW - 5, z)


def body_shell(d_out, d_in, x0=0, x1=L, profile=BODY):
    """沿 X 擠出之薄殼基底（外偏移 d_out、內洞偏移 d_in），絕不侵入車廂內腔。"""
    outer = [(z, y) for (y, z) in (profile if not d_out else offset(profile, d_out))]
    inner = [(z, y) for (y, z) in (profile if not d_in else offset(profile, d_in))]
    return f"extrude2d({fmt(outer)}, {-x1}, {-x0}, holes=[{fmt(inner)}]) | rot(0,-90,0)"


def rounded_poly(pts, r=25, n=4):
    """將凸多邊形頂點做圓角處理，避免尖銳轉角與自我交錯。"""
    out = []
    m = len(pts)
    for i in range(m):
        p0, p1, p2 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m]
        v1 = (p0[0] - p1[0], p0[1] - p1[1])
        v2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        u1, u2 = (v1[0] / l1, v1[1] / l1), (v2[0] / l2, v2[1] / l2)
        dot = max(-0.999, min(0.999, u1[0] * u2[0] + u1[1] * u2[1]))
        half = math.acos(dot) / 2
        d = min(r / math.tan(half), l1 * 0.4, l2 * 0.4)
        rr = d * math.tan(half)
        t1 = (p1[0] + u1[0] * d, p1[1] + u1[1] * d)
        t2 = (p1[0] + u2[0] * d, p1[1] + u2[1] * d)
        bx, by = u1[0] + u2[0], u1[1] + u2[1]
        bl = math.hypot(bx, by)
        dc = rr / math.sin(half)
        cx, cy = p1[0] + bx / bl * dc, p1[1] + by / bl * dc
        a1 = math.atan2(t1[1] - cy, t1[0] - cx)
        a2 = math.atan2(t2[1] - cy, t2[0] - cx)
        da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
        for k in range(n + 1):
            a = a1 + da * k / n
            out.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return out


def build():
    out = []

    # 1. 中空白色車身殼（內壁 offset -80，兩端端牆厚 80）並挖除側窗與門窗開口
    inner_poly = [(z, y) for (y, z) in offset(BODY, -WALL_T)]
    out.append(f"_inner_cav = extrude2d({fmt(inner_poly)}, {-(L - END_T)}, {-END_T}) | rot(0,-90,0)")

    cut_exprs = []
    for x0, x1 in WINDOWS:
        cut_exprs.append(side_region(rrect(x0, x1, WIN_Z0, WIN_Z1, 92), -1800, 1800))
    for x0, x1 in DOORS:
        for wx0, wx1 in door_windows(x0, x1):
            cut_exprs.append(side_region(rrect(wx0, wx1, DWIN_Z0, DWIN_Z1, 90), -1800, 0))

    for idx, expr in enumerate(cut_exprs):
        out.append(f"_wcut{idx} = {expr}")

    # 前端牆開口：通往車頭觀景區（寬 1290、高 400..2275，對齊客室端牆開口）
    out.append("_front_pass = box(200, 1290, 1875, at=(40, 0, 1337.5))")
    body_ops = f"{body_extrude()} | cut(_inner_cav) | cut(_front_pass)"
    for idx in range(len(cut_exprs)):
        body_ops += f" | cut(_wcut{idx})"
    out.append(f"livery_body = {body_ops} | {WHITE} | smooth(40)")

    # 2. 車身黑色窗帶（薄殼 -2..+6，前端斜線上承車頭 V 形下折於 x=0 處 z=1006.55 無縫銜接）
    band = [(-10, 1001.03), (260, 1150), (L + 50, 1150), (L + 50, 2390), (-10, 2390)]
    out.append(f"_r = {side_region(band)}")
    band_ops = f"{body_shell(6, -2)} | intersect(_r)"
    for idx in range(len(cut_exprs)):
        band_ops += f" | cut(_wcut{idx})"
    out.append(f"livery_band = {band_ops} | {BLACK} | smooth(40)")

    # 3. 車身藍色下飾條（薄殼 +2..+10，沿黑色窗帶下緣並在車門處斷開避免重疊）
    stripe = [(-10, 946.03), (260, 1095), (L + 50, 1095), (L + 50, 1158), (260, 1158), (-10, 1009.03)]
    out.append(f"_r = {side_region(stripe)}")
    stripe_ops = f"{body_shell(10, 2)} | intersect(_r)"
    for j, (x0, x1) in enumerate(DOORS):
        out.append(f"_dcut{j} = {side_region([(x0 - 2, 300), (x1 + 2, 300), (x1 + 2, 2310), (x0 - 2, 2310)], -1800, 1800)}")
        stripe_ops += f" | cut(_dcut{j})"
    out.append(f"livery_stripe = {stripe_ops} | {BLUE} | smooth(40)")

    # 4. 車身藍色上飾條（薄殼 +2..+10，對照效果圖與車頭外觀圖沿窗帶上緣延伸）
    top_stripe = [(-10, 2380), (L + 50, 2380), (L + 50, 2432), (-10, 2432)]
    skin(out, "livery_topstripe", body_shell(10, 2), side_region(top_stripe), BLUE)

    # 5. 車頭兩側黑色窗帶、上下藍色飾條與圓角三角窗
    # 前緣 corner_x(z)+190 距車頭曲面 X_front(HW,z) 退縮逾 130 mm，該區外表面與 NOSEP 柱面一致，
    # 採薄殼求交並精確止於 x=0 與車身零重疊對接，根除 nose_loft 斜切破面與自交問題。
    cab_shell_6 = body_shell(6, -2, x0=-1200, x1=0, profile=NOSEP)
    cab_shell_10 = body_shell(10, 2, x0=-1200, x1=0, profile=NOSEP)
    cab_shell_13 = body_shell(13, 4, x0=-1200, x1=0, profile=NOSEP)

    for sgn, nm in [(1, "R"), (-1, "L")]:
        ys = (1000, 1800) if sgn > 0 else (-1800, -1000)

        # 5a. 車頭側面黑色窗帶（含駕駛室下方 V 形下折，尖端 (-320, 830)）
        zs = [1015.0 + (2390.0 - 1015.0) * i / 12 for i in range(13)]
        cb = [(corner_x(z) + 190, z) for z in zs] + [(10, 2390.0), (10, 1012.07), (-320, 830.0)]
        skin(out, f"livery_cabband{nm}", cab_shell_6, side_region(cb, *ys), BLACK)

        # 5b. 車頭側面藍色下飾條（沿 V 形下折與車身下飾條連續）
        x_f_top = corner_x(1020.0) + 190
        x_f_bot = corner_x(963.0) + 190
        cs = [(x_f_bot, 963.0), (-320, 775.0), (10, 957.07), (10, 1020.07), (-320, 838.0), (x_f_top, 1020.0)]
        skin(out, f"livery_cabstripe{nm}", cab_shell_10, side_region(cs, *ys), BLUE)

        # 5c. 車頭側面藍色上飾條
        cts = [(corner_x(2380.0) + 190, 2380.0), (10, 2380.0), (10, 2432.0), (corner_x(2432.0) + 190, 2432.0)]
        skin(out, f"livery_cabtopstripe{nm}", cab_shell_10, side_region(cts, *ys), BLUE)

        # 5d. 車頭側面三角窗（凸圓角收尖輪廓，底緣 1285 與側窗齊平，採清晰藍灰玻璃反光）
        x_b0 = corner_x(WIN_Z0) + 228
        x_t0 = corner_x(2175) + 228
        x_back = max(-85.0, x_t0 + 40.0)
        tri_pts = rounded_poly([(x_b0, WIN_Z0), (x_back, WIN_Z0), (x_back, 2175), (x_t0, 2175)], r=25, n=4)
        skin(out, f"livery_triwin{nm}", cab_shell_13, side_region(tri_pts, *ys), TRIWIN_GLASS)

    # 6. 車頂灰帶（薄殼 -2..+8，僅覆蓋外表面不侵入內腔）
    skin(out, "livery_roof", body_shell(8, -2), f"box({L + 200}, 2360, 400, at=({L / 2}, 0, {ZT}))", ROOF)

    # 7. 側窗半透明玻璃（精確 1000 / 1800 / 1000 × 710 mm，R92）與 P2 50 mm 立體膠條窗框（外高 810，R142）
    for i, (x0, x1) in enumerate(WINDOWS):
        skin(out, f"livery_win{i}", body_shell(3, -11), side_region(rrect(x0, x1, WIN_Z0, WIN_Z1, 92)), CLEAR_GLASS)
        out.append(f"_wf_out = {side_region(rrect(x0 - 50, x1 + 50, WIN_Z0 - 50, WIN_Z1 + 50, 142))}")
        out.append(f"livery_winframe{i} = {body_shell(9, 4)} | intersect(_wf_out) | cut(_wcut{i}) | {WIN_FRAME} | smooth(40)")

    # 8. 車門（雙扇薄殼 -2..+12，高 1875 mm 並挖除門窗洞）+ 半透明門窗玻璃 + 門縫
    for i, (x0, x1) in enumerate(DOORS):
        mid = (x0 + x1) / 2
        out.append(f"_dr = {side_region([(x0, DOOR_Z0), (x1, DOOR_Z0), (x1, DOOR_Z1), (x0, DOOR_Z1)])}")
        (w0, w1), (w2, w3) = door_windows(x0, x1)
        dw0 = side_region(rrect(w0, w1, DWIN_Z0, DWIN_Z1, 90), -1800, 0)
        dw1 = side_region(rrect(w2, w3, DWIN_Z0, DWIN_Z1, 90), -1800, 0)
        out.append(f"_dwc0 = {dw0}")
        out.append(f"_dwc1 = {dw1}")
        out.append(f"livery_door{i} = {body_shell(12, -2)} | intersect(_dr) | cut(_dwc0) | cut(_dwc1) | {DOOR} | smooth(40)")
        for j, (wx0, wx1) in enumerate(door_windows(x0, x1)):
            skin(out, f"livery_dwin{i}{j}", body_shell(9, -8), side_region(rrect(wx0, wx1, DWIN_Z0, DWIN_Z1, 90), -1800, 0), CLEAR_GLASS)
        skin(out, f"livery_dseam{i}", body_shell(14, 6),
             side_region([(mid - 8, DOOR_Z0), (mid + 8, DOOR_Z0), (mid + 8, DOOR_Z1), (mid - 8, DOOR_Z1)]), BLACK)

    # 9. 車頂空調罩（P1/P2：四面斜坡截頭四角錐，底 2634×1740、頂 2190×1308、高 183）
    z_ac0, z_ac1 = ZT - 15, ZT + 168
    for i, xc in enumerate([716 + 222 + 1095, L - 716 - 222 - 1095]):
        xz_trap = [(xc - 1317, z_ac0), (xc + 1317, z_ac0), (xc + 1095, z_ac1), (xc - 1095, z_ac1)]
        yz_trap = [(-870, z_ac0), (870, z_ac0), (654, z_ac1), (-654, z_ac1)]
        out.append(f"_ac_xz = {side_region(xz_trap, -1000, 1000)}")
        out.append(f"_ac_yz = {front_region(yz_trap, x0=xc - 1400, x1=xc + 1400)}")
        out.append(f"livery_ac{i} = _ac_xz | intersect(_ac_yz) | {ROOF}")

    return out
