"""
3D 翻轉動畫生成 (3D Flip Animation) — Tennis Racket Theorem
============================================================
使用 matplotlib 3D 動畫功能渲染剛體翻轉過程，輸出 .mp4 影片。
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import matplotlib.animation as animation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from euler_solver import (
    RigidBody, simulate, quat_to_rotation_matrix, quat_rotate_vector
)

plt.rcParams.update({'axes.unicode_minus': False})
try:
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
except Exception:
    pass


def create_box_vertices(lx=2.0, ly=1.0, lz=0.5):
    """
    建立長方體頂點 (body-frame)。
    lx, ly, lz 分別對應軸 1, 2, 3 的半長度。
    用不同比例模擬 I₁ < I₂ < I₃ 的物體。
    """
    verts = np.array([
        [-lx, -ly, -lz], [+lx, -ly, -lz], [+lx, +ly, -lz], [-lx, +ly, -lz],
        [-lx, -ly, +lz], [+lx, -ly, +lz], [+lx, +ly, +lz], [-lx, +ly, +lz],
    ])
    # 6 個面的頂點索引
    faces = [
        [0, 1, 2, 3],  # bottom (-z)
        [4, 5, 6, 7],  # top (+z)
        [0, 1, 5, 4],  # front (-y)
        [2, 3, 7, 6],  # back (+y)
        [0, 3, 7, 4],  # left (-x)
        [1, 2, 6, 5],  # right (+x)
    ]
    # 用不同顏色標識各面，方便觀察翻轉
    face_colors = [
        (0.8, 0.2, 0.2, 0.7),  # 紅 (bottom)
        (0.2, 0.6, 0.2, 0.7),  # 綠 (top)
        (0.2, 0.2, 0.8, 0.7),  # 藍 (front)
        (0.8, 0.8, 0.2, 0.7),  # 黃 (back)
        (0.8, 0.4, 0.0, 0.7),  # 橙 (left)
        (0.6, 0.2, 0.8, 0.7),  # 紫 (right)
    ]
    return verts, faces, face_colors


def generate_flip_animation(output_path=None, fps=30, duration=8.0,
                            I1=1.0, I2=2.0, I3=3.0, Omega=10.0, epsilon=0.01):
    """
    生成翻轉動畫 .mp4 檔案。

    Parameters
    ----------
    output_path : str, optional
        輸出路徑，預設為 output/animations/flip_animation.mp4
    fps : int
        影片幀率
    duration : float
        動畫長度 (秒)
    """
    if output_path is None:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', 'animations')
        os.makedirs(out_dir, exist_ok=True)
        output_path = os.path.join(out_dir, 'flip_animation.mp4')

    print(f"生成翻轉動畫: I1:I2:I3 = {I1}:{I2}:{I3}, Ω={Omega}, ε={epsilon}")

    # 模擬
    body = RigidBody(I1, I2, I3)
    w0 = np.array([epsilon * Omega, Omega, epsilon * Omega])
    n_frames = int(fps * duration)
    t_eval = np.linspace(0, duration, n_frames)

    result = simulate(body, w0, (0, duration), t_eval=t_eval)

    # 建立物體
    verts_body, faces_idx, face_colors = create_box_vertices(
        lx=0.3, ly=0.8, lz=1.2  # 讓 z 最長 → I₃ 最大
    )

    # 建立圖形
    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')

    def update(frame):
        ax.cla()

        # 取得旋轉矩陣
        R = quat_to_rotation_matrix(result.quaternions[:, frame])

        # 旋轉頂點到 lab-frame
        verts_lab = (R @ verts_body.T).T

        # 建立多面體
        poly_verts = [[verts_lab[j] for j in face] for face in faces_idx]
        poly = Poly3DCollection(poly_verts, facecolors=face_colors, edgecolors='k', linewidths=0.5)
        ax.add_collection3d(poly)

        # 繪製角速度向量 (紅色, body→lab)
        omega_body = result.omega[:, frame]
        omega_lab = quat_rotate_vector(result.quaternions[:, frame], omega_body)
        scale = 0.15  # 縮放因子
        ax.quiver(0, 0, 0, omega_lab[0]*scale, omega_lab[1]*scale, omega_lab[2]*scale,
                  color='red', linewidth=2, arrow_length_ratio=0.15, label=r'$\vec{\omega}$')

        # 繪製角動量向量 (藍色, body→lab, 應保持固定方向)
        L_body = body.angular_momentum_body(omega_body)
        L_lab = quat_rotate_vector(result.quaternions[:, frame], L_body)
        L_scale = scale / max(np.linalg.norm(L_lab), 1e-10) * 2.0
        ax.quiver(0, 0, 0, L_lab[0]*L_scale, L_lab[1]*L_scale, L_lab[2]*L_scale,
                  color='blue', linewidth=2, arrow_length_ratio=0.15, label=r'$\vec{L}$')

        # 設定視角和範圍
        ax.set_xlim([-2, 2])
        ax.set_ylim([-2, 2])
        ax.set_zlim([-2, 2])
        ax.set_xlabel('X (lab)')
        ax.set_ylabel('Y (lab)')
        ax.set_zlabel('Z (lab)')

        t_now = result.t[frame]
        ax.set_title(f'Tennis Racket Theorem 翻轉動畫\n'
                     f't = {t_now:.2f} s | '
                     f'ω₂ = {omega_body[1]:.1f} rad/s',
                     fontsize=12)

        if frame == 0:
            ax.legend(loc='upper left', fontsize=9)

        return []

    print(f"  渲染 {n_frames} 幀...")
    anim = animation.FuncAnimation(fig, update, frames=n_frames, interval=1000/fps, blit=False)

    # 嘗試用 ffmpeg 儲存，如果沒有則用 pillow
    try:
        writer = animation.FFMpegWriter(fps=fps, bitrate=2000)
        anim.save(output_path, writer=writer)
        print(f"  ✓ 動畫已儲存: {output_path}")
    except Exception as e:
        print(f"  FFmpeg 不可用 ({e}), 嘗試用 GIF 格式...")
        gif_path = output_path.replace('.mp4', '.gif')
        try:
            writer = animation.PillowWriter(fps=min(fps, 15))
            anim.save(gif_path, writer=writer)
            print(f"  ✓ 動畫已儲存 (GIF): {gif_path}")
        except Exception as e2:
            print(f"  ✗ 動畫儲存失敗: {e2}")
            print("  提示：請安裝 ffmpeg 或 pillow 以支援動畫輸出")

    plt.close(fig)


if __name__ == '__main__':
    print("="*50)
    print("Tennis Racket Theorem — 3D Flip Animation")
    print("="*50)

    # 主動畫：繞中間軸翻轉
    generate_flip_animation(
        duration=6.0, fps=30,
        I1=1.0, I2=2.0, I3=3.0, Omega=10.0, epsilon=0.01
    )

    # 穩定旋轉對照（可選）
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output', 'animations')
    generate_flip_animation(
        output_path=os.path.join(out_dir, 'stable_axis1.mp4'),
        duration=4.0, fps=30,
        I1=1.0, I2=2.0, I3=3.0, Omega=10.0, epsilon=0.001
    )

    print("\n動畫生成完成！")
