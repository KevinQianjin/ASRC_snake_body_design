"""M5 hub-ring strain screen with the resolved rod/bore-edge contact loads superposed (linear FE).

Builds the same FE body as ``evening_20261129/module_gauges.py`` (M5 lane STL crop, archived native
control lattice, P2 tets, NiTi sleeve backbone, 500 MPa bond on the four mounted ribs of the +/-12 mm
guides, prescribed D1 rotations) and solves, in the same factorisation, the 15 archived unit load
columns plus extra columns that carry the 30 Nov resolved contact loads:

* each active contact sample (``contact_loads.py``) gives a point on the sharp bore exit edge and a
  force on the ring in the ring's corotated frame; the force is spread over the FE boundary nodes
  within a patch radius ``R_p`` of that point (weights 1 - (d/R_p)^2, resultant preserved);
* the equal and opposite force on the NiTi rod is returned to the body through the rod's sleeves.
  The rod is the archived fixed-fixed backbone between z = -33 and +33 mm, so its +33 mm share
  (transverse a^2(a+3b)/L^3, axial a/L) is applied to the D1 master translations in the D1 frame;
  the D0 share goes to the clamp.  D1 rotations are prescribed, so the reaction moment is absorbed.

Mission strain at a state = archived 15-column field x archived loads + contact columns of that
state (unit coefficient).  Gauge metric and gauge points are the archived 0.5/1.0 mm Sobol gauges.
"""
import argparse, json, resource, sys, time
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh
from cvxopt import cholmod, matrix, spmatrix
import pymetis
from scipy import sparse
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot

HERE = Path(__file__).resolve().parent
EV29 = HERE.parent / "evening_20261129"
sys.path.insert(0, str(EV29))
import module_gauges as MG  # noqa: E402  (imports attribution -> crown_mesh chain)
from strain_check import element_strain  # noqa: E402

A, cm, BS = MG.A, MG.cm, MG.BS
BF, F = cm.BF, cm.F
SLEEVE_TIP = 33.0
SCREEN = 0.012


def modal_solve_extra(body, extra):
    """crown_mesh.modal_solve with additional load columns ``extra`` (Ntot, k) appended."""
    bare = body.system(500.0, 0.06)
    del body.Kr
    K = BF.add_k(body, bare, BF.sleeve_backbone_stiffness_d1()[0])
    del bare
    pres = body.c1 + np.arange(3, 6)
    free = np.setdiff1d(np.arange(K.shape[0]), pres)
    block = K[free][:, free].tocsr()
    m = 15 + extra.shape[1]
    rhs = np.zeros((len(free), m))
    rhs[:, :3] = -K[free][:, pres].toarray()
    rhs[-12:, 3:15] = np.eye(12)
    rhs[:, 15:] = extra[free]
    sc = 1 / np.sqrt(block.diagonal())
    graph = block[::3, ::3].tocsr(); graph.setdiag(0); graph.eliminate_zeros()
    order = pymetis.nested_dissection(pymetis.CSRAdjacency(graph.indptr, graph.indices))[0]
    perm = (3 * np.asarray(order)[:, None] + np.arange(3)).ravel()
    perm = perm[perm < block.shape[0]]
    del graph
    low = sparse.tril(block, format="coo")
    low.data *= sc[low.row] * sc[low.col]
    fm = spmatrix(low.data, low.row.astype(np.int64), low.col.astype(np.int64), size=block.shape)
    del low
    fac = cholmod.symbolic(fm, p=matrix(perm.astype(np.int64)), uplo="L")
    cholmod.numeric(fm, fac)
    del fm
    work = matrix(rhs * sc[:, None]); cholmod.solve(fac, work)
    sol = np.array(work) * sc[:, None]
    del fac, work
    resid = np.max(np.abs(block @ sol - rhs), axis=0) / np.maximum(np.abs(rhs).max(0), 1e-30)
    assert resid.max() < 1e-7, resid
    U = np.zeros((K.shape[0], m)); U[free] = sol; U[pres, :3] = np.eye(3)
    return U, float(resid.max())


