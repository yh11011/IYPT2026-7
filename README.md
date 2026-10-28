# IYPT 2026 Problem 7 — Tennis Racket Theorem

**2026-10-28：六題理論與數值研究、63 組案例與 31 頁完整簡報已交付。** [研究成果](research_report.md) · [線上簡報與下載](https://dzhanibekov.nex11.me/research/)。包含 PPTX（講者備註與 HTML 附件）、PDF、單檔離線 HTML、原始資料與來源快照；尚無實體實驗量測。

目前正式數值流程為 **v2**：請先閱讀 [數值研究與重現指南](docs/simulation_research_v2.md)。執行 `python3 simulation/scaling_study.py` 產生可追溯的研究圖表，或以 `python3 simulation/research.py` 匯出單次設定與軌跡。根目錄與 3D 入口共用研究介面。

下方舊版輸出路徑說明屬歷史流程；`observable_study.py` 現在導向獨立的 v2 研究目錄。舊版姿態軸與 epsilon 定義產生的數字必須重新計算。
### 剛體非對稱自由旋轉與中間軸不穩定性研究

本倉庫是 IYPT 2026 Problem 7「Tennis Racket Theorem」的**理論與數值研究工作區**。目前已完成六個研究問題的理論與數值分析、3D 互動模型、完整簡報與實驗方案設計；**尚未進行正式實體實驗，因此本倉庫不宣稱任何實驗驗證結果。**

目前內容包含：
1. **理論與數值研究成果**（`research_report.md`）
2. **Python 數值模擬工具**（`simulation/`）
3. **可觀察翻轉量分析**（姿態角、onset time、flip duration、full-flip time、free-fall visibility）
4. **實驗規劃**（`experiment/`）
5. **理論推導筆記**（`theory/theory_derivation.md`）
6. **3D 即時互動模擬器**（根目錄 `index.html` 與 `3d-model/`）

> 線上即時模擬器：<https://dzhanibekov.nex11.me/>

---

## 目前研究階段

- [x] 題目解析與核心物理問題整理
- [x] 無外力矩剛體 Euler equations 建模
- [x] 中間主軸線性穩定性分析
- [x] Python 數值求解器與參數掃描程式
- [x] Quaternion 姿態追蹤
- [x] 姿態翻轉 observable 定義
- [x] 自由落體可觀察時間模型
- [x] 數值研究自動產圖與擬合程式
- [x] 基本 regression tests / GitHub Actions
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
├── README.md
├── research_report.md
├── requirements.txt
├── 題目-中.txt / 題目-英.txt
│
├── docs/
│   └── research_questions.md          # 正式研究問題 RQ1–RQ6
│
├── simulation/
│   ├── euler_solver.py                # Euler equations + quaternion 姿態積分
│   ├── observables.py                 # 姿態翻轉與 free-fall observable
│   ├── observable_study.py            # epsilon / free-fall 數值研究、擬合與產圖
│   ├── validation.py                  # 數值求解器驗證
│   ├── plotting.py                    # 相圖、角速度與 Polhode 視覺化
│   ├── parameter_sweep.py             # Ω、慣量比例、ε、擾動方向參數掃描
│   ├── theory_comparison.py           # 理論預測與數值解比較
│   ├── animation.py                   # 3D 動畫
│   └── data_analysis.py               # 未來實驗資料分析工具
│
├── tests/
│   └── test_simulation.py             # 守恆量、quaternion、observable regression tests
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

## 建議先執行的數值研究

安裝依賴：

```bash
python -m pip install -r requirements.txt
```

先跑 regression tests：

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

再執行 observable study：

```bash
python simulation/observable_study.py
```

程式會在 `simulation/output/observables/` 產生：

- `orientation_definition.png`：姿態角與 onset / flip-start / flip-end / full-flip 定義
- `epsilon_observables.csv`：不同初始擾動的數值結果
- `epsilon_timing.png`：epsilon 對 onset / full-flip time 的影響
- `epsilon_flip_duration.png`：epsilon 對快速翻轉持續時間的影響
- `epsilon_log_fit.png`：檢查 `t ~ ln(1/epsilon)` 的數值趨勢
- `epsilon_fit_summary.json`：由實際模擬輸出自動計算的 slope / R²
- `free_fall_visibility.csv`：不同垂直初速度的可觀察條件
- `free_fall_visibility.png`：飛行時間與翻轉時間比較
- `free_fall_summary.json`：理想模型下的臨界垂直初速度
- `NUMERICAL_STUDY_README.md`：該次執行結果摘要

這些皆為**數值模擬輸出，不是實驗資料**。

---

## 正式翻轉 observable

既有 `find_flip_time()` 以 `omega_2 = 0` 的第一次過零作為動力學診斷；它不再被視為唯一的「肉眼翻轉時間」。

正式數值研究改以 quaternion 姿態追蹤選定 body axis，並使用明確的 operational definitions：

- onset：姿態角首次達 15°
- rapid flip start：首次達 45°
- rapid flip end：首次達 135°
- full flip：首次達 170°
- flip duration：135° crossing time − 45° crossing time

這些角度不是自然常數；未來必須在報告中明確交代，並可依實驗影像分析需求調整。

---

## 目前可採用的理論預測

設三個主轉動慣量滿足

$$I_1<I_2<I_3.$$

對接近中間主軸 $I_2$ 的旋轉，在小擾動近似下，擾動成長率為

$$
\lambda=\Omega\sqrt{\frac{(I_2-I_1)(I_3-I_2)}{I_1I_3}}.
$$

因此可提出以下**待數值模擬與實驗檢驗的預測**：

- 初始自旋角速度 $\Omega$ 越大，擾動成長越快。
- 當 $I_2$ 接近 $I_1$ 或 $I_3$ 時，中間軸不穩定性減弱。
- 小擾動條件下，等待翻轉的特徵時間預期具有

$$
t\sim\frac{1}{\lambda}\ln\frac{C}{\epsilon}
$$

的形式，其中常數 $C$ 依初始條件與 observable 定義而改變。

數值研究應比較由資料擬合得到的 `ln(1/epsilon)` slope 與理論的

$$
\frac{1}{\lambda},
$$

而不是預先手寫 R² 或斜率。

---

## 關於自由落體

在均勻重力場且忽略空氣阻力時，重力通過質心，不對剛體質心產生淨外力矩，因此平移與旋轉可近似解耦；但飛行時間限制了翻轉是否能在落地前被觀察。

若垂直初速度為 $v_{0y}$，且拋出與落回高度相同：

$$
T_{\mathrm{flight}}=\frac{2v_{0y}}{g}.
$$

因此可以定義「完整翻轉可見」條件：

$$
T_{\mathrm{flight}}\ge t_{\mathrm{full\ flip}}.
$$

這提供了 IYPT 題目中 `during its free fall` 與旋轉動力學之間的直接連接。

---

## 數值模擬的證據層級

Python 模擬使用的就是同一組 Euler equations，因此「理論與數值結果高度一致」只能視為**數值方法與方程實作的一致性檢查**，不能取代真實實驗驗證。

正式研究的證據鏈應為：

**理論預測 → 數值模擬 → 實體實驗 → 誤差與失效範圍分析**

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
