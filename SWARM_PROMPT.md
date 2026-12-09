# Antigravity /swarm 指令

在 Antigravity 開啟本資料夾，對話框輸入 `/swarm`，按 Tab，貼上下方內容。
第一次建議保留最後一句「先只做規劃」，確認分工後再讓它開始。

```text
請先閱讀 AGENTS.md，依其中的檔案歸屬與規則分工。

目標：完成文湖線模型車 3D 模型，外觀與 refs/ 的參考圖一致，並讓嚴格檢查全部通過。

分工（每項一個工作代理，只改自己的檔案）：
1. livery：修正 livery_cabbandL/R、livery_cabstripeL/R、livery_triwinL/R 的破面，讓嚴格檢查通過；再對照 refs/效果圖.jpg 檢查駕駛室側面黑區與 V 形下折。
2. front：修正 front_housingR 的破面；對照 refs/效果圖.jpg 與 refs/車頭外觀圖.jpg 微調眉燈、大燈、擋風玻璃的位置與比例。
3. interior：依 parts/interior.py 的待辦清單與 refs/P3–P6 建立內裝。需要車身改成殼體時，在看板上 @livery 協調。
4. chassis：依 refs/效果圖.jpg 改善轉向架與膠輪外觀，連結器要縮在拱形開口內。

驗收（驗收代理執行）：
- python build.py --strict 沒有錯誤。
- node tools/render_views.js 產生的 renders/view_front34.png、view_front.png、view_side.png、view_logo.png，和 refs/ 對應圖並排比較，外觀一致才算通過；不一致就退回該工作代理。
- 尺寸和施工圖的誤差在 ±20 mm 以內。
- 全部通過後執行 python build.py，更新 web/ 的模型檔。

先只做規劃、列出分工與驗收方式，等我確認後再開始。
```
