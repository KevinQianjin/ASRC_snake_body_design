"""Local trust-region continuation on the alternating lower rows."""

from balanced import *
from reroute import run as make_route


def fit_right(env, p, src, tag, t, a, b, res=0.055, ids=None, reg=0.095, low=2.53):
    r = improve(
        env,
        p,
        src,
        tag,
        pressure=None,
        low=low,
        res=res,
        reg=reg,
        tw=0.26,
        caps=[t, a, b],
        fixture=0.006,
        steps=13,
        ids=ids,
    )
    if not r or r["failed"]:
        return
    key = r["label"]
    d = dict(np.load(H / "holds" / (key + ".npz")))
    if np.max(np.array(quality(d)[1:]) - STRICT) > 0.0:
        return
    return key


def try_full(env, p):
    choice = None
    for src, tag, up, m5, m6, res in [
        ("p10_safe_trim", "final", 25.84, 97.84, 23.88, 0.072),
        ("p10_safe_trim", "local", 25.83, 97.86, 23.86, 0.045),
        ("p10_safe_trim", "bare", 25.94, 97.96, 23.962, 0.032),
        ("p10_safe_trim", "hard", 25.75, 97.75, 23.75, 0.038),
    ]:
        sel = fit_right(env, p, src, tag, up, m5, m6, res)
        if sel:
            new = unit(env, p, sel, 10, 17, verbose=False)
            if new and (H / "reach" / (new + ".json")).exists():
                choice = new
                break
    print("Complete east", choice, flush=True)


def subrow(env, p):
    for ids, j, loc in [
        (range(35, 42, 2), "east4", "p10_end"),
        (range(5, 38, 2), "east17", "p10_safe_trim"),
        ([39, 41], "east2", "p10_end"),
        (range(5, 36, 2), "east16", "p10_main"),
        ([37, 39, 41], "east3", "p10_end"),
    ]:
        try:
            fit_right(env, p, loc, j, 25.68, 97.76, 23.82, 0.12, ids)
        except Exception:
            traceback.print_exc()


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    for key in sys.argv[1:]:
        try:
            if key == "full":
                try_full(env, p)
            if key == "split":
                subrow(env, p)
        except Exception:
            traceback.print_exc()
