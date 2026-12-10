"""底盤、連結器、轉向架與高架軌道（負責：chassis 工作代理）。零件前綴：chassis_

參考：refs/效果圖.jpg、refs/車頭外觀圖.jpg、refs/P2_立面圖B.jpg
座標：X=車長（車頭朝 -X，車身 x=0..13040）、Y=車寬（±1345）、Z=高（車身底 z=300、軌面 z=-550）。
網頁相容契約：網頁「軌道」開關會隱藏名稱以 chassis_deck / chassis_guide / chassis_rail 開頭的零件，
所有軌道零件務必保留這些前綴。
"""
from common import (
    L, NOSE, RAIL,
    UNDER, STEEL, TIRE, CONC,
    front_region, rrect,
)

# ---------------- 自訂細部材質 ----------------
# 底盤深灰側裙與設備箱（對照效果圖車底深灰護罩）
SKIRT = 'mat("chassis_skirt", color=(0.18,0.19,0.21), metallic=0.35, roughness=0.45)'
# 連結器鑄鋼頭（效果圖中略帶暖灰金屬質感的密著式自動連結器）
COUPLER_MAT = 'mat("coupler_metal", color=(0.30,0.31,0.33), metallic=0.85, roughness=0.32)'   # 鎗灰金屬
# 輪框與轉向架深色鋼件
RIM_MAT = 'mat("wheel_rim", color=(0.24,0.25,0.28), metallic=0.75, roughness=0.32)'
BOGIE_MAT = 'mat("bogie_frame", color=(0.14,0.15,0.17), metallic=0.55, roughness=0.5)'
# 膠輪行駛道防滑磨耗面（比混凝土橋面略深）
WAY_MAT = 'mat("track_way", color=(0.56,0.55,0.53), roughness=0.88)'
# 導軌夾具與第三軌護蓋
CLAMP_MAT = 'mat("rail_clamp", color=(0.66,0.64,0.60), metallic=0.55, roughness=0.45)'
INSUL_MAT = 'mat("power_cover", color=(0.22,0.24,0.26), roughness=0.65)'

# ---------------- 主要幾何常數（單位 mm） ----------------
BOGIES = [1600, L - 1600]     # 前後轉向架中心 X（對稱於車身兩端，位於前/後側窗下方、車門之前）
AXLE_DX = 455                 # 同組轉向架前後軸距半值（軸距 910 mm，兩胎間隙 140 mm）
R_TIRE = 385                  # 膠輪外半徑（直徑 770 mm；頂部 z=220 < 車身底 z=300）
W_TIRE = 320                  # 單側膠輪寬度
Y_WHEEL = 1000                # 膠輪橫向中心（與行駛道中心 ±1000 對齊，外緣 ±1160 略縮於車身底 ±1270）
Z_AXLE = RAIL + R_TIRE        # 車軸中心高度（-550 + 385 = -165）

Y_RAIL_IN = 1480              # 側邊導軌內側導向面 Y 座標
Z_GUIDE = -370                # 側邊導軌與水平導向輪中心高度
R_GW = 160                    # 水平導向輪外半徑（直徑 320 mm）
Y_GW = Y_RAIL_IN - R_GW - 4   # 水平導向輪中心 Y（1316 mm，與導軌內面保留 4 mm 淨隙）
GW_DX = 920                   # 水平導向輪距轉向架中心 X 距離


