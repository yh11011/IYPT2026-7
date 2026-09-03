"""
基礎圖表繪製 (Basic Plots) — Tennis Racket Theorem
====================================================
產出核心視覺化圖表：
1. 三軸角速度 ω(t) 時間序列（穩定/不穩定比較）
2. Polhode 圖（body-frame ω-space）
3. 相位圖（ω₁ vs ω₃ 投影）
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from euler_solver import RigidBody, simulate

# --- 全域繪圖設定 ---
plt.rcParams.update({
    'font.size': 11, 'axes.labelsize': 13, 'axes.titlesize': 14,
    'lines.linewidth': 1.5, 'axes.unicode_minus': False,
})
try:
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']
except Exception:
    pass


def plot_time_series(out_dir):
    """
    1. 三軸角速度 ω(t) 對比圖
    分別顯示繞 minimum / intermediate / maximum moment axis 旋轉的行為。
    """
    body = RigidBody(1.0, 2.0, 3.0)
    t_span = (0, 30)
    t_eval = np.linspace(0, 30, 3000)

    # (a) 繞最小慣量軸 (stable)
    w0_min = np.array([10.0, 0.1, 0.1])
    res_min = simulate(body, w0_min, t_span, t_eval=t_eval)

    # (b) 繞中間慣量軸 (unstable → 翻轉!)
    w0_int = np.array([0.1, 10.0, 0.1])
    res_int = simulate(body, w0_int, t_span, t_eval=t_eval)

    # (c) 繞最大慣量軸 (stable)
    w0_max = np.array([0.1, 0.1, 10.0])
    res_max = simulate(body, w0_max, t_span, t_eval=t_eval)

    fig, axs = plt.subplots(3, 3, figsize=(16, 10), sharex=True)

    results = [res_min, res_int, res_max]
    titles = [
        '繞最小慣量軸 (Min I axis, stable)',
        '繞中間慣量軸 (Int I axis, UNSTABLE)',
        '繞最大慣量軸 (Max I axis, stable)'
    ]
    colors = ['#1f77b4', '#2ca02c', '#d62728']
    labels = [r'$\omega_1$ (body-frame)', r'$\omega_2$ (body-frame)', r'$\omega_3$ (body-frame)']

    for col, (res, title) in enumerate(zip(results, titles)):
        axs[0, col].set_title(title, fontsize=12)
        for row in range(3):
            axs[row, col].plot(res.t, res.omega[row, :], color=colors[row], linewidth=1)
            axs[row, col].grid(True, alpha=0.3)
            if col == 0:
                axs[row, col].set_ylabel(labels[row])
        axs[2, col].set_xlabel('時間 t (s)')

    fig.suptitle('Body-frame 角速度 (Angular Velocity)\n'
                 r'$I_1:I_2:I_3 = 1:2:3$, 初始擾動 $\epsilon = 0.01$',
                 fontsize=14, y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(out_dir, 'omega_time_series.png'), dpi=300)
    fig.savefig(os.path.join(out_dir, 'omega_time_series.pdf'))
    plt.close(fig)
    print("  ✓ omega_time_series 完成")


def plot_polhode(out_dir):
    """
    2. Polhode 圖：body-frame ω-space 中能量橢球 ∩ 角動量橢球的交線。
    """
    body = RigidBody(1.0, 2.0, 3.0)
    I1, I2, I3 = body.I1, body.I2, body.I3

    # 用一組初始條件決定能量和角動量
    w0_ref = np.array([0.1, 10.0, 0.1])
    T = body.kinetic_energy(w0_ref)
    L = body.angular_momentum_magnitude(w0_ref)

    # 生成橢球面 (wireframe)
    u = np.linspace(0, 2 * np.pi, 60)
    v = np.linspace(0, np.pi, 30)
    cx = np.outer(np.cos(u), np.sin(v))
    cy = np.outer(np.sin(u), np.sin(v))
    cz = np.outer(np.ones_like(u), np.cos(v))

    # 能量橢球面 (Energy ellipsoid): I₁ω₁² + I₂ω₂² + I₃ω₃² = 2T
    # → 半軸 = √(2T/Iₖ)
    x_E = np.sqrt(2*T/I1) * cx
    y_E = np.sqrt(2*T/I2) * cy
    z_E = np.sqrt(2*T/I3) * cz

    # 角動量橢球面 (Angular momentum ellipsoid): I₁²ω₁² + I₂²ω₂² + I₃²ω₃² = L²
    # → 半軸 = L/Iₖ
    x_L = (L/I1) * cx
    y_L = (L/I2) * cy
    z_L = (L/I3) * cz

    fig = plt.figure(figsize=(12, 9))
    ax = fig.add_subplot(111, projection='3d')

    # 畫橢球面 (半透明)
    ax.plot_surface(x_E, y_E, z_E, color='dodgerblue', alpha=0.08, edgecolor='none')
    ax.plot_surface(x_L, y_L, z_L, color='tomato', alpha=0.08, edgecolor='none')

    # 畫多條 polhode 軌跡
    init_conditions = [
        (np.array([0.01, 10.0, 0.01]), 'black', 'near separatrix'),
        (np.array([0.5,  9.9,  0.5]),  'green', r'$\epsilon=0.05$'),
        (np.array([1.5,  9.5,  1.5]),  'purple', r'$\epsilon=0.15$'),
        (np.array([3.0,  8.0,  3.0]),  'orange', r'$\epsilon=0.3$'),
        # 穩定軸附近
        (np.array([10.0, 0.5,  0.5]),  'blue', 'near axis 1 (stable)'),
        (np.array([0.5,  0.5,  10.0]), 'red', 'near axis 3 (stable)'),
    ]

    for w0, color, label in init_conditions:
        res = simulate(body, w0, (0, 40), t_eval=np.linspace(0, 40, 4000))
        ax.plot(res.omega[0, :], res.omega[1, :], res.omega[2, :],
                color=color, linewidth=1.2, alpha=0.8, label=label)

    ax.set_xlabel(r'$\omega_1$ (rad/s)', fontsize=12)
    ax.set_ylabel(r'$\omega_2$ (rad/s)', fontsize=12)
    ax.set_zlabel(r'$\omega_3$ (rad/s)', fontsize=12)
    ax.set_title('體坐標系 ω-空間中的 Polhode\n(Body-frame ω-space polhode curves)',
                 fontsize=13, pad=15)

    # 添加座標系標註
    ax.text2D(0.02, 0.02, '座標系: Body-frame\n藍面: 能量橢球\n紅面: 角動量橢球',
              transform=ax.transAxes, fontsize=9, verticalalignment='bottom',
              bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.7))

    ax.legend(loc='upper right', fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, 'polhode_3d.png'), dpi=300)
    fig.savefig(os.path.join(out_dir, 'polhode_3d.pdf'))
    plt.close(fig)
    print("  ✓ polhode_3d 完成")


def plot_phase_portrait(out_dir):
    """
    3. 相位圖：ω₁ vs ω₃ 投影，展示 separatrix 拓撲結構。
    """
    body = RigidBody(1.0, 2.0, 3.0)

    fig, ax = plt.subplots(figsize=(9, 8))

    # 不同能量級的軌跡
    # 繞中間軸的不穩定軌跡
    for eps in [0.001, 0.01, 0.05, 0.1, 0.2, 0.3]:
        w0 = np.array([eps * 10, 10.0, eps * 10])
        res = simulate(body, w0, (0, 30), t_eval=np.linspace(0, 30, 3000))
        ax.plot(res.omega[0, :], res.omega[2, :], '-', alpha=0.5, linewidth=0.8)

    # 繞穩定軸的軌跡
    for w2_init in [1.0, 3.0, 5.0, 7.0]:
        w0_s1 = np.array([10.0, w2_init, 0.5])
        res_s1 = simulate(body, w0_s1, (0, 15), t_eval=np.linspace(0, 15, 1500))
        ax.plot(res_s1.omega[0, :], res_s1.omega[2, :], 'b-', alpha=0.3, linewidth=0.6)

        w0_s3 = np.array([0.5, w2_init, 10.0])
        res_s3 = simulate(body, w0_s3, (0, 15), t_eval=np.linspace(0, 15, 1500))
        ax.plot(res_s3.omega[0, :], res_s3.omega[2, :], 'r-', alpha=0.3, linewidth=0.6)

    # 近似 separatrix
    w0_sep = np.array([1e-5, 10.0, 1e-5])
    res_sep = simulate(body, w0_sep, (0, 50), t_eval=np.linspace(0, 50, 5000))
    ax.plot(res_sep.omega[0, :], res_sep.omega[2, :], 'k--', linewidth=2.5,
            label='Separatrix (approx)')

    # 標記平衡點
    ax.plot(0, 0, 'ko', markersize=8)
    ax.annotate('中間軸\n(unstable)', (0, 0), textcoords="offset points",
                xytext=(15, 15), fontsize=9)

    ax.set_xlabel(r'$\omega_1$ (body-frame)', fontsize=13)
    ax.set_ylabel(r'$\omega_3$ (body-frame)', fontsize=13)
    ax.set_title(r'相位圖投影 (Phase Portrait: $\omega_1$ vs $\omega_3$)'
                 '\n座標系: Body-frame', fontsize=13)
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_aspect('equal')
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, 'phase_portrait.png'), dpi=300)
    fig.savefig(os.path.join(out_dir, 'phase_portrait.pdf'))
    plt.close(fig)
    print("  ✓ phase_portrait 完成")


def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', 'plots')
    os.makedirs(out_dir, exist_ok=True)

    print("="*50)
    print("生成基礎圖表 (Generating basic plots)...")
    print("="*50)

    plot_time_series(out_dir)
    plot_polhode(out_dir)
    plot_phase_portrait(out_dir)

    print(f"\n所有圖表已儲存至: {out_dir}")


if __name__ == '__main__':
    main()
