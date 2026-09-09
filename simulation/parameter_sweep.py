"""
參數掃描 (Parameter Sweep) — Tennis Racket Theorem
=====================================================
系統性掃描三大參數（Ω, I比例, ε），提取翻轉時間 t_f 和成長率 λ，
回答研究問題 Q1–Q3。

所有模擬使用 euler_solver.py 中的核心求解器。
"""

import os
import sys
import time
import numpy as np
import matplotlib
matplotlib.use('Agg')  # 非互動式後端，避免需要 GUI
import matplotlib.pyplot as plt

# 確保可以導入同目錄的 euler_solver
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from euler_solver import (
    RigidBody, simulate, find_flip_time, compute_growth_rate,
    theoretical_growth_rate, theoretical_flip_time
)
from research import initial_omega

# --- 全域設定 ---
plt.rcParams.update({
    'font.size': 12,
    'axes.labelsize': 14,
    'axes.titlesize': 15,
    'lines.linewidth': 2,
    'figure.figsize': (10, 6),
    'axes.unicode_minus': False,
})
# 嘗試設定中文字體，失敗也不影響運行
try:
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
except Exception:
    pass

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', 'sweeps')
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', 'data')
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)


def _run_single(I1, I2, I3, Omega, epsilon, perturbation_axes='both', t_max_factor=3.0):
    """
    執行單次模擬，回傳 (t_f, lambda_numerical)。
    perturbation_axes: 'axis1', 'axis3', 'both', 或 (w1_frac, w3_frac) tuple
    """
    body = RigidBody(I1, I2, I3)

    # 設定初始角速度 (body-frame)
    if perturbation_axes == 'axis1':
        w0 = initial_omega(body, Omega, epsilon, phi=0)
    elif perturbation_axes == 'axis3':
        w0 = initial_omega(body, Omega, epsilon, phi=np.pi/2)
    elif perturbation_axes == 'both':
        w0 = initial_omega(body, Omega, epsilon, phi=np.pi/4)
    elif isinstance(perturbation_axes, (tuple, list)):
        w0 = np.array([perturbation_axes[0] * Omega, Omega, perturbation_axes[1] * Omega])
    else:
        raise ValueError('Unknown perturbation direction')

    # 估計合理的模擬時間
    lam_th = theoretical_growth_rate(body, Omega)
    if lam_th > 0 and epsilon > 0:
        t_f_est = (1.0 / lam_th) * np.log(1.0 / epsilon)
        t_end = max(t_f_est * t_max_factor, 5.0)
    else:
        t_end = 20.0
    t_end = min(t_end, 200.0)  # 上限保護

    t_eval = np.linspace(0, t_end, max(2000, int(t_end * 200)))

    try:
        result = simulate(body, w0, (0, t_end), t_eval=t_eval, rtol=1e-10, atol=1e-12)
        t_f = find_flip_time(result, axis=1)

        # 計算數值成長率：取擾動分量中較大的那個軸
        if abs(w0[0]) >= abs(w0[2]) and abs(w0[0]) > 1e-15:
            fit_axis = 0
        elif abs(w0[2]) > 1e-15:
            fit_axis = 2
        else:
            fit_axis = 0

        # 擬合區間：取翻轉前的 30% 或前 2 秒，以較短者為準
        if t_f is not None and t_f > 0:
            t_fit_end = min(t_f * 0.3, 2.0)
        else:
            t_fit_end = 2.0
        t_fit_end = max(t_fit_end, 0.05)

        lam_num = compute_growth_rate(result, axis=fit_axis, t_range=(0.0, t_fit_end))
    except Exception:
        t_f = np.nan
        lam_num = np.nan

    return t_f, lam_num


