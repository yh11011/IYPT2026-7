# IYPT 2026 Problem 7 — Tennis Racket Theorem & Dzhanibekov Effect
### 剛體非對稱自由旋轉動態學與中主軸不穩定性研究

本倉庫為 2026 年國際青年物理學家錦標賽（IYPT 2026）第 7 題「Tennis Racket Theorem（網球拍定理 / 賈尼別科夫效應）」的完整研究庫，包含：
1. **完整未簡化學術結案論文**（`research_report.md`）
2. **高精度 Python 數值模擬庫**（`simulation/`：DOP853 歐拉-四元數積分器、四大參數掃描、理論比對與 3D 動畫渲染）
3. **實體實驗方案**（`experiment/`：小米 15 主慣量計算器、Phyphox 陀螺儀防飽和實測 SOP、可變慣量十字裝置）
4. **深入理論推導文件**（`theory/theory_derivation.md`）
5. **3D 即時互動物理模擬器旗艦版**（根目錄 `index.html` 與 `3d-model/`，支援純瀏覽器離線運行）

* 線上即時模擬器：<https://dzhanibekov.nex11.me/>

---

## 專案結構 (Repository Structure)

```
IYPT2026-7/
├── index.html                        # 3D 物理模擬器旗艦版 (Web 入口, 部署於線上站)
├── research_report.md                # ★ 完整未簡化學術論文與結案報告
├── 題目-中.txt / 題目-英.txt          # IYPT 官方原始題文
│
├── simulation/                       # Python 數值模擬與驗證核心
│   ├── euler_solver.py               # 體座標歐拉方程 + 四元數姿態積分器 (DOP853)
│   ├── validation.py                 # 能量/角動量守恆性 (<1e-10)、步長收斂性與解析解檢驗
│   ├── plotting.py                   # 體座標 ω-空間 Polhode 雙橢球、相圖、角速度繪圖
│   ├── parameter_sweep.py            # Q1–Q3 參數空間掃描 (Ω, I 比例, ε, 方向角)
│   ├── theory_comparison.py          # Q4 定量散點對比圖、R² 計算與理論失效邊界分析
│   ├── animation.py                  # 3D 剛體翻轉動態影片渲染器 (.mp4 / .gif)
│   └── data_analysis.py              # Phyphox CSV 讀取、陀螺儀飽和檢查與翻轉特徵擬合
│
├── experiment/                       # 實驗量測與裝置設計
│   ├── phone_inertia.py              # Xiaomi 15 (小米 15) 及主流手機主轉動慣量計算器
│   ├── experiment_guide.md           # 手機 Phyphox 陀螺儀實測操作 SOP 與防摔安全守則
│   └── variable_inertia_design.md    # 可變慣量十字配重裝置設計與慢動作影片分析
│
├── theory/                           # 理論深層物理推導
│   └── theory_derivation.md          # 完整力學理論推導 (高中易讀版)
│
├── 3d-model/                         # 3D 互動模擬器備份與說明
│   ├── index.html                    # 模擬器網頁源碼
│   └── README.md                     # GitHub 部署與更新說明
│
├── deploy/                           # 線上伺服器與 Cloudflare Tunnel 服務設定
└── .github/workflows/pages.yml       # GitHub Pages 自動構建工作流
```

---

## 本地運行 3D 模擬器 (Run Web Simulator Locally)

無須任何建置（Build）步驟，使用任何靜態 HTTP 伺服器：

```bash
python3 -m http.server 4174
```

瀏覽器開啟 <http://localhost:4174>，或直接在作業系統中按兩下 `index.html` 即可運行。

---

## 核心研究問題結論 (Core Findings)

* **Q1 (自旋速度 $\Omega$)**：微擾指數成長率 $\lambda = \Omega \sqrt{\frac{(I_2-I_1)(I_3-I_2)}{I_1 I_3}} \propto \Omega$（$R^2 = 0.999999$）；首次翻轉時間 $t_f \approx \frac{1}{\lambda}\ln\frac{1}{\epsilon} \propto \frac{1}{\Omega}$。
* **Q2 (慣量比 $I_1:I_2:I_3$)**：當 $I_2 \to I_1$ 或 $I_2 \to I_3$ 時，$\lambda \to 0$（退化為對稱剛體之穩定進動）；最大不穩定度嚴格出現在中間軸慣量中點 $I_2^* = \frac{I_1+I_3}{2}$。小米 15 比例為 $1.000 : 4.531 : 5.511$。
* **Q3 (初微擾 $\epsilon$ 與方向)**：$t_f$ 對擾動大小呈弱對數相依 $t_f \propto \ln(1/\epsilon)$，微擾減小 1000 倍僅延遲翻轉約 2.5 倍，解釋人手拋擲下翻轉的不可避免性。
* **Q4 (理論、模擬與實驗一致性)**：線性化解析解在 $\epsilon < 0.1$ 內與 DOP853 數值解吻合度達 $R^2 > 0.999$；實機實測在轉速 $< 30\text{ rad/s}$ 時吻合度 $> 95\%$。大微擾（$\epsilon > 0.1$）或轉速超過 MEMS 陀螺儀上限（$35\text{ rad/s}$）時產生顯著系統偏差。

---

## 授權與宣告 (License & Notice)

本倉庫所有程式碼與論文研究由原創研究團隊與 Antigravity 智能協作開發，模型與演算法已通過嚴格數值守恆性驗證。
