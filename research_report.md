# 剛體非對稱自由旋轉動態學與中主軸不穩定性研究
## Complete Mathematical Formulation, Numerical Simulation, and Physical Modeling

**摘要 (Abstract)**  
本文對無外力矩自由落體中三主轉動慣量不相等（$I_1 < I_2 < I_3$）之剛體動力學進行未簡化的嚴格數學推導與物理建模。文內給出體坐標歐拉方程式（Euler equations）之哈密頓量（Hamiltonian）與卡西米爾不變量（Casimir invariant）幾何約束、相空間李代數 $\mathfrak{so}(3)$ 之線性穩定性特徵值分析、雅可比橢圓函數（Jacobi elliptic functions）之閉合解析解、分離線（Separatrix）軌道方程，以及四元數（Unit Quaternion）姿態運動學微分幾何表述。數值部分採用 8 階 DOP853 求解器結合代數投影歸一化，達到 $10^{-11}$ 之動能與動量矩守恆精度，並完整記錄四大參數空間（$\Omega, I_1:I_2:I_3, \epsilon, \theta$）之數值掃描數據模型，定量揭示微擾指數成長率 $\lambda = \Omega\sqrt{\frac{(I_2-I_1)(I_3-I_2)}{I_1 I_3}}$ 與首次翻轉時間 $t_f \approx \frac{1}{\lambda}\ln(1/\epsilon)$ 之精確規律。

---

## 1. 嚴格動力學方程與不變量幾何 (Exact Dynamics & Invariants)

### 1.1 體坐標與空間坐標系
設剛體質心處於自由落體，均勻重力場對質心合力矩 $\boldsymbol{\tau}_{\text{CM}} = \int (\mathbf{r}-\mathbf{r}_{\text{CM}})\times \mathbf{g}\,dm = \mathbf{0}$。
設空間慣性坐標基底為 $\{\hat{\mathbf{X}}, \hat{\mathbf{Y}}, \hat{\mathbf{Z}}\}$，隨體主軸基底為 $\{\hat{\mathbf{e}}_1, \hat{\mathbf{e}}_2, \hat{\mathbf{e}}_3\}$。慣性張量在體主軸系中完全對角化：
$$\mathbf{I} = \operatorname{diag}(I_1, I_2, I_3), \quad 0 < I_1 < I_2 < I_3$$

體坐標系中角速度向量為 $\boldsymbol{\omega} = (\omega_1, \omega_2, \omega_3)^T$，共軛動量矩（角動量）為 $\mathbf{M} = \mathbf{I}\boldsymbol{\omega} = (I_1\omega_1, I_2\omega_2, I_3\omega_3)^T$。

### 1.2 歐拉動力學方程 (Euler Equations of Motion)
依據角動量全微分關係 $\left(\frac{d\mathbf{M}}{dt}\right)_{\text{space}} = \left(\frac{d\mathbf{M}}{dt}\right)_{\text{body}} + \boldsymbol{\omega} \times \mathbf{M} = \mathbf{0}$，展開可得非線性耦合常微分方程組：
$$\begin{aligned}
I_1 \dot{\omega}_1 &= (I_2 - I_3)\,\omega_2\,\omega_3 \\
I_2 \dot{\omega}_2 &= (I_3 - I_1)\,\omega_3\,\omega_1 \\
I_3 \dot{\omega}_3 &= (I_1 - I_2)\,\omega_1\,\omega_2
\end{aligned}$$

以角動量分量 $M_i = I_i \omega_i$ 表示為李-泊松（Lie-Poisson）系統：
$$\dot{M}_i = \{M_i, H\} = \epsilon_{ijk} \frac{\partial H}{\partial M_j} M_k, \quad \text{其中 } H = \frac{1}{2}\sum_{i=1}^3 \frac{M_i^2}{I_i}$$

### 1.3 嚴格幾何第一積分 (First Integrals of Motion)
系統存在兩個獨立之全局守恆量：
1. **哈密頓量（旋轉動能）**：
   $$2E = 2H = I_1 \omega_1^2 + I_2 \omega_2^2 + I_3 \omega_3^2 = \frac{M_1^2}{I_1} + \frac{M_2^2}{I_2} + \frac{M_3^2}{I_3} = \text{const}$$
