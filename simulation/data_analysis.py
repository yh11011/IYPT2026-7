"""
Phyphox 實驗數據分析 (Experimental Data Analysis)
==================================================
分析手機陀螺儀記錄的 CSV 數據，提取翻轉時間和成長率，
並與數值模擬進行比較。
"""

import os
import sys
import glob
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from euler_solver import (
    RigidBody, simulate, find_flip_time, compute_growth_rate,
    theoretical_growth_rate, theoretical_flip_time
)

plt.rcParams.update({
    'font.size': 11, 'axes.labelsize': 13, 'axes.titlesize': 14,
    'lines.linewidth': 1.5, 'axes.unicode_minus': False,
})
try:
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
except Exception:
    pass


def load_phyphox_csv(filepath):
    """
    載入 Phyphox 導出的 CSV 數據。
    Phyphox gyroscope 數據通常有以下欄位:
    Time (s), Gyroscope x (rad/s), Gyroscope y (rad/s), Gyroscope z (rad/s)

    回傳 (time, omega_x, omega_y, omega_z) 四個 numpy 陣列。
    """
    # 嘗試不同分隔符
    for sep in [',', '\t', ';']:
        try:
            data = np.genfromtxt(filepath, delimiter=sep, skip_header=1, filling_values=np.nan)
            if data.ndim == 2 and data.shape[1] >= 4:
                # 移除 NaN 行
                valid = ~np.any(np.isnan(data[:, :4]), axis=1)
                data = data[valid]
                return data[:, 0], data[:, 1], data[:, 2], data[:, 3]
        except Exception:
            continue

    raise ValueError(f"無法讀取 CSV 檔案: {filepath}")


def analyze_single_experiment(filepath, phone_body, axis_name='intermediate',
                              omega_main_axis=1, output_dir=None):
    """
    分析單次實驗數據。

    Parameters
    ----------
    filepath : str
        Phyphox CSV 路徑
    phone_body : RigidBody
        手機的 RigidBody 物件 (用於模擬比較)
    axis_name : str
        實驗繞的軸名稱 (用於標題)
    omega_main_axis : int
        主旋轉角速度所在的軸 (0, 1, 或 2)
    output_dir : str
        圖片輸出路徑
    """
    if output_dir is None:
        output_dir = os.path.dirname(filepath)

    basename = os.path.splitext(os.path.basename(filepath))[0]
    t, wx, wy, wz = load_phyphox_csv(filepath)

    omega_exp = np.array([wx, wy, wz])

    # --- 圖 1: 實驗三軸角速度 vs 時間 ---
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
    labels = [r'$\omega_x$', r'$\omega_y$', r'$\omega_z$']
    colors = ['#1f77b4', '#2ca02c', '#d62728']

    for i in range(3):
        axes[i].plot(t, omega_exp[i, :], color=colors[i], linewidth=0.8)
        axes[i].set_ylabel(f'{labels[i]} (rad/s)')
        axes[i].grid(True, alpha=0.3)

    axes[2].set_xlabel('時間 (s)')
    fig.suptitle(f'Phyphox 實驗數據: {axis_name} 軸\n檔案: {basename}', fontsize=13)
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, f'{basename}_timeseries.png'), dpi=300)
    plt.close(fig)

    # --- 提取翻轉時間 ---
    w_main = omega_exp[omega_main_axis, :]
    sign_changes = np.where(np.diff(np.sign(w_main)))[0]

    if len(sign_changes) > 0:
        # 線性插值取精確過零時間
        idx = sign_changes[0]
        if idx + 1 < len(t):
            t_f_exp = t[idx] + (0 - w_main[idx]) / (w_main[idx+1] - w_main[idx]) * (t[idx+1] - t[idx])
        else:
            t_f_exp = t[idx]
        print(f"  實驗翻轉時間 t_f = {t_f_exp:.4f} s")
    else:
        t_f_exp = None
        print(f"  未偵測到翻轉")

    # --- 提取成長率 ---
    # 選取非主軸分量
    other_axes = [i for i in range(3) if i != omega_main_axis]
    growth_signal = np.sqrt(omega_exp[other_axes[0], :]**2 + omega_exp[other_axes[1], :]**2)

    # 取初期成長段
    if t_f_exp is not None:
        mask = t < t_f_exp * 0.3
    else:
        mask = t < t[-1] * 0.2

    if np.sum(mask) > 5 and np.max(growth_signal[mask]) > 1e-3:
        t_fit = t[mask]
        g_fit = np.maximum(growth_signal[mask], 1e-12)
        log_g = np.log(g_fit)
        # 線性回歸
        p = np.polyfit(t_fit, log_g, 1)
        lambda_exp = p[0]
        print(f"  實驗成長率 λ_exp = {lambda_exp:.4f} 1/s")
    else:
        lambda_exp = None
        print(f"  無法擬合成長率")

    # --- 與模擬比較 ---
    Omega_exp = np.max(np.abs(w_main[:10]))  # 估計初始角速度
    if Omega_exp > 0.5:
        epsilon_est = np.mean(growth_signal[:5]) / Omega_exp if np.mean(growth_signal[:5]) > 0 else 0.01

        w0_sim = np.zeros(3)
        w0_sim[omega_main_axis] = Omega_exp
        for ax in other_axes:
            w0_sim[ax] = epsilon_est * Omega_exp

        t_end_sim = t[-1] - t[0]
        t_eval_sim = np.linspace(0, t_end_sim, len(t))

        result_sim = simulate(phone_body, w0_sim, (0, t_end_sim), t_eval=t_eval_sim)

        # 繪製實驗 vs 模擬比較
        fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)

        for i in range(3):
            axes[i].plot(t - t[0], omega_exp[i, :], '-', color=colors[i], alpha=0.7,
                         linewidth=0.8, label='實驗 (Experiment)')
            axes[i].plot(result_sim.t, result_sim.omega[i, :], '--', color='black',
                         linewidth=1.2, label='模擬 (Simulation)')
            axes[i].set_ylabel(f'{labels[i]} (rad/s)')
            axes[i].grid(True, alpha=0.3)
            if i == 0:
                axes[i].legend(fontsize=9)

        axes[2].set_xlabel('時間 (s)')
        fig.suptitle(f'實驗 vs 數值模擬比較: {axis_name} 軸', fontsize=13)
        fig.tight_layout()
        fig.savefig(os.path.join(output_dir, f'{basename}_comparison.png'), dpi=300)
        plt.close(fig)

    return {
        'file': basename,
        'axis': axis_name,
        't_f_exp': t_f_exp,
        'lambda_exp': lambda_exp,
        'Omega_est': Omega_exp,
    }


