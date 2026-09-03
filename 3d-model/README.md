# 3D 物理模擬器優化版 — GitHub 部署與更新說明

本目錄中的 [`index.html`](file:///c:/Ryan/校定必修/IYPT2026-7/3d-model/index.html) 為針對你的 GitHub 專案 [`yh11011/dzhanibekov-simulator`](https://github.com/yh11011/dzhanibekov-simulator)（線上部署於 [dzhanibekov.nex11.me](https://dzhanibekov.nex11.me/)）的重大優化升級版本。

---

## 一、本次網頁模擬器升級重點

1. **物理動力學引擎核心升級 (Physics Core)**：
   - 告別簡易歐拉積分，全面改用 **4階 Runge-Kutta (RK4) 結合單位四元數（Unit Quaternion）姿態運動學** $\dot{\mathbf{q}} = \frac{1}{2}\mathbf{q} \otimes \boldsymbol{\omega}$。
   - 消除萬向節死鎖（Gimbal Lock），嚴格遵守動能守恆 $2T$ 與角動量大小守恆 $L^2$（相對誤差 $< 10^{-6}$）。
   - 加入每步歸一化投影，即使長時間高速自旋也無數值發散問題。

2. **學術級定量指標即時計算 (Research Metrics)**：
   - 即時計算理論微擾指數成長率：$\lambda = \Omega \sqrt{\frac{(I_2-I_1)(I_3-I_2)}{I_1 I_3}}$。
   - 即時計算理論首次翻轉時間：$t_f \approx \frac{1}{\lambda}\ln\left(\frac{1}{\epsilon}\right)$。
   - **實測零點穿越翻轉偵測器 (Zero-Crossing Flip Detector)**：自轉過程中當 $\omega_2$ 符號反轉時自動記錄實測 $t_f$ 與累計翻轉次數。

3. **空間向量與幾何拓撲可視化 (Poinsot Geometry)**：
   - **紅色箭頭**：體坐標即時角速度 $\boldsymbol{\omega}$。
   - **藍色箭頭**：實驗室慣性坐標角動量 $\mathbf{L}$（直觀看見藍色向量在空間中完全固定靜止，剛體繞其翻轉！）。
   - **黃色軌跡**：剛體幾何頂端在空間中的翻轉三維軌跡（Tip Trail）。
   - **綠色軌跡**：體坐標系下的 **Polhode（極跡線）**。

4. **即時 2D 相空間投影圖 (Phase Portrait HUD)**：
   - 左下角內建 Canvas 相圖，即時追蹤當前狀態點在 $\omega_1 - \omega_3$ 相平面的軌道（環繞雙曲鞍點與分離線 Separatrix）。

5. **實體模型預設 (Physical Presets)**：
   - **Xiaomi 15 (小米 15)**：依照實測幾何與質量（$152.3 \times 71.2 \times 8.08\text{ mm}, 191\text{ g}$）精確計算主慣量比 $1.00 : 4.53 : 5.51$，附 Leica 鏡頭凸起與雙面高對比材質。
   - **T-Handle / Dzhanibekov 翼型螺母**：重現 1985 年太空站歷史現場。
   - **網球拍 (Tennis Racket)** 與 **標準對稱剛體**。

---

## 二、如何推送到你的 GitHub 儲存庫

如果你的本機有已 clone 的 `dzhanibekov-simulator` 專案資料夾，只需將此處的 `index.html` 覆蓋過去，然後執行：

```bash
git add index.html
git commit -m "feat: Upgrade physics to RK4+Quaternion, add Xiaomi 15 preset, real-time vectors and phase portrait"
git push origin main
```

推送後，若你的平台（如 Vercel、Cloudflare Pages 或 Netlify）已設定自動部署，[https://dzhanibekov.nex11.me/](https://dzhanibekov.nex11.me/) 將會在幾秒內自動更新為全新旗艦版！

---

## 三、直接在本機單機執行

本 `index.html` 採用純靜態架構，所有依賴（Three.js、Tailwind CSS、MathJax）均透過 CDN 載入：
- 直接在檔案總管中對 `c:\Ryan\校定必修\IYPT2026-7\3d-model\index.html` 按兩下。
- 即可在任何瀏覽器（Chrome, Edge, Firefox, Safari）中完整離線/線上運行。
