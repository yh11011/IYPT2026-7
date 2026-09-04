# IYPT 2026 Problem 7 — Tennis Racket Theorem
### 剛體非對稱自由旋轉與中間軸不穩定性研究

本倉庫是 IYPT 2026 Problem 7「Tennis Racket Theorem」的**研究前置準備工作區**。目前已完成理論整理、數值模擬工具、3D 互動模型與實驗方案設計；**尚未進行正式實體實驗，因此本倉庫不宣稱任何實驗驗證結果。**

目前內容包含：
1. **研究前置整理**（`research_report.md`）
2. **Python 數值模擬工具**（`simulation/`：Euler equations、四元數姿態積分、參數掃描、圖表與動畫）
3. **實驗規劃**（`experiment/`：主慣量估算、Phyphox 量測 SOP、可變慣量裝置設計）
4. **理論推導筆記**（`theory/theory_derivation.md`）
5. **3D 即時互動模擬器**（根目錄 `index.html` 與 `3d-model/`）

> 線上即時模擬器：<https://dzhanibekov.nex11.me/>

---

## 目前研究階段

- [x] 題目解析與核心物理問題整理
- [x] 無外力矩剛體 Euler equations 建模
- [x] 中間主軸線性穩定性分析
- [x] Python 數值求解器與參數掃描程式
- [x] 3D 互動視覺化工具
- [x] 實驗方案與量測流程設計
- [ ] 正式執行實體實驗
- [ ] 蒐集與整理原始實驗數據
- [ ] 實驗不確定度與誤差分析
- [ ] 理論／數值模擬／實驗三方比較
- [ ] 最終研究結論與簡報

---

## 專案結構

```text
IYPT2026-7/
├── index.html
├── research_report.md                # 研究前置準備稿
├── 題目-中.txt / 題目-英.txt
│
├── simulation/
│   ├── euler_solver.py               # Euler equations + quaternion 姿態積分
│   ├── validation.py                 # 數值求解器驗證
│   ├── plotting.py                   # 相圖、角速度與 Polhode 視覺化
│   ├── parameter_sweep.py            # Ω、慣量比例、ε、擾動方向參數掃描
│   ├── theory_comparison.py          # 理論預測與數值解比較
│   ├── animation.py                  # 3D 動畫
│   └── data_analysis.py              # 未來實驗資料分析工具
│
├── experiment/
│   ├── phone_inertia.py
│   ├── experiment_guide.md
│   └── variable_inertia_design.md
│
├── theory/
│   └── theory_derivation.md
│
└── 3d-model/
    ├── index.html
    └── README.md
```

---

## 目前可採用的理論預測

設三個主轉動慣量滿足

$$I_1<I_2<I_3.$$

對接近中間主軸 $I_2$ 的旋轉，在小擾動近似下，擾動成長率為

$$
\lambda=\Omega\sqrt{\frac{(I_2-I_1)(I_3-I_2)}{I_1I_3}}.
$$

因此可提出以下**待模擬與實驗檢驗的預測**：

- 初始自旋角速度 $\Omega$ 越大，擾動成長越快。
- 當 $I_2$ 接近 $I_1$ 或 $I_3$ 時，中間軸不穩定性減弱。
- 小擾動條件下，翻轉特徵時間預期具有

$$
t_f\sim\frac{1}{\lambda}\ln\frac{C}{\epsilon}
$$

的形式，其中常數 $C$ 會依初始條件與翻轉定義而改變，因此在正式研究中必須明確定義 $t_f$，不能只靠單一近似式直接當成實驗結論。

---

## 關於自由落體

在均勻重力場且忽略空氣阻力時，重力通過質心，不對剛體質心產生淨外力矩，因此旋轉部分可近似視為無外力矩剛體運動。自由落體主要限制物體在空中的可觀察時間。

後續可比較：

$$
T_{\mathrm{flight}}
$$

與旋轉翻轉的特徵時間 $t_f$，研究物體是否能在落地前完成可觀察的翻轉。

---

## 數值模擬的定位

Python 模擬使用的就是同一組 Euler equations，因此「理論與數值結果高度一致」只能視為**數值方法與方程實作的一致性檢查**，不能取代真實實驗驗證。

正式研究完成後，應將結果分成三層呈現：

**理論預測 → 數值模擬 → 實體實驗**

只有取得真實實驗資料後，才能討論模型對現實物體的吻合程度。

---

## 本地運行 3D 模擬器

```bash
python3 -m http.server 4174
```

再以瀏覽器開啟 `http://localhost:4174`。

---

## 研究狀態聲明

目前所有涉及實體物體的內容皆屬**實驗設計、理論估算或待驗證假設**。在正式實驗完成以前，不應使用「實驗證實」、「吻合度 > X%」、「已驗證模型」等結論性表述。