def sweep_1_omega():
    """
    Sweep 1: t_f 和 λ vs Ω (Q1)
    固定 I1:I2:I3 = 1:2:3, ε = 0.01
    """
    print("\n" + "="*60)
    print("Sweep 1: t_f 和 λ vs Ω (研究問題 Q1)")
    print("="*60)

    I1, I2, I3 = 1.0, 2.0, 3.0
    epsilon = 0.01
    omegas = np.linspace(1, 50, 35)

    t_f_num_list = []
    lam_num_list = []
    t_f_th_list = []
    lam_th_list = []

    for i, Omega in enumerate(omegas):
        print(f"  [{i+1}/{len(omegas)}] Ω = {Omega:.1f} rad/s ...", end=" ")
        body = RigidBody(I1, I2, I3)
        lam_th = theoretical_growth_rate(body, Omega)
        t_f_th = theoretical_flip_time(body, Omega, epsilon)

        t_f, lam_num = _run_single(I1, I2, I3, Omega, epsilon, 'both')

        t_f_num_list.append(t_f)
        lam_num_list.append(lam_num)
        t_f_th_list.append(t_f_th)
        lam_th_list.append(lam_th)
        print(f"t_f={t_f:.4f}s, λ_num={lam_num:.4f}" if t_f is not None else "no flip")

    # 轉為 numpy 陣列
    t_f_num = np.array(t_f_num_list, dtype=float)
    lam_num = np.array(lam_num_list, dtype=float)
    t_f_th = np.array(t_f_th_list, dtype=float)
    lam_th = np.array(lam_th_list, dtype=float)

    # 儲存數據
    np.savez(os.path.join(DATA_DIR, 'sweep1.npz'),
             omegas=omegas, t_f_num=t_f_num, lam_num=lam_num,
             t_f_th=t_f_th, lam_th=lam_th, epsilon=epsilon)

    # --- 圖 1: t_f vs Ω ---
    fig, ax = plt.subplots()
    valid = ~np.isnan(t_f_num)
    ax.plot(omegas[valid], t_f_num[valid], 'bo-', markersize=4, label=r'數值解 (Numerical $t_f$)')
    ax.plot(omegas, t_f_th, 'r--', linewidth=2, label=r'理論預測 $t_f \approx \frac{1}{\lambda}\ln\frac{1}{\epsilon}$')
    ax.set_xlabel(r'初始角速度 $\Omega$ (rad/s)')
    ax.set_ylabel(r'第一次翻轉時間 $t_f$ (s)')
    ax.set_title(r'$t_f$ vs $\Omega$  ($I_1:I_2:I_3=1:2:3$, $\epsilon=0.01$)')
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep1_tf_vs_omega.png'), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep1_tf_vs_omega.pdf'))
    plt.close(fig)

    # --- 圖 2: λ_num vs λ_theory ---
    fig, ax = plt.subplots()
    valid = ~np.isnan(lam_num) & (lam_th > 0)
    ax.scatter(lam_th[valid], lam_num[valid], c=omegas[valid], cmap='viridis', s=30)
    lim = [0, max(lam_th.max(), np.nanmax(lam_num)) * 1.1]
    ax.plot(lim, lim, 'k--', linewidth=1, label='y = x')
    ax.set_xlabel(r'$\lambda_{\mathrm{theory}}$ (1/s)')
    ax.set_ylabel(r'$\lambda_{\mathrm{numerical}}$ (1/s)')
    ax.set_title(r'成長率比較 ($\lambda$ comparison)')
    ax.legend()
    ax.grid(True, alpha=0.3)
    # 加 colorbar
    sm = plt.cm.ScalarMappable(cmap='viridis', norm=plt.Normalize(omegas.min(), omegas.max()))
    sm.set_array([])
    plt.colorbar(sm, ax=ax, label=r'$\Omega$ (rad/s)')
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep1_lambda_scatter.png'), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep1_lambda_scatter.pdf'))
    plt.close(fig)

    # --- 圖 3: 相對誤差 ---
    fig, ax = plt.subplots()
    valid = ~np.isnan(lam_num) & (lam_th > 0)
    err_lam = np.abs(lam_num[valid] - lam_th[valid]) / lam_th[valid] * 100
    ax.plot(omegas[valid], err_lam, 'g^-', markersize=4)
    ax.set_xlabel(r'$\Omega$ (rad/s)')
    ax.set_ylabel(r'$\lambda$ 相對誤差 (%)')
    ax.set_title(r'Growth rate relative error (成長率相對誤差)')
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep1_lambda_error.png'), dpi=300)
    plt.close(fig)

    print("  Sweep 1 完成！")