def boundary_nodes(conn):
    t = conn[:, :4]
    faces = np.sort(np.vstack([t[:, [0, 1, 2]], t[:, [0, 1, 3]], t[:, [0, 2, 3]], t[:, [1, 2, 3]]]), axis=1)
    uniq, cnt = np.unique(faces, axis=0, return_counts=True)
    return np.unique(uniq[cnt == 1])


def surface_nodes(body, lattice, points, reach=2.5):
    """All P2 nodes (corner and mid-side) within 1e-5 mm of the lattice surface near ``points``."""
    cand = np.unique(np.concatenate(cKDTree(body.X).query_ball_point(np.asarray(points), reach)))
    d = np.abs(trimesh.proximity.signed_distance(lattice, body.X[cand]))
    return cand[d < 1e-5]


def contact_columns(body, rows, R_p, S, lattice):
    """Per (state, ring) full-length load vectors and patch statistics."""
    pts = [np.asarray(p) + [0, 0, g["ring_center_ref_mm"][2]] for r in rows for g in r["export_rings"]
           for p in g["surface_point_local_mm"]]
    surf = surface_nodes(body, lattice, pts)
    tree = cKDTree(body.X[surf])
    Ntot = body.n + 12
    cols, meta = [], []
    for r in rows:
        s = r["step"]
        R_d1 = Rot.from_rotvec(S["end_rotvec"][s] * r["lam_reached"]).as_matrix()
        rep = {c["ring"]: c for c in r["rings"]}
        for ring in r["export_rings"]:
            if not ring["force_on_ring_local_N"]:
                continue
            f_nodal = np.zeros(body.X.shape[0] * 3)
            zc = ring["ring_center_ref_mm"][2]
            npatch, cad_offset = [], []
            for sp_, f in zip(ring["surface_point_local_mm"], ring["force_on_ring_local_N"]):
                g = np.asarray(sp_) + [0, 0, zc]
                idx = tree.query_ball_point(g, R_p)
                assert len(idx) >= 3, (s, ring["ring"], R_p, len(idx))
                d = np.linalg.norm(body.X[surf[idx]] - g, axis=1)
                w = 1 - (d / R_p) ** 2; w /= w.sum()
                for node, wi in zip(surf[idx], w):
                    f_nodal[3 * node:3 * node + 3] += wi * np.asarray(f)
                npatch.append(len(idx))
                cad_offset.append(float(trimesh.proximity.closest_point(lattice, g[None])[1][0]))
            v = np.zeros(Ntot)
            v[:body.n] = body.T.T @ f_nodal
            # rod reaction -> +33 mm sleeve share on the D1 master (D1 frame)
            f_rod = np.asarray(rep[ring["ring"]]["force_vec_world_N"])
            zrod = float(np.mean([p[2] for p in ring["rod_point_local_mm"]])) + zc
            a, b = zrod + SLEEVE_TIP, SLEEVE_TIP - zrod; L = a + b
            share = np.array([a * a * (a + 3 * b) / L ** 3] * 2 + [a / L])
            d1 = share * (R_d1.T @ f_rod)
            v[body.c1:body.c1 + 3] += d1
            cols.append(v)
            loc = np.asarray(ring["surface_point_local_mm"]) + [0, 0, zc]
            w = np.linalg.norm(ring["force_on_ring_local_N"], axis=1)
            meta.append(dict(step=s, ring=ring["ring"], patch_radius_mm=R_p,
                             resultant_local_N=ring["resultant_local_N"],
                             resultant_N=float(np.linalg.norm(ring["resultant_local_N"])),
                             edge_point_mm=(w @ loc / w.sum()).tolist(), patch_nodes=npatch,
                             edge_point_to_cad_surface_mm=cad_offset,
                             d1_reaction_N=d1.tolist(), rod_point_z_mm=zrod))
    return np.array(cols).T, meta