def _build_underframe(out):
    """底盤大梁與車底設備箱（全面控制在 z <= 298、x = 24..13016，不穿透車廂或車頭）。"""
    # 1. 底盤主承載底板（z = 232 .. 298，寬 2360 < 車身底寬 2540）
    out.append(f"chassis_frame_plate = box({L - 48}, 2360, 66, at=({L / 2}, 0, 265)) | {UNDER}")

    # 2. 左右縱向主大梁（位在輪胎內側 y=±540，貫穿前後轉向架與設備艙，z = 112 .. 234）
    for sgn, nm in [(1, "R"), (-1, "L")]:
        out.append(
            f"chassis_frame_beam{nm} = box({L - 120}, 130, 122, at=({L / 2}, {sgn * 540}, 173)) | {UNDER}"
        )

    # 3. 轉向架正上方牽引枕梁（z = 160 .. 236，支撐空氣彈簧上座）
    for i, bx in enumerate(BOGIES):
        out.append(f"chassis_bolster{i} = box(540, 1520, 76, at=({bx}, 0, 198)) | {BOGIE_MAT}")

    # 4. 前後端簡短轉接裙段（銜接車頭白色下裙 z=0 與車尾，避開輪胎與導向輪）
    front_skirt = [(-1215, 296), (1215, 296), (1150, 20), (-1150, 20)]
    out.append(f"chassis_skirt_front = {front_region(front_skirt, 24, 520)} | {SKIRT}")
    rear_skirt = [(-1235, 296), (1235, 296), (1160, -140), (-1160, -140)]
    out.append(f"chassis_skirt_rear = {front_region(rear_skirt, L - 520, L - 24)} | {SKIRT}")

    # 4b. 轉向架區側裙板（依渲染圖：白色車身下方黑色裙板，遮住膠輪上半部；z = -40 .. 296）
    for tag, x0, x1 in [("F", 24, 2836), ("B", 10204, L - 24)]:
        for sgn, nm in [(1, "R"), (-1, "L")]:
            out.append(
                f"chassis_sideskirt_{tag}{nm} = box({x1 - x0}, 16, 336, at=({(x0 + x1) / 2}, {sgn * 1240}, 128)) | {SKIRT}"
            )

    # 5. 中段車底設備箱群（x = 2860 .. 10180，分 5 艙並留 24 mm 分隔縫，呈現效果圖深灰車底側裙）
    #    斷面上寬 ±1245（z=296，略縮於車身底 ±1270），下寬 ±1155（z=-168），下緣內收
    equip_profile = [
        (-1245, 296), (1245, 296),
        (1245, 90), (1155, -168),
        (-1155, -168), (-1245, 90),
    ]
    bays = [
        ("aps", 2860, 4160),      # 輔助電源箱
        ("vvvf", 4184, 5760),     # 牽引逆變器箱
        ("ctrl", 5784, 7256),     # 主控電氣箱
        ("batt", 7280, 8856),     # 蓄電池箱
        ("brake", 8880, 10180),   # 煞車控制與空壓機箱
    ]
    for tag, x0, x1 in bays:
        out.append(f"chassis_box_{tag} = {front_region(equip_profile, x0, x1)} | {SKIRT}")
        # 左右側面立體檢修門框（微凸出側裙 10 mm，位於上下緣之間）
        xc = (x0 + x1) / 2
        bw = (x1 - x0) - 120
        for sgn, nm in [(1, "R"), (-1, "L")]:
            out.append(
                f"chassis_panel_{tag}{nm} = box({bw:.1f}, 18, 220, at=({xc:.1f}, {sgn * 1236}, 165)) | {UNDER}"
            )

    # 6. 牽引逆變器與煞車箱外側散熱格柵條（增加側面層次感）
    for tag, x0, x1 in [("vvvf", 4184, 5760), ("brake", 8880, 10180)]:
        xc = (x0 + x1) / 2
        bw = (x1 - x0) - 240
        for k, zz in enumerate([115, 165, 215]):
            for sgn, nm in [(1, "R"), (-1, "L")]:
                out.append(
                    f"chassis_louver_{tag}{nm}{k} = box({bw:.1f}, 14, 18, at=({xc:.1f}, {sgn * 1246}, {zz})) | {STEEL}"
                )

    # 7. 中央車底雙儲氣筒（位於設備艙下方中央區域 z = -283 .. -127，增添機械質感）
    for sgn, nm in [(1, "R"), (-1, "L")]:
        out.append(
            f"chassis_airtank_{nm} = cyl(78, 1650, axis=x, segs=24, at=({L / 2}, {sgn * 340}, -205)) | {UNDER} | smooth(40)"
        )