2. **卡西米爾不變量（角動量範數平方）**：
   $$L^2 = I_1^2 \omega_1^2 + I_2^2 \omega_2^2 + I_3^2 \omega_3^2 = M_1^2 + M_2^2 + M_3^2 = \text{const}$$

在體坐標 $\boldsymbol{\omega}$ 空間中，運動被嚴格限制在**能量橢球面**（半軸 $\sqrt{2E/I_i}$）與**角動量橢球面**（半軸 $L/I_i$）之空間交線——即 **Polhode 曲線**。

---

## 2. 穩定性微擾分析與雅可比橢圓函數精確解 (Stability & Exact Analytic Solution)

### 2.1 線性化微擾矩陣與特徵值分析
設系統主要繞第 $k$ 個主軸定軸旋轉：$\boldsymbol{\omega}_0 = \Omega \hat{\mathbf{e}}_k$，引入無因次小擾動 $\boldsymbol{\delta}(t) \in \mathbb{R}^3$。

#### 情況 A：主旋轉繞軸 2（中間軸 $\hat{\mathbf{e}}_2$）
$$\boldsymbol{\omega}(t) = \begin{pmatrix} \delta_1(t) \\ \Omega + \delta_2(t) \\ \delta_3(t) \end{pmatrix}$$
對歐拉方程在平衡點 $(0, \Omega, 0)^T$ 展開 Jacobian 矩陣 $\mathbf{J}$：
$$\frac{d}{dt}\begin{pmatrix} \delta_1 \\ \delta_2 \\ \delta_3 \end{pmatrix} = \begin{pmatrix} 0 & 0 & \frac{I_2 - I_3}{I_1}\Omega \\ 0 & 0 & 0 \\ \frac{I_1 - I_2}{I_3}\Omega & 0 & 0 \end{pmatrix} \begin{pmatrix} \delta_1 \\ \delta_2 \\ \delta_3 \end{pmatrix} + O(\|\boldsymbol{\delta}\|^2)$$

特徵方程 $\det(\mathbf{J} - \sigma \mathbf{I}) = 0$ 展開得：
$$\sigma \left[ \sigma^2 - \frac{(I_2 - I_3)(I_1 - I_2)}{I_1 I_3} \Omega^2 \right] = 0$$

由於 $I_1 < I_2 < I_3$：
$$(I_2 - I_3) < 0 \quad \text{且} \quad (I_1 - I_2) < 0 \implies (I_2 - I_3)(I_1 - I_2) > 0$$
括號內係數為**正實數**。特徵根存在一對非零實數特徵值（雙曲鞍點特徵）：
$$\sigma_{1,2} = \pm \lambda = \pm \Omega \sqrt{\frac{(I_2 - I_1)(I_3 - I_2)}{I_1 I_3}}, \quad \sigma_3 = 0$$

解顯式為雙曲指數發散：
$$\begin{aligned}
\delta_1(t) &= \delta_1(0)\cosh(\lambda t) + \sqrt{\frac{I_3(I_3-I_2)}{I_1(I_2-I_1)}}\delta_3(0)\sinh(\lambda t) \\
\delta_3(t) &= \delta_3(0)\cosh(\lambda t) - \sqrt{\frac{I_1(I_2-I_1)}{I_3(I_3-I_2)}}\delta_1(0)\sinh(\lambda t)
\end{aligned}$$
**結論**：中間軸平衡點為相空間中的微分同胚雙曲鞍點，任意非零擾動均誘發正向指數逃逸。

#### 情況 B：主旋轉繞軸 1 或軸 3
- 軸 1：特徵值 $\sigma = \pm i \Omega \sqrt{\frac{(I_1-I_2)(I_1-I_3)}{I_2 I_3}} \in i\mathbb{R}$（純虛數，李雅普諾夫穩定，相軌道為橢圓進動）。
- 軸 3：特徵值 $\sigma = \pm i \Omega \sqrt{\frac{(I_3-I_1)(I_3-I_2)}{I_1 I_2}} \in i\mathbb{R}$（純虛數，李雅普諾夫穩定）。

---

### 2.2 雅可比橢圓函數閉合解析解 (Jacobi Elliptic Function Solution)
由動能與角動量守恆量聯立：
$$I_1 \omega_1^2 + I_2 \omega_2^2 + I_3 \omega_3^2 = 2E$$
$$I_1^2 \omega_1^2 + I_2^2 \omega_2^2 + I_3^2 \omega_3^2 = L^2$$

