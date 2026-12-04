#!/usr/bin/env python3
"""Exact rational certificate verifier for PC-000591 (Universal Lieb-Oxford Constant).

Verifies exact continuous multi-channel spherical-shell Onsager-Lewin-Lieb-Seiringer
upper-bound certificates for C_LO in 100% exact arbitrary-precision integer and
rational arithmetic. Never trusts any submitted constant or claim; recomputes the
certified upper bound from scratch and compares against records.json.
"""
import bisect
from fractions import Fraction as Q
from functools import lru_cache
import json
import math
import multiprocessing
import os
import sys

# Workers inherit the validated certificate and exact arithmetic closures via fork.
_BLOCK_CHECKER = None


def _check_inherited_block(block):
    return _BLOCK_CHECKER(block)


MAX_FILE_BYTES = 15_000_000
MAX_SHELLS = 500
MAX_CHANNELS = 16
MAX_EDGES = 8000
MAX_COORD_SCALE = 10**12
MAX_MASS_SCALE = 10**15
MAX_ALLOC_SCALE = 10**18
MAX_RADIUS = 10**12
MAX_EDGE = 10**15
MAX_ALLOC = 10**24
MAX_CHANNEL_ABS_MULT = 1000
MAX_RECTANGLES = 800_000

KERNEL_SCALE = 10**18
INV_RADIUS_SCALE = 10**24
COST_SCALE = 10**24

ALLOWED_KEYS = {
    "format",
    "coordinate_scale",
    "mass_scale",
    "allocation_scale",
    "radii",
    "mu",
    "nu",
    "covariance_channels",
    "edges",
    "allocation",
    "claimed_constant",
    "notes",
}


def verdict(valid, objective=None, improves_record=False, milestone="L0", message=""):
    out = {
        "valid": bool(valid),
        "level": "A" if valid else None,
        "milestone": milestone,
        "score": objective if valid else None,
        "objective": objective if valid else None,
        "improves_record": bool(valid and improves_record),
        "message": str(message)[:2000],
    }
    print(json.dumps(out))
    return 0


