import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from euler_solver import RigidBody, simulate, find_flip_time


def main():
    # Portable output path relative to this repository.
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "validation")
    os.makedirs(out_dir, exist_ok=True)

    print("========================================")
    print("Numerical Validation of Euler Solver")
    print("========================================")

    body = RigidBody(1.0, 2.0, 3.0)
    Omega = 10.0
    epsilon = 0.01
    w0 = np.array([epsilon, Omega, epsilon])
    t_span = (0.0, 50.0)
    t_eval = np.linspace(0, 50, 5000)

    res = simulate(body, w0, t_span, t_eval=t_eval, rtol=1e-10, atol=1e-12)

    # 1. Energy conservation
    E = res.energy_array()
    E_error_max = np.max(np.abs(E - E[0])) / E[0]

    plt.figure(figsize=(8, 4))
    plt.plot(res.t, E / E[0], label="T(t)/T(0)")
    plt.xlabel("Time (s)")
    plt.ylabel("Relative Energy (T/T0)")
    plt.title("Energy Conservation")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(out_dir, "energy_conservation.png"), dpi=300)
    plt.close()

    print(f"Test 1: Energy Conservation - {'PASS' if E_error_max < 1e-8 else 'FAIL'} "
          f"(Max relative error: {E_error_max:.2e})")

    # 2. Angular-momentum magnitude conservation
    L_mag = res.angular_momentum_magnitude()
    L_error_max = np.max(np.abs(L_mag - L_mag[0])) / L_mag[0]

    plt.figure(figsize=(8, 4))
    plt.plot(res.t, L_mag / L_mag[0], label="|L(t)|/|L(0)|")
    plt.xlabel("Time (s)")
    plt.ylabel("Relative Angular Momentum (|L|/|L0|)")
    plt.title("Angular Momentum Magnitude Conservation")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(out_dir, "angular_momentum_conservation.png"), dpi=300)
    plt.close()

    print(f"Test 2: Angular Momentum Conservation - {'PASS' if L_error_max < 1e-8 else 'FAIL'} "
          f"(Max relative error: {L_error_max:.2e})")

    # 3. Numerical convergence of the current omega_2 zero-crossing metric.
    # NOTE: this is a numerical diagnostic. It is not yet the final experimental
    # definition of a visible 180-degree body flip.
    tols = [(1e-6, 1e-8), (1e-8, 1e-10), (1e-10, 1e-12), (1e-12, 1e-14)]
    t_f_list = []

    print("\nConvergence Test Table:")
    print(f"{'rtol':<10} {'atol':<10} {'omega2 zero-crossing (s)':<25}")
    print("-" * 48)

    for rtol, atol in tols:
        res_tol = simulate(body, w0, t_span, t_eval=t_eval, rtol=rtol, atol=atol)
        t_f = find_flip_time(res_tol, axis=1)
        t_f_list.append(t_f)
        print(f"{rtol:<10.0e} {atol:<10.0e} {t_f:<25.6f}")

    diffs = np.diff(t_f_list)

    plt.figure(figsize=(8, 4))
    tol_labels = ["1e-6", "1e-8", "1e-10", "1e-12"]
    plt.plot(tol_labels, t_f_list, marker='o', linestyle='-')
    plt.xlabel("Tolerance level (rtol)")
    plt.ylabel("omega2 zero-crossing time (s)")
    plt.title("Numerical Convergence")
    plt.grid(True)
    plt.savefig(os.path.join(out_dir, "convergence_test.png"), dpi=300)
    plt.close()

    print(f"Test 3: Convergence - {'PASS' if np.abs(diffs[-1]) < 1e-3 else 'FAIL'} "
          f"(Difference between tightest tolerances: {np.abs(diffs[-1]):.2e} s)")

    # 4. Symmetric-top analytical validation.
    # This deliberately tests a case with I1 = I2, for which a simple exact
    # trigonometric solution is available. It is NOT a Jacobi-elliptic-function
    # validation of the fully asymmetric rigid body.
    sym_body = RigidBody(1.0, 1.0, 1.5)
    w0_sym = np.array([1.0, 0.0, 5.0])
    res_sym = simulate(sym_body, w0_sym, (0, 5), t_eval=np.linspace(0, 5, 500))

    Omega_p = w0_sym[2] * (sym_body.I3 - sym_body.I1) / sym_body.I1
    w1_ana = w0_sym[0] * np.cos(Omega_p * res_sym.t) - w0_sym[1] * np.sin(Omega_p * res_sym.t)
    w2_ana = w0_sym[0] * np.sin(Omega_p * res_sym.t) + w0_sym[1] * np.cos(Omega_p * res_sym.t)
    w3_ana = np.full_like(res_sym.t, w0_sym[2])

    error_w1 = np.max(np.abs(res_sym.omega[0, :] - w1_ana))
    error_w2 = np.max(np.abs(res_sym.omega[1, :] - w2_ana))
    error_w3 = np.max(np.abs(res_sym.omega[2, :] - w3_ana))

    plt.figure(figsize=(10, 6))
    plt.plot(res_sym.t, res_sym.omega[0, :], label='Numerical w1', linewidth=2)
    plt.plot(res_sym.t, w1_ana, '--', label='Analytical w1', linewidth=2)
    plt.plot(res_sym.t, res_sym.omega[1, :], label='Numerical w2', linewidth=2)
    plt.plot(res_sym.t, w2_ana, '--', label='Analytical w2', linewidth=2)
    plt.xlabel("Time (s)")
    plt.ylabel("Angular Velocity")
    plt.title("Symmetric-top Analytical vs Numerical Validation")
    plt.grid(True)
    plt.legend()
    plt.savefig(os.path.join(out_dir, "analytical_comparison.png"), dpi=300)
    plt.close()

    max_ana_error = max(error_w1, error_w2, error_w3)
    print(f"\nTest 4: Symmetric-top Analytical Comparison - "
          f"{'PASS' if max_ana_error < 1e-6 else 'FAIL'} (Max error: {max_ana_error:.2e})")

    print("\nNumerical validation complete. Plots saved to:", out_dir)
    print("These tests validate the numerical implementation only; they do not constitute experimental verification.")
    if not (E_error_max < 1e-8 and L_error_max < 1e-8 and np.abs(diffs[-1]) < 1e-3 and max_ana_error < 1e-6):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
