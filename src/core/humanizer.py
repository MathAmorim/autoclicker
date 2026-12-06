import math
import random


def apply_coordinate_jitter(x: int, y: int, radius_px: int) -> tuple[int, int]:
    """
    Applies a Gaussian-distributed random offset around (x, y), clamped within a circle
    of the given radius in pixels.
    """
    if radius_px <= 0:
        return x, y

    # Gaussian sigma = radius / 2.5 concentrates most clicks near the center like a human
    sigma = radius_px / 2.5
    dx = random.gauss(0.0, sigma)
    dy = random.gauss(0.0, sigma)

    dist = math.hypot(dx, dy)
    if dist > radius_px:
        scale = radius_px / dist
        dx *= scale
        dy *= scale

    return int(round(x + dx)), int(round(y + dy))


def generate_bezier_path(
    start_x: int,
    start_y: int,
    end_x: int,
    end_y: int,
    steps: int = 18,
    curve_variance: float = 0.2,
) -> list[tuple[int, int]]:
    """
    Generates a smooth quadratic Bezier path from (start_x, start_y) to (end_x, end_y)
    with a randomized perpendicular control point offset and ease-in-out spacing.
    """
    dist = math.hypot(end_x - start_x, end_y - start_y)
    if dist < 2 or steps <= 1:
        return [(end_x, end_y)]

    # Midpoint with perpendicular offset proportional to distance
    mid_x = (start_x + end_x) / 2.0
    mid_y = (start_y + end_y) / 2.0

    # Unit perpendicular vector
    perp_x = -(end_y - start_y) / dist
    perp_y = (end_x - start_x) / dist

    max_offset = max(4.0, dist * curve_variance)
    offset = random.uniform(-max_offset, max_offset)

    ctrl_x = mid_x + perp_x * offset
    ctrl_y = mid_y + perp_y * offset

    points: list[tuple[int, int]] = []
    for i in range(1, steps + 1):
        # Smoothstep ease-in-out parameter t
        u = i / steps
        t = u * u * (3.0 - 2.0 * u)
        inv = 1.0 - t

        px = inv * inv * start_x + 2.0 * inv * t * ctrl_x + t * t * end_x
        py = inv * inv * start_y + 2.0 * inv * t * ctrl_y + t * t * end_y
        points.append((int(round(px)), int(round(py))))

    # Guarantee exact final landing coordinate
    points[-1] = (end_x, end_y)
    return points


def random_hold_duration(min_ms: int, max_ms: int) -> float:
    """Returns a randomized hold duration in seconds between min_ms and max_ms."""
    lo = max(1, int(min_ms))
    hi = max(lo, int(max_ms))
    return random.uniform(lo, hi) / 1000.0


def apply_delay_jitter(base_seconds: float, jitter_percent: float) -> float:
    """Applies a symmetric percentage jitter (+/- jitter_percent%) to a delay in seconds."""
    if base_seconds <= 0 or jitter_percent <= 0:
        return max(0.0, base_seconds)
    factor = jitter_percent / 100.0
    delta = base_seconds * factor
    return max(0.001, random.uniform(base_seconds - delta, base_seconds + delta))