def sweep_2_inertia():
    """
    Sweep 2: λ 和 t_f vs I 比例 (Q2)
    固定 I1=1, Ω=10, ε=0.01
    """
    print("\n" + "="*60)
    print("Sweep 2: λ 和 t_f vs I 比例 (研究問題 Q2)")
    print("="*60)

    I1 = 1.0
    Omega = 10.0
    epsilon = 0.01
    N_grid = 20

    I2_vals = np.linspace(1.2, 4.8, N_grid)

    # 存放結果
    all_I2 = []
    all_I3 = []
    all_lam_num = []
    all_lam_th = []
    all_tf_num = []
    all_tf_th = []

    total = 0
    for I2 in I2_vals:
        I3_vals = np.linspace(I2 + 0.2, 5.0, N_grid)
        total += len(I3_vals)

    count = 0
    for I2 in I2_vals:
        I3_vals = np.linspace(I2 + 0.2, 5.0, N_grid)
        for I3 in I3_vals:
            if I3 > I1 + I2:
                continue
            count += 1
            if count % 20 == 0 or count == 1:
                print(f"  [{count}/{total}] I2={I2:.2f}, I3={I3:.2f} ...")

            body = RigidBody(I1, I2, I3)
            lam_th = theoretical_growth_rate(body, Omega)
            tf_th = theoretical_flip_time(body, Omega, epsilon)

            tf_num, lam_num = _run_single(I1, I2, I3, Omega, epsilon, 'both')

            all_I2.append(I2)
            all_I3.append(I3)
            all_lam_num.append(lam_num)
            all_lam_th.append(lam_th)
            all_tf_num.append(tf_num if tf_num is not None else np.nan)
            all_tf_th.append(tf_th)

    all_I2 = np.array(all_I2)
    all_I3 = np.array(all_I3)
    all_lam_num = np.array(all_lam_num)
    all_lam_th = np.array(all_lam_th)
    all_tf_num = np.array(all_tf_num)
    all_tf_th = np.array(all_tf_th)

    np.savez(os.path.join(DATA_DIR, 'sweep2.npz'),
             I2=all_I2, I3=all_I3, lam_num=all_lam_num, lam_th=all_lam_th,
             tf_num=all_tf_num, tf_th=all_tf_th, epsilon=epsilon, Omega=Omega)

    # --- 圖: 2D heatmaps (理論 vs 數值 並列) ---
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    valid = ~np.isnan(all_lam_num)
    sc1 = axes[0].scatter(all_I2[valid], all_I3[valid], c=all_lam_th[valid],
                          cmap='viridis', s=20, marker='s')
    axes[0].set_xlabel(r'$I_2$')
    axes[0].set_ylabel(r'$I_3$')
    axes[0].set_title(r'理論成長率 $\lambda_{\mathrm{theory}}$ (1/s)')
    plt.colorbar(sc1, ax=axes[0])

    sc2 = axes[1].scatter(all_I2[valid], all_I3[valid], c=all_lam_num[valid],
                          cmap='viridis', s=20, marker='s')
    axes[1].set_xlabel(r'$I_2$')
    axes[1].set_ylabel(r'$I_3$')
    axes[1].set_title(r'數值成長率 $\lambda_{\mathrm{numerical}}$ (1/s)')
    plt.colorbar(sc2, ax=axes[1])

    fig.suptitle(r'$\lambda$ vs $(I_2, I_3)$  ($I_1=1$, $\Omega=10$, $\epsilon=0.01$)')
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep2_lambda_heatmaps.png'), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep2_lambda_heatmaps.pdf'))
    plt.close(fig)

    # --- 圖: t_f heatmap ---
    fig, ax = plt.subplots(figsize=(8, 6))
    valid = ~np.isnan(all_tf_num)
    sc = ax.scatter(all_I2[valid], all_I3[valid], c=all_tf_num[valid],
                    cmap='plasma', s=20, marker='s')
    ax.set_xlabel(r'$I_2$')
    ax.set_ylabel(r'$I_3$')
    ax.set_title(r'數值翻轉時間 $t_f$ vs $(I_2, I_3)$')
    plt.colorbar(sc, ax=ax, label=r'$t_f$ (s)')
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep2_tf_heatmap.png'), dpi=300)
    plt.close(fig)

    # --- 圖: 1D slice (固定 I3=3) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    mask = np.abs(all_I3 - 3.0) < 0.3
    if np.sum(mask) > 2:
        idx = np.argsort(all_I2[mask])
        ax1.plot(all_I2[mask][idx], all_lam_th[mask][idx], 'r--', label='Theory')
        ax1.plot(all_I2[mask][idx], all_lam_num[mask][idx], 'bo-', markersize=4, label='Numerical')
        ax1.set_xlabel(r'$I_2$')
        ax1.set_ylabel(r'$\lambda$ (1/s)')
        ax1.set_title(r'$\lambda$ vs $I_2$ ($I_1=1, I_3\approx3$)')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        valid_s = ~np.isnan(all_tf_num[mask])
        ax2.plot(all_I2[mask][idx][valid_s[idx]], all_tf_th[mask][idx][valid_s[idx]], 'r--', label='Theory')
        ax2.plot(all_I2[mask][idx][valid_s[idx]], all_tf_num[mask][idx][valid_s[idx]], 'bo-', markersize=4, label='Numerical')
        ax2.set_xlabel(r'$I_2$')
        ax2.set_ylabel(r'$t_f$ (s)')
        ax2.set_title(r'$t_f$ vs $I_2$ ($I_1=1, I_3\approx3$)')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep2_1d_slice.png'), dpi=300)
    plt.close(fig)

    print("  Sweep 2 完成！")


