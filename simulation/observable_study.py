import csv
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from euler_solver import RigidBody, simulate
from observables import flip_observables, free_fall_visibility


def run_case(body, Omega, epsilon, t_end=8.0, n=8000):
    w0 = np.array([epsilon, Omega, epsilon], dtype=float)
    t_eval = np.linspace(0.0, t_end, n)
    return simulate(body, w0, (0.0, t_end), t_eval=t_eval, rtol=1e-10, atol=1e-12)


def epsilon_study(out_dir):
    body = RigidBody(1.0, 2.0, 3.0)
    Omega = 10.0
    eps_values = np.logspace(-5, -1, 13)
    rows = []

    for eps in eps_values:
        res = run_case(body, Omega, eps)
        obs = flip_observables(res, axis=2)
        rows.append({
            "epsilon": eps,
            "onset_time_s": obs["onset_time"],
            "flip_duration_s": obs["flip_duration"],
            "full_flip_time_s": obs["full_flip_time"],
        })

    path = os.path.join(out_dir, "epsilon_observables.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return path


def free_fall_study(out_dir):
    body = RigidBody(1.0, 2.0, 3.0)
    Omega = 10.0
    epsilon = 0.01
    res = run_case(body, Omega, epsilon)
    launch_speeds = np.linspace(1.0, 8.0, 15)
    rows = []

    for v0 in launch_speeds:
        obs = free_fall_visibility(res, v0_vertical=v0, axis=2)
        rows.append({
            "v0_vertical_m_s": v0,
            "flight_time_s": obs["flight_time"],
            "onset_time_s": obs["onset_time"],
            "full_flip_time_s": obs["full_flip_time"],
            "onset_visible": obs["onset_visible_before_landing"],
            "full_flip_visible": obs["full_flip_visible_before_landing"],
            "visibility_ratio": obs["visibility_ratio"],
        })

    path = os.path.join(out_dir, "free_fall_visibility.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return path


def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "observables")
    os.makedirs(out_dir, exist_ok=True)
    p1 = epsilon_study(out_dir)
    p2 = free_fall_study(out_dir)
    print("Observable study complete.")
    print("Saved:", p1)
    print("Saved:", p2)
    print("These are numerical-study outputs only, not experimental results.")


if __name__ == "__main__":
    main()
