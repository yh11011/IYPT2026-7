# Research Questions — Tennis Racket Theorem

2026-10-28 已完成以下六題的理論與數值分析，成果見 [`research_report.md`](../research_report.md) 與 [`3d-model/research/`](../3d-model/research/)。尚無實體實驗資料；實驗方案與不確定度規劃已整理進簡報。正式研究主線如下。

## RQ1 — 為什麼中間主軸不穩定？
以 Euler equations 與線性穩定性分析證明：若 $I_1<I_2<I_3$，繞 $I_1$、$I_3$ 的純旋轉為線性穩定，而繞 $I_2$ 的純旋轉具有實特徵值，會放大小擾動。

## RQ2 — 失穩有多快？
研究線性成長率

$$
\lambda=\Omega\sqrt{\frac{(I_2-I_1)(I_3-I_2)}{I_1I_3}}
$$

對 $\Omega$ 與主轉動慣量比例的依賴。

## RQ3 — 初始擾動影響「等待翻轉」還是「翻轉本身」？
不再只用單一 $t_f$。區分：onset time、flip duration、full flip time。

## RQ4 — 角速度翻轉與姿態翻轉是否相同？
既有 `omega_2 = 0` 只保留為動力學診斷。正式可觀察翻轉改由 quaternion 所描述的 body-axis orientation 定義。

## RQ5 — 不同初始條件是否產生不同翻轉模式？
利用 $E$、$L^2$、$2EI_2-L^2$ 與相空間軌道分類初始狀態，觀察 separatrix 兩側是否出現不同翻轉型態。

## RQ6 — 自由落體時間是否足以讓翻轉被觀察？
理想均勻重力場中，重力對質心的淨力矩為零，因此平移與自轉可近似解耦；但飛行時間會限制是否能看見完整翻轉。

同高拋回原高度時：

$$
T_{flight}=\frac{2v_{0y}}{g}.
$$

比較 $T_{flight}$ 與 onset/full-flip time，建立落地前能否看見完整翻轉的條件。

## 報告結果的證據層級

1. 理論預測
2. 數值模擬
3. 實體實驗

在實驗完成前，任何數值模擬結果都不得寫成「實驗驗證」。
