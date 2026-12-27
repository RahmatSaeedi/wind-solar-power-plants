"""The short string check printed in chapter 10 (linear data-sheet rule)."""


def string_check(n, voc, vmp, t_cold, t_hot, v_sys=1500, v_min=933,
                 mu_v=-0.0027, gamma=-0.0035, v_drop=0.0):
    """Voltages of n modules in series and the two verdicts."""
    v_cold = n * voc * (1 + mu_v * (t_cold - 25))
    v_hot = n * vmp * (1 + gamma * (t_hot - 25)) - v_drop
    return {"cold": round(v_cold), "safe": v_cold <= v_sys,
            "hot": round(v_hot), "in window": v_hot >= v_min}


if __name__ == "__main__":
    for n, tc, th in ((26, -15, 72), (27, -15, 72), (27, -25, 72),
                      (28, -15, 72), (26, -15, 80)):
        for drop in (0.0, 18.5):
            print(n, tc, th, drop,
                  string_check(n, 49.90, 41.96, tc, th, v_drop=drop))