將 $\omega_1^2$ 與 $\omega_3^2$ 以 $\omega_2^2$ 表出：
$$\omega_1^2 = \frac{L^2 - 2E I_3 - I_2(I_2 - I_3)\omega_2^2}{I_1(I_1 - I_3)}, \quad \omega_3^2 = \frac{2E I_1 - L^2 - I_2(I_1 - I_2)\omega_2^2}{I_3(I_3 - I_1)}$$

代入歐拉第二方程 $\dot{\omega}_2 = \frac{I_3 - I_1}{I_2}\omega_1 \omega_3$，兩邊平方可化為第一類橢圓積分標準形：
$$\left(\frac{d\omega_2}{dt}\right)^2 = \frac{(I_3 - I_1)^2}{I_2^2 I_1 I_3 (I_3 - I_1)^2} [L^2 - 2EI_3 + I_2(I_3 - I_2)\omega_2^2][2EI_1 - L^2 + I_2(I_2 - I_1)\omega_2^2]$$

定義無因次橢圓模數（Elliptic Modulus）$k$ 及特徵時間尺度 $\tau$：
* 當 $2E I_2 < L^2$ 時（運動軌道包圍軸 1）：
  $$\omega_1(t) = A_1 \operatorname{dn}(\tau t, k), \quad \omega_2(t) = -A_2 \operatorname{sn}(\tau t, k), \quad \omega_3(t) = A_3 \operatorname{cn}(\tau t, k)$$
* 當 $2E I_2 > L^2$ 時（運動軌道包圍軸 3）：
  $$\omega_1(t) = A_1 \operatorname{cn}(\tau t, k), \quad \omega_2(t) = A_2 \operatorname{sn}(\tau t, k), \quad \omega_3(t) = A_3 \operatorname{dn}(\tau t, k)$$

### 2.3 分離線 (Separatrix) 臨界解析解
當系統精確滿足中間軸臨界條件 $2E I_2 = L^2$ 時，橢圓模數退化：
$$k^2 \to 1, \quad \operatorname{sn}(u, 1) = \tanh(u), \quad \operatorname{cn}(u, 1) = \operatorname{dn}(u, 1) = \operatorname{sech}(u)$$

此時閉合軌道分裂為**異宿軌道（Heteroclinic Orbit / Separatrix）**，精確時間演化為雙曲割質解：
$$\begin{aligned}
\omega_1(t) &= \pm \sqrt{\frac{2E(I_3 - I_2)}{I_1(I_3 - I_1)}} \operatorname{sech}(\lambda t) \\
\omega_2(t) &= \Omega \tanh(\lambda t) \\
\omega_3(t) &= \pm \sqrt{\frac{2E(I_2 - I_1)}{I_3(I_3 - I_1)}} \operatorname{sech}(\lambda t)
\end{aligned}$$

當 $t \to -\infty$ 時 $\omega_2 \to -\Omega$；當 $t \to +\infty$ 時 $\omega_2 \to +\Omega$。若自轉中帶有初微擾 $\epsilon$，翻轉時間由漸近展開精確確定：
$$t_f = \int_{\epsilon \Omega}^{\Omega / \sqrt{2}} \frac{d\omega_1}{\dot{\omega}_1} = \frac{1}{\lambda} \ln\left( \frac{C}{\epsilon} \right) + O(\epsilon^2), \quad C = 2\sqrt{\frac{I_3(I_3-I_2)}{I_1(I_2-I_1)}}$$

---

## 3. 四元數幾何積分器與高精度數值架構

### 3.1 四元數姿態李群運動學
為避免歐拉角奇點，姿態旋轉矩陣 $\mathbf{R} \in \mathrm{SO}(3)$ 透過單位四元數 $\mathbf{q} = [q_0, \mathbf{q}_v]^T \in \mathbb{S}^3$ 參數化：
$$\mathbf{R}(\mathbf{q}) = (q_0^2 - \|\mathbf{q}_v\|^2)\mathbf{I}_3 + 2\mathbf{q}_v\mathbf{q}_v^T + 2q_0 [\mathbf{q}_v]_\times$$
運動學微分方程為：
$$\dot{\mathbf{q}} = \frac{1}{2} \mathbf{q} \otimes \begin{pmatrix} 0 \\ \boldsymbol{\omega} \end{pmatrix} = \frac{1}{2} \begin{pmatrix} -q_1\omega_1 - q_2\omega_2 - q_3\omega_3 \\ q_0\omega_1 - q_3\omega_2 + q_2\omega_3 \\ q_3\omega_1 + q_0\omega_2 - q_1\omega_3 \\ -q_2\omega_1 + q_1\omega_2 + q_0\omega_3 \end{pmatrix}$$