def sweep_3_epsilon():
    """
    Sweep 3: t_f vs ε (Q3)
    固定 I1:I2:I3 = 1:2:3, Ω = 10
    """
    print("\n" + "="*60)
    print("Sweep 3: t_f vs ε (研究問題 Q3)")
    print("="*60)

    I1, I2, I3 = 1.0, 2.0, 3.0
    Omega = 10.0
    epsilons = np.logspace(-6, np.log10(0.5), 35)

    tf_axis1 = []
    tf_axis3 = []
    tf_both = []
    tf_theory = []

    body = RigidBody(I1, I2, I3)

    for i, eps in enumerate(epsilons):
        print(f"  [{i+1}/{len(epsilons)}] ε = {eps:.2e} ...", end=" ")

        lam_th = theoretical_growth_rate(body, Omega)
        tf_th = theoretical_flip_time(body, Omega, eps)
        tf_theory.append(tf_th)

        t1, _ = _run_single(I1, I2, I3, Omega, eps, 'axis1')
        t3, _ = _run_single(I1, I2, I3, Omega, eps, 'axis3')
        tb, _ = _run_single(I1, I2, I3, Omega, eps, 'both')

        tf_axis1.append(t1 if t1 is not None else np.nan)
        tf_axis3.append(t3 if t3 is not None else np.nan)
        tf_both.append(tb if tb is not None else np.nan)
        print(f"t_f(1)={t1:.3f}, t_f(3)={t3:.3f}, t_f(b)={tb:.3f}" if t1 is not None else "...")

    tf_axis1 = np.array(tf_axis1)
    tf_axis3 = np.array(tf_axis3)
    tf_both = np.array(tf_both)
    tf_theory = np.array(tf_theory)

    np.savez(os.path.join(DATA_DIR, 'sweep3.npz'),
             epsilons=epsilons, tf_axis1=tf_axis1, tf_axis3=tf_axis3,
             tf_both=tf_both, tf_theory=tf_theory)

    # --- 圖: t_f vs ε ---
    fig, ax = plt.subplots()
    v1 = ~np.isnan(tf_axis1)
    v3 = ~np.isnan(tf_axis3)
    vb = ~np.isnan(tf_both)
    ax.semilogx(epsilons[v1], tf_axis1[v1], 'o-', markersize=4, label=r'擾動在軸1 ($\omega_1$ perturbation)')
    ax.semilogx(epsilons[v3], tf_axis3[v3], 's-', markersize=4, label=r'擾動在軸3 ($\omega_3$ perturbation)')
    ax.semilogx(epsilons[vb], tf_both[vb], 'd-', markersize=4, label=r'混合擾動 (mixed)')
    ax.semilogx(epsilons, tf_theory, 'k--', linewidth=2, label=r'理論 $t_f \approx \frac{1}{\lambda}\ln\frac{1}{\epsilon}$')
    ax.set_xlabel(r'擾動大小 $\epsilon$')
    ax.set_ylabel(r'$t_f$ (s)')
    ax.set_title(r'$t_f$ vs $\epsilon$ ($I_1:I_2:I_3=1:2:3$, $\Omega=10$)')
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep3_tf_vs_epsilon.png'), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep3_tf_vs_epsilon.pdf'))
    plt.close(fig)

    print("  Sweep 3 完成！")


