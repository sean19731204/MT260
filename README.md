# 文湖線模型車 3D 模型

依北投機廠模型車施工圖（P1–P6）與車頭外觀圖，用 Sculta 建立的 3D 模型。

## 資料夾
```
wenhu_model/
├─ AGENTS.md          給 AI 代理看的規則（檔案歸屬、座標、驗收標準、已知問題）
├─ SWARM_PROMPT.md    Antigravity /swarm 可直接貼上的指令
├─ refs/              參考圖：施工圖 P1–P6、車頭外觀圖、效果圖、捷運標誌
├─ common.py          共用尺寸、斷面、材質、幾何工具
├─ parts/
│   ├─ nose.py        車頭曲面
│   ├─ front.py       車頭正面：面罩、擋風玻璃、眉燈、大燈、標誌
│   ├─ livery.py      車身殼與側面塗裝、車窗、車門、空調罩
│   ├─ interior.py    內裝（尚未建模，內有待辦清單）
│   └─ chassis.py     底盤、轉向架、軌道
├─ build.py           組合所有零件 → out/wenhu.glb，並更新網頁模型
├─ tools/render_views.js  固定視角出圖，供比對參考圖
├─ web/               3D 檢視網頁（index.html + 模型檔）
├─ out/               建置輸出（可刪，會重新產生）
├─ renders/           出圖
└─ archive/           第一、二版的舊檔
```

## 第一次使用
需要 Python 3.9 以上和 Node.js 18 以上。

```bash
npm install
npx playwright install chromium
python build.py
node tools/render_views.js
```

## 用 Antigravity /swarm 協作
1. 用 Antigravity 開啟這個資料夾。
2. 打開 `SWARM_PROMPT.md`，複製裡面的指令。
3. 在對話框輸入 `/swarm`，按 Tab，貼上指令。
4. 確認總指揮列出的分工後，回覆「開始」。
5. 在「Open the Swarm UI」看板上追蹤進度，最後看 `renders/` 的出圖決定是否接受。
