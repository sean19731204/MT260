# 文湖線模型車 — AI 代理工作規則

以 Sculta（`npx sculta-3d`）依施工圖建立文湖線模型車 3D 模型。所有回覆與註解請用繁體中文。

## 座標與單位
- 單位 mm。X=車長（車頭朝 -X，車身與車頭接合處 x=0），Y=車寬，Z=高。
- 車廂 13040 × 2690，車身底 z=300、車頂 z=2858；車頭長 1500、下巴高 489、拱形開口寬 1420；軌面 z=-550。
- 尺寸以 `refs/` 施工圖為準；車頭外觀以 `refs/車頭外觀圖.jpg`、`refs/效果圖.jpg` 為準；標誌以 `refs/logo.png` 為準。

## 檔案歸屬（每個檔案只有一個負責的代理）
| 檔案 | 負責代理 | 零件名稱前綴 | 內容 |
|---|---|---|---|
| `parts/nose.py` | nose | `nose_` | 車頭曲面、拱形開口 |
| `parts/front.py` | front | `front_` | 面罩、擋風玻璃、目的地顯示器、眉燈、大燈、標誌 |
| `parts/livery.py` | livery | `livery_` | 車身殼、側面窗帶與飾條、車頭側面黑區與三角窗、側窗、車門、車頂空調罩 |
| `parts/interior.py` | interior | `interior_` | 內裝（P3–P6） |
| `parts/chassis.py` | chassis | `chassis_` | 底盤、連結器、轉向架、軌道 |
| `web/index.html` | web | — | 3D 檢視網頁 |
| `common.py`、`build.py`、`tools/` | 無（只能讀） | — | 共用常數與工具；要改請在看板上提出，由總指揮決定 |

- 只改自己負責的檔案。需要別的模組配合時，在看板上 @ 對方。
- `parts/nose.py` 的 `nose_loft(d)`、`X_front(y, z)` 被 front、livery 引用，介面不可變更。
- 每個模組提供 `build() -> list[str]`，回傳 Sculta-Pipe 指令行。暫存幾何用 `_` 開頭命名（例如 `_r`）。
- 貼在表面的色塊一律用 `common.skin()`：以膨脹 d mm 的基底實體與投影區域相交。同一位置疊多層時，上層的 d 要比下層大。
- `chassis_deck*`、`chassis_guide*`、`chassis_rail*` 的名稱被網頁「軌道」開關使用，不要改掉這些前綴。

## 建置與驗收
```bash
npm install
npx playwright install chromium
python build.py                  # 產生 out/wenhu.glb，並更新 web/wenhu-model-base64.txt
python build.py --only nose,front   # 只組合部分模組，調整時較快
python build.py --strict         # 嚴格檢查：所有零件必須是封閉實體
node tools/render_views.js       # 在 renders/ 產生 6 個固定視角，供和 refs/ 比對
```

驗收標準：
1. `python build.py --strict` 沒有錯誤（目前有已知問題，見下方）。
2. `renders/view_front34.png`、`view_front.png`、`view_side.png`、`view_logo.png` 和對應的參考圖並排比較，外觀一致。
3. 尺寸和施工圖的誤差在 ±20 mm 以內。

## 目前已知問題（嚴格模式未通過的零件）
- `livery_cabbandL/R`、`livery_cabstripeL/R`、`livery_triwinL/R`：車頭側面貼皮，有破面或自我交錯。
- `front_housingR`：右側大燈燈殼有 4 條開放邊。
- Sculta 的布林運算若遇到共面，常見修法是把座標微調 1～3 mm（避免整數剛好落在斷面上）。