def gauges(body, modes, centers, radii=(0.5, 1.0)):
    """crown_mesh.gauges generalised to any number of columns (identical integration)."""
    m = modes.shape[1]
    offsets = cm.gauge_points()
    nodal = (body.T @ modes[:body.n]).reshape(-1, 3, m)
    Xv = body.X[body.conn[:, :4]]
    centroid = Xv.mean(1)
    grads, vol = F.bary_grad(Xv)
    data = {}
    for name, site in centers.items():
        site = np.asarray(site)
        zone = np.flatnonzero(np.all((Xv.min(1) <= site + 1) & (Xv.max(1) >= site - 1), axis=1))
        tree = cKDTree(centroid[zone])
        data[name] = {}
        for radius in radii:
            pts = site + radius * offsets
            found = np.zeros(len(pts), bool); strain = np.zeros((len(pts), 3, 3, m))
            for st in range(0, len(pts), 128):
                sl = slice(st, st + 128); p = pts[sl]
                near = zone[tree.query(p, k=min(96, len(zone)))[1].reshape(len(p), -1)]
                u = np.einsum("pqki,pqi->pqk", grads[near, 1:], p[:, None] - Xv[near, 0])
                bary = np.concatenate([1 - u.sum(2, keepdims=True), u], 2)
                score = bary.min(2); best = np.argmax(score, 1); ix = np.arange(len(p))
                ok = score[ix, best] >= -1e-9
                if not ok.any():
                    continue
                tet = near[ix, best][ok]
                _, sg = F.shape(bary[ix, best][ok])
                gr = np.einsum("pak,pkj->paj", sg, grads[tet])
                H = np.einsum("paiq,paj->pijq", nodal[body.conn[tet]], gr)
                strain[sl][ok] = 0.5 * (H + H.transpose(0, 2, 1, 3)); found[sl] = ok
            assert found.sum() > 256, (name, radius, found.sum())
            data[name][str(radius)] = dict(modes=strain[found].mean(0), material_fraction=float(found.mean()))
    return data


