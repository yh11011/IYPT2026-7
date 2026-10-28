# 數值研究 v2：定義、驗證與重現

本工具計算無外力矩剛體的 Euler equations 與姿態運動學，輸出屬數值結果。實驗驗證仍需獨立量測。

## 執行方式

需要 Python 3.11+、Node.js 22+；安裝 `requirements.txt` 後執行：

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 simulation/validation.py
python3 simulation/scaling_study.py
python3 simulation/research.py
python3 simulation/research.py --config path/to/config.json --output simulation/output/my-run
python3 -m http.server 4174
```

根目錄網頁導向 `3d-model/` 的共同研究介面。載入單次執行的 `config.json` 即可重播並匯出網頁結果。載入時幾何僅為姿態示意，幾何預設控制會停用；「恢復幾何預設」解除設定。播放速度只改變時間推進速度，觀察期限來自設定。

## 物理約定與介面

### 互動研究工作台

網頁下方同步顯示三軸角速度、翻轉角度及相軌跡。角度曲線的水平虛線標示門檻，垂直虛線標示首次事件；白色游標對應目前 3D 姿態。事件按鈕可跳到最接近該事件的已記錄樣本。

拖曳時間軸或點擊時間曲線會暫停並跳到實際樣本，不插值出新的研究資料。左右箭頭逐樣本查看；「播放」沿已記錄軌跡回放，到最新資料後繼續計算；觀察完成後可按「重播」從頭查看。「最新」只跳到計算進度。回放不改變原始 CSV、事件或觀察截止時間。曲線為顯示效率抽樣繪製，定量分析請用完整匯出資料。

「研究參數」可直接編輯 I₁、I₂、I₃、主軸、Ω、相對擾動 ε、方向 φ 與觀察時間。φ 在其餘兩個軸依索引遞增的平面內量度，單位為度；「使用線性成長方向」填入中間軸的成長模態方向。按「套用並重新計算」才建立新軌跡。非法慣量會顯示錯誤並保留舊結果。套用時保留目前設定的 q₀、積分步長與事件門檻。

介面顯示初始角速度／姿態和中間軸線性 κ、λ；λ 僅適用於小擾動近似。自訂慣量顯示示意模型，不宣稱該形狀具有輸入的慣量。瀏覽器限制每次 120 秒、500,000 積分步及 60,000 樣本，超出時可用 Python 執行。

工作台驗證命令：`node --test tests/test_workbench.js`。完整瀏覽器驗證為 `python3 tests/browser_workbench.py`，需要額外安裝 Playwright 及 Chromium；涵蓋參數套用、非法輸入、事件跳轉、回放不改變匯出資料、設定載入及行動版配置。

- 全部使用 SI 單位；`moments` 是已排序的三個主慣量。要求正值、有限且 `I1 <= I2 <= I3 <= I1 + I2`。不自動排序，避免偷偷改變座標系；呼叫者須同步轉換角速度與姿態。平面與對稱極限合法。
- `omega0` 在主軸 body frame，`q0=[w,x,y,z]` 將 body 轉到 world；主軸 `axis` 使用 0、1、2。預設為中間軸 1。
- `initial_omega` 使用 `epsilon=norm(omega_transverse)/abs(Omega)`；方向 `phi` 在其餘兩軸依索引遞增的平面中定義。預設選中間軸線性成長模態。絕對初始姿態不影響自由旋轉事件時間。
- JSON `version=2`，另含 `duration`、`sample_dt`、`rtol`、`atol`、`fixed_h` 和 `thresholds_deg`。Python 使用 DOP853 容差，網頁使用 RK4 固定步長；最後一步必要時縮短。網頁 CSV 的時間欄位為實際採樣時間，間隔受固定步長量化。
- `flip_observables` 預設軸由舊版 2 改為 1。角度以初始 world 角動量為參考，初始反向時修正符號。一般 `orientation_angle` 仍可作診斷，但不可直接當作翻轉事件。
- 門檻預設為 15° onset、45°開始、135°結束、170°完整反轉；角度門檻首次到達時間以局部線性插值計算。完整反轉計數須先位於對應起始端，再到達相反端；第一次事件時間與反轉計數可因初態未在起始端而不同。過零時間另列。
- 零角動量的方向未定義；Python 陣列使用 NaN，事件 JSON 使用 null。未達門檻代表在觀察期限內未觀察到，不能解讀為永遠不翻轉。

## 證據與驗收

純主軸解析旋轉、對稱陀螺解、任意初始姿態、負自旋和近對稱案例涵蓋符號、座標與特殊情況。跨語言以相同輸入比較角速度、旋轉差角和事件時間；q 與 -q 視為同一姿態。

基準門檻為守恆相對誤差 1e-7、跨語言角速度相對尺度誤差 1e-5、姿態差 1e-4 rad、事件差 1e-3 s；這些不是任意轉速及時間長度的保證。RK4 步長與輸出取樣間隔都需收斂。

尺度研究固定慣量與相對初態比較 `abs(Omega)*t`；小擾動研究分別擬合成長模態和 axis1 擾動，不假設截距一致。報告原始資料、擬合區間、殘差、小擾動子區間、門檻敏感度、短觀察窗與長時間守恆誤差。兩個斜率相近不構成實驗驗證。

每次研究產生獨立目錄，內有逐案例設定、時間序列、事件和 provenance（Git revision、dirty 狀態及依賴版本）。輸出目錄不得覆寫。正式發表前應提交並保存對應程式版本；dirty=true 的 revision 單獨不足以重現未提交程式。

## 舊結果與實驗交接

`observable_study.py` 命令現在導向 v2 研究。歷史 `parameter_sweep.py`、`theory_comparison.py` 和陀螺儀分析仍屬 omega 分量過零診斷，其 flip 標籤不可與 v2 姿態門檻混用。舊輸出須重新計算；舊報告中的數字不會自動獲得 v2 有效性。

下一階段實驗須提供慣量與主軸估計、釋放時間、初始角速度／姿態、實際時間戳及量測不確定度。由動力學積分重建的姿態不能冒充獨立影片量測。先做少量試拍確認事件可辨識，再決定影像追蹤與非理想力矩模型。

## 完整理論與數值研究簡報（2026-10-28）

成果入口：[研究報告](../research_report.md)、[公開下載](https://dzhanibekov.nex11.me/research/)。`simulation/complete_study.py --output NEW_DIRECTORY` 補齊三軸穩定性、慣量成長率、方向／分離軌道與自由落體研究，與 `scaling_study.py` 共 63 組案例。`tools/build_research_presentation.py --study COMPLETE_DIRECTORY --scaling SCALING_DIRECTORY` 由原始結果產出 31 頁 PPTX／PDF／HTML、研究報告、單檔離線 HTML 與資料包；額外依賴見 `tools/presentation-requirements.txt`。

初始成長率擬合只取首次超過上界前的連續初始分支，避免後續翻轉重回相同幅度區間而污染擬合。成長模態基準滿足 `2EI2-L²≈0`，屬分離軌道；不能將數值捨入後的重複翻轉當成物理週期。
