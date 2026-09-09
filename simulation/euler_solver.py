import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import interp1d
from dataclasses import dataclass
from typing import Optional, Tuple, Callable, List

# =============================================================================
# Quaternion utility functions (四元数工具函数)
# =============================================================================

def quat_multiply(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    """
    四元数乘法 (Quaternion multiplication).
    q = [w, x, y, z] (即 [q0, q1, q2, q3]).
    """
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array([
        w1*w2 - x1*x2 - y1*y2 - z1*z2,
        w1*x2 + x1*w2 + y1*z2 - z1*y2,
        w1*y2 - x1*z2 + y1*w2 + z1*x2,
        w1*z2 + x1*y2 - y1*x2 + z1*w2
    ])

def quat_conjugate(q: np.ndarray) -> np.ndarray:
    """四元数共轭 (Quaternion conjugate)."""
    return np.array([q[0], -q[1], -q[2], -q[3]])

def quat_normalize(q: np.ndarray) -> np.ndarray:
    """四元数归一化 (Quaternion normalization)."""
    norm = np.linalg.norm(q)
    if norm == 0:
        raise ValueError('Quaternion must be nonzero.')
    return q / norm

def quat_rotate_vector(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """
    使用四元数旋转向量 (Rotate vector by quaternion).
    将向量从 body-frame (体坐标系) 转换到 lab-frame (实验室坐标系).
    公式: v' = q * v * q^*
    """
    vq = np.array([0.0, v[0], v[1], v[2]])
    q_inv = quat_conjugate(q)
    # v' = q * v * q^*
    return quat_multiply(quat_multiply(q, vq), q_inv)[1:]

def quat_to_rotation_matrix(q: np.ndarray) -> np.ndarray:
    """
    将四元数转换为旋转矩阵 (Rotation matrix).
    表示从 body-frame 到 lab-frame 的旋转.
    """
    q = quat_normalize(q)
    w, x, y, z = q
    return np.array([
        [1 - 2*(y**2 + z**2), 2*(x*y - w*z),     2*(x*z + w*y)],
        [2*(x*y + w*z),     1 - 2*(x**2 + z**2), 2*(y*z - w*x)],
        [2*(x*z - w*y),     2*(y*z + w*x),     1 - 2*(x**2 + y**2)]
    ])


# =============================================================================
# Physics Models (物理模型)
# =============================================================================

class RigidBody:
    """
    刚体 (Rigid body) 类，存储主转动惯量 (principal moments of inertia) 并提供相关物理量计算。
    """
    def __init__(self, I1: float, I2: float, I3: float):
        moments = np.asarray([I1, I2, I3], dtype=float)
        if not np.all(np.isfinite(moments)) or np.any(moments <= 0):
            raise ValueError('Moments must be finite and positive.')
        if np.any(np.diff(moments) < 0) or I3 > (I1 + I2) * (1 + 1e-12):
            raise ValueError('Require I1 <= I2 <= I3 <= I1 + I2; transform frames before sorting.')
        self.I1 = I1
        self.I2 = I2
        self.I3 = I3
        self.I = np.array([I1, I2, I3])

    def kinetic_energy(self, omega: np.ndarray) -> float:
        """计算旋转动能 (Rotational kinetic energy) T."""
        return 0.5 * np.sum(self.I * omega**2)

    def angular_momentum_body(self, omega: np.ndarray) -> np.ndarray:
        """计算 body-frame 中的角动量 (Angular momentum vector)."""
        return self.I * omega

    def angular_momentum_magnitude(self, omega: np.ndarray) -> float:
        """计算角动量大小 (Magnitude of angular momentum) |L|."""
        return np.linalg.norm(self.angular_momentum_body(omega))

    def body_to_lab(self, v_body: np.ndarray, q: np.ndarray) -> np.ndarray:
        """将向量从 body-frame 转换到 lab-frame."""
        return quat_rotate_vector(q, v_body)


@dataclass
class SimulationResult:
    """存储仿真结果 (Simulation result)."""
    t: np.ndarray
    omega: np.ndarray       # shape (3, N), body-frame angular velocities
    quaternions: np.ndarray # shape (4, N), quaternions representing orientation
    body: RigidBody

    def energy_array(self) -> np.ndarray:
        """计算每个时间点的旋转动能 (Rotational kinetic energy)."""
        N = len(self.t)
        return np.array([self.body.kinetic_energy(self.omega[:, i]) for i in range(N)])

    def angular_momentum_magnitude(self) -> np.ndarray:
        """计算每个时间点的角动量大小 (Magnitude of angular momentum)."""
        N = len(self.t)
        return np.array([self.body.angular_momentum_magnitude(self.omega[:, i]) for i in range(N)])

    def angular_momentum_lab(self) -> np.ndarray:
        """
        计算 lab-frame 中的角动量 (Angular momentum vector in lab frame). 
        理论上无外力矩时应为常数矢量，用于验证守恒。
        """
        N = len(self.t)
        L_lab = np.zeros((3, N))
        for i in range(N):
            L_body = self.body.angular_momentum_body(self.omega[:, i])
            L_lab[:, i] = self.body.body_to_lab(L_body, self.quaternions[:, i])
        return L_lab

    def omega_lab(self) -> np.ndarray:
        """计算 lab-frame 中的角速度 (Angular velocity vector in lab frame)."""
        N = len(self.t)
        w_lab = np.zeros((3, N))
        for i in range(N):
            w_lab[:, i] = self.body.body_to_lab(self.omega[:, i], self.quaternions[:, i])
        return w_lab

    def rotation_matrices(self) -> np.ndarray:
        """计算从 body-frame 到 lab-frame 的旋转矩阵阵列. 形状 (N, 3, 3)."""
        N = len(self.t)
        R_array = np.zeros((N, 3, 3))
        for i in range(N):
            R_array[i] = quat_to_rotation_matrix(self.quaternions[:, i])
        return R_array


# =============================================================================
# Core Solver (核心求解器)
# =============================================================================

def simulate(body: RigidBody, omega0: np.ndarray, t_span: Tuple[float, float], 
             t_eval: Optional[np.ndarray] = None, rtol: float = 1e-10, atol: float = 1e-12, 
             q0: Optional[np.ndarray] = None) -> SimulationResult:
    """
    求解无力矩欧拉方程和四元数运动学方程 (Solve torque-free Euler equations and quaternion kinematics).
    """
    omega0 = np.asarray(omega0, dtype=float)
    if omega0.shape != (3,) or not np.all(np.isfinite(omega0)):
        raise ValueError('omega0 must contain three finite values.')
    if len(t_span) != 2 or not np.all(np.isfinite(t_span)) or t_span[1] <= t_span[0]:
        raise ValueError('Require a finite increasing time span.')
    if not np.isfinite(rtol) or not np.isfinite(atol) or min(rtol, atol) <= 0:
        raise ValueError('Tolerances must be positive and finite.')
    if q0 is None:
        q0 = np.array([1.0, 0.0, 0.0, 0.0]) # 默认单位旋转 (Identity rotation)
    q0 = np.asarray(q0, dtype=float)
    if q0.shape != (4,) or not np.all(np.isfinite(q0)):
        raise ValueError('q0 must contain four finite values.')
    q0 = quat_normalize(q0)
    
    # 状态向量 (State vector): y = [w1, w2, w3, q0, q1, q2, q3]
    y0 = np.concatenate([omega0, q0])
    
    I1, I2, I3 = body.I1, body.I2, body.I3
    
    def dynamics(t: float, y: np.ndarray) -> np.ndarray:
        w1, w2, w3, q_0, q_1, q_2, q_3 = y
        
        # 欧拉方程 (Euler equations in body frame)
        dw1 = (I2 - I3) / I1 * w2 * w3
        dw2 = (I3 - I1) / I2 * w3 * w1
        dw3 = (I1 - I2) / I3 * w1 * w2
        
        # 四元数运动学 (Quaternion kinematics)
        q = np.array([q_0, q_1, q_2, q_3])
        # 微小修正：尽管积分器精度高，但此处可直接使用当前未归一化的q来积分，并在之后归一化
        w_quat = np.array([0.0, w1, w2, w3])
        dq = 0.5 * quat_multiply(q, w_quat)
        
        return np.array([dw1, dw2, dw3, dq[0], dq[1], dq[2], dq[3]])
        
    # DOP853 提供极高精度，适合刚体长期积分，能很好地维持守恒律
    sol = solve_ivp(dynamics, t_span, y0, t_eval=t_eval, method='DOP853', rtol=rtol, atol=atol)
    if not sol.success:
        raise RuntimeError(sol.message)
    
    omega = sol.y[0:3, :]
    quaternions = sol.y[3:7, :]
    
    # 每一时间步对四元数进行归一化 (Normalize quaternion after steps)
    for i in range(quaternions.shape[1]):
        quaternions[:, i] = quat_normalize(quaternions[:, i])
        
    return SimulationResult(t=sol.t, omega=omega, quaternions=quaternions, body=body)


# =============================================================================
# Analysis Functions (分析函数)
# =============================================================================

def find_flip_time(result: SimulationResult, axis: int = 1, threshold: float = 0.1) -> Optional[float]:
    """
    寻找首次翻转时间 (First flip time).
    翻转定义为所选轴的角速度分量首次穿过0 (符号改变).
    axis=1 代表 w2 (intermediate axis).
    """
    w = result.omega[axis, :]
    t = result.t
    
    # 寻找符号变化 (Find sign changes)
    sign_changes = np.where(np.diff(np.sign(w)))[0]
    
    if len(sign_changes) == 0:
        return None
        
    idx = sign_changes[0]
    # 使用线性插值获取精确过零点时间 (Linear interpolation for accurate zero-crossing)
    t_interp = interp1d(w[idx:idx+2], t[idx:idx+2])
    t_flip = float(t_interp(0.0))
    return t_flip

def compute_growth_rate(result: SimulationResult, axis: int = 0, t_range: Optional[Tuple[float, float]] = None) -> float:
    """
    拟合初期扰动的指数增长率 (Exponential growth rate of perturbation).
    默认对 axis=0 或 2 进行拟合。
    """
    t = result.t
    w = np.abs(result.omega[axis, :])
    
    if t_range is not None:
        mask = (t >= t_range[0]) & (t <= t_range[1])
        t_fit = t[mask]
        w_fit = w[mask]
    else:
        # 默认取前 10% 尚未发生完全翻转的区域进行拟合 (Default window: first 10%)
        idx_end = max(2, len(t) // 10)
        t_fit = t[:idx_end]
        w_fit = w[:idx_end]
        
    # log(w) = lambda * t + C
    # 避免 log(0)
    w_fit = np.maximum(w_fit, 1e-12)
    log_w = np.log(w_fit)
    
    # 线性回归得到斜率 (Linear regression to get slope)
    poly = np.polyfit(t_fit, log_w, 1)
    lambda_num = poly[0]
    return lambda_num

def theoretical_growth_rate(body: RigidBody, Omega: float) -> float:
    """
    理论增长率 (Theoretical growth rate) 从线性稳定分析得出。
    假设主流角速度 Omega 位于 intermediate axis (I2).
    """
    I1, I2, I3 = body.I1, body.I2, body.I3
    val = (I2 - I1) * (I3 - I2) / (I1 * I3)
    if val <= 0:
        return 0.0
    return abs(Omega) * np.sqrt(val)

def theoretical_flip_time(body: RigidBody, Omega: float, epsilon: float) -> float:
    """
    理论翻转时间估计 (Theoretical flip time estimate).
    基于线性理论: t_f ~ (1/lambda) * ln(1/epsilon)
    """
    lam = theoretical_growth_rate(body, Omega)
    if lam == 0:
        return float('inf')
    return (1.0 / lam) * np.log(1.0 / epsilon)


# =============================================================================
# Demonstration (演示)
# =============================================================================

if __name__ == '__main__':
    print("--- Tennis Racket Theorem (Dzhanibekov Effect) Simulation ---")
    
    # I1:I2:I3 = 1:2:3
    body = RigidBody(1.0, 2.0, 3.0)
    
    Omega = 10.0
    epsilon = 0.01
    
    # w2 (index 1) has the main angular velocity, w1 and w3 are perturbations
    w0 = np.array([epsilon, Omega, epsilon])
    
    t_span = (0.0, 10.0)
    t_eval = np.linspace(0, 10, 1000)
    
    print("Starting simulation...")
    result = simulate(body, w0, t_span, t_eval=t_eval)
    print("Simulation complete.\n")
    
    # 1. 能量守恒测试 (Energy conservation test)
    E = result.energy_array()
    E_error = np.max(np.abs(E - E[0])) / E[0]
    print(f"Energy conservation max relative error: {E_error:.2e}")
    
    # 2. 角动量守恒测试 (Angular momentum conservation test)
    L_mag = result.angular_momentum_magnitude()
    L_mag_error = np.max(np.abs(L_mag - L_mag[0])) / L_mag[0]
    print(f"Angular momentum magnitude max relative error: {L_mag_error:.2e}")
    
    L_lab = result.angular_momentum_lab()
    # np.linalg.norm on the difference between L_lab at time t and t=0
    L_lab_diff = np.max(np.linalg.norm(L_lab - L_lab[:, [0]], axis=0)) / L_mag[0]
    print(f"Angular momentum vector (lab frame) max relative error: {L_lab_diff:.2e}\n")
    
    # 3. 增长率对比 (Growth rate comparison)
    lambda_th = theoretical_growth_rate(body, Omega)
    # 取初期小段时间以提取线性增长阶段
    lambda_num = compute_growth_rate(result, axis=0, t_range=(0.0, 0.3))
    
    print(f"Theoretical growth rate: {lambda_th:.4f}")
    print(f"Numerical growth rate:   {lambda_num:.4f}\n")
    
    # 4. 翻转时间对比 (Flip time comparison)
    # 此处假设初始扰动相对于主轴的比例为 epsilon / Omega，但这取决于具体定义
    # 按照要求这里传入 epsilon
    t_f_th = theoretical_flip_time(body, Omega, epsilon)
    t_f_num = find_flip_time(result, axis=1)
    
    print(f"Theoretical flip time: {t_f_th:.4f}")
    if t_f_num is not None:
        print(f"Numerical flip time:   {t_f_num:.4f}")
    else:
        print("No flip detected in the simulation window.")
