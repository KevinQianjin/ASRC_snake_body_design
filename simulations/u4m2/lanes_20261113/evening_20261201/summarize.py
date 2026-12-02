"""Tabulate the contact-traction screen (q7 vs fine tier) and draw the summary figure."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
R = HERE / "results"
SITES = [("peak_whole_lattice", "Crown (M5 own peak)"), ("m6_crown_peak", "Crown (M6 peak site)"),
         ("ring0_arch", "ring_0 arch"), ("peak_inner_rings", "ring_1 (M5 peak site)"),
         ("m6_ring_1", "ring_1 (M6 peak site)"), ("edge_ring_0_s1843", "ring_0 contact edge"),
         ("edge_ring_1_s1843", "ring_1 contact edge")]
STATES = ["1760", "1812", "1843"]


def load(name):
    p = R / name
    return json.loads(p.read_text()) if p.exists() else None


def table(d):
    out = {}
    for site, _ in SITES:
        out[site] = {}
        for rad in ("0.5", "1.0"):
            st = d["gauges"][site][rad]["states"]
            out[site][rad] = {s: {k: v for k, v in st[s].items() if not k.startswith("contact_only")} for s in STATES}
    return out


def main():
    q7, fine = load("ring_contact_q7.json"), load("ring_contact_fine.json")
    summ = dict(q7_mesh=q7["mesh"]["tets"], q7=table(q7))
    if fine:
        summ["fine_mesh"] = fine["mesh"]["tets"]; summ["fine"] = table(fine)
        tier = {}
        for site, _ in SITES:
            for rad in ("0.5", "1.0"):
                for s in STATES:
                    for k, v in summ["q7"][site][rad][s].items():
                        f = summ["fine"][site][rad][s][k]
                        tier[f"{site}|{rad}|{s}|{k}"] = (f / v - 1) if v > 0 else None
        fixed = {k: v for k, v in tier.items() if not k.startswith("edge_")}
        summ["tier_change_fixed_sites_max_abs"] = max(abs(v) for v in fixed.values())
        summ["tier_change_edge_sites_max_abs"] = max(abs(v) for k, v in tier.items() if k.startswith("edge_"))
        summ["tier_change"] = tier
    for name in ("q7", "fine"):
        d = q7 if name == "q7" else fine
        if d:
            summ[f"{name}_element_centroid_peaks"] = {s: {v: {k: x["strain"] for k, x in r.items()} for v, r in d["element_centroid_peaks"][s].items()} for s in STATES}
    env = load("ring_contact_envelope_q7.json")
    if env:
        cs = {int(m["step"]): m for m in env["contact_columns"]}
        out = {}
        for site, _ in SITES[:5]:
            out[site] = {}
            for rad in ("0.5", "1.0"):
                st = env["gauges"][site][rad]["states"]
                nc = {int(k): v["no_contact"] for k, v in st.items()}
                wc = {int(k): v["with_contact_Rp0.5"] for k, v in st.items()}
                kn, kw = max(nc, key=nc.get), max(wc, key=wc.get)
                rise = {k: wc[k] / nc[k] - 1 for k in nc}
                out[site][rad] = dict(states=len(st), max_no_contact=nc[kn], state_no_contact=kn,
                                      max_with_contact=wc[kw], state_with_contact=kw,
                                      max_relative_rise=max(rise.values()), state_max_rise=max(rise, key=rise.get),
                                      states_above_screen_no_contact=sum(v > 0.012 for v in nc.values()),
                                      states_above_screen_with_contact=sum(v > 0.012 for v in wc.values()))
        summ["envelope_q7"] = dict(contact_states=len(cs), sites=out)
    (R / "summary.json").write_text(json.dumps(summ, indent=2) + "\n")
    # figure: 0.5 / 1.0 mm gauges at state 1812, no contact vs with contact (R_p 0.5 / 1.0), both tiers
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for ax, rad in zip(axes, ("0.5", "1.0")):
        y = np.arange(len(SITES))
        tiers = [("q7", q7)] + ([("fine", fine)] if fine else [])
        h = 0.8 / (3 * len(tiers))
        k = 0
        for tn, d in tiers:
            for var, col in (("no_contact", "#9aa5b1"), ("with_contact_Rp0.5", "#c0392b"), ("with_contact_Rp1.0", "#e59866")):
                vals = [max(d["gauges"][s][rad]["states"][st][var] for st in STATES) * 100 for s, _ in SITES]
                ax.barh(y - 0.4 + (k + 0.5) * h, vals, h, color=col, alpha=1 if tn == "fine" else 0.55,
                        label=f"{tn}: {var.replace('_', ' ')}")
                k += 1
        ax.axvline(1.2, color="k", ls="--", lw=1); ax.text(1.22, len(SITES) - 0.6, "1.2% screen", fontsize=8)
        ax.set_yticks(y, [n for _, n in SITES]); ax.invert_yaxis()
        ax.set_xlabel(f"{rad} mm gauge |principal strain| (%), max over states 1760/1812/1843")
        ax.set_title(f"{rad} mm gauge")
    h_, l_ = axes[0].get_legend_handles_labels()
    fig.legend(h_, l_, fontsize=7, loc="lower center", ncol=6, frameon=False)
    fig.suptitle("M5 PA12 body, linear FE: archived mission loads ± resolved rod/bore-edge contact loads (30 Nov model)")
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(R / "evening_20261201_summary.png", dpi=130)
    print(json.dumps({k: v for k, v in summ.items() if k.startswith("tier_change_") or k.endswith("mesh")}, indent=1))


if __name__ == "__main__":
    main()