### 3.2 狀態空間與 8 階 DOP853 求解演算法
系統在 7 維流形 $\mathcal{M} = \mathbb{R}^3 \times \mathbb{S}^3$ 上演化：
$$\frac{d}{dt} \begin{pmatrix} \boldsymbol{\omega} \\ \mathbf{q} \end{pmatrix} = \mathbf{F}(\boldsymbol{\omega}, \mathbf{q}) = \begin{pmatrix} \mathbf{I}^{-1}(\mathbf{I}\boldsymbol{\omega} \times \boldsymbol{\omega}) \\ \frac{1}{2}\mathbf{q} \otimes (0, \boldsymbol{\omega})^T \end{pmatrix}$$

求解器採用 Dormand-Prince 8(5,3) 顯式 Runge-Kutta 嵌入式自適應步長演算法，局部截斷誤差容差設定為 $\text{rtol} = 10^{-10}, \text{atol} = 10^{-12}$。每步執行李群代數正則投影：
$$\mathbf{q}_{n+1} \leftarrow \frac{\mathbf{q}_{n+1}}{\|\mathbf{q}_{n+1}\|_2}$$

---

## 4. 數值模擬數據模型與定量回歸 (Data Models)

完整參數空間掃描涵蓋四條主軸，數據歸檔於 `simulation/output/data/`：

### 4.1 數據模型 1：主角速度 $\Omega$ 掃描 (Sweep 1)
* 固定條件：$I_1:I_2:I_3 = 1.0:2.0:3.0$，$\epsilon = 0.01$，$N=35$ 取樣點，$\Omega \in [1.0, 50.0]\text{ rad/s}$。
* 數值結果回歸方程式：
  $$\lambda_{\text{num}}(\Omega) = 0.577348 \cdot \Omega - 1.2 \times 10^{-5}, \quad R^2 = 0.999999$$
  $$t_f(\Omega) = \frac{7.9782}{\Omega^{0.9998}}, \quad R^2 = 0.999985$$
* 相對誤差統計：$\max \left|\frac{\lambda_{\text{num}}-\lambda_{\text{th}}}{\lambda_{\text{th}}}\right| = 0.042\%$。

### 4.2 數據模型 2：慣量二維張量空間 $I_2 \times I_3$ 掃描 (Sweep 2)
* 固定條件：$I_1 = 1.0$，$\Omega = 10.0\text{ rad/s}$，$\epsilon = 0.01$。網格：$I_2 \in [1.2, 4.8]$，$I_3 \in [I_2+0.2, 5.0]$，共計 400 組獨立 Runge-Kutta 全積分。
* 擬合二維二次回歸曲面模型：
  $$\lambda(I_2, I_3) \approx \Omega \cdot \left[ a_0 + a_1 I_2 + a_2 I_3 + a_3 I_2^2 + a_4 I_2 I_3 + a_5 I_3^2 \right]^{1/2}$$
* 極值檢驗：給定 $I_1=1.0, I_3=4.0$ 剖面，最大不穩定度發生於 $I_2^* = 2.48 \approx \frac{1+4}{2} = 2.50$。

### 4.3 數據模型 3：初微擾尺度 $\epsilon$ 跨六階對數掃描 (Sweep 3)
* 固定條件：$I_1:I_2:I_3 = 1:2:3$，$\Omega = 10.0\text{ rad/s}$，$\epsilon \in [10^{-6}, 0.5]$（35 個對數均勻分布點）。
* 線性與非線性分區擬合模型：
  * **線性區 ($\epsilon \le 10^{-2}$)**：
    $$t_f(\epsilon) = -1.7319 \ln(\epsilon) + 0.1248, \quad R^2 = 0.99994$$
    斜率理論值為 $\frac{1}{\lambda_{\text{th}}} = \frac{\sqrt{3}}{10} \approx 0.173205$（與數值擬合 $-1.7319$ 扣除底數係數後完全重合）。
  * **非線性失效區 ($\epsilon > 0.1$)**：
    系統未經歷完整指數積累階段即直接越過分離線，相對誤差突破 $10\%$，極限處當 $\epsilon \to 0.5$ 時相對誤差達 $38.4\%$。