def sweep_4_direction():
    """
    Sweep 4: t_f vs 擾動方向角 θ (Q3 extended)
    固定 I1:I2:I3 = 1:2:3, Ω = 10, |ε| = 0.01
    """
    print("\n" + "="*60)
    print("Sweep 4: t_f vs 擾動方向角 θ (Q3 extended)")
    print("="*60)

    I1, I2, I3 = 1.0, 2.0, 3.0
    Omega = 10.0
    epsilon = 0.01
    thetas = np.linspace(0, 2 * np.pi, 48, endpoint=False)

    tfs = []
    for i, theta in enumerate(thetas):
        print(f"  [{i+1}/{len(thetas)}] θ = {np.degrees(theta):.1f}° ...", end=" ")
        w1_frac = epsilon * np.cos(theta)
        w3_frac = epsilon * np.sin(theta)
        tf, _ = _run_single(I1, I2, I3, Omega, epsilon, (w1_frac, w3_frac))
        tfs.append(tf if tf is not None else np.nan)
        print(f"t_f = {tfs[-1]:.4f}" if not np.isnan(tfs[-1]) else "no flip")

    tfs = np.array(tfs)

    np.savez(os.path.join(DATA_DIR, 'sweep4.npz'),
             thetas=thetas, tfs=tfs, epsilon=epsilon)

    # --- 極座標圖 ---
    fig, ax = plt.subplots(subplot_kw={'projection': 'polar'}, figsize=(8, 8))
    valid = ~np.isnan(tfs)
    # 閉合曲線
    th_plot = np.concatenate([thetas[valid], [thetas[valid][0]]])
    tf_plot = np.concatenate([tfs[valid], [tfs[valid][0]]])
    ax.plot(th_plot, tf_plot, 'ro-', linewidth=2, markersize=4)
    ax.set_title(r'$t_f$ vs 擾動方向角 $\theta$ (Perturbation direction)', pad=20)
    ax.set_xlabel(r'$\theta$ = atan2($\epsilon_3$, $\epsilon_1$)')
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep4_polar.png'), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, 'sweep4_polar.pdf'))
    plt.close(fig)

    print("  Sweep 4 完成！")


if __name__ == '__main__':
    print("="*60)
    print("Tennis Racket Theorem — Parameter Sweep")
    print("="*60)
    t_start = time.time()

    sweep_1_omega()
    sweep_2_inertia()
    sweep_3_epsilon()
    sweep_4_direction()

    t_end = time.time()
    print(f"\n所有掃描完成！總耗時 {t_end - t_start:.1f} 秒")
    print(f"圖表儲存於: {OUTPUT_DIR}")
    print(f"數據儲存於: {DATA_DIR}")