def _build_coupler(out):
    """車頭密著式自動連結器（完整收於車頭下方拱形開口內：寬 1420、平頂 z=395、切深至 x=-980，零干涉）。"""
    # 1. 背牆安裝座法蘭（緊貼拱口內側背牆 x = -1012 .. -982，寬 840，z = 35..335 遠低於拱肩 z≈386）
    out.append(f"chassis_coupler_mount = box(30, 840, 300, at=(-997, 0, 185)) | {BOGIE_MAT}")

    # 2. 中央壓潰緩衝管與環箍（從背牆延伸至連結器頭，x = -1248 .. -1008，中心 z = 193）
    out.append(f"chassis_coupler_shank = cyl(78, 240, axis=x, segs=24, at=(-1128, 0, 193)) | {UNDER} | smooth(40)")
    out.append(f"chassis_coupler_collar = cyl(98, 52, axis=x, segs=24, at=(-1162, 0, 193)) | {STEEL} | smooth(40)")

    # 3. 主連結器頭（帶圓角正面端板，寬 500、高 290、厚 148，x = -1392 .. -1244，z = 48..338 < 拱頂 395）
    head_poly = rrect(-250, 250, 48, 338, 24, n=4)
    out.append(f"chassis_coupler_head = {front_region(head_poly, -1392, -1244)} | {COUPLER_MAT}")

    # 正面上下保護框緣（凸出至 x = -1403）
    out.append(f"chassis_coupler_rim_t = box(14, 460, 22, at=(-1396, 0, 325)) | {COUPLER_MAT}")
    out.append(f"chassis_coupler_rim_b = box(14, 460, 22, at=(-1396, 0, 61)) | {COUPLER_MAT}")

    # 4. 正面雙圓形對接機構（對照效果圖：左導向錐凸頭＋右導向套筒凹口，y = ±114, z = 193）
    # 左側（-Y）對接外筒＋凸出圓錐頭（最前緣 x = -1438，仍縮於鼻尖 -1500 內）
    out.append(f"chassis_coupler_ringL = cyl(68, 36, axis=x, segs=28, at=(-1404, -114, 193)) | {UNDER} | smooth(40)")
    out.append(f"chassis_coupler_coneL = cyl(35, 46, axis=x, segs=24, at=(-1415, -114, 193)) | {STEEL} | smooth(40)")
    # 右側（+Y）對接外筒＋內縮鎖孔
    out.append(f"_cp_holeR = cyl(44, 56, axis=x, segs=24, at=(-1416, 114, 193))")
    out.append(
        f"chassis_coupler_ringR = cyl(68, 38, axis=x, segs=28, at=(-1403, 114, 193)) | cut(_cp_holeR) | {UNDER} | smooth(40)"
    )
    out.append(f"chassis_coupler_pinR = cyl(23, 32, axis=x, segs=20, at=(-1406, 114, 193)) | {STEEL} | smooth(40)")

    # 5. 下方電氣連結箱與懸吊支撐組（x = -1372 .. -1220, z = -22 .. 50）
    out.append(f"chassis_coupler_ebox = box(152, 330, 72, at=(-1296, 0, 14)) | {UNDER}")
    out.append(f"chassis_coupler_ecover = box(18, 280, 50, at=(-1376, 0, 14)) | {COUPLER_MAT}")
    for sgn, nm in [(1, "R"), (-1, "L")]:
        out.append(f"chassis_coupler_foot{nm} = box(84, 52, 46, at=(-1290, {sgn * 110}, -34)) | {BOGIE_MAT}")

    # 6. 左右兩側管線接頭箱與機械支撐架（y = ±280 .. ±445, z = 115 .. 270，留足拱肩淨空）
    for sgn, nm in [(1, "R"), (-1, "L")]:
        out.append(f"chassis_coupler_arm{nm} = box(220, 74, 140, at=(-1122, {sgn * 310}, 190)) | {BOGIE_MAT}")
        out.append(f"chassis_coupler_hose{nm} = cyl(30, 200, axis=x, segs=18, at=(-1132, {sgn * 395}, 145)) | {UNDER} | smooth(40)")
        out.append(f"chassis_coupler_valve{nm} = cyl(42, 60, axis=x, segs=20, at=(-1235, {sgn * 328}, 192)) | {STEEL} | smooth(40)")
        # 頂部定位耳塊（z = 338 .. 366，低於拱頂 z = 395 共 29 mm）
        out.append(f"chassis_coupler_lug{nm} = box(68, 44, 28, at=(-1316, {sgn * 165}, 352)) | {STEEL}")


