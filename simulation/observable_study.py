import csv
import json
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from euler_solver import RigidBody, simulate, theoretical_growth_rate
from observables import flip_observables, free_fall_visibility
from research import initial_omega


def run_case(body, Omega, epsilon, t_end=8.0, n=8000):
    w0 = initial_omega(body, Omega, epsilon)
    t_eval = np.linspace(0.0, t_end, n)
    return simulate(body, w0, (0.0, t_end), t_eval=t_eval, rtol=1e-10, atol=1e-12)


def save_rows(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def linear_fit_with_r2(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x = x[mask]
    y = y[mask]
    if x.size < 2:
        return np.nan, np.nan, np.nan
    slope, intercept = np.polyfit(x, y, 1)
    yhat = slope * x + intercept
    ss_res = np.sum((y - yhat) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = np.nan if ss_tot == 0 else 1.0 - ss_res / ss_tot
    return float(slope), float(intercept), float(r2)


def epsilon_study(out_dir):
    body = RigidBody(1.0, 2.0, 3.0)
    Omega = 10.0
    eps_values = np.logspace(-5, -1, 13)
    rows = []

    for eps in eps_values:
        res = run_case(body, Omega, eps)
        obs = flip_observables(res, axis=1)
        rows.append({
            "epsilon": float(eps),
            "onset_time_s": obs["onset_time"],
            "flip_duration_s": obs["flip_duration"],
            "full_flip_time_s": obs["full_flip_time"],
        })

    csv_path = os.path.join(out_dir, "epsilon_observables.csv")
    save_rows(csv_path, rows)

    eps = np.array([r["epsilon"] for r in rows], dtype=float)
    onset = np.array([r["onset_time_s"] for r in rows], dtype=float)
    duration = np.array([r["flip_duration_s"] for r in rows], dtype=float)
    full = np.array([r["full_flip_time_s"] for r in rows], dtype=float)
    x = np.log(1.0 / eps)

    onset_slope, onset_intercept, onset_r2 = linear_fit_with_r2(x, onset)
    full_slope, full_intercept, full_r2 = linear_fit_with_r2(x, full)
    lambda_th = theoretical_growth_rate(body, Omega)
    theory_slope = 1.0 / lambda_th if lambda_th > 0 else np.nan

    plt.figure(figsize=(8, 5))
    plt.semilogx(eps, onset, "o-", label="Onset time")
    plt.semilogx(eps, full, "s-", label="Full-flip time")
    plt.gca().invert_xaxis()
    plt.xlabel("Initial perturbation epsilon")
    plt.ylabel("Time (s)")
    plt.title("Perturbation size vs flip timing")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    timing_plot = os.path.join(out_dir, "epsilon_timing.png")
    plt.savefig(timing_plot, dpi=250)
    plt.close()

    plt.figure(figsize=(8, 5))
    plt.semilogx(eps, duration, "o-")
    plt.gca().invert_xaxis()
    plt.xlabel("Initial perturbation epsilon")
    plt.ylabel("Flip duration (s)")
    plt.title("Perturbation size vs rapid flip duration")
    plt.grid(True)
    plt.tight_layout()
    duration_plot = os.path.join(out_dir, "epsilon_flip_duration.png")
    plt.savefig(duration_plot, dpi=250)
    plt.close()

    plt.figure(figsize=(8, 5))
    plt.plot(x, onset, "o", label="Numerical onset")
    if np.isfinite(onset_slope):
        xx = np.linspace(np.nanmin(x), np.nanmax(x), 200)
        plt.plot(xx, onset_slope * xx + onset_intercept,
                 label=f"Fit: slope={onset_slope:.4g}, R2={onset_r2:.5f}")
        plt.plot(xx, theory_slope * xx + onset_intercept,
                 "--", label=f"Theoretical slope 1/lambda={theory_slope:.4g}")
    plt.xlabel("ln(1/epsilon)")
    plt.ylabel("Onset time (s)")
    plt.title("Test of logarithmic onset-time scaling")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    fit_plot = os.path.join(out_dir, "epsilon_log_fit.png")
    plt.savefig(fit_plot, dpi=250)
    plt.close()

    summary = {
        "model": {"I1": 1.0, "I2": 2.0, "I3": 3.0, "Omega_rad_s": Omega},
        "orientation_axis": 2,
        "thresholds_deg": {"onset": 15.0, "flip_start": 45.0, "flip_end": 135.0, "full_flip": 170.0},
        "theoretical_lambda_s^-1": lambda_th,
        "theoretical_log_slope_1_over_lambda_s": theory_slope,
        "onset_fit": {"slope_s": onset_slope, "intercept_s": onset_intercept, "r2": onset_r2},
        "full_flip_fit": {"slope_s": full_slope, "intercept_s": full_intercept, "r2": full_r2},
        "interpretation_rule": "Compare fitted onset slope with 1/lambda. Do not treat fit quality as experimental validation.",
    }
    summary_path = os.path.join(out_dir, "epsilon_fit_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    return [csv_path, timing_plot, duration_plot, fit_plot, summary_path], summary


def free_fall_study(out_dir):
    body = RigidBody(1.0, 2.0, 3.0)
    Omega = 10.0
    epsilon = 0.01
    res = run_case(body, Omega, epsilon)
    launch_speeds = np.linspace(1.0, 8.0, 15)
    rows = []

    for v0 in launch_speeds:
        obs = free_fall_visibility(res, v0_vertical=v0, axis=1)
        rows.append({
            "v0_vertical_m_s": float(v0),
            "flight_time_s": obs["flight_time"],
            "onset_time_s": obs["onset_time"],
            "full_flip_time_s": obs["full_flip_time"],
            "onset_visible": bool(obs["onset_visible_before_landing"]),
            "full_flip_visible": bool(obs["full_flip_visible_before_landing"]),
            "visibility_ratio": obs["visibility_ratio"],
        })

    csv_path = os.path.join(out_dir, "free_fall_visibility.csv")
    save_rows(csv_path, rows)

    v0 = np.array([r["v0_vertical_m_s"] for r in rows], dtype=float)
    T = np.array([r["flight_time_s"] for r in rows], dtype=float)
    full_flip_time = float(rows[0]["full_flip_time_s"])
    onset_time = float(rows[0]["onset_time_s"])

    plt.figure(figsize=(8, 5))
    plt.plot(v0, T, "o-", label="Ideal flight time")
    if np.isfinite(onset_time):
        plt.axhline(onset_time, linestyle="--", label="Onset time")
    if np.isfinite(full_flip_time):
        plt.axhline(full_flip_time, linestyle=":", label="Full-flip time")
    plt.xlabel("Initial vertical launch speed (m/s)")
    plt.ylabel("Time (s)")
    plt.title("Free-fall observation window vs flip times")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plot_path = os.path.join(out_dir, "free_fall_visibility.png")
    plt.savefig(plot_path, dpi=250)
    plt.close()

    g = 9.80665
    onset_vcrit = 0.5 * g * onset_time if np.isfinite(onset_time) else np.nan
    full_vcrit = 0.5 * g * full_flip_time if np.isfinite(full_flip_time) else np.nan
    summary = {
        "model": {"I1": 1.0, "I2": 2.0, "I3": 3.0, "Omega_rad_s": Omega, "epsilon": epsilon},
        "onset_time_s": onset_time,
        "full_flip_time_s": full_flip_time,
        "critical_vertical_speed_for_onset_m_s": onset_vcrit,
        "critical_vertical_speed_for_full_flip_m_s": full_vcrit,
        "assumptions": [
            "uniform gravity",
            "negligible air drag",
            "launch and landing at the same height",
            "translation and torque-free rotation treated as decoupled",
        ],
    }
    summary_path = os.path.join(out_dir, "free_fall_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    return [csv_path, plot_path, summary_path], summary


def orientation_example(out_dir):
    body = RigidBody(1.0, 2.0, 3.0)
    res = run_case(body, Omega=10.0, epsilon=0.01, t_end=3.0, n=5000)
    obs = flip_observables(res, axis=1)

    plt.figure(figsize=(9, 5))
    plt.plot(res.t, obs["angle_deg"], label="Body-axis orientation angle")
    for angle, label in [(15, "onset"), (45, "flip start"), (135, "flip end"), (170, "full flip")]:
        plt.axhline(angle, linestyle="--", linewidth=1, label=f"{label}: {angle} deg")
    plt.xlabel("Time (s)")
    plt.ylabel("Orientation angle (deg)")
    plt.title("Operational definition of a visible flip")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    path = os.path.join(out_dir, "orientation_definition.png")
    plt.savefig(path, dpi=250)
    plt.close()
    return path


def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "observables")
    os.makedirs(out_dir, exist_ok=True)

    eps_files, eps_summary = epsilon_study(out_dir)
    fall_files, fall_summary = free_fall_study(out_dir)
    orientation_plot = orientation_example(out_dir)

    report_path = os.path.join(out_dir, "NUMERICAL_STUDY_README.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Numerical observable study\n\n")
        f.write("These files are generated from the Euler-equation simulation only. They are not experimental data.\n\n")
        f.write("## What to inspect\n\n")
        f.write("- `orientation_definition.png`: how onset / rapid-flip duration / full flip are operationally defined.\n")
        f.write("- `epsilon_timing.png`: whether smaller perturbations mainly delay the flip.\n")
        f.write("- `epsilon_flip_duration.png`: whether rapid flip duration is less sensitive to epsilon.\n")
        f.write("- `epsilon_log_fit.png`: test of the predicted logarithmic scaling.\n")
        f.write("- `free_fall_visibility.png`: whether the available flight time is long enough to observe the flip.\n\n")
        f.write("## Auto-generated fit values\n\n")
        f.write(f"- theoretical lambda = {eps_summary['theoretical_lambda_s^-1']:.8g} s^-1\n")
        f.write(f"- theoretical 1/lambda = {eps_summary['theoretical_log_slope_1_over_lambda_s']:.8g} s\n")
        f.write(f"- onset-fit slope = {eps_summary['onset_fit']['slope_s']:.8g} s\n")
        f.write(f"- onset-fit R2 = {eps_summary['onset_fit']['r2']:.8g}\n")
        f.write(f"- critical vertical speed for full flip = {fall_summary['critical_vertical_speed_for_full_flip_m_s']:.8g} m/s\n\n")
        f.write("Do not copy these values into the final report until the script has actually been run in your environment and the generated outputs have been checked.\n")

    print("Observable numerical study complete.")
    for p in eps_files + fall_files + [orientation_plot, report_path]:
        print("Saved:", p)
    print("These are numerical-simulation outputs only, not experimental results.")


if __name__ == "__main__":
    # The historical command now produces isolated, fully traceable v2 runs.
    from scaling_study import main as research_main
    research_main()
