"""N-channel JFET self-bias DC analysis (gate grounded through RG, IG ~ 0).

Units: SI only -> current in A, voltage in V, resistance in ohm.

Self-bias:  VGS = -ID * RS
Shockley:   ID  = IDSS * (1 - VGS/VP)^2   valid for VP <= VGS <= 0 (VP < 0)
Q-point:    VDS = VDD - ID * (RD + RS), saturation check VDS >= VGS - VP
"""

import math


def validate_parameters(vdd_v, rd_ohm, rs_ohm, idss_a, vp_v):
    """Raise ValueError if any parameter is outside the model scope."""
    if idss_a <= 0:
        raise ValueError("IDSS must be > 0 (A)")
    if vp_v >= 0:
        raise ValueError("VP must be < 0 for an N-channel JFET (V)")
    if vdd_v <= 0:
        raise ValueError("VDD must be > 0 (V)")
    if rd_ohm < 0 or rs_ohm < 0:
        raise ValueError("RD and RS must be >= 0 (ohm)")


def solve_self_bias(vdd_v, rd_ohm, rs_ohm, idss_a, vp_v):
    """Solve the self-bias Q-point and return a structured result (SI units).

    The operating point must satisfy both equations:
        ID = IDSS * (1 - VGS/VP)^2   and   VGS = -ID * RS
    Substituting gives a quadratic in ID:
        (IDSS*k^2) ID^2 + (2*IDSS*k - 1) ID + IDSS = 0,  k = RS/VP
    Only roots with ID >= 0 and VP <= VGS <= 0 are physically meaningful.
    """
    validate_parameters(vdd_v, rd_ohm, rs_ohm, idss_a, vp_v)

    k = rs_ohm / vp_v
    a = idss_a * k * k
    b = 2.0 * idss_a * k - 1.0
    c = idss_a

    # --- solve the quadratic (handle the degenerate RS = 0 case) ---
    roots = []
    if abs(a) < 1e-18:
        if abs(b) > 1e-18:
            roots = [-c / b]
    else:
        disc = b * b - 4.0 * a * c
        if disc >= 0:
            sq = math.sqrt(disc)
            roots = [(-b + sq) / (2.0 * a), (-b - sq) / (2.0 * a)]

    # --- keep only physically valid roots: ID >= 0 and VP <= VGS <= 0 ---
    tol = 1e-12
    valid_roots = []
    for id_a in roots:
        if id_a < -tol:
            continue
        vgs_v = -id_a * rs_ohm
        if vp_v - tol <= vgs_v <= tol:
            valid_roots.append(id_a)

    if not valid_roots:
        return {
            "status": "Warning",
            "message": "No physically valid Q-point in VP <= VGS <= 0; no Q-point shown.",
            "idq_a": None,
            "vgsq_v": None,
            "vdsq_v": None,
            "region": None,
        }

    idq = min(valid_roots)  # if two roots pass, the lower stable bias point
    vgsq = -idq * rs_ohm
    vdsq = vdd_v - idq * (rd_ohm + rs_ohm)
    vds_min = vgsq - vp_v  # minimum VDS to stay in saturation

    if vdsq >= vds_min:
        status = "Valid"
        region = "Saturation"
        message = "Q-point is in the saturation region; model applicable."
    else:
        status = "Warning"
        region = "Ohmic/Unclear"
        message = (f"Model not applicable: VDS={vdsq:.4f} V < VGS-VP={vds_min:.4f} V "
                   f"(operating region is not saturation).")

    return {
        "status": status,
        "message": message,
        "idq_a": idq,
        "vgsq_v": vgsq,
        "vdsq_v": vdsq,
        "vds_min_v": vds_min,
        "region": region,
    }


def print_result(name, result):
    print(f"[{name}] status = {result['status']}  ({result.get('region')})")
    if result["idq_a"] is not None:
        print(f"  IDQ  = {result['idq_a']:.6f} A")
        print(f"  VGSQ = {result['vgsq_v']:.4f} V")
        print(f"  VDSQ = {result['vdsq_v']:.4f} V")
    print(f"  -> {result['message']}")


def main():
    # Lab examples (SI units)
    cases = [
        ("J4", 15.0, 2000.0, 1000.0, 0.008, -4.0),  # normal: expect Valid
        ("J5", 6.0, 2000.0, 1000.0, 0.008, -4.0),    # low VDD: expect Warning
    ]
    for name, vdd, rd, rs, idss, vp in cases:
        result = solve_self_bias(vdd, rd, rs, idss, vp)
        print_result(f"{name}: VDD={vdd} V, RD={rd} ohm, RS={rs} ohm", result)
        print()


if __name__ == "__main__":
    main()