def check_gyro_saturation(filepath, output_dir=None):
    """
    檢查陀螺儀是否飽和 (saturation)。
    如果角速度值在某個極值附近持續不變（平頂），就可能飽和了。
    """
    t, wx, wy, wz = load_phyphox_csv(filepath)

    max_vals = [np.max(np.abs(wx)), np.max(np.abs(wy)), np.max(np.abs(wz))]
    axis_names = ['x', 'y', 'z']

    print(f"\n陀螺儀量測範圍檢查:")
    for name, val in zip(axis_names, max_vals):
        print(f"  軸 {name}: max |ω| = {val:.2f} rad/s ({np.degrees(val):.1f} °/s)")

    # 常見手機陀螺儀量程：±2000 °/s = ±34.9 rad/s
    TYPICAL_MAX = 34.9  # rad/s
    for name, val in zip(axis_names, max_vals):
        if val > TYPICAL_MAX * 0.95:
            print(f"  ⚠ 軸 {name} 可能已飽和！({val:.1f} rad/s ≈ {np.degrees(val):.0f} °/s)")

    return max_vals


def batch_analyze(data_dir, phone_body, output_dir=None):
    """
    批次分析目錄下所有 CSV 檔案。
    """
    if output_dir is None:
        output_dir = os.path.join(data_dir, 'analysis_output')
    os.makedirs(output_dir, exist_ok=True)

    csv_files = glob.glob(os.path.join(data_dir, '*.csv'))

    if not csv_files:
        print(f"在 {data_dir} 中未找到 CSV 檔案。")
        print("請將 Phyphox 導出的 CSV 檔案放在該目錄中。")
        return []

    results = []
    for f in csv_files:
        print(f"\n--- 分析: {os.path.basename(f)} ---")
        try:
            check_gyro_saturation(f)
            r = analyze_single_experiment(f, phone_body, output_dir=output_dir)
            results.append(r)
        except Exception as e:
            print(f"  ✗ 分析失敗: {e}")

    # 摘要表
    if results:
        print("\n" + "="*60)
        print("實驗摘要")
        print("="*60)
        print(f"{'檔案':<25} {'軸':<15} {'t_f (s)':<12} {'λ (1/s)':<12}")
        print("-" * 64)
        for r in results:
            tf_str = f"{r['t_f_exp']:.4f}" if r['t_f_exp'] is not None else "N/A"
            lam_str = f"{r['lambda_exp']:.4f}" if r['lambda_exp'] is not None else "N/A"
            print(f"{r['file']:<25} {r['axis']:<15} {tf_str:<12} {lam_str:<12}")

    return results


if __name__ == '__main__':
    print("="*50)
    print("Tennis Racket Theorem — 實驗數據分析")
    print("="*50)

    # 小米 15 的轉動慣量 (近似為均勻長方體)
    # 尺寸: 152.3 × 71.2 × 8.08 mm, 質量: 191 g
    m = 0.191  # kg
    l = 0.1523  # m (最長邊)
    w = 0.0712  # m
    h = 0.00808  # m

    # 主軸轉動慣量 (均勻長方體公式)
    Ix = m * (w**2 + h**2) / 12   # 繞 x 軸 (垂直寬和厚)
    Iy = m * (l**2 + h**2) / 12   # 繞 y 軸 (垂直長和厚)
    Iz = m * (l**2 + w**2) / 12   # 繞 z 軸 (垂直長和寬)

    # 排序 → minimum / intermediate / maximum
    I_sorted = sorted([(Ix, 'x'), (Iy, 'y'), (Iz, 'z')])
    print(f"\n小米 15 轉動慣量:")
    for I_val, axis in I_sorted:
        print(f"  I_{axis} = {I_val:.6e} kg·m²")
    print(f"  排序: I_{I_sorted[0][1]} < I_{I_sorted[1][1]} < I_{I_sorted[2][1]}")
    print(f"  中間軸 (intermediate axis): {I_sorted[1][1]} 軸 → 繞此軸旋轉會不穩定翻轉")

    phone_body = RigidBody(I_sorted[0][0], I_sorted[1][0], I_sorted[2][0])

    # 分析數據
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            '..', 'experiment', 'phyphox_data')

    if os.path.isdir(data_dir):
        batch_analyze(data_dir, phone_body)
    else:
        print(f"\n數據目錄不存在: {data_dir}")
        print("請建立該目錄並將 Phyphox CSV 檔案放入其中。")
        print("提示: 在 Phyphox 中選擇 Gyroscope 實驗，拋擲後導出 CSV。")
        os.makedirs(data_dir, exist_ok=True)
        print(f"已建立空目錄: {data_dir}")
