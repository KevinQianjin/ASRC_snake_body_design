"""Test short reversible axial corrections between exposure and active steering."""

from restore import J, scene, np, save
from retrieval import InspectionPlant, HEAD_COM_MM, local, NativeClearance, FAILURES
import sys


def init(plant, w, g, tag):
    file = J / "proposals" / ("partial_" + tag + ".npz")
    data = dict(np.load(file))
    b = data["base"]
    x = data["root"][0]
    plant.orient(b)
    n, _, f = local(plant, data["z"][0], g)
    frame = b @ f
    ns = n[:50] @ b.T + x
    guard = NativeClearance(g, b[:, 0], data["support"])
    delta = np.arange(-8.0, 8.1, 0.25)
    test = []
    for h in delta:
        try:
            gaps = guard.static(w, ns + h * b[:, 0], frame)
            test.append(dict(axial_mm=h, minimum_mm=min(gaps), margins_mm=list(gaps)))
        except FAILURES as e:
            test.append(dict(axial_mm=h, minimum_mm=-1.0, reason=str(e)))
    ok = []
    for j in range(len(test)):
        a, c = sorted((len(test) // 2, j))
        if min(s["minimum_mm"] for s in test[a : c + 1]) >= 5.23 and test[j]["minimum_mm"] >= 5.52:
            ok.append((test[j]["minimum_mm"] - 0.025 * abs(delta[j]), j))
    name = tag + "_offset"
    save(J / "stroke" / (name + ".json"), dict(id=str(data["id"]), scan=test, choices=ok))
    if not ok:
        print("No axial correction", name)
        return
    h = delta[max(ok)[1]]
    for key in ("z", "rest", "tension"):
        data[key] = np.stack([data[key][0]] * 2)
    data["root"] = np.stack((x, x + h * b[:, 0]))
    data["depth"] = np.r_[0.0, h]
    np.savez_compressed(J / "proposals" / ("partial_" + name + ".npz"), **data)
    print("FOUND", name, h)


if __name__ == "__main__":
    w, gs, t = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    (J / "stroke").mkdir(exist_ok=True)
    for tag in sys.argv[1:]:
        init(plant, w, gs["oval"], tag)
