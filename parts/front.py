"""車頭正面細節（負責：front 工作代理）。零件前綴：front_

範圍：黑色面罩、擋風玻璃、目的地顯示器、藍色眉燈、斜置雙眼大燈、捷運標誌。
參考：refs/車頭外觀圖.jpg、refs/效果圖.jpg、refs/logo.png
所有正視座標為 (y, z)，以 front_region() 沿 X 投影到車頭表面。
"""
from common import NOSE, BLACK, WSGLASS, BLUE, HOUSING, LAMP, front_region, rrect, strip, qbez, skin
from parts.nose import nose_loft


def mask_poly():
    """黑色梯形面罩外輪廓（正視 y, z；右半由上往下再鏡像左半）。

    上緣包覆車頂前緣內側（保留兩側白色肩部），兩側沿 A 柱直下至藍色眉燈頂緣，
    再於眉燈下方外擴包覆大燈，下緣平滑收至 z=498（高於拱形開口 z=395）。
    """
    right = [
        (1015.0, 2920.0),
        (1062.0, 2600.0),
        (1072.0, 2200.0),
        (1058.0, 1800.0),
        (1032.0, 1360.0),
        (1030.0, 1135.0),
        (1176.0, 1162.0),
        (1158.0, 1005.0),
        (1110.0, 825.0),
    ]
    right += qbez((1110.0, 825.0), (1025.0, 650.0), (795.0, 576.0), n=6)
    right += qbez((795.0, 576.0), (505.0, 508.0), (0.0, 498.0), n=6)
    left = [(-y, z) for (y, z) in reversed(right[:-1])]
    return right + left


def windshield_poly():
    """擋風玻璃輪廓（上微拱、下微彎的圓角梯形，依車頭外觀圖校準）。"""
    right = [(0.0, 1148.0)]
    right += qbez((0.0, 1148.0), (580.0, 1158.0), (825.0, 1255.0), n=8)
    right += qbez((825.0, 1255.0), (925.0, 1315.0), (925.0, 1455.0), n=6)
    right += [(952.0, 1820.0), (972.0, 2120.0)]
    right += qbez((972.0, 2120.0), (968.0, 2325.0), (805.0, 2382.0), n=6)
    right += qbez((805.0, 2382.0), (460.0, 2435.0), (0.0, 2438.0), n=8)
    left = [(-y, z) for (y, z) in reversed(right[1:-1])]
    return right + left


def brow_side_poly(sgn):
    """藍色眉毛車型燈罩（單側多邊形，自外上尖翼沿大燈上緣與內側斜下至面罩下緣）。"""
    pts = [(1188.0, 1226.0)]
    pts += qbez((1188.0, 1226.0), (885.0, 1075.0), (692.0, 962.0), n=6)
    pts += qbez((692.0, 962.0), (632.0, 922.0), (602.0, 845.0), n=5)
    pts += [(522.0, 675.0), (469.2, 562.6), (523.4, 566.5), (576.0, 675.0), (656.0, 840.0)]
    pts += qbez((656.0, 840.0), (686.0, 888.0), (742.0, 918.0), n=5)
    pts += qbez((742.0, 918.0), (938.0, 1018.0), (1182.0, 1142.0), n=6)
    if sgn < 0:
        pts = [(-y, z) for (y, z) in reversed(pts)]
    return pts


def housing_poly(sgn):
    """斜置大燈燈殼（圓角流線眼形，緊貼藍色眉燈下方，避免水平共面導致破面）。"""
    pts = [(648.0, 650.0)]
    pts += qbez((648.0, 650.0), (892.0, 712.0), (1058.0, 852.0), n=6)
    pts += qbez((1058.0, 852.0), (1112.0, 945.0), (1090.0, 1036.0), n=6)
    pts += qbez((1090.0, 1036.0), (922.0, 952.0), (744.0, 868.0), n=6)
    pts += qbez((744.0, 868.0), (698.0, 838.0), (676.0, 780.0), n=4)
    pts += qbez((676.0, 780.0), (646.0, 710.0), (648.0, 650.0), n=4)[:-1]
    if sgn < 0:
        pts = [(-y, z) for (y, z) in reversed(pts)]
    return pts


