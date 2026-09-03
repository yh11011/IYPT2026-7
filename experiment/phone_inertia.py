"""
手機轉動慣量計算 (Phone Moment of Inertia Calculator)
======================================================
根據手機尺寸和質量，計算三個主軸的轉動慣量，
確定 minimum / intermediate / maximum principal moment axis。

重要：不以「長軸、中間軸、短軸」猜測穩定性，
     而是先由幾何尺寸計算 I，再嚴格排序。
"""

import sys
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'simulation'))
from euler_solver import RigidBody, theoretical_growth_rate, theoretical_flip_time

# =============================================================================
# 常見手機型號預設值
# =============================================================================
PHONE_PRESETS = {
    'Xiaomi 15': {
        'length_mm': 152.3,
        'width_mm': 71.2,
        'thickness_mm': 8.08,
        'mass_g': 191,
    },
    'iPhone 16': {
        'length_mm': 147.6,
        'width_mm': 71.6,
        'thickness_mm': 7.80,
        'mass_g': 170,
    },
    'iPhone 16 Pro': {
        'length_mm': 149.6,
        'width_mm': 71.5,
        'thickness_mm': 8.25,
        'mass_g': 199,
    },
    'Samsung Galaxy S24': {
        'length_mm': 147.0,
        'width_mm': 70.6,
        'thickness_mm': 7.6,
        'mass_g': 167,
    },
    'Samsung Galaxy S25': {
        'length_mm': 146.9,
        'width_mm': 70.1,
        'thickness_mm': 7.2,
        'mass_g': 162,
    },
}


def compute_phone_inertia(length_mm, width_mm, thickness_mm, mass_g, name="Phone"):
    """
    計算手機（近似為均勻長方體）的三個主軸轉動慣量。

    對於均勻長方體，三個主軸就是三個對稱軸：
    - I_x = m(w² + h²)/12  (繞長邊方向的軸)
    - I_y = m(l² + h²)/12  (繞寬邊方向的軸)
    - I_z = m(l² + w²)/12  (繞厚度方向的軸/螢幕法線)

    其中 l = length, w = width, h = thickness。

    Returns
    -------
    dict : 包含所有計算結果的字典
    """
    # 轉換單位
    l = length_mm / 1000  # m
    w = width_mm / 1000   # m
    h = thickness_mm / 1000  # m
    m = mass_g / 1000     # kg

    # 計算轉動慣量
    # 繞 x 軸：x 軸沿長邊方向 → I_x 取決於垂直於 x 的截面 (w, h)
    I_x = m * (w**2 + h**2) / 12
    # 繞 y 軸：y 軸沿寬邊方向 → I_y 取決於 (l, h)
    I_y = m * (l**2 + h**2) / 12
    # 繞 z 軸：z 軸沿厚度方向（螢幕法線）→ I_z 取決於 (l, w)
    I_z = m * (l**2 + w**2) / 12

    # 排序
    inertias = [
        (I_x, 'x', '沿長邊 (along length)'),
        (I_y, 'y', '沿寬邊 (along width)'),
        (I_z, 'z', '螢幕法線 (screen normal)'),
    ]
    inertias_sorted = sorted(inertias, key=lambda x: x[0])

    I_min, I_mid, I_max = inertias_sorted[0][0], inertias_sorted[1][0], inertias_sorted[2][0]
    axis_min, axis_mid, axis_max = inertias_sorted[0][1], inertias_sorted[1][1], inertias_sorted[2][1]
    desc_min, desc_mid, desc_max = inertias_sorted[0][2], inertias_sorted[1][2], inertias_sorted[2][2]

    # 比例
    ratio_str = f"{I_min/I_min:.2f} : {I_mid/I_min:.2f} : {I_max/I_min:.2f}"

    print(f"\n{'='*60}")
    print(f"手機轉動慣量計算結果: {name}")
    print(f"{'='*60}")
    print(f"  尺寸: {length_mm} × {width_mm} × {thickness_mm} mm")
    print(f"  質量: {mass_g} g ({m} kg)")
    print()
    print(f"  轉動慣量 (均勻長方體近似):")
    print(f"    I_x = {I_x:.6e} kg·m²  ({desc_min if axis_min=='x' else desc_mid if axis_mid=='x' else desc_max})")
    print(f"    I_y = {I_y:.6e} kg·m²  ({desc_min if axis_min=='y' else desc_mid if axis_mid=='y' else desc_max})")
    print(f"    I_z = {I_z:.6e} kg·m²  ({desc_min if axis_min=='z' else desc_mid if axis_mid=='z' else desc_max})")
    print()
    print(f"  排序:")
    print(f"    MINIMUM:      I_{axis_min} = {I_min:.6e} kg·m²  ({desc_min})")
    print(f"    INTERMEDIATE: I_{axis_mid} = {I_mid:.6e} kg·m²  ({desc_mid})")
    print(f"    MAXIMUM:      I_{axis_max} = {I_max:.6e} kg·m²  ({desc_max})")
    print(f"    比例 I_min : I_mid : I_max = {ratio_str}")
    print()
    print(f"  ★ 中間軸 = {axis_mid} 軸 ({desc_mid})")
    print(f"    繞此軸旋轉會產生 Dzhanibekov 翻轉！")

    # 計算理論預測
    body = RigidBody(I_min, I_mid, I_max)
    for Omega in [5, 10, 15, 20]:
        lam = theoretical_growth_rate(body, Omega)
        for eps in [0.01, 0.05]:
            tf = theoretical_flip_time(body, Omega, eps)
            print(f"    Ω={Omega:>2} rad/s, ε={eps}: λ={lam:.2f} 1/s, t_f≈{tf:.3f} s")

    return {
        'name': name,
        'I_min': I_min, 'I_mid': I_mid, 'I_max': I_max,
        'axis_min': axis_min, 'axis_mid': axis_mid, 'axis_max': axis_max,
        'desc_min': desc_min, 'desc_mid': desc_mid, 'desc_max': desc_max,
        'ratio': ratio_str,
        'body': body,
    }


