"""
理論 vs 數值定量比較 (Theory vs Numerical Comparison)
====================================================
整合所有 parameter sweep 數據，產出 Q4 的核心比較圖：
- λ_theory vs λ_numerical 散點圖
- t_f_theory vs t_f_numerical 散點圖
- 理論失效分析（error vs ε）
- 統計摘要表
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', 'sweeps')
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', 'data')
os.makedirs(OUTPUT_DIR, exist_ok=True)

plt.rcParams.update({
    'font.size': 12, 'axes.labelsize': 14, 'axes.titlesize': 15,
    'lines.linewidth': 2, 'figure.figsize': (10, 6), 'axes.unicode_minus': False,
})
try:
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
except Exception:
    pass


def load_all_data():
    """載入所有 sweep 數據，回傳合併的字典。"""
    all_lam_th = []
    all_lam_num = []
    all_tf_th = []
    all_tf_num = []
    all_eps = []

    # Sweep 1
    f1 = os.path.join(DATA_DIR, 'sweep1.npz')
    if os.path.exists(f1):
        d = np.load(f1)
        valid = ~np.isnan(d['lam_num']) & ~np.isnan(d['t_f_num'])
        all_lam_th.extend(d['lam_th'][valid])
        all_lam_num.extend(d['lam_num'][valid])
        all_tf_th.extend(d['t_f_th'][valid])
        all_tf_num.extend(d['t_f_num'][valid])
        all_eps.extend([float(d['epsilon'])] * int(valid.sum()))

    # Sweep 2
    f2 = os.path.join(DATA_DIR, 'sweep2.npz')
    if os.path.exists(f2):
        d = np.load(f2)
        valid = ~np.isnan(d['lam_num']) & ~np.isnan(d['tf_num'])
        all_lam_th.extend(d['lam_th'][valid])
        all_lam_num.extend(d['lam_num'][valid])
        all_tf_th.extend(d['tf_th'][valid])
        all_tf_num.extend(d['tf_num'][valid])
        all_eps.extend([float(d['epsilon'])] * int(valid.sum()))

    # Sweep 3 — 這裡只用 tf_both
    f3 = os.path.join(DATA_DIR, 'sweep3.npz')
    if os.path.exists(f3):
        d = np.load(f3)
        valid = ~np.isnan(d['tf_both']) & ~np.isnan(d['tf_theory'])
        all_tf_th.extend(d['tf_theory'][valid])
        all_tf_num.extend(d['tf_both'][valid])
        all_eps.extend(d['epsilons'][valid])
        # Sweep 3 不單獨有 λ 數據，跳過

    if len(all_lam_th) == 0 and len(all_tf_th) == 0:
        print("未找到數據！請先執行 parameter_sweep.py。")
        return None

    return {
        'lam_th': np.array(all_lam_th),
        'lam_num': np.array(all_lam_num),
        'tf_th': np.array(all_tf_th),
        'tf_num': np.array(all_tf_num),
        'epsilon': np.array(all_eps),
    }


def r2_score(y_true, y_pred):
    """計算 R² 決定係數。"""
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    if ss_tot == 0:
        return 1.0
    return 1.0 - ss_res / ss_tot


def plot_lambda_comparison(data):
    """λ_theory vs λ_numerical 散點圖。"""
    lam_th = data['lam_th']
    lam_num = data['lam_num']

    if len(lam_th) == 0:
        print("  無 λ 數據可繪圖。")
        return None

    r2 = r2_score(lam_th, lam_num)

    fig, ax = plt.subplots()
    ax.scatter(lam_th, lam_num, c='steelblue', s=20, alpha=0.7)
    lim = [0, max(lam_th.max(), lam_num.max()) * 1.1]
    ax.plot(lim, lim, 'k--', linewidth=1, label='y = x')
    ax.set_xlabel(r'$\lambda_{\mathrm{theory}}$ (1/s)')
    ax.set_ylabel(r'$\lambda_{\mathrm{numerical}}$ (1/s)')
    ax.set_title(f'成長率比較 (Growth Rate Comparison) | $R^2 = {r2:.4f}$')
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'theory_comp_lambda.png'), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, 'theory_comp_lambda.pdf'))
    plt.close(fig)

    print(f"  λ comparison: R² = {r2:.6f}")
    return r2


def plot_tf_comparison(data):
    """t_f_theory vs t_f_numerical 散點圖。"""
    tf_th = data['tf_th']
    tf_num = data['tf_num']
    eps = data['epsilon']

    if len(tf_th) == 0:
        print("  無 t_f 數據可繪圖。")
        return None

    # 只取有限值
    valid = np.isfinite(tf_th) & np.isfinite(tf_num) & (tf_th > 0) & (tf_num > 0)
    tf_th = tf_th[valid]
    tf_num = tf_num[valid]
    eps_v = eps[valid] if len(eps) == len(data['tf_th']) else eps[:len(tf_th)]

    r2 = r2_score(tf_th, tf_num)

    fig, ax = plt.subplots()
    if len(eps_v) == len(tf_th):
        sc = ax.scatter(tf_th, tf_num, c=np.log10(eps_v + 1e-15), cmap='plasma', s=20, alpha=0.7)
        plt.colorbar(sc, ax=ax, label=r'$\log_{10}(\epsilon)$')
    else:
        ax.scatter(tf_th, tf_num, c='steelblue', s=20, alpha=0.7)

    lim = [0, max(tf_th.max(), tf_num.max()) * 1.1]
    ax.plot(lim, lim, 'k--', linewidth=1, label='y = x')
    ax.set_xlabel(r'$t_{f,\mathrm{theory}}$ (s)')
    ax.set_ylabel(r'$t_{f,\mathrm{numerical}}$ (s)')
    ax.set_title(f'翻轉時間比較 (Flip Time Comparison) | $R^2 = {r2:.4f}$')
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'theory_comp_tf.png'), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, 'theory_comp_tf.pdf'))
    plt.close(fig)

    print(f"  t_f comparison: R² = {r2:.6f}")
    return r2


def plot_theory_breakdown():
    """理論失效分析：error vs ε。"""
    f3 = os.path.join(DATA_DIR, 'sweep3.npz')
    if not os.path.exists(f3):
        print("  無 sweep3 數據，跳過失效分析。")
        return

    d = np.load(f3)
    eps = d['epsilons']
    tf_num = d['tf_both']
    tf_th = d['tf_theory']

    valid = np.isfinite(tf_num) & np.isfinite(tf_th) & (tf_num > 0)
    eps_v = eps[valid]
    err_tf = np.abs(tf_num[valid] - tf_th[valid]) / tf_num[valid] * 100

    fig, ax = plt.subplots()
    ax.semilogx(eps_v, err_tf, 'o-', markersize=5, label=r'$t_f$ 相對誤差')
    ax.axhline(10, color='r', linestyle='--', linewidth=1, label='10% 閾值')
    ax.set_xlabel(r'$\epsilon$')
    ax.set_ylabel('相對誤差 (%)')
    ax.set_title('理論失效分析 (Theory Breakdown Analysis)')
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, 'theory_breakdown.png'), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, 'theory_breakdown.pdf'))
    plt.close(fig)

    # 找到理論失效的 ε 閾值
    exceed = eps_v[err_tf > 10]
    if len(exceed) > 0:
        print(f"  理論在 ε > {exceed[0]:.2e} 時開始產生 > 10% 偏差")
    else:
        print("  理論在所有測試的 ε 範圍內偏差 < 10%")


def print_summary(data, r2_lam, r2_tf):
    """印出統計摘要。"""
    print("\n" + "="*60)
    print("統計摘要 (Summary Statistics)")
    print("="*60)

    if len(data['lam_th']) > 0:
        valid = (data['lam_th'] > 0) & np.isfinite(data['lam_num'])
        err_lam = np.abs(data['lam_num'][valid] - data['lam_th'][valid]) / data['lam_th'][valid] * 100
        print(f"  成長率 λ:")
        print(f"    平均誤差: {np.mean(err_lam):.2f}%")
        print(f"    最大誤差: {np.max(err_lam):.2f}%")
        if r2_lam is not None:
            print(f"    R²: {r2_lam:.6f}")

    valid = np.isfinite(data['tf_th']) & np.isfinite(data['tf_num']) & (data['tf_num'] > 0)
    if valid.sum() > 0:
        err_tf = np.abs(data['tf_num'][valid] - data['tf_th'][valid]) / data['tf_num'][valid] * 100
        print(f"  翻轉時間 t_f:")
        print(f"    平均誤差: {np.mean(err_tf):.2f}%")
        print(f"    最大誤差: {np.max(err_tf):.2f}%")
        if r2_tf is not None:
            print(f"    R²: {r2_tf:.6f}")

    # 儲存 CSV
    summary_path = os.path.join(OUTPUT_DIR, 'summary_statistics.csv')
    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write("Metric,Mean_Error_pct,Max_Error_pct,R2\n")
        if len(data['lam_th']) > 0 and r2_lam is not None:
            f.write(f"Lambda,{np.mean(err_lam):.4f},{np.max(err_lam):.4f},{r2_lam:.6f}\n")
        if valid.sum() > 0 and r2_tf is not None:
            f.write(f"FlipTime,{np.mean(err_tf):.4f},{np.max(err_tf):.4f},{r2_tf:.6f}\n")
    print(f"\n  統計表已儲存至: {summary_path}")


if __name__ == '__main__':
    print("="*60)
    print("Tennis Racket Theorem — Theory vs Numerical Comparison")
    print("="*60)

    data = load_all_data()
    if data is not None:
        r2_lam = plot_lambda_comparison(data)
        r2_tf = plot_tf_comparison(data)
        plot_theory_breakdown()
        print_summary(data, r2_lam, r2_tf)
        print(f"\n所有比較圖已儲存至: {OUTPUT_DIR}")
