import numpy as np


def quaternion_to_rotation_matrix(q):
    """Convert quaternion [w, x, y, z] to a body-to-lab rotation matrix."""
    q = np.asarray(q, dtype=float)
    norm = np.linalg.norm(q)
    if norm == 0:
        raise ValueError("Quaternion norm is zero.")
    q = q / norm
    w, x, y, z = q
    return np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - z*w),     2*(x*z + y*w)],
        [2*(x*y + z*w),     1 - 2*(x*x + z*z), 2*(y*z - x*w)],
        [2*(x*z - y*w),     2*(y*z + x*w),     1 - 2*(x*x + y*y)],
    ])


def body_axis_history(result, axis=2):
    """Return one body principal axis expressed in the inertial frame over time."""
    if axis not in (0, 1, 2):
        raise ValueError("axis must be 0, 1, or 2")
    e = np.eye(3)[:, axis]
    axes = []
    for q in result.quaternions.T:
        axes.append(quaternion_to_rotation_matrix(q) @ e)
    return np.asarray(axes)


def orientation_angle(result, axis=2):
    """Angle between a selected body axis and its initial inertial direction."""
    axes = body_axis_history(result, axis=axis)
    ref = axes[0]
    dots = np.clip(axes @ ref, -1.0, 1.0)
    return np.arccos(dots)


def first_threshold_time(t, y, threshold, direction="above"):
    """Return first threshold crossing time using local linear interpolation."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    if t.ndim != 1 or y.ndim != 1 or t.size != y.size:
        raise ValueError("t and y must be 1D arrays with equal length")

    if direction == "above":
        crossed = y >= threshold
    elif direction == "below":
        crossed = y <= threshold
    else:
        raise ValueError("direction must be 'above' or 'below'")

    idx = np.flatnonzero(crossed)
    if idx.size == 0:
        return np.nan

    i = int(idx[0])
    if i == 0:
        return float(t[0])

    y0, y1 = y[i - 1], y[i]
    t0, t1 = t[i - 1], t[i]
    if y1 == y0:
        return float(t1)

    alpha = (threshold - y0) / (y1 - y0)
    alpha = float(np.clip(alpha, 0.0, 1.0))
    return float(t0 + alpha * (t1 - t0))


def flip_coordinate(result, axis=1):
    """Sign-corrected alignment with initial world angular momentum, not spin phase."""
    axes = body_axis_history(result, axis)
    momentum = result.angular_momentum_lab()[:, 0]
    magnitude = np.linalg.norm(momentum)
    if magnitude == 0:
        return np.full(result.t.shape, np.nan)
    alignment = axes @ (momentum / magnitude)
    return np.clip(alignment * (1 if alignment[0] >= 0 else -1), -1, 1)


def flip_observables(result, axis=1,
                     onset_angle_deg=15.0,
                     flip_start_deg=45.0,
                     flip_end_deg=135.0,
                     full_flip_deg=170.0):
    """Orientation-based observables for a visible tennis-racket flip.

    Thresholds are operational definitions, not universal constants. They should
    be reported explicitly and may later be adjusted to match the experiment.
    """
    thresholds = [onset_angle_deg, flip_start_deg, flip_end_deg, full_flip_deg]
    if not np.all(np.isfinite(thresholds)) or not 0 < thresholds[0] < thresholds[1] < 90 < thresholds[2] < thresholds[3] < 180:
        raise ValueError("Require 0 < onset < start < 90 < end < full < 180 degrees.")

    coordinate = flip_coordinate(result, axis)
    angle = np.arccos(coordinate)
    deg = np.degrees(angle)

    onset_time = first_threshold_time(result.t, deg, onset_angle_deg)
    flip_start_time = first_threshold_time(result.t, deg, flip_start_deg)
    flip_end_time = first_threshold_time(result.t, deg, flip_end_deg)
    full_flip_time = first_threshold_time(result.t, deg, full_flip_deg)

    if np.isfinite(flip_start_time) and np.isfinite(flip_end_time):
        flip_duration = flip_end_time - flip_start_time
    else:
        flip_duration = np.nan

    reversals, zeros = [], []
    edge = np.cos(np.radians(full_flip_deg))
    armed = bool(coordinate[0] >= -edge)
    state = 1
    for i in range(1, len(coordinate)):
        before, after = coordinate[i-1], coordinate[i]
        if before * after < 0:
            zeros.append(float(result.t[i-1] - before * (result.t[i]-result.t[i-1]) / (after-before)))
        if not armed:
            armed = bool(after >= -edge)
        elif state * after <= edge:
            target = state * edge
            reversals.append(float(result.t[i-1] + (target-before) * (result.t[i]-result.t[i-1]) / (after-before)))
            state *= -1
    return {
        "definition_version": 2,
        "coordinate": coordinate,
        "reversal_times": reversals,
        "zero_crossing_times": zeros,
        "reversal_intervals": np.diff(reversals).tolist(),
        "status": "undefined_zero_momentum" if np.all(np.isnan(coordinate)) else ("observed" if reversals else "not_observed_within_window"),
        "observation_end_s": float(result.t[-1]),
        "angle_deg": deg,
        "onset_time": onset_time,
        "flip_start_time": flip_start_time,
        "flip_end_time": flip_end_time,
        "flip_duration": flip_duration,
        "full_flip_time": full_flip_time,
        "thresholds_deg": {
            "onset": onset_angle_deg,
            "flip_start": flip_start_deg,
            "flip_end": flip_end_deg,
            "full_flip": full_flip_deg,
        },
    }


def flight_time_same_height(v0_vertical, g=9.80665):
    """Ideal projectile flight time for launch and landing at the same height."""
    v0_vertical = float(v0_vertical)
    g = float(g)
    if v0_vertical < 0:
        raise ValueError("v0_vertical must be non-negative")
    if g <= 0:
        raise ValueError("g must be positive")
    return 2.0 * v0_vertical / g


def free_fall_visibility(result, v0_vertical, axis=1, g=9.80665, **kwargs):
    """Compare ideal flight time with orientation-based flip observables."""
    obs = flip_observables(result, axis=axis, **kwargs)
    T = flight_time_same_height(v0_vertical, g=g)
    return {
        **obs,
        "flight_time": T,
        "onset_visible_before_landing": np.isfinite(obs["onset_time"]) and obs["onset_time"] <= T,
        "full_flip_visible_before_landing": np.isfinite(obs["full_flip_time"]) and obs["full_flip_time"] <= T,
        "visibility_ratio": (T / obs["full_flip_time"]) if np.isfinite(obs["full_flip_time"]) and obs["full_flip_time"] > 0 else np.nan,
    }