def _build_bogies(out):
    """膠輪轉向架：H 形構架、獨立左右膠輪（輪胎+深凹輪框+輪轂）、車軸與馬達、空氣彈簧懸吊與水平導向輪。"""
    for i, bx in enumerate(BOGIES):
        # 1. 轉向架 H 形主構架（縱梁位於輪胎內側 y = ±685，不碰輪胎 y = ±840..±1160）
        for sgn, nm in [(1, "R"), (-1, "L")]:
            out.append(
                f"chassis_bogie_side{i}{nm} = box(1480, 110, 165, at=({bx}, {sgn * 685}, -105)) | {BOGIE_MAT}"
            )
        # 中央搖枕橫梁（連接左右縱梁，承載空氣彈簧）
        out.append(f"chassis_bogie_cross{i} = box(460, 1460, 155, at=({bx}, 0, -95)) | {BOGIE_MAT}")

        # 2. 兩軸之間橫置牽引馬達
        out.append(f"chassis_bogie_motor{i} = cyl(135, 760, axis=y, segs=24, at=({bx}, 0, -145)) | {UNDER} | smooth(40)")

        # 3. 空氣彈簧二系懸吊＋液壓避震器（左右各一組，z = -22 .. 164，頂在牽引枕梁下方）
        for sgn, nm in [(1, "R"), (-1, "L")]:
            sy = sgn * 685
            out.append(f"chassis_susp_base{i}{nm} = cyl(155, 28, axis=z, segs=24, at=({bx}, {sy}, -8)) | {STEEL} | smooth(40)")
            out.append(f"chassis_susp_bagL{i}{nm} = cyl(175, 68, axis=z, segs=28, at=({bx}, {sy}, 40)) | {TIRE} | smooth(40)")
            out.append(f"chassis_susp_ring{i}{nm} = cyl(158, 22, axis=z, segs=24, at=({bx}, {sy}, 85)) | {STEEL} | smooth(40)")
            out.append(f"chassis_susp_bagU{i}{nm} = cyl(175, 68, axis=z, segs=28, at=({bx}, {sy}, 130)) | {TIRE} | smooth(40)")
            # 垂直減震筒（位於空氣彈簧前後側）
            for k, dx_d in enumerate([-230, 230]):
                out.append(
                    f"chassis_damper{i}{nm}{k} = cyl(24, 210, axis=z, segs=16, at=({bx + dx_d}, {sgn * 745}, 65)) | {STEEL} | smooth(40)"
                )

        # 4. 前後雙軸與左右獨立膠輪（輪胎＋內凹輪框＋輪轂蓋，絕非貫穿圓柱）
        for j, dx in enumerate([-AXLE_DX, AXLE_DX]):
            wx = bx + dx
            # 貫穿兩側輪心之車軸（止於輪心內側 ±920，不穿出外側）與中央差速器齒輪箱
            out.append(f"chassis_axle{i}{j} = cyl(64, 1840, axis=y, segs=24, at=({wx}, 0, {Z_AXLE})) | {STEEL} | smooth(40)")
            out.append(f"chassis_diff{i}{j} = cyl(132, 340, axis=y, segs=24, at=({wx}, 0, {Z_AXLE})) | {BOGIE_MAT} | smooth(40)")

            for sgn, nm in [(1, "R"), (-1, "L")]:
                # 軸箱座（連接車軸與轉向架縱梁）
                out.append(
                    f"chassis_axlebox{i}{j}{nm} = box(220, 150, 190, at=({wx}, {sgn * 710}, {Z_AXLE})) | {BOGIE_MAT}"
                )

                # 獨立膠輪外胎：以同軸凹槽差集做出深凹輪框空間（無共面問題）
                wy = sgn * Y_WHEEL
                out_cut_y = sgn * (Y_WHEEL + 115)  # 凹槽中心偏外側，寬 140 涵蓋 Y_WHEEL+45 .. Y_WHEEL+185
                in_cut_y = sgn * (Y_WHEEL - 115)   # 內側亦做輕度內凹
                out.append(f"_tc_o = cyl(238, 140, axis=y, segs=32, at=({wx}, {out_cut_y}, {Z_AXLE}))")
                out.append(f"_tc_i = cyl(215, 130, axis=y, segs=28, at=({wx}, {in_cut_y}, {Z_AXLE}))")
                out.append(
                    f"chassis_tire{i}{j}{nm} = cyl({R_TIRE}, {W_TIRE}, axis=y, segs=36, at=({wx}, {wy}, {Z_AXLE}))"
                    f" | cut(_tc_o) | cut(_tc_i) | {TIRE} | smooth(40)"
                )

                # 金屬輪框外唇環（嵌於胎體凹槽內，呈現明顯的深凹輪圈層次）
                rim_y = sgn * (Y_WHEEL + 82)
                out.append(f"_rh = cyl(190, 130, axis=y, segs=28, at=({wx}, {rim_y}, {Z_AXLE}))")
                out.append(
                    f"chassis_rim{i}{j}{nm} = cyl(234, 82, axis=y, segs=32, at=({wx}, {rim_y}, {Z_AXLE}))"
                    f" | cut(_rh) | {RIM_MAT} | smooth(40)"
                )

                # 輪框幅盤與中央凸出輪轂（對照效果圖的輪中心雙環輪轂）
                disc_y = sgn * (Y_WHEEL + 58)
                hub_y = sgn * (Y_WHEEL + 92)
                cap_y = sgn * (Y_WHEEL + 118)
                out.append(f"chassis_disc{i}{j}{nm} = cyl(196, 36, axis=y, segs=28, at=({wx}, {disc_y}, {Z_AXLE})) | {RIM_MAT} | smooth(40)")
                out.append(f"chassis_hub{i}{j}{nm} = cyl(96, 56, axis=y, segs=24, at=({wx}, {hub_y}, {Z_AXLE})) | {BOGIE_MAT} | smooth(40)")
                out.append(f"chassis_hubcap{i}{j}{nm} = cyl(52, 34, axis=y, segs=20, at=({wx}, {cap_y}, {Z_AXLE})) | {STEEL} | smooth(40)")

        # 5. 前後水平導向輪與導向橫梁支臂（貼合側邊導軌內側面 y = ±1480、高度 z = -370）
        for end_idx, gdx in enumerate([-GW_DX, GW_DX]):
            gx = bx + gdx
            # 導向橫梁（將左右水平導向輪連接回轉向架縱梁，高於軌面 180 mm，不碰膠輪）
            out.append(
                f"chassis_garm_bar{i}{end_idx} = box(110, {2 * Y_GW}, 82, at=({gx}, 0, {Z_GUIDE + 88})) | {BOGIE_MAT}"
            )
            # 縱向支臂（從轉向架縱梁前端伸到導向橫梁）
            arm_xc = bx + (gdx * 0.78)
            for sgn, nm in [(1, "R"), (-1, "L")]:
                out.append(
                    f"chassis_garm_link{i}{end_idx}{nm} = box(420, 86, 82, at=({arm_xc:.1f}, {sgn * 685}, {Z_GUIDE + 88})) | {BOGIE_MAT}"
                )
                # 水平導向輪（輪胎＋輪框中心＋垂直軸銷，對準側邊導軌內面）
                gy = sgn * Y_GW
                out.append(
                    f"chassis_gwheel{i}{end_idx}{nm} = cyl({R_GW}, 82, axis=z, segs=28, at=({gx}, {gy}, {Z_GUIDE})) | {TIRE} | smooth(40)"
                )
                out.append(
                    f"chassis_gwheel_hub{i}{end_idx}{nm} = cyl(78, 94, axis=z, segs=20, at=({gx}, {gy}, {Z_GUIDE})) | {RIM_MAT} | smooth(40)"
                )
                out.append(
                    f"chassis_gwheel_pin{i}{end_idx}{nm} = cyl(36, 130, axis=z, segs=16, at=({gx}, {gy}, {Z_GUIDE + 42})) | {STEEL} | smooth(40)"
                )


