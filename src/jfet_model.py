"""JFET transfer characteristic (Shockley model) for an N-channel JFET.

Units: SI only -> current in A, voltage in V, resistance in ohm.
Valid model range: VP <= VGS <= 0 with VP < 0.
"""


def transfer_current(idss_a, vp_v, vgs_v):
    """Return drain current ID (A) for a given VGS (V).

    - VGS <= VP  -> cutoff, ID = 0 (a normal physical state, not an error)
    - VGS > 0    -> ValueError (outside the Shockley model scope)
    - VP >= 0 or IDSS <= 0 -> ValueError (invalid parameters)
    """
    if idss_a <= 0:
        raise ValueError("IDSS must be > 0 (A)")
    if vp_v >= 0:
        raise ValueError("VP must be < 0 for an N-channel JFET (V)")
    if vgs_v > 0:
        raise ValueError("VGS > 0 is outside the Shockley model for an N-channel JFET")
    if vgs_v <= vp_v:
        return 0.0  # cutoff
    return idss_a * (1 - vgs_v / vp_v) ** 2


def transfer_curve(idss_a, vp_v, n=41):
    """Return a list of (vgs_v, id_a) samples from VP to 0 V inclusive."""
    if n < 2:
        raise ValueError("n must be >= 2")
    step = -vp_v / (n - 1)  # VP is negative, so step is positive
    points = []
    for i in range(n):
        vgs = vp_v + i * step
        points.append((vgs, transfer_current(idss_a, vp_v, vgs)))
    return points


def main():
    idss = 0.008  # A  (8 mA)
    vp = -4.0     # V

    print(f"IDSS = {idss} A, VP = {vp} V")
    print(" VGS(V)    ID(A)")
    for vgs, ids in transfer_curve(idss, vp, n=9):
        print(f"{vgs:7.2f}  {ids:.6f}")

    import os
    import matplotlib
    matplotlib.use("Agg")  # save to file, no GUI needed
    import matplotlib.pyplot as plt

    curve = transfer_curve(idss, vp, n=81)
    vgs_values = [v for v, _ in curve]
    id_values = [i for _, i in curve]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(vgs_values, id_values, color="#07766e", linewidth=2.5)
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (A)")
    ax.set_title(f"N-channel JFET Transfer Characteristic (IDSS={idss} A, VP={vp} V)")
    ax.grid(True, alpha=0.3)

    os.makedirs("outputs", exist_ok=True)
    out = os.path.join("outputs", "transfer_curve.png")
    fig.savefig(out, dpi=150, bbox_inches="tight")
    print(f"Saved plot: {out}")


if __name__ == "__main__":
    main()