def ceildiv(n, d):
    return -((-n) // d)


def is_strict_int(x):
    return type(x) is int


def reject_nonfinite(tok):
    raise ValueError(f"Non-finite JSON constant {tok!r} is forbidden")


def unique_keys_hook(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError(f"Duplicate JSON key {k!r}")
        d[k] = v
    return d


def compute_pi_upper_rational():
    # Machin's formula: pi = 16 * arctan(1/5) - 4 * arctan(1/239).
    # Alternating series with decreasing terms:
    # Stopping arctan(1/5) after j=20 (positive term) gives a strict upper bound (< 10^-30 error).
    # Stopping arctan(1/239) after j=9 (negative term) gives a strict lower bound (< 10^-49 error).
    atan5_hi = Q(0)
    for j in range(21):
        term = Q(1, (2 * j + 1) * (5 ** (2 * j + 1)))
        atan5_hi = atan5_hi + term if (j % 2 == 0) else atan5_hi - term
    atan239_lo = Q(0)
    for j in range(10):
        term = Q(1, (2 * j + 1) * (239 ** (2 * j + 1)))
        atan239_lo = atan239_lo + term if (j % 2 == 0) else atan239_lo - term
    pi_hi = 16 * atan5_hi - 4 * atan239_lo
    # Sanity check: 3.141592653589793 < pi_hi < 355/113
    if not (Q(3141592653589793, 10**15) < pi_hi < Q(355, 113)):
        raise RuntimeError("Internal pi enclosure check failed")
    return pi_hi


def upward_float_cbrt(cube_q):
    # Returns the smallest IEEE-754 float64 x > 0 such that Fraction(x)**3 >= cube_q.
    if cube_q <= 0:
        raise ValueError("Computed cube bound must be positive")
    est = (cube_q.numerator / cube_q.denominator) ** (1.0 / 3.0)
    if not math.isfinite(est) or est <= 0.0:
        raise ValueError("Computed objective overflows float64")
    for _ in range(16):
        prev = math.nextafter(est, 0.0)
        if prev > 0.0 and Q(prev) ** 3 >= cube_q:
            est = prev
        else:
            break
    for _ in range(32):
        if Q(est) ** 3 >= cube_q:
            break
        est = math.nextafter(est, math.inf)
    if not math.isfinite(est) or Q(est) ** 3 < cube_q:
        raise ValueError("Failed to certify upward IEEE-754 float64 cube root")
    return est


def load_record(pkg_dir):
    rec_path = os.path.join(pkg_dir, "records.json")
    with open(rec_path, "r", encoding="utf-8") as rf:
        rec = json.load(rf, parse_constant=reject_nonfinite)
    if not isinstance(rec, dict):
        raise ValueError("records.json must be a JSON object")
    if rec.get("direction") != "min":
        raise ValueError("records.json direction must be 'min'")
    val = rec.get("value")
    if not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(val) or val <= 0:
        raise ValueError("records.json value must be a positive finite number")
    if "exact" in rec and rec["exact"] is not None:
        rec_q = Q(str(rec["exact"]))
    else:
        rec_q = Q(val)
    return float(val), rec_q


def verify_certificate(cert_path):
    if not os.path.isfile(cert_path):
        return False, None, f"Missing submission file: {cert_path}"
    fsize = os.path.getsize(cert_path)
    if fsize <= 0:
        return False, None, "certificate.json is empty"
    if fsize > MAX_FILE_BYTES:
        return False, None, f"certificate.json exceeds {MAX_FILE_BYTES} bytes ({fsize})"

    with open(cert_path, "r", encoding="utf-8") as f:
        raw_text = f.read()

    data = json.loads(
        raw_text,
        parse_constant=reject_nonfinite,
        object_pairs_hook=unique_keys_hook,
    )
    if not isinstance(data, dict):
        return False, None, "Top-level JSON value must be an object"

    extra_keys = set(data.keys()) - ALLOWED_KEYS
    if extra_keys:
        return False, None, f"Unknown keys in certificate.json: {sorted(extra_keys)}"

    if "format" in data and data["format"] is not None:
        if data["format"] not in (
            "signed-lo-linear-reciprocal-v1",
            "covariance-lo-linear-reciprocal-v1",
            "pc-lo-shell-certificate-v1",
        ):
            return False, None, f"Unsupported certificate format: {data['format']!r}"

    for req in ("coordinate_scale", "mass_scale", "allocation_scale", "radii", "mu", "edges", "allocation"):
        if req not in data:
            return False, None, f"Missing required field: {req!r}"

    cs = data["coordinate_scale"]
    ms = data["mass_scale"]
    gs = data["allocation_scale"]
    if not (is_strict_int(cs) and 1 <= cs <= MAX_COORD_SCALE):
        return False, None, f"coordinate_scale must be an integer in [1, {MAX_COORD_SCALE}]"
    if not (is_strict_int(ms) and 1 <= ms <= MAX_MASS_SCALE):
        return False, None, f"mass_scale must be an integer in [1, {MAX_MASS_SCALE}]"
    if not (is_strict_int(gs) and 1 <= gs <= MAX_ALLOC_SCALE):
        return False, None, f"allocation_scale must be an integer in [1, {MAX_ALLOC_SCALE}]"

    r = data["radii"]
    p = data["mu"]
    q = data.get("nu", p)
    edges = data["edges"]
    G = data["allocation"]
    channels = data.get("covariance_channels", [])

    if not isinstance(r, list) or not (1 <= len(r) <= MAX_SHELLS):
        return False, None, f"radii must be a list of length in [1, {MAX_SHELLS}]"
    K = len(r)
    if not isinstance(p, list) or len(p) != K:
        return False, None, "mu must be a list with the same length as radii"
    if not isinstance(q, list) or len(q) != K:
        return False, None, "nu must be a list with the same length as radii"
    if not isinstance(channels, list) or len(channels) > MAX_CHANNELS:
        return False, None, f"covariance_channels must be a list of at most {MAX_CHANNELS} channels"
    if data.get("format") == "signed-lo-linear-reciprocal-v1" and channels:
        return False, None, "signed-lo-linear-reciprocal-v1 does not allow covariance_channels"
    if not isinstance(edges, list) or not (2 <= len(edges) <= MAX_EDGES):
        return False, None, f"edges must be a list of length in [2, {MAX_EDGES}]"
    if not isinstance(G, list) or len(G) != len(edges):
        return False, None, "allocation must be a list with the same length as edges"

    if not all(is_strict_int(x) and 1 <= x <= MAX_RADIUS for x in r):
        return False, None, f"All radii must be positive integers <= {MAX_RADIUS}"
    if not all(r[i] < r[i + 1] for i in range(K - 1)):
        return False, None, "radii must be strictly increasing"

    if not all(is_strict_int(x) and x >= 0 for x in p):
        return False, None, "All mu weights must be nonnegative integers"
    if sum(p) != ms:
        return False, None, f"sum(mu) must equal mass_scale ({ms}), got {sum(p)}"

    max_chan_abs = MAX_CHANNEL_ABS_MULT * ms
    if not all(is_strict_int(x) and abs(x) <= max_chan_abs for x in q):
        return False, None, "nu weights must be integers within allowed magnitude"
    if sum(q) != ms:
        return False, None, f"sum(nu) must equal mass_scale ({ms}), got {sum(q)}"

    for idx_c, z in enumerate(channels):
        if not isinstance(z, list) or len(z) != K:
            return False, None, f"Channel {idx_c} must be a list of length {K}"
        if not all(is_strict_int(x) and abs(x) <= max_chan_abs for x in z):
            return False, None, f"Channel {idx_c} entries must be integers within allowed magnitude"
        if sum(z) != 0:
            return False, None, f"Channel {idx_c} must have exact zero total mass, got {sum(z)}"

    if not all(is_strict_int(x) and 1 <= x <= MAX_EDGE for x in edges):
        return False, None, f"All edges must be positive integers <= {MAX_EDGE}"
    if not all(edges[i] < edges[i + 1] for i in range(len(edges) - 1)):
        return False, None, "edges must be strictly increasing"

    if not all(is_strict_int(x) and 1 <= x <= MAX_ALLOC for x in G):
        return False, None, f"All allocation values must be positive integers <= {MAX_ALLOC}"

    # Tail cutoff condition: L_n >= 3 * max(r), ensuring R_2 = r_j / v <= 1/3 for all v > L_n.
    if edges[-1] < 3 * r[-1]:
        return False, None, f"Tail cutoff violated: edges[-1]={edges[-1]} < 3*max(radii)={3 * r[-1]}"

    # Construct exact symmetric shell-covariance matrix W_ij in units of ms^2:
    # W_ij = p_i q_j + q_i p_j - q_i q_j - sum_l z_{li} z_{lj}
    #      = p_i p_j - (q_i - p_i)(q_j - p_j) - sum_l z_{li} z_{lj}.
    ms2 = ms * ms
    ks = KERNEL_SCALE
    S = INV_RADIUS_SCALE

    P0, P1, Phi, Plo = [], [], [], []
    N0, N1, Nhi, Nlo = [], [], [], []
    active_pos, active_neg = [], []
    positive_mass = 0
    tail_moment = 0
    total_w = 0

    for i in range(K):
        pi, qi = p[i], q[i]
        p0 = [0] * (K + 1)
        p1 = [0] * (K + 1)
        phi = [0] * (K + 1)
        plo = [0] * (K + 1)
        n0 = [0] * (K + 1)
        n1 = [0] * (K + 1)
        nhi = [0] * (K + 1)
        nlo = [0] * (K + 1)
        hp = False
        hn = False
        row_sum = 0
        for j in range(K):
            rj = r[j]
            chan_dot = 0
            for z in channels:
                chan_dot += z[i] * z[j]
            w = pi * q[j] + qi * p[j] - qi * q[j] - chan_dot
            row_sum += w
            if w > 0:
                hp = True
                positive_mass += w
                tail_moment += w * (rj ** 3)
                p0[j + 1] = p0[j] + w
                p1[j + 1] = p1[j] + w * rj
                phi[j + 1] = phi[j] + ceildiv(w * S, rj)
                plo[j + 1] = plo[j] + (w * S) // rj
            else:
                p0[j + 1] = p0[j]
                p1[j + 1] = p1[j]
                phi[j + 1] = phi[j]
                plo[j + 1] = plo[j]
            if w < 0:
                hn = True
                nw = -w
                n0[j + 1] = n0[j] + nw
                n1[j + 1] = n1[j] + nw * rj
                nhi[j + 1] = nhi[j] + ceildiv(nw * S, rj)
                nlo[j + 1] = nlo[j] + (nw * S) // rj
            else:
                n0[j + 1] = n0[j]
                n1[j + 1] = n1[j]
                nhi[j + 1] = nhi[j]
                nlo[j + 1] = nlo[j]
        if row_sum != pi * ms:
            return False, None, f"Row-sum identity failed at shell {i}: {row_sum} != {pi * ms}"
        total_w += row_sum
        P0.append(p0)
        P1.append(p1)
        Phi.append(phi)
        Plo.append(plo)
        N0.append(n0)
        N1.append(n1)
        Nhi.append(nhi)
        Nlo.append(nlo)
        if hp:
            active_pos.append(i)
        if hn:
            active_neg.append(i)

    if total_w != ms2:
        return False, None, f"Total weight identity failed: {total_w} != {ms2}"

    # Origin floor condition: min(h) >= 2 * P * L_0^3 ensures Psi(u, v) <= f(u) + f(v)
    # across (0, L_0) x [L_0, L_n] as well as (0, L_0)^2.
    min_G_all = min(G)
    if min_G_all * ms2 * (cs ** 3) < 2 * positive_mass * (edges[0] ** 3) * gs:
        return (
            False,
            None,
            "Origin floor inequality violated: min(allocation) < 2 * P * L_0^3",
        )

    def eval_pos_upper_raw(u, v):
        uv = u * v
        tot = 0
        for i in active_pos:
            ri = r[i]
            riv = ri * v
            p0, p1, phi, plo = P0[i], P1[i], Phi[i], Plo[i]
            if riv > uv:
                j2 = bisect.bisect_right(r, (riv - uv) // u)
                if j2 > 0:
                    w2 = p0[j2]
                    if w2:
                        tot += ceildiv(w2 * (ri - u) * ks, ri * ms2)
            else:
                j2 = 0
            j_lo = bisect.bisect_right(r, (uv - riv) // u) if uv >= riv else j2
            j3 = bisect.bisect_left(r, ceildiv(riv + uv, u))
            if j_lo < j3:
                sw0 = p0[j3] - p0[j_lo]
                if sw0:
                    sw1 = p1[j3] - p1[j_lo]
                    swinv_hi = phi[j3] - phi[j_lo]
                    num4 = v * v * ((ri - u) ** 2) * swinv_hi + S * (
                        u * u * sw1 + 2 * u * v * (ri - u) * sw0
                    )
                    den4 = 4 * ri * u * v * S * ms2
                    tot += ceildiv(num4 * ks, den4)
            if j3 < K:
                sw0 = p0[K] - p0[j3]
                if sw0:
                    swinv_lo = plo[K] - plo[j3]
                    num3 = sw0 * S - v * swinv_lo
                    tot += ceildiv(num3 * ks, S * ms2)
        return tot

    def eval_neg_lower_raw(u, v):
        if not active_neg:
            return 0
        uv = u * v
        tot = 0
        for i in active_neg:
            ri = r[i]
            riv = ri * v
            n0, n1, nhi, nlo = N0[i], N1[i], Nhi[i], Nlo[i]
            if riv > uv:
                j2 = bisect.bisect_right(r, (riv - uv) // u)
                if j2 > 0:
                    w2 = n0[j2]
                    if w2:
                        tot += (w2 * (ri - u) * ks) // (ri * ms2)
            else:
                j2 = 0
            j_lo = bisect.bisect_right(r, (uv - riv) // u) if uv >= riv else j2
            j3 = bisect.bisect_left(r, ceildiv(riv + uv, u))
            if j_lo < j3:
                sw0 = n0[j3] - n0[j_lo]
                if sw0:
                    sw1 = n1[j3] - n1[j_lo]
                    swinv_lo = nlo[j3] - nlo[j_lo]
                    num4 = v * v * ((ri - u) ** 2) * swinv_lo + S * (
                        u * u * sw1 + 2 * u * v * (ri - u) * sw0
                    )
                    den4 = 4 * ri * u * v * S * ms2
                    tot += (num4 * ks) // den4
            if j3 < K:
                sw0 = n0[K] - n0[j3]
                if sw0:
                    swinv_hi = nhi[K] - nhi[j3]
                    num3 = sw0 * S - v * swinv_hi
                    tot += (num3 * ks) // (S * ms2)
        return tot

    @lru_cache(maxsize=250_000)
    def pos_node(idx_u, idx_v):
        if idx_u > idx_v:
            idx_u, idx_v = idx_v, idx_u
        return eval_pos_upper_raw(edges[idx_u], edges[idx_v])

    @lru_cache(maxsize=250_000)
    def neg_node(idx_u, idx_v):
        if not active_neg:
            return 0
        if idx_u > idx_v:
            idx_u, idx_v = idx_v, idx_u
        return eval_neg_lower_raw(edges[idx_u], edges[idx_v])

    def dir_curvature_upper(a, b, c, d):
        tot = 0
        ba2 = (b - a) ** 2
        i_start = bisect.bisect_right(r, a)
        for idx in range(bisect.bisect_left(active_pos, i_start), len(active_pos)):
            i = active_pos[idx]
            ri = r[i]
            j_hi = bisect.bisect_right(r, (d * (ri - a) - 1) // a)
            if j_hi > 0:
                sw = P0[i][j_hi]
                if sw:
                    tot += ceildiv(sw * b * ba2 * ks, 4 * ri * a * a * ms2)
        if active_neg:
            j_mid = bisect.bisect_left(r, ceildiv(2 * c * d, c + d))
            for i in active_neg:
                ri = r[i]
                s_min1 = (c * (a - ri)) // a + 1 if a >= ri else 0
                s_min2 = (c * (ri - b)) // b + 1 if ri >= b else 0
                s_min = max(0, s_min1, s_min2)
                s_max = ceildiv(d * (ri + a), a) - 1
                if s_min > s_max:
                    continue
                j_lo = bisect.bisect_left(r, s_min)
                j_hi = bisect.bisect_right(r, s_max)
                if j_lo >= j_hi:
                    continue
                n0, n1, nhi = N0[i], N1[i], Nhi[i]
                if n0[j_hi] == n0[j_lo]:
                    continue
                L_end = min(j_hi, j_mid)
                if j_lo < L_end:
                    if a > ri:
                        j_capL = min(
                            L_end,
                            max(j_lo, bisect.bisect_left(r, ceildiv(d * (a - ri), a))),
                        )
                    else:
                        j_capL = j_lo
                    if j_lo < j_capL:
                        sw_inv = nhi[j_capL] - nhi[j_lo]
                        if sw_inv:
                            tot += ceildiv(
                                b * d * ba2 * ri * sw_inv * ks,
                                16 * (a ** 4) * S * ms2,
                            )
                    if j_capL < L_end:
                        sw0 = n0[L_end] - n0[j_capL]
                        if sw0:
                            sw1 = n1[L_end] - n1[j_capL]
                            sw_inv = nhi[L_end] - nhi[j_capL]
                            numB = b * ba2 * (S * (sw1 - 2 * d * sw0) + d * d * sw_inv)
                            denB = 16 * ri * a * a * d * S * ms2
                            tot += ceildiv(numB * ks, denB)
                R_start = max(j_lo, j_mid)
                if R_start < j_hi:
                    j_capR = max(
                        R_start,
                        min(j_hi, bisect.bisect_right(r, (c * (ri + a)) // a)),
                    )
                    if R_start < j_capR:
                        sw0 = n0[j_capR] - n0[R_start]
                        if sw0:
                            sw1 = n1[j_capR] - n1[R_start]
                            sw_inv = nhi[j_capR] - nhi[R_start]
                            numC = b * d * ba2 * (S * (sw1 - 2 * c * sw0) + c * c * sw_inv)
                            denC = 16 * ri * a * a * c * c * S * ms2
                            tot += ceildiv(numC * ks, denC)
                    if j_capR < j_hi:
                        sw_inv = nhi[j_hi] - nhi[j_capR]
                        if sw_inv:
                            tot += ceildiv(
                                b * d * ba2 * ri * sw_inv * ks,
                                16 * (a ** 4) * S * ms2,
                            )
        return tot

    @lru_cache(maxsize=None)
    def min_G_range(l, h):
        return min(G[l : h + 1])

    cs3 = cs ** 3

    def lhs_sufficient(gi, gj, u, v, numerator, denominator):
        u3 = u ** 3
        v3 = v ** 3
        return cs3 * (gi * u3 + gj * v3) * denominator >= numerator * gs * u3 * v3

    def check_leaf(i, j):
        a, b, c, d = edges[i], edges[i + 1], edges[j], edges[j + 1]
        err = dir_curvature_upper(a, b, c, d) + dir_curvature_upper(c, d, a, b)
        eps = max(
            Q(((b - a) ** 2) * (a + 2 * b), 4 * (a ** 3)),
            Q(((d - c) ** 2) * (c + 2 * d), 4 * (c ** 3)),
        )
        fac = 1 + eps
        fnum, fden = fac.numerator, fac.denominator
        for ii in (i, i + 1):
            for jj in (j, j + 1):
                u, v = edges[ii], edges[jj]
                ku = pos_node(ii, jj) - neg_node(ii, jj) + err
                if not lhs_sufficient(G[ii], G[jj], u, v, 2 * fnum * ku, fden * ks):
                    return False, f"Domain inequality failed in curvature cell ({i}, {j}) at corner ({ii}, {jj})"
        return True, ""

    # Adaptive branch-and-bound verification over [L_0, L_n]^2 (using symmetry u <= v).
    n = len(edges) - 1
    def check_block(block):
        pending = [block]
        checked = accepted = leaves = 0
        while pending:
            l, h, s, t = pending.pop()
            if l >= t:
                continue
            checked += 1
            if checked > MAX_RECTANGLES:
                return False, checked, accepted, leaves, f"Subdivision exceeded MAX_RECTANGLES ({MAX_RECTANGLES}); refine grid or allocation margin"
            b, d = edges[h], edges[t]
            ku = pos_node(l, s) - neg_node(h, t)
            if lhs_sufficient(min_G_range(l, h), min_G_range(s, t), b, d, 2 * ku, ks):
                accepted += 1
            elif h - l == 1 and t - s == 1:
                ok_leaf, leaf_msg = check_leaf(l, s)
                if not ok_leaf:
                    return False, checked, accepted, leaves, leaf_msg
                leaves += 1
            elif h - l >= t - s:
                mid = (l + h) // 2
                pending.extend([(l, mid, s, t), (mid, h, s, t)])
            else:
                mid = (s + t) // 2
                pending.extend([(l, h, s, mid), (l, h, mid, t)])
        return True, checked, accepted, leaves, ""

    # Process the first five tree levels identically, then distribute the
    # surviving disjoint blocks. Traversal order changes, proof tests do not.
    frontier = [(0, n, 0, n)]
    checked = accepted = leaves = 0
    for _ in range(5):
        following = []
        for l, h, s, t in frontier:
            if l >= t:
                continue
            checked += 1
            b, d = edges[h], edges[t]
            ku = pos_node(l, s) - neg_node(h, t)
            if lhs_sufficient(min_G_range(l, h), min_G_range(s, t), b, d, 2 * ku, ks):
                accepted += 1
            elif h - l == 1 and t - s == 1:
                ok_leaf, leaf_msg = check_leaf(l, s)
                if not ok_leaf:
                    return False, None, leaf_msg
                leaves += 1
            elif h - l >= t - s:
                mid = (l + h) // 2
                following.extend([(l, mid, s, t), (mid, h, s, t)])
            else:
                mid = (s + t) // 2
                following.extend([(l, h, s, mid), (l, h, mid, t)])
        frontier = following

    if frontier:
        if "fork" in multiprocessing.get_all_start_methods():
            global _BLOCK_CHECKER
            _BLOCK_CHECKER = check_block
            context = multiprocessing.get_context("fork")
            with context.Pool(min(8, os.cpu_count() or 1, len(frontier))) as pool:
                results = pool.map(_check_inherited_block, frontier)
            _BLOCK_CHECKER = None
        else:
            results = list(map(check_block, frontier))
        for valid_block, count, monotone, curvature, message in results:
            if not valid_block:
                return False, None, message
            checked += count
            accepted += monotone
            leaves += curvature
    if checked > MAX_RECTANGLES:
        return False, None, f"Subdivision exceeded MAX_RECTANGLES ({MAX_RECTANGLES}); refine grid or allocation margin"

    # Recompute exact rational upper bound on A = int_0^inf h(u)/u^2 du, self-energy D(mu, mu), and C_LO^3.
    middle_num = sum(
        ceildiv((gi + gj) * cs * (b - a) * COST_SCALE, 2 * gs * a * b)
        for a, b, gi, gj in zip(edges, edges[1:], G, G[1:])
    )
    origin_q = Q(positive_mass * (edges[0] ** 2), 2 * ms2 * cs * cs)
    tail_q = Q(27 * tail_moment, 128 * ms2 * cs * cs * edges[-1])
    integral_upper_q = origin_q + Q(middle_num, COST_SCALE) + tail_q

    active_mu = [(ri, pi) for ri, pi in zip(r, p) if pi > 0]
    energy_q = sum(
        (Q(pi * pj * cs, 2 * ms2 * max(ri, rj)) for ri, pi in active_mu for rj, pj in active_mu),
        Q(0),
    )

    pi_upper_q = compute_pi_upper_rational()
    cube_upper_q = Q(27, 2) * pi_upper_q * (energy_q ** 2) * integral_upper_q

    msg = (
        f"Verified exact continuous certificate: shells={K}, channels={len(channels)}, "
        f"intervals={n}, rectangles={checked}, monotone={accepted}, curvature_leaves={leaves}"
    )
    return True, cube_upper_q, msg


def main():
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(20000)

    pkg_dir = os.path.dirname(os.path.abspath(__file__))
    sub_dir = sys.argv[1] if len(sys.argv) > 1 else "submission"
    cert_path = os.path.join(sub_dir, "certificate.json")

    rec_val, rec_q = load_record(pkg_dir)
    ok, cube_upper_q, msg = verify_certificate(cert_path)
    if not ok:
        return verdict(False, message=msg)

    obj_float = upward_float_cbrt(cube_upper_q)
    rec_cube_q = rec_q ** 3

    # Strict improvement requires beating the record BOTH in exact rational cube comparison
    # AND in the certified upward-rounded IEEE-754 float64 value.
    improves = (cube_upper_q < rec_cube_q) and (obj_float < rec_val)
    if improves:
        milestone = "L3"
        full_msg = f"{msg}; certified C_LO <= {obj_float:.10f} strictly improves record {rec_val}"
    elif cube_upper_q == rec_cube_q or abs(obj_float - rec_val) <= 1e-8:
        milestone = "L2"
        full_msg = f"{msg}; certified C_LO <= {obj_float:.10f} matches record {rec_val}"
    else:
        milestone = "L1"
        full_msg = f"{msg}; certified C_LO <= {obj_float:.10f} (record is {rec_val})"

    return verdict(True, objective=obj_float, improves_record=improves, milestone=milestone, message=full_msg)


if __name__ == "__main__":
    try:
        rc = main()
    except SystemExit:
        raise
    except BaseException as exc:
        verdict(False, message=f"Invalid submission ({type(exc).__name__}): {exc}")
        rc = 0
    sys.exit(rc)