def _build_track(out):
    """高架軌道系統（嚴格保留 chassis_deck* / chassis_guide* / chassis_rail* 前綴以相容網頁軌道開關）。"""
    span = L + NOSE + 6000    # 20540 mm
    x0 = -4500
    x1 = x0 + span            # 16040 mm
    xc = (x0 + x1) / 2        # 5770 mm

    # 1. 混凝土高架橋面主結構（chassis_deck*）
    #    一體化箱型梁＋帶斜翼緣橋面板（頂面 z=-630，與行駛道無縫銜接，無懸空斷層）
    deck_profile = [
        (-1920, -630), (1920, -630),
        (1920, -820), (1320, -960),
        (960, -1620), (-960, -1620),
        (-1320, -960), (-1920, -820),
    ]
    out.append(f"chassis_deck_girder = {front_region(deck_profile, x0, x1)} | {CONC}")

    # 橋面兩側混凝土緣石（外凸護邊，對照效果圖橋面兩側厚實米白護緣）
    for idx, sgn in enumerate([-1, 1]):
        cy = sgn * 1810
        out.append(f"chassis_deck_curb{idx} = box({span}, 220, 170, at=({xc}, {cy}, -550)) | {CONC}")

    # 中央檢修步道與排水槽蓋板
    out.append(f"chassis_deck_walkway = box({span}, 920, 44, at=({xc}, 0, -612)) | {CONC}")

    # 2. 膠輪行駛道（chassis_guide*：中心 ±1000、頂面精準於 RAIL = -550）
    for idx, sgn in enumerate([-1, 1]):
        yy = sgn * Y_WHEEL
        # 混凝土行駛道基座（z = -636 .. -562，嵌入橋面板 6 mm 穩固結合）
        out.append(f"chassis_guide_base{idx} = box({span}, 480, 74, at=({xc}, {yy}, -599)) | {CONC}")
        # 深灰防滑磨耗面（z = -562 .. -550，頂面剛好與膠輪接觸於 z = -550）
        out.append(f"chassis_guide_pad{idx} = box({span}, 440, 12, at=({xc}, {yy}, {RAIL - 6})) | {WAY_MAT}")

    # 3. 側邊工字型金屬導軌與固定支座（chassis_rail*：內面 |y| = 1480、中心 z = -370）
    #    對照效果圖：工字型側導軌 + 等距金屬固定夾具支座 + 外側供電軌
    for idx, sgn in enumerate([-1, 1]):
        # 側立工字型導軌斷面（內側導向面 |y| = 1480，外側 |y| = 1584，高 z = -445 .. -295）
        y_in = sgn * Y_RAIL_IN
        y_in2 = sgn * (Y_RAIL_IN + 26)
        y_out1 = sgn * (Y_RAIL_IN + 78)
        y_out2 = sgn * (Y_RAIL_IN + 104)
        rail_pts = [
            (y_in, -445), (y_in2, -445), (y_in2, -396), (y_out1, -396),
            (y_out1, -445), (y_out2, -445), (y_out2, -295), (y_out1, -295),
            (y_out1, -344), (y_in2, -344), (y_in2, -295), (y_in, -295),
        ]
        if sgn < 0:
            rail_pts = list(reversed(rail_pts))
        out.append(f"chassis_rail_beam{idx} = {front_region(rail_pts, x0, x1)} | {STEEL}")

        # 供電第三軌與絕緣防護罩（位在導軌下方外側，y = ±1635, z = -514 .. -456）
        out.append(f"chassis_rail_power{idx} = box({span}, 68, 58, at=({xc}, {sgn * 1635}, -485)) | {INSUL_MAT}")

    # 導軌固定支座／夾具塊（沿橋面每 2400 mm 一組，將工字軌鎖固於混凝土橋面，高度辨識度）
    clamp_xs = list(range(-3600, 16000, 2400))
    for ci, cx in enumerate(clamp_xs):
        for idx, sgn in enumerate([-1, 1]):
            # 支座底板（貼合橋面 z = -634 .. -586）
            out.append(
                f"chassis_rail_cbase{idx}_{ci} = box(260, 250, 48, at=({cx}, {sgn * 1590}, -610)) | {CLAMP_MAT}"
            )
            # 支座垂直夾持塊（緊靠導軌外側支撐至頂端 z = -590 .. -285）
            out.append(
                f"chassis_rail_cpost{idx}_{ci} = box(140, 120, 305, at=({cx}, {sgn * 1618}, -438)) | {CLAMP_MAT}"
            )


def build():
    out = []
    _build_underframe(out)
    _build_coupler(out)
    _build_bogies(out)
    _build_track(out)
    return out
