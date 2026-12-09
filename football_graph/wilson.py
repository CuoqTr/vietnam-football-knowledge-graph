"""Helpers for planning and reporting Wilson confidence intervals."""
from math import ceil, sqrt
from statistics import NormalDist


def wilson_z(confidence_level):
    if not 0 < confidence_level < 1:
        raise ValueError("confidence_level must be between 0 and 1")
    return NormalDist().inv_cdf((1 + confidence_level) / 2)


def wilson_sample_size(margin_of_error, confidence_level=0.95):
    if not 0 < margin_of_error < 1:
        raise ValueError("margin_of_error must be between 0 and 1")
    z = wilson_z(confidence_level)
    return ceil(z * z * 0.25 / (margin_of_error * margin_of_error))


def wilson_interval(successes, trials, confidence_level=0.95):
    if trials < 1:
        raise ValueError("trials must be at least 1")
    if not 0 <= successes <= trials:
        raise ValueError("successes must be between 0 and trials")

    z = wilson_z(confidence_level)
    proportion = successes / trials
    z_squared = z * z
    denominator = 1 + z_squared / trials
    center = (proportion + z_squared / (2 * trials)) / denominator
    half_width = (
        z
        * sqrt(
            proportion * (1 - proportion) / trials
            + z_squared / (4 * trials * trials)
        )
        / denominator
    )
    return max(0.0, center - half_width), min(1.0, center + half_width)
