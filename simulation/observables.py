import numpy as np


def quaternion_to_rotation_matrix(q):
    """Convert quaternion [w, x, y, z] to a 3x3 rotation matrix."""
    q = np.asarray(q, dtype=float)
    q = q / np.linalg.norm(q)
    w, x, y, z = q
    return np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - z*w),     2*(x*z + y*w)],
        [2*(x*y + z*w),     1 - 2*(x*x + z*z), 2*(y*z - x*w)],
        [2*(x*z - y*w),     2*(y*z + x*w),     1 - 2*(x*x + y*y)],
    ])


def body_axis_history(result, axis=2):
    """Return one body principal axis expressed in the inertial frame over time."""
    e = np.eye(3)[:, axis]
    axes = []
    for q in result.quaternion.T:
        axes.append(quaternion_to_rotation_matrix(q) @ e)
    return np.asarray(axes)


def orientation_angle(result, axis=2):
    """Angle between a selected body axis and its initial inertial direction."""
    axes = body_axis_history(result, axis=axis)
    ref = axes[0]
    dots = np.clip(axes @ ref, -1.0, 1.0)
    return np.arccos(dots)


def first_threshold_time(t, y, threshold, direction="above"):
    y = np.asarray(y)
    if direction == "above":
        mask = y >= threshold
    else:
        mask = y <= threshold
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return np.nan
    return float(t[idx[0]])


def flip_observables(result, axis=2,
                     onset_angle_deg=15.0,
                     flip_start_deg=45.0,
                     flip_end_deg=135.0,
                     full_flip_deg=170.0):
    """Orientation-based observables for a visible tennis-racket flip."""
    angle = orientation_angle(result, axis=axis)
    deg = np.degrees(angle)

    onset_time = first_threshold_time(result.t, deg, onset_angle_deg)
    flip_start_time = first_threshold_time(result.t, deg, flip_start_deg)
    flip_end_time = first_threshold_time(result.t, deg, flip_end_deg)
    full_flip_time = first_threshold_time(result.t, deg, full_flip_deg)

    if np.isfinite(flip_start_time) and np.isfinite(flip_end_time):
        flip_duration = flip_end_time - flip_start_time
    else:
        flip_duration = np.nan

    return {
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
    return 2.0 * float(v0_vertical) / float(g)


def free_fall_visibility(result, v0_vertical, axis=2, g=9.80665, **kwargs):
    """Compare ideal flight time with orientation-based flip times."""
    obs = flip_observables(result, axis=axis, **kwargs)
    T = flight_time_same_height(v0_vertical, g=g)
    return {
        **obs,
        "flight_time": T,
        "onset_visible_before_landing": np.isfinite(obs["onset_time"]) and obs["onset_time"] <= T,
        "full_flip_visible_before_landing": np.isfinite(obs["full_flip_time"]) and obs["full_flip_time"] <= T,
        "visibility_ratio": (T / obs["full_flip_time"]) if np.isfinite(obs["full_flip_time"]) and obs["full_flip_time"] > 0 else np.nan,
    }
