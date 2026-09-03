import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from euler_solver import RigidBody, simulate, find_flip_time

def main():
    out_dir = r"c:\Ryan\校定必修\IYPT2026-7\simulation\output\validation"
    os.makedirs(out_dir, exist_ok=True)
    
    print("========================================")
    print("Numerical Validation of Euler Solver")
    print("========================================")
    
    # 共同参数 (Common parameters)
    body = RigidBody(1.0, 2.0, 3.0)
    Omega = 10.0
    epsilon = 0.01
    w0 = np.array([epsilon, Omega, epsilon])
    t_span = (0.0, 50.0)
    t_eval = np.linspace(0, 50, 5000)
    
    # 运行基准测试 (Run baseline test)
    res = simulate(body, w0, t_span, t_eval=t_eval, rtol=1e-10, atol=1e-12)
    
    # =========================================================
    # 1. 能量守恒测试 (Energy conservation test)
    # =========================================================
    E = res.energy_array()
    E_error_max = np.max(np.abs(E - E[0])) / E[0]
    
    plt.figure(figsize=(8, 4))
    plt.plot(res.t, E / E[0], label="T(t)/T(0)")
    plt.xlabel("Time (s)")
    plt.ylabel("Relative Energy (T/T0)")
    plt.title("能量守恒测试 (Energy Conservation)")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(out_dir, "energy_conservation.png"), dpi=300)
    plt.close()
    
    if E_error_max < 1e-8:
        print(f"Test 1: Energy Conservation - PASS (Max relative error: {E_error_max:.2e})")
    else:
        print(f"Test 1: Energy Conservation - FAIL (Max relative error: {E_error_max:.2e})")
        
    # =========================================================
    # 2. 角动量守恒测试 (Angular momentum conservation test)
    # =========================================================
    L_mag = res.angular_momentum_magnitude()
    L_error_max = np.max(np.abs(L_mag - L_mag[0])) / L_mag[0]
    
    plt.figure(figsize=(8, 4))
    plt.plot(res.t, L_mag / L_mag[0], label="|L(t)|/|L(0)|", color='orange')
    plt.xlabel("Time (s)")
    plt.ylabel("Relative Angular Momentum (|L|/|L0|)")
    plt.title("角动量大小守恒测试 (Angular Momentum Magnitude Conservation)")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(out_dir, "angular_momentum_conservation.png"), dpi=300)
    plt.close()
    
    if L_error_max < 1e-8:
        print(f"Test 2: Angular Momentum Conservation - PASS (Max relative error: {L_error_max:.2e})")
    else:
        print(f"Test 2: Angular Momentum Conservation - FAIL (Max relative error: {L_error_max:.2e})")

    # =========================================================
    # 3. 收敛性测试 (Convergence test)
    # =========================================================
    tols = [(1e-6, 1e-8), (1e-8, 1e-10), (1e-10, 1e-12), (1e-12, 1e-14)]
    t_f_list = []
    
    print("\nConvergence Test Table:")
    print(f"{'rtol':<10} {'atol':<10} {'Flip Time (s)':<15}")
    print("-" * 35)
    
    for rtol, atol in tols:
        res_tol = simulate(body, w0, t_span, t_eval=t_eval, rtol=rtol, atol=atol)
        t_f = find_flip_time(res_tol, axis=1)
        t_f_list.append(t_f)
        print(f"{rtol:<10.0e} {atol:<10.0e} {t_f:<15.6f}")
        
    diffs = np.diff(t_f_list)
    
    plt.figure(figsize=(8, 4))
    tol_labels = [f"1e-{i}" for i in range(6, 13, 2)]
    plt.plot(tol_labels, t_f_list, marker='o', linestyle='-')
    plt.xlabel("Tolerance level (rtol)")
    plt.ylabel("Flip Time t_f (s)")
    plt.title("收敛性测试 (Convergence Test)")
    plt.grid(True)
    plt.savefig(os.path.join(out_dir, "convergence_test.png"), dpi=300)
    plt.close()
    
    # If the difference between the tightest tolerances is small, we pass
    if np.abs(diffs[-1]) < 1e-3:
        print(f"Test 3: Convergence Test - PASS (Max diff between tightest tols: {np.abs(diffs[-1]):.2e} s)")
    else:
        print(f"Test 3: Convergence Test - FAIL (Max diff between tightest tols: {np.abs(diffs[-1]):.2e} s)")

    # =========================================================
    # 4. 雅可比椭圆函数解析解比对 (Jacobi Elliptic Function Comparison)
    # =========================================================
    # For a simple case (symmetric top where I1 = I2), exact solution is simple sines/cosines.
    # For asymmetric, we use ellipj. Let's do symmetric top to be safe and clear.
    sym_body = RigidBody(1.0, 1.0, 3.0)
    w0_sym = np.array([1.0, 0.0, 5.0])
    res_sym = simulate(sym_body, w0_sym, (0, 5), t_eval=np.linspace(0, 5, 500))
    
    # Analytical solution for symmetric top (torque-free)
    # w3 = const = w0_sym[2]
    # w1 = w0_sym[0] * cos(Omega_p * t) + w0_sym[1] * sin(Omega_p * t)
    # w2 = -w0_sym[0] * sin(Omega_p * t) + w0_sym[1] * cos(Omega_p * t)
    # Omega_p = w3 * (I3 - I1) / I1
    Omega_p = w0_sym[2] * (sym_body.I3 - sym_body.I1) / sym_body.I1
    
    w1_ana = w0_sym[0] * np.cos(Omega_p * res_sym.t) + w0_sym[1] * np.sin(Omega_p * res_sym.t)
    w2_ana = -w0_sym[0] * np.sin(Omega_p * res_sym.t) + w0_sym[1] * np.cos(Omega_p * res_sym.t)
    w3_ana = np.full_like(res_sym.t, w0_sym[2])
    
    error_w1 = np.max(np.abs(res_sym.omega[0, :] - w1_ana))
    error_w2 = np.max(np.abs(res_sym.omega[1, :] - w2_ana))
    error_w3 = np.max(np.abs(res_sym.omega[2, :] - w3_ana))
    
    plt.figure(figsize=(10, 6))
    plt.plot(res_sym.t, res_sym.omega[0, :], 'b-', label='Num w1', linewidth=2)
    plt.plot(res_sym.t, w1_ana, 'r--', label='Ana w1', linewidth=2)
    plt.plot(res_sym.t, res_sym.omega[1, :], 'g-', label='Num w2', linewidth=2)
    plt.plot(res_sym.t, w2_ana, 'm--', label='Ana w2', linewidth=2)
    plt.xlabel("Time (s)")
    plt.ylabel("Angular Velocity")
    plt.title("解析解对比 (Analytical vs Numerical) - Symmetric Top")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(out_dir, "analytical_comparison.png"), dpi=300)
    plt.close()
    
    max_ana_error = max(error_w1, error_w2, error_w3)
    if max_ana_error < 1e-6:
        print(f"\nTest 4: Analytical Comparison - PASS (Max error: {max_ana_error:.2e})")
    else:
        print(f"\nTest 4: Analytical Comparison - FAIL (Max error: {max_ana_error:.2e})")
        
    print("\nValidation complete. All plots saved to:", out_dir)

if __name__ == "__main__":
    main()
