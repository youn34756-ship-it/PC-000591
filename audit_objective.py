"""Recompute a decimal upper bound from the integer certificate, using the standard library."""
import argparse
import json
from fractions import Fraction
from pathlib import Path


def pi_upper():
    def atan_partial(denominator, last_term):
        return sum(
            Fraction((-1) ** n, (2 * n + 1) * denominator ** (2 * n + 1))
            for n in range(last_term + 1)
        )

    return 16 * atan_partial(5, 24) - 4 * atan_partial(239, 11)


def ceiling(value):
    return -(-value.numerator // value.denominator)


def audit(certificate, decimal_places):
    r = certificate["radii"]
    p = certificate["mu"]
    q = certificate.get("nu", p)
    z = certificate.get("covariance_channels", [])
    cs = certificate["coordinate_scale"]
    ms = certificate["mass_scale"]
    gs = certificate["allocation_scale"]
    edges = certificate["edges"]
    h = certificate["allocation"]
    assert len(r) == len(p) == len(q) and len(edges) == len(h)
    assert sum(p) == sum(q) == ms and all(sum(ch) == 0 for ch in z)

    positive_mass = tail_moment = 0
    for i in range(len(r)):
        for j in range(len(r)):
            weight = p[i]*q[j] + q[i]*p[j] - q[i]*q[j] - sum(ch[i]*ch[j] for ch in z)
            positive_mass += max(0, weight)
            tail_moment += max(0, weight) * r[j]**3

    # The radii increase. Each distinct pair contributes twice to the energy sum.
    energy = Fraction()
    previous_mass = 0
    for radius, mass in zip(r, p):
        energy += Fraction(cs * mass * (mass + 2 * previous_mass), 2 * ms**2 * radius)
        previous_mass += mass

    integral = Fraction(positive_mass * edges[0]**2, 2 * ms**2 * cs**2)
    integral += Fraction(27 * tail_moment, 128 * ms**2 * cs**2 * edges[-1])
    integral += sum(
        Fraction((u + v) * cs * (b - a), 2 * gs * a * b)
        for a, b, u, v in zip(edges, edges[1:], h, h[1:])
    )
    cube_upper = Fraction(27, 2) * pi_upper() * energy**2 * integral
    scale = 10 ** decimal_places
    low, high = 0, max(scale, ceiling(cube_upper) * scale)
    while high - low > 1:
        midpoint = (low + high) // 2
        if Fraction(midpoint, scale)**3 < cube_upper:
            low = midpoint
        else:
            high = midpoint
    print(f"Upper bound rounded upward: {high // scale}.{high % scale:0{decimal_places}d}")
    print(f"Strictly below registered bound: {cube_upper < Fraction('1.534173360')**3}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate", type=Path)
    parser.add_argument("--digits", default=10, type=int, choices=range(1, 16))
    args = parser.parse_args()
    audit(json.loads(args.certificate.read_text(encoding="utf-8")), args.digits)