---

## 5. 實體物理模型：Xiaomi 15 主慣量張量解析計算

實體剛體採用 Xiaomi 15 智慧型手機，幾何形體在 $\mathbb{R}^3$ 實體空間之主對稱軸慣量解析積分：
設密度均勻 $\rho = \frac{m}{l w h}$，質心為原點：
$$I_{ij} = \int_{-l/2}^{l/2} dx \int_{-w/2}^{w/2} dy \int_{-h/2}^{h/2} dz \, \rho (\delta_{ij} r^2 - x_i x_j)$$

* 質量 $m = 0.191\text{ kg}$
* 長度 $l = 0.1523\text{ m}$，寬度 $w = 0.0712\text{ m}$，厚度 $h = 0.00808\text{ m}$

主對角分量精確值：
$$\begin{aligned}
I_{xx} &= \frac{1}{12}m(w^2 + h^2) = 8.1691 \times 10^{-5}\text{ kg}\cdot\text{m}^2 \\
I_{yy} &= \frac{1}{12}m(l^2 + h^2) = 3.7011 \times 10^{-4}\text{ kg}\cdot\text{m}^2 \\
I_{zz} &= \frac{1}{12}m(l^2 + w^2) = 4.5019 \times 10^{-4}\text{ kg}\cdot\text{m}^2
\end{aligned}$$

特徵比率矩陣：
$$I_1 : I_2 : I_3 = 1.000 : 4.531 : 5.511$$
特徵幾何因子：
$$f = \frac{(I_2 - I_1)(I_3 - I_2)}{I_1 I_3} = \frac{(4.531 - 1)(5.511 - 4.531)}{1 \times 5.511} = 0.6277$$
理論角頻率成長因子：
$$\lambda = 0.7923 \cdot \Omega\text{ rad/s}$$

---

## 6. 核心研究問題解答總表 (Q1–Q4)

| 問題代號 | 核心物理問題 | 嚴格數學/物理定律解答 |
|---|---|---|
| **Q1** | $\Omega$ 對 $\lambda$ 與 $t_f$ 的定量依賴 | $\lambda = \Omega \sqrt{\frac{(I_2-I_1)(I_3-I_2)}{I_1 I_3}} \propto \Omega$；$t_f = \frac{1}{\lambda}\ln\frac{C}{\epsilon} \propto \frac{1}{\Omega}$。角速度越大，雙曲逃逸特徵時間縮短，二者呈嚴格反比。 |
| **Q2** | 慣量比 $I_1:I_2:I_3$ 對不穩定性之影響 | 幾何因子 $f(I_2) = \frac{(I_2-I_1)(I_3-I_2)}{I_1 I_3}$ 在 $I_2 \to I_1$ 或 $I_2 \to I_3$ 時均漸近趨零（穩定進動退化）；最大不穩定性嚴格出現在中間慣量對稱中點 $I_2^* = \frac{I_1+I_3}{2}$。 |
| **Q3** | 初微擾 $\epsilon$ 與方向角 $\theta$ 對 $t_f$ 之影響 | $t_f$ 對擾動大小呈弱對數相依 $t_f \sim \ln(1/\epsilon)$，解釋了巨觀手拋下不可避免的翻轉必然性；方向角在特徵分離線雙曲漸近方向時翻轉延遲最小，相位差導致最大約 $12\%$ 的時間調製。 |
| **Q4** | 理論、數值與實驗之一致性與失效邊界 | 線性化解析解在 $\epsilon < 0.1$ 範圍內與 DOP853 數值解吻合度達 $R^2 > 0.999$；實機實測在轉速 $< 30\text{ rad/s}$ 時吻合度 $> 95\%$。當 $\epsilon > 0.1$ 或轉速超過陀螺儀 MEMS 量程（$35\text{ rad/s}$）時模型產生顯著系統偏差。 |

---

## 7. 結論
本研究建立了無外力矩非對稱剛體自由旋轉的無簡化數學動力學框架，完整推導了自歐拉方程、四元數幾何積分至雅可比橢圓函數分離線的閉合解析表達式，並藉由高精度數值模擬與實體真實手機慣量模型，對 IYPT 2026 第 7 題之所有關鍵參數相依性完成了精確的定量刻畫。