# ---------------- 捷運標誌 ----------------
# 依 refs/logo.png 描出的綠色 S 形色帶（圖片座標 px，y 向下）；藍色為同形狀位移 (+97, +83)
def logo_shape():
    pts = [(243, 233), (283, 196)]
    pts += qbez((283, 196), (290, 190), (302, 190))
    pts += [(325, 190)] + qbez((325, 190), (342, 190), (352, 178))
    pts += [(385, 120)] + qbez((385, 120), (395, 107), (412, 107))
    pts += [(570, 107), (530, 144)] + qbez((530, 144), (523, 150), (510, 150))
    pts += [(490, 150)] + qbez((490, 150), (474, 150), (464, 162))
    pts += [(425, 221)] + qbez((425, 221), (415, 233), (398, 233))
    return pts


LOGO_SCALE = 0.98                # mm/px → 標誌寬約 416 mm、高約 205 mm
LOGO_CX, LOGO_CY = 455.0, 211.5  # 圖片中心 px
LOGO_Z = 848.0                   # 標誌中心高度 mm（對照車頭外觀圖約 847 mm）
LOGO_FLIP = -1                   # 從車外正面看，綠色在左上


def logo_yz(dx, dy):
    return [(LOGO_FLIP * (px + dx - LOGO_CX) * LOGO_SCALE, LOGO_Z - (py + dy - LOGO_CY) * LOGO_SCALE)
            for (px, py) in logo_shape()]


def build():
    out = []
    # 黑色梯形面罩（最底層貼皮 d=8；後緣延伸至 x=-2，與車身車頂灰帶 x=0 接縫對齊消除白縫）
    skin(out, "front_mask", nose_loft(8), front_region(mask_poly(), x1=-2.0), BLACK)

    # 擋風玻璃（d=16）與頂部目的地顯示器（d=18）
    skin(out, "front_windshield", nose_loft(16), front_region(windshield_poly()), WSGLASS)
    skin(out, "front_destination", nose_loft(18), front_region(rrect(-425, 425, 2568, 2682, 22)),
         'mat("dest_display", color=(0.2,0.22,0.25), emissive=(0.1,0.15,0.25), emissive_strength=0.3)')

    # 藍色眉燈（左右 d=14）與中央下緣細藍線（d=13.6，避免交界 Z-fighting）
    for sgn, nm in [(1, "R"), (-1, "L")]:
        skin(out, f"front_brow{nm}", nose_loft(14), front_region(brow_side_poly(sgn)), BLUE)
    brow_c_path = [(-495.0, 577.5), (-255.0, 560.0), (0.0, 555.0), (255.0, 560.0), (495.0, 577.5)]
    skin(out, "front_browC", nose_loft(13.6), front_region(strip(brow_c_path, 26)), BLUE)

    # 斜置大燈燈殼（d=12）+ 斜向雙圓燈（d=22，內低外高對齊燈殼傾角）
    for sgn, nm in [(1, "R"), (-1, "L")]:
        skin(out, f"front_housing{nm}", nose_loft(12), front_region(housing_poly(sgn)), HOUSING)
        for k, (yy, zz) in enumerate([(795.0, 790.0), (968.0, 872.0)]):
            out.append(f"_r = cyl(68, 1400, axis=x, segs=32, at=({-NOSE + 500}, {sgn * yy}, {zz}))")
            out.append(f"front_lamp{nm}{k} = {nose_loft(22)} | intersect(_r) | {LAMP}")

    # 捷運標誌（d=20；綠 #43B03A、藍 #0078B3）
    out.append(f"_r = {front_region(logo_yz(0, 0))}")
    out.append(f'front_logo_g = {nose_loft(20)} | intersect(_r) | mat("logo_green", color=(0.02,0.04,0.02), roughness=0.6, emissive=(0.263,0.690,0.227), emissive_strength=1)')
    out.append(f"_r = {front_region(logo_yz(97, 83))}")
    out.append(f'front_logo_b = {nose_loft(20)} | intersect(_r) | mat("logo_blue", color=(0.0,0.02,0.04), roughness=0.6, emissive=(0.0,0.471,0.702), emissive_strength=1)')
    return out
