"""The one function shown in chapter 6: a DC feeder in a few lines.

    python -m companion.ch06.feeder_small
"""


def feeder(current_a, length_m, area_mm2, v_start,
           rho_20=2.82e-8, alpha_20=0.00403, temp_c=50.0):
    """Drop (V), drop as a fraction of v_start, loss (W) of a DC feeder.

    length_m is the one-way length; the defaults are for aluminium.
    """
    rho = rho_20 * (1 + alpha_20 * (temp_c - 20.0))      # ohm m, warm
    area_m2 = area_mm2 * 1e-6                            # mm2 -> m2
    r_loop = 2 * rho * length_m / area_m2                # out and back
    drop_v = r_loop * current_a
    return drop_v, drop_v / v_start, drop_v * current_a


if __name__ == "__main__":
    for area in (240, 300, 400):
        drop, fraction, loss = feeder(314.64, 180, area, 1091)
        print(f"{area} mm2: {drop:5.2f} V  {fraction:7.2%}  {loss:5.0f} W")
