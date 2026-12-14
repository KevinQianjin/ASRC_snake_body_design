from links import *
from assembly_c6 import rgb, nominal
import base64


def b64(a, fmt):
    return base64.b64encode(np.ascontiguousarray(a, dtype=fmt)).decode()


def mesh(k):
    if k in ["screw", "nut"]:
        v, f = nominal(k).tessellate(0.004, 0.1)
        return tm.Trimesh([p.toTuple() for p in v], f)
    if k in ["A", "B", "B06", "B07", "F2", "F3"]:
        return pivot.trimesh_of(m(k).simplify(0.012))
    if k in ["Q2", "S", "W"]:
        return raw(k)
    return pivot.trimesh_of(standard(k))


def main():
    geom = {}
    scene = tm.Scene()
    for k in sorted(set([r[0] for r in pieces().values()] + ["Q2", "S", "W", "F3"])):
        ms = mesh(k)
        print(k, len(ms.faces), flush=True)
        geom[k] = [b64(ms.vertices, "<f4"), b64(ms.faces, "<u4"), rgb(k)]
        ms.visual.face_colors = (*rgb(k), 255)
        scene.geometry[k] = ms
    for key, (k, t) in pieces().items():
        mat = rotation(x=-90) @ t
        mat[:3, :] *= 0.001
        scene.graph.update(frame_to=key, matrix=mat, geometry=k)
    glb = OUT / "Views/M5-C6_F2_straight.glb"
    scene.export(glb)
    v = tm.load_scene(glb)
    assert (
        len(v.graph.nodes_geometry) == len(pieces())
        and abs(v.extents[1] - 0.096) < 0.0001
    )

    def mat(m):
        return np.round(m.T.ravel(), 9).tolist()

    qu = Rot(-22.5) @ T(x=RP) @ np.linalg.inv(FLAT)
    d = dict(
        parts=geom,
        whole=[[key, k, mat(t)] for key, (k, t) in pieces().items()],
        trial=mat(qu),
        spacers=[mat(Rot(a) @ T(z=-0.80)) for a in ANG],
        tool=mat(W_pose(0, HINGES[0], -1)),
    )
    Path("webdata.json").write_text(json.dumps(d, separators=(",", ":")))
    print("webdata", Path("webdata.json").stat().st_size)


if __name__ == "__main__":
    main()
