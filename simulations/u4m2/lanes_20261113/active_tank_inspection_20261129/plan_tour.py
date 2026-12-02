"""Plan scans on fixed fixture lines using continuous changes of twelve winch commands."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
import json
from pathlib import Path
import time

import numpy as np

from active_motion import Edge, Knot, MIN_GAP_MM, Rejected, Transitions, enter, matrix
from inspection_checks import REAR_EXPOSURE_LIMIT_MM, frame_coverage, static_gaps
from tank_geometry import GROUP_NAMES, TankGeometry


@dataclass(frozen=True)
class Hold:
    device: int
    feed: float
    seen: np.ndarray
    covered: np.ndarray
    coil: tuple


def capture(tank, device, feed, bank, attitude, rail, minimum_area=150.):
    root = rail + feed*attitude[:, 0]
    if (root[1]+80.)/attitude[1, 0] > REAR_EXPOSURE_LIMIT_MM:
        return None
    n = root+bank["nodes"][device] @ attitude.T
    f = attitude @ bank["frames"][device, -1]
    seen, good, distances = frame_coverage(tank, n[-1], f)
    if tank.areas[good].sum() < minimum_area or min(static_gaps(tank, n, f)) < MIN_GAP_MM:
        return None
    return Hold(device, float(feed), seen, good, distances)


def steer(tank, model, attitude, rail, start, target, fine=False):
    a, s = start
    b, t = target
    x, y = rail + s*attitude[:, 0], rail + t*attitude[:, 0]
    if abs(t-s) < 1e-8 and a == b:
        return []
    if abs(t-s) < 1e-8 or a == b:
        return [("articulate" if a != b else "feed_assist", model.certify(tank, a, b, attitude, x, y, fine))]
    try:
        moved = model.certify(tank, b, b, attitude, x, y)
        changed = model.certify(tank, a, b, attitude, x, x, fine)
        return [("articulate", changed), ("feed_assist", moved)]
    except Rejected:
        pass
    try:
        moved = model.certify(tank, a, a, attitude, x, y)
        changed = model.certify(tank, a, b, attitude, y, y, fine)
        return [("feed_assist", moved), ("articulate", changed)]
    except Rejected:
        return [("articulate_with_feed", model.certify(tank, a, b, attitude, x, y, fine))]


def entry_leg(tank, model, attitude, rail, device, feed):
    key, sample = model.get(device, device, 0.)
    root = rail + feed*attitude[:, 0]
    outside, gaps = enter(tank, sample, attitude, root)
    tangent = model.check_tangent(key, sample)
    edge = Edge((Knot(sample, outside, gaps, tangent), Knot(sample, root, gaps, tangent)), gaps, 0., 0., 2)
    return edge


def demonstrations(tank, model, baseline, refined, bundle):
    """First reproduce the B reference as a continuous in-tank steering mission."""
    r = json.loads(refined.read_text())
    station = r["station"]
    a = r["start_catalogue_id"]
    b = station["orientation"]//24
    yaw = (station["orientation"]%24)*15-180
    angles = float(baseline["pitch"][a]), yaw, float(baseline["roll"][a])
    attitude = matrix(*angles)
    rail = np.array(r["bend_root_mm"])
    end = (np.array(station["root_mm"])-rail) @ attitude[:, 0]
    roof = capture(tank, a, 0., baseline, attitude, rail)
    wall = capture(tank, b, end, baseline, attitude, rail)
    assert roof is not None and wall is not None
    assert 0 in tank.kinds[roof.covered] and 3 in tank.kinds[wall.covered]
    entry = entry_leg(tank, model, attitude, rail, a, 0.)
    path = steer(tank, model, attitude, rail, (a, 0.), (b, end), fine=True)
    assert path[0][0] == "articulate" and len(path) == 2
    bundle.add("B", angles, entry, [(roof, []), (wall, path)], "fixed_base_turn")


def options(tank, bank, seed, peers, covered):
    angles = seed["pitch"], seed["yaw"], seed["roll"]
    base = matrix(*angles)
    root = np.asarray(seed["root_mm"])
    axis = base[:, 0]
    ids = np.flatnonzero((bank["pitch"] == angles[0]) & (bank["roll"] == angles[2]))
    trials = {(seed["source"], 0.)}
    for p in peers:
        difference = np.asarray(p["root_mm"])-root
        feed = float(difference @ axis)
        if abs(feed) <= 240 and np.linalg.norm(difference-feed*axis) < 26:
            trials.add((p["source"], round(feed/4)*4.))
    for device in ids:
        trials.update((int(device), float(x)) for x in np.arange(-120., 141., 14.))
    holds = []
    for q, s in sorted(trials):
        h = capture(tank, q, s, bank, base, root)
        if h is not None and tank.areas[h.covered[~covered[h.covered]]].sum() > 100.:
            holds.append(h)
    return angles, base, root, ids, holds


def entry_options(tank, model, attitude, rail, ids, preferred):
    bank = model.bank
    ordered = sorted(map(int, ids), key=lambda i: (float(bank["bend"][i].sum()), i))[:4]
    trials = [(q, preferred.feed+d) for d in (0., -45., -90., 35., -135.) for q in ordered]
    choices = []
    for q, s in trials:
        try:
            entry = entry_leg(tank, model, attitude, rail, q, s)
        except Rejected:
            continue
        score = abs(s-preferred.feed) + (12. if q == preferred.device else 0.) - .4*min(entry.lower_gaps)
        choices.append((score, q, s, entry))
        if len(choices) >= 6:
            break
    return sorted(choices, key=lambda x: x[0])


def try_fixture(tank, model, seed, peers, covered, rejected, shot_limit, find_entry=entry_options):
    angles, attitude, rail, ids, holds = options(tank, model.bank, seed, peers, covered)
    if not holds:
        rejected["no_new_images_on_rail"] += 1
        return None
    goal = max(holds, key=lambda h: tank.areas[h.covered[~covered[h.covered]]].sum())
    if len({h.device for h in holds}) < 2 and len(ids) < 2:
        rejected["no_articulation_choice"] += 1
        return None
    entries = find_entry(tank, model, attitude, rail, ids, goal)
    if not entries:
        rejected["no_lean_entry"] += 1
    for _, q, s, entry in entries[:3]:
        route = []
        already = covered.copy()
        moving = False
        remaining = list(holds)
        failed = 0
        while remaining and len(route)<shot_limit and failed<6:
            best = None
            score = 0.
            for hold in remaining:
                gain = float(tank.areas[hold.covered[~already[hold.covered]]].sum())
                if gain < 110.:
                    continue
                command = np.max(abs(model.bank["rest"][hold.device]-model.bank["rest"][q]))
                cost = 12.+abs(hold.feed-s)/30.+command/12.
                # Make the first valid in-tank change a priority, then maximize new usable area per time.
                weight = 1.3 if hold.device != q and not moving else 1.
                if gain*weight/cost > score:
                    best, score = hold, gain*weight/cost
            if best is None:
                break
            remaining = [h for h in remaining if h is not best]
            try:
                edge = steer(tank, model, attitude, rail, (q,s), (best.device,best.feed))
            except Rejected as error:
                rejected[str(error)] += 1
                failed += 1
                continue
            route.append((best, edge))
            moving |= any(phase.startswith("articulate") for phase, _ in edge)
            already[best.covered] = True
            q, s = best.device, best.feed
        if moving and route:
            return angles, entry, route
        rejected["no_verified_in_tank_steering"] += 1
    return None


def fixture_cases(tank, stations, per_bin):
    groups = defaultdict(list)
    rails = defaultdict(list)
    for seed in stations:
        pitch, yaw, roll = seed["pitch"], seed["yaw"], seed["roll"]
        direction = matrix(pitch,yaw,roll)[:,0]
        root = np.asarray(seed["root_mm"])
        crossing = root - (root[1]/direction[1])*direction
        key = (seed["port"],pitch,yaw,roll)
        cell = tuple((crossing[[0,2]]/48.).round().astype(int))
        groups[key].append(seed)
        rails[key+cell].append(seed)
    candidates = []
    for key, batch in rails.items():
        regioned = defaultdict(list)
        for seed in batch:
            regioned[int(tank.kinds[seed["target"]])].append(seed)
        for region, seeds in regioned.items():
            ranked = sorted(seeds, key=lambda s: -tank.areas[s["cells"]].sum())
            for seed in ranked[:per_bin]:
                candidates.append((region, key, seed, groups[key[:4]], len(batch)))
    return candidates


def survey(tank, model, stations, bundle, passes, attempts, seconds, shot_limit, prior_covered=None):
    trials = fixture_cases(tank, stations, 1)
    tried = set()
    outcomes = Counter()
    region_passes = Counter()
    attempted = 0
    begin = time.monotonic()
    allowed = {k: np.flatnonzero(tank.kinds == k) for k in range(len(GROUP_NAMES))}
    areas = {k: tank.areas[mask].sum() for k,mask in allowed.items()}
    checked_by_region = Counter()
    if prior_covered is None:
        prior_covered = np.zeros(len(tank.centers), dtype=bool)
    for _ in range(attempts):
        if len(bundle.passes) >= passes or time.monotonic()-begin >= seconds:
            break
        scores = []
        covered = bundle.covered | prior_covered
        for r,key,seed,peers,n in trials:
            if key in tried:
                continue
            fresh = np.asarray(seed["cells"])[~covered[seed["cells"]]]
            gain = float(tank.areas[fresh].sum())
            if gain < 100:
                continue
            missing = 1.-tank.areas[allowed[r][covered[allowed[r]]]].sum()/areas[r]
            priority = (.6 if r in (0,7) else 1.6) / (1.+.14*checked_by_region[r])
            score = gain*missing*priority*(1.+.13*np.log1p(n))
            scores.append((score,r,key,seed,peers,n))
        if not scores:
            break
        _,region,key,seed,peers,_ = max(scores,key=lambda x:x[0])
        tried.add(key)
        checked_by_region[region] += 1
        attempted += 1
        result = try_fixture(tank, model, seed, peers, covered, outcomes, shot_limit)
        if result:
            angles, entry, route = result
            bundle.add(seed["port"], angles, entry, route, "area_survey")
            region_passes[region] += 1
            print("Pass", len(bundle.passes), seed["port"], GROUP_NAMES[region], len(route), "scan holds",
                  "coverage", round(float(tank.areas[bundle.covered].sum()/1e6),5), "m2",
                  "solves", model.solves, flush=True)
        else:
            print("Trial", attempted, GROUP_NAMES[region], "no verified new pass", dict(outcomes), flush=True)
        bundle.checkpoint(dict(candidate_fixtures=len(trials), attempted=attempted, elapsed_s=time.monotonic()-begin,
                               accepted_by_target={GROUP_NAMES[k]:v for k,v in region_passes.items()},
                               attempted_by_target={GROUP_NAMES[k]:v for k,v in checked_by_region.items()},
                               rejection_counts=dict(outcomes), exact_interior_solves=model.solves,
                               pretension_command_adjustments=model.retensioned))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tank", type=Path)
    p.add_argument("catalogue", type=Path)
    p.add_argument("scan_proposals", type=Path)
    p.add_argument("refined_baseline", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--passes", type=int, default=25)
    p.add_argument("--attempts", type=int, default=90)
    p.add_argument("--seconds", type=float, default=1000.)
    p.add_argument("--shots", type=int, default=11)
    p.add_argument("--demo", action="store_true")
    args = p.parse_args()
    tank = TankGeometry(args.tank)
    with np.load(args.catalogue) as f:
        bank = {k:f[k] for k in f.files}
    with gzip.open(args.scan_proposals, "rt", encoding="utf-8") as f:
        proposals = json.load(f)
    if len(proposals["surfaces"]) != len(GROUP_NAMES) and not args.demo:
        raise RuntimeError("A full mask requires proposals for every surface group")
    from tour_results import Bundle
    bundle = Bundle(tank, args.output, proposals, args)
    model = Transitions(bank)
    demonstrations(tank, model, bank, args.refined_baseline, bundle)
    bundle.checkpoint(dict(demo_completed=True, exact_interior_solves=model.solves))
    if not args.demo:
        survey(tank, model, proposals["stations"], bundle, args.passes, args.attempts, args.seconds, args.shots)
    bundle.finalize()


if __name__ == "__main__":
    main()