def plot_phone_axes(result, output_path=None):
    """
    繪製手機示意圖，標示三個主軸和對應的轉動慣量。
    """
    if output_path is None:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)))
        output_path = os.path.join(out_dir, f"phone_axes_{result['name'].replace(' ', '_')}.png")

    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')

    # 手機外形 (縮放到可視大小)
    l, w, h = 0.5, 0.23, 0.03  # 視覺比例
    verts = np.array([
        [-l, -w, -h], [+l, -w, -h], [+l, +w, -h], [-l, +w, -h],
        [-l, -w, +h], [+l, -w, +h], [+l, +w, +h], [-l, +w, +h],
    ])
    faces = [[0,1,2,3], [4,5,6,7], [0,1,5,4], [2,3,7,6], [0,3,7,4], [1,2,6,5]]
    face_colors = [
        (0.3, 0.3, 0.3, 0.5),  # 背面
        (0.1, 0.1, 0.1, 0.8),  # 螢幕面
        (0.4, 0.4, 0.4, 0.3),
        (0.4, 0.4, 0.4, 0.3),
        (0.4, 0.4, 0.4, 0.3),
        (0.4, 0.4, 0.4, 0.3),
    ]
    poly = Poly3DCollection([[verts[j] for j in f] for f in faces],
                            facecolors=face_colors, edgecolors='k', linewidths=0.5)
    ax.add_collection3d(poly)

    # 繪製三個主軸
    arrow_len = 0.7
    axis_info = {
        'x': (np.array([1,0,0]), 'green'),
        'y': (np.array([0,1,0]), 'blue'),
        'z': (np.array([0,0,1]), 'red'),
    }

    for axis_name in ['x', 'y', 'z']:
        direction, color = axis_info[axis_name]
        # 判斷此軸是 min/mid/max
        if axis_name == result['axis_min']:
            label = f'{axis_name} (MIN)'
            ls = '-'
        elif axis_name == result['axis_mid']:
            label = f'{axis_name} (INTERMEDIATE ★)'
            ls = '-'
            color = 'red'  # 強調不穩定軸
        else:
            label = f'{axis_name} (MAX)'
            ls = '-'

        ax.quiver(0, 0, 0, direction[0]*arrow_len, direction[1]*arrow_len, direction[2]*arrow_len,
                  color=color, linewidth=3, arrow_length_ratio=0.1, label=label)
        ax.quiver(0, 0, 0, -direction[0]*arrow_len, -direction[1]*arrow_len, -direction[2]*arrow_len,
                  color=color, linewidth=3, arrow_length_ratio=0.1)

    ax.set_xlim([-1, 1])
    ax.set_ylim([-1, 1])
    ax.set_zlim([-1, 1])
    ax.set_xlabel('X (長邊方向)')
    ax.set_ylabel('Y (寬邊方向)')
    ax.set_zlabel('Z (螢幕法線)')
    ax.set_title(f'{result["name"]} 主軸示意圖\n'
                 f'I ratio = {result["ratio"]}',
                 fontsize=13)
    ax.legend(loc='upper left', fontsize=9)

    fig.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    print(f"  ✓ 示意圖已儲存: {output_path}")


if __name__ == '__main__':
    print("="*60)
    print("手機轉動慣量計算器 (Phone Moment of Inertia Calculator)")
    print("="*60)

    # 計算所有預設手機
    for name, specs in PHONE_PRESETS.items():
        result = compute_phone_inertia(
            specs['length_mm'], specs['width_mm'],
            specs['thickness_mm'], specs['mass_g'],
            name=name
        )
        plot_phone_axes(result)

    print("\n所有手機計算完成！")