def principal(T):
    return float(np.abs(np.linalg.eigvalsh(T)).max())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--contact", nargs="+", required=True, help="contact_loads JSONL files")
    p.add_argument("--lattice", type=Path, required=True)
    p.add_argument("--patch", type=float, nargs="+", default=[0.5, 1.0])
    p.add_argument("--quality", type=float, default=7.0)
    p.add_argument("--volume", type=float, default=0.85)
    p.add_argument("--edge", type=float, default=0.39)
    p.add_argument("--max-tets", type=int, default=208000)
    p.add_argument("--sites-from", type=Path, default=EV29 / "results/m5_q7.json")
    p.add_argument("--edge-site-steps", type=int, nargs="*",
                   help="only add contact-edge gauge sites for these states (default: all)")
    p.add_argument("--no-element-peaks", action="store_true")
    p.add_argument("--refine-edges", action="store_true",
                   help="also apply crown_mesh's local surface refinement around the contact edge points")
    p.add_argument("--revision", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    t0 = time.monotonic()
    BS.BODY = MG.BODIES["M5"]
    cm.INPUTS = EV29 / "results/rod_steps_M5.npz"
    S = dict(np.load(cm.INPUTS))
    loads = np.c_[S["end_rotvec"], S["station_wrench"][:, 0], S["station_wrench"][:, 1]]
    rows = [json.loads(l) for f in a.contact for l in Path(f).read_text().splitlines()]
    assert all(r["converged"] for r in rows)
    lattice, info = BS.lattice()
    imp = trimesh.load_mesh(a.lattice)
    nodes = imp.vertices.copy()
    for cut in (BS.Z_LO, BS.Z_HI):
        nodes[abs(nodes[:, 2] - cut) < 1e-4, 2] = cut
    lattice = trimesh.Trimesh(vertices=nodes, faces=imp.faces, process=False)
    assert lattice.is_volume and lattice.body_count == 1
    if a.refine_edges:
        crowns = cm.crown_centers
        edge_pts = {f"edge_{r['step']}_{g['ring']}": np.mean(g["surface_point_local_mm"], 0) + [0, 0, g["ring_center_ref_mm"][2]]
                    for r in rows for g in r["export_rings"] if g["surface_point_local_mm"]}
        cm.crown_centers = lambda: crowns() | edge_pts
    body = cm.build_body(lattice, info, a.quality, a.volume, a.edge, a.max_tets)
    if a.refine_edges:
        cm.crown_centers = crowns
    print("mesh", body.mesh["tets"], flush=True)
    cols, meta = [], []
    for R_p in a.patch:
        c, m_ = contact_columns(body, rows, R_p, S, lattice); cols.append(c); meta += m_
    extra = np.hstack(cols)
    U, resid = modal_solve_extra(body, extra)
    print("solved", U.shape, resid, flush=True)
    # gauge sites: 29 Nov fixed sites + the contact edge points (one per state/ring, R_p-independent)
    ref = json.loads(a.sites_from.read_text())["sites"]
    sites = {k: v["0.5"]["center_mm"] for k, v in ref.items()}
    for mm in meta:
        if mm["patch_radius_mm"] == a.patch[0] and (a.edge_site_steps is None or mm["step"] in a.edge_site_steps):
            sites[f"edge_{mm['ring']}_s{mm['step']}"] = mm["edge_point_mm"]
    G = gauges(body, U, sites)
    states = sorted({r["step"] for r in rows})
    report = {}
    for site, by_r in G.items():
        report[site] = {}
        for rad, d in by_r.items():
            M = d["modes"]
            out = dict(center_mm=list(map(float, sites[site])), material_fraction=d["material_fraction"], states={})
            for s in states:
                base = M[:, :, :15] @ loads[s]
                e = dict(no_contact=principal(base))
                for R_p in a.patch:
                    idx = [15 + j for j, mm in enumerate(meta) if mm["step"] == s and mm["patch_radius_mm"] == R_p]
                    tot = base + M[:, :, idx].sum(-1)
                    e[f"with_contact_Rp{R_p}"] = principal(tot)
                    for j in idx:
                        e[f"contact_only_{meta[j - 15]['ring']}_Rp{R_p}"] = principal(M[:, :, j])
                out["states"][str(s)] = e
            report[site][rad] = out
    # element-centroid peaks in ring regions, with and without contact
    pos = body.X[body.conn[:, :4]].mean(1); rr = np.hypot(*pos[:, :2].T); z = pos[:, 2]
    regions = {"ring_0_band": (np.abs(z + 18.475) < 2.5) & (rr < 13),
               "ring_1_band": (np.abs(z + 4.975) < 2.5) & (rr < 13),
               "crown_neighborhood": (np.abs(z) > 19.97) & (np.abs(z) < 24) & (rr > 7) & (rr < 13)}
    peaks = {}
    for s in ([] if a.no_element_peaks else states):
        coef = np.zeros(U.shape[1]); coef[:15] = loads[s]
        variants = {"no_contact": coef.copy()}
        for R_p in a.patch:
            c2 = coef.copy()
            for j, mm in enumerate(meta):
                if mm["step"] == s and mm["patch_radius_mm"] == R_p:
                    c2[15 + j] = 1.0
            variants[f"with_contact_Rp{R_p}"] = c2
        peaks[str(s)] = {}
        for vn, c in variants.items():
            disp = (body.T @ (U[:body.n] @ c)).reshape(-1, 3)
            eps, _ = element_strain(body.X, body.conn, disp)
            mag = np.abs(np.linalg.eigvalsh(eps)).max(1)
            peaks[str(s)][vn] = {k: dict(strain=float(mag[msk].max()), point_mm=pos[np.flatnonzero(msk)[mag[msk].argmax()]].tolist())
                                 for k, msk in regions.items()}
    res = dict(source_revision=a.revision, mesh=body.mesh, requested_local_edge_mm=a.edge,
               lattice=str(a.lattice), relative_residual=resid, patch_radii_mm=a.patch,
               input_hashes={Path(x).name: sha256(Path(x).read_bytes()).hexdigest()
                             for x in (BS.BODY, cm.INPUTS, a.lattice, *a.contact)},
               contact_columns=meta, gauges=report, element_centroid_peaks=peaks, screen=SCREEN,
               peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
               elapsed_s=time.monotonic() - t0)
    Path(a.out).write_text(json.dumps(res, indent=2, allow_nan=False) + "\n")
    print(a.out, flush=True)


if __name__ == "__main__":
    main()
