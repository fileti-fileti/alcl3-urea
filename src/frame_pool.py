#!/usr/bin/env python3
"""Frame pool of AIMD runs: join restart segments, QC, per-frame descriptors and
decorrelation, to choose frames for relabelling (dataset generation, ADR-0017 exempt).

Usage (numpy + scipy: call an env's python explicitly, e.g. the `analysis` env):
  frame_pool.py analyse <run_dir>... -o <outdir> [--T 333]
  frame_pool.py select <pool_dir> -o <outdir> [--test <sys>...] [--stride-steps 100]
                [--enrich-max 20]
  frame_pool.py selftest

Run dir: CP2K legacy layout (`src/setup_aimd_runs.py`): equilibration `<sys>_eq-pos-1*.xyz`
+ `<sys>_eq-1.ener`, production `<sys>-pos-1*.xyz` + `<sys>-1.ener`, cubic cell in
`prod.inp`. Steps written twice by restarts: the last written copy is kept (as in rdf.py).
QC: equilibration steps 0..2000 and production 0..10000 every 10 (201 + 1001 frames), same
atom order in every frame, finite coordinates, every printed step present in the .ener.

Descriptors per frame (analysis only; the AIMD energies are sampling-level, never labels):
- T and E_pot from the .ener;
- species census by the bond graph of SI S2.2 / src/extract_species.py: bond if
  d < r_i + r_j (Al 1.0, Cl 1.7, O N C 1.0, H 0.37 A), Cl bonds only to Al, minimum image;
- ureas (one per C) by H count on their O and N atoms: 3 H (ureate), 5 H (uronium);
- Al coordination numbers (bonded neighbours).
Decorrelation per run (production): autocorrelation of E_pot (every step, 0.5 fs) and RMS
displacement of H and of heavy atoms vs lag (minimum image; frames every 5 fs).

Output: <outdir>/<sys>.T<T>.frames.csv (one row per frame), <sys>.T<T>.pool.json (QC,
decorrelation, census summary, sha256 of every source file, repo commit).

select (rule in docs/frames-t333-v1.md): production frames at steps multiple of
--stride-steps, plus up to --enrich-max frames per run where the proton-transfer state
(ureas with 3 H, with 5 H) differs from the previous frame. Writes frames_trainval.extxyz,
frames_test.extxyz (positions and cell only: no energies or forces), MANIFEST.csv and
SELECTION.json (commit, parameters, sha256). Refuses uncommitted src/ or changed sources.
"""
import argparse
import collections
import datetime
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

RADII = {"Al": 1.0, "Cl": 1.7, "O": 1.0, "N": 1.0, "C": 1.0, "H": 0.37}
EQ_STEPS = list(range(0, 2001, 10))
PROD_STEPS = list(range(0, 10001, 10))
DT_FS = 0.5
FRAME_FS = 5.0
LAGS_FRAMES = [1, 2, 4, 10, 20, 40, 100, 200]          # 5 fs .. 1 ps
ACF_MAX_STEPS = 2000                                    # 1 ps
STEP_RE = re.compile(r"\bi\s*=\s*(\d+)")
VERSION = 1


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def repo_state():
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        head = subprocess.check_output(["git", "-C", here, "rev-parse", "HEAD"],
                                       universal_newlines=True).strip()
        dirty = subprocess.check_output(["git", "-C", here, "status", "--porcelain", "--",
                                         "."], universal_newlines=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown", True
    return head, bool(dirty)


def read_xyz(paths, origin=None):
    """Frames in file order; last copy of a repeated step wins. -> (elements, {step: xyz}).
    origin: optional dict, filled with {step: path of the copy kept}."""
    frames, elements = {}, None
    for path in paths:
        with open(path) as f:
            while True:
                head = f.readline()
                if not head.strip():
                    break
                n = int(head)
                m = STEP_RE.search(f.readline())
                if not m:
                    sys.exit("{}: no 'i = <step>' in a comment line".format(path))
                rows = [f.readline().split() for _ in range(n)]
                el = [r[0] for r in rows]
                if elements is None:
                    elements = el
                elif el != elements:
                    sys.exit("{}: atom order differs from the first frame".format(path))
                frames[int(m.group(1))] = np.array([r[1:4] for r in rows], dtype=float)
                if origin is not None:
                    origin[int(m.group(1))] = path
    return np.array(elements), frames


def read_ener(path):
    """{step: (T_K, E_pot_Ha, cons_Ha)}; last row of a repeated step wins."""
    out = {}
    with open(path) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            c = line.split()
            out[int(c[0])] = (float(c[3]), float(c[4]), float(c[5]))
    return out


def run_files(run_dir):
    sysname = os.path.basename(os.path.normpath(run_dir))

    def traj(prefix):
        parts = sorted(glob.glob(os.path.join(run_dir, prefix + "-pos-1.part*.xyz")))
        last = os.path.join(run_dir, prefix + "-pos-1.xyz")
        if not os.path.isfile(last):
            sys.exit("{}: missing".format(last))
        return parts + [last]

    with open(os.path.join(run_dir, "prod.inp")) as f:
        m = re.search(r"&CELL.*?ABC\s*(?:\[angstrom\])?\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)",
                      f.read(), re.S | re.I)
    abc = [float(x) for x in m.groups()]
    if max(abc) - min(abc) > 1e-6:
        sys.exit("{}: cell is not cubic: {}".format(run_dir, abc))
    return sysname, abc[0], {
        "eq": (traj(sysname + "_eq"), os.path.join(run_dir, sysname + "_eq-1.ener"), EQ_STEPS),
        "prod": (traj(sysname), os.path.join(run_dir, sysname + "-1.ener"), PROD_STEPS),
    }


def bonds(elements, xyz, L):
    """Bonded pairs (i, j), i < j, by the SI S2.2 criterion, minimum image."""
    w = np.mod(xyz, L)
    w[w >= L] = 0.0
    pairs = cKDTree(w, boxsize=L).query_pairs(2 * RADII["Cl"], output_type="ndarray")
    i, j = pairs[:, 0], pairs[:, 1]
    d = xyz[i] - xyz[j]
    d -= L * np.round(d / L)
    r = np.sqrt((d * d).sum(axis=1))
    rad = np.array([RADII[e] for e in elements])
    ok = r < rad[i] + rad[j]
    cl_i, cl_j = elements[i] == "Cl", elements[j] == "Cl"
    ok &= (~cl_i & ~cl_j) | (cl_i & (elements[j] == "Al")) | (cl_j & (elements[i] == "Al"))
    return i[ok], j[ok]


def name_of(counts, per_al_o):
    """Species name as src/extract_species.py label() (ligand = urea, one C each)."""
    n_al, n_cl, n_u = counts.get("Al", 0), counts.get("Cl", 0), counts.get("C", 0)
    charge = 3 * n_al - n_cl
    odd = not (counts.get("O", 0) == n_u and counts.get("N", 0) == 2 * n_u
               and counts.get("H", 0) == 4 * n_u)
    if n_al == 0 and n_cl == 0:
        name = "urea" if n_u == 1 else "U{}".format(n_u)
    else:
        name = "Al" + (str(n_al) if n_al > 1 else "") + "Cl" + (str(n_cl) if n_cl > 1 else "")
        if n_u:
            name += "U" + (str(n_u) if n_u > 1 else "")
    if charge:
        name += {1: "_p", -1: "_m", 2: "_2p", -2: "_2m"}.get(charge, "_q{}".format(charge))
    if n_al >= 2 and n_u >= 2:
        name += "_iso" + "-".join(str(x) for x in sorted(per_al_o, reverse=True))
    if odd:
        name += "_ODD"
    return name


def describe(elements, xyz, L):
    """-> (census Counter, n_urea_3H, n_urea_5H, Al CN Counter)."""
    n = len(elements)
    i, j = bonds(elements, xyz, L)
    adj = [[] for _ in range(n)]
    for a, b in zip(i, j):
        adj[a].append(b)
        adj[b].append(a)
    g = coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n))
    ncomp, lab = connected_components(g, directed=False)
    census = collections.Counter()
    for c in range(ncomp):
        idx = np.where(lab == c)[0]
        counts = collections.Counter(elements[idx].tolist())
        per_al_o = [sum(1 for b in adj[a] if elements[b] == "O")
                    for a in idx if elements[a] == "Al"]
        census[name_of(counts, per_al_o)] += 1
    n3 = n5 = 0
    for c in np.where(elements == "C")[0]:
        heavy = [b for b in adj[c] if elements[b] in ("O", "N")]
        nh = sum(1 for a in heavy for b in adj[a] if elements[b] == "H")
        n3 += nh == 3
        n5 += nh == 5
    al_cn = collections.Counter(len(adj[a]) for a in np.where(elements == "Al")[0])
    return census, n3, n5, al_cn


def acf_time(x, max_lag):
    """Normalised autocorrelation up to max_lag and its integral up to the first zero."""
    x = np.asarray(x) - np.mean(x)
    n = len(x)
    f = np.fft.rfft(x, 2 * n)
    acf = np.fft.irfft(f * np.conj(f))[:max_lag + 1]
    acf /= acf[0]
    acf = acf * n / (n - np.arange(max_lag + 1))      # unbiased
    zero = np.where(acf <= 0)[0]
    stop = int(zero[0]) if len(zero) else max_lag
    return acf, float(acf[:stop].sum() - 0.5), stop


def rms_disp(coords, mask, L, lags):
    out = {}
    for lag in lags:
        d = coords[lag:, mask] - coords[:-lag, mask]
        d -= L * np.round(d / L)
        out[lag] = float(np.sqrt((d * d).sum(axis=2).mean()))
    return out


def analyse(run_dir, outdir, T):
    sysname, L, phases = run_files(run_dir)
    name = "{}.T{}".format(sysname, T)
    meta = {"name": name, "run_dir": os.path.abspath(run_dir), "box_A": L, "sources": [],
            "phases": {}}
    rows, census_tot = [], {}
    elements = None
    for phase in ("eq", "prod"):
        paths, ener_path, want = phases[phase]
        el, frames = read_xyz(paths)
        if elements is None:
            elements = el
        elif not np.array_equal(el, elements):
            sys.exit("{}: atom order differs between eq and prod".format(name))
        steps = sorted(frames)
        if steps != want:
            sys.exit("{} {}: steps {}..{} ({} unique), expected {}..{} every 10".format(
                name, phase, steps[0], steps[-1], len(steps), want[0], want[-1]))
        coords = np.array([frames[s] for s in steps])
        if not np.isfinite(coords).all():
            sys.exit("{} {}: non-finite coordinates".format(name, phase))
        ener = read_ener(ener_path)
        missing = [s for s in steps if s in ener] != steps
        all_steps = sorted(ener)
        if missing or all_steps != list(range(want[0], want[-1] + 1)):
            sys.exit("{} {}: .ener steps {}..{} ({} unique) do not cover every step".format(
                name, phase, all_steps[0], all_steps[-1], len(all_steps)))
        temps = np.array([ener[s][0] for s in all_steps])
        epot = np.array([ener[s][1] for s in all_steps])
        cons = np.array([ener[s][2] for s in all_steps])
        ctot = collections.Counter()
        n_changes, prev = 0, None
        for k, s in enumerate(steps):
            census, n3, n5, al_cn = describe(elements, coords[k], L)
            ctot.update(census)
            key = tuple(sorted(census.items()))
            n_changes += prev is not None and key != prev
            prev = key
            rows.append([phase, s, s * DT_FS, ener[s][0], ener[s][1], n3, n5,
                         sum(v for nm, v in census.items() if nm.endswith("_ODD")),
                         ";".join("{}:{}".format(*kv) for kv in sorted(census.items())),
                         ";".join("CN{}:{}".format(*kv) for kv in sorted(al_cn.items()))])
        census_tot[phase] = {k: v / len(steps) for k, v in sorted(ctot.items())}
        info = {"frames": len(steps), "steps": [steps[0], steps[-1]],
                "T_mean_K": float(temps.mean()), "T_sd_K": float(temps.std(ddof=1)),
                "cons_change_Ha": float(cons[-1] - cons[0]),
                "census_changes_between_frames": int(n_changes),
                "census_mean_per_frame": census_tot[phase]}
        if phase == "prod":
            acf, tau, stop = acf_time(epot, ACF_MAX_STEPS)
            info["epot_acf_tau_int_fs"] = tau * DT_FS
            info["epot_acf_first_zero_fs"] = stop * DT_FS
            info["epot_acf_at_fs"] = {str(int(l * DT_FS)): float(acf[l])
                                      for l in (10, 20, 50, 100, 200, 400, 1000, 2000)}
            heavy = elements != "H"
            info["rms_disp_A"] = {
                "H": {str(int(l * FRAME_FS)): v for l, v in
                      rms_disp(coords, ~heavy, L, LAGS_FRAMES).items()},
                "heavy": {str(int(l * FRAME_FS)): v for l, v in
                          rms_disp(coords, heavy, L, LAGS_FRAMES).items()}}
            first = [ener[s][0] for s in range(0, 201)]
            info["T_mean_first_100fs_K"] = float(np.mean(first))
        meta["phases"][phase] = info
        meta["sources"] += [{"path": os.path.abspath(p), "sha256": sha256(p)}
                            for p in paths + [ener_path]]
    meta["atoms"] = {str(e): int((elements == e).sum()) for e in sorted(set(elements))}
    commit, dirty = repo_state()
    meta.update({"repo_commit": commit, "src_dirty": dirty, "pool_version": VERSION,
                 "script_sha256": sha256(os.path.abspath(__file__)),
                 "numpy": np.__version__, "python": sys.version.split()[0],
                 "created": datetime.datetime.now().isoformat(timespec="seconds")})
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, name + ".frames.csv"), "w") as f:
        f.write("phase,step,time_fs,T_K,epot_sampling_Ha,n_urea_3H,n_urea_5H,n_odd,"
                "census,al_cn\n")
        for r in rows:
            f.write("{},{},{:.1f},{:.3f},{:.9f},{},{},{},{},{}\n".format(*r))
    with open(os.path.join(outdir, name + ".pool.json"), "w") as f:
        json.dump(meta, f, indent=1, sort_keys=True)
        f.write("\n")
    p = meta["phases"]["prod"]
    print("{}: eq {} + prod {} frames; prod <T> {:.1f} K; tau_int(E_pot) {:.1f} fs; "
          "census changes {}/{}".format(name, meta["phases"]["eq"]["frames"], p["frames"],
                                        p["T_mean_K"], p["epot_acf_tau_int_fs"],
                                        p["census_changes_between_frames"], p["frames"] - 1))


def pick_frames(steps, states, stride, enrich_max):
    """Base: steps that are multiples of `stride`. Enrichment: steps whose state differs from
    the previous frame's and are not base, up to enrich_max evenly spread in time order.
    -> (base, extra), sorted lists of steps."""
    base = [s for s in steps if s % stride == 0]
    in_base = set(base)
    cand = [steps[k] for k in range(1, len(steps))
            if states[k] != states[k - 1] and steps[k] not in in_base]
    if len(cand) > enrich_max:
        idx = sorted(set(int(i) for i in np.round(np.linspace(0, len(cand) - 1, enrich_max))))
        if len(idx) != enrich_max:
            sys.exit("enrichment: {} distinct picks instead of {}".format(len(idx), enrich_max))
        cand = [cand[i] for i in idx]
    return base, cand


def select(pool_dir, outdir, test_runs, stride, enrich_max):
    """Frames by the rule of docs/frames-t333-v1.md -> extxyz per split + MANIFEST.csv."""
    commit, dirty = repo_state()
    if dirty:
        sys.exit("src/ has uncommitted changes: commit before selecting (record the commit)")
    pools = sorted(glob.glob(os.path.join(pool_dir, "*.pool.json")))
    if not pools:
        sys.exit("{}: no *.pool.json".format(pool_dir))
    os.makedirs(outdir, exist_ok=True)
    out_files = {sp: os.path.join(outdir, "frames_{}.extxyz".format(sp))
                 for sp in ("trainval", "test")}
    handles = {sp: open(p, "w") for sp, p in out_files.items()}
    n_in = {"trainval": 0, "test": 0}
    manifest, per_run = [], {}
    for pj in pools:
        with open(pj) as f:
            meta = json.load(f)
        if meta.get("src_dirty", True):
            sys.exit("{}: analysed with uncommitted src/; re-run analyse".format(pj))
        for s in meta["sources"]:
            if sha256(s["path"]) != s["sha256"]:
                sys.exit("{}: changed since the analysis".format(s["path"]))
        src_sha = {s["path"]: s["sha256"] for s in meta["sources"]}
        name = meta["name"]
        sysname, ttag = name.split(".")
        with open(os.path.join(pool_dir, name + ".frames.csv")) as f:
            head = f.readline().strip().split(",")
            rows = [dict(zip(head, line.rstrip("\n").split(","))) for line in f]
        rows = [r for r in rows if r["phase"] == "prod"]
        steps = [int(r["step"]) for r in rows]
        states = [(int(r["n_urea_3H"]), int(r["n_urea_5H"])) for r in rows]
        by_step = {int(r["step"]): r for r in rows}
        base, extra = pick_frames(steps, states, stride, enrich_max)
        sysname2, L, phases = run_files(meta["run_dir"])
        if sysname2 != sysname or L != meta["box_A"]:
            sys.exit("{}: run dir does not match the pool".format(name))
        origin = {}
        elements, frames = read_xyz(phases["prod"][0], origin)
        split = "test" if sysname in test_runs else "trainval"
        fh = handles[split]
        in_base = set(base)
        for s in sorted(base + extra):
            fid = "{}.s{:06d}".format(name, s)
            reason = "stride" if s in in_base else "proton_transfer"
            r = by_step[s]
            fh.write("{}\n".format(len(elements)))
            fh.write('Lattice="{0!r} 0.0 0.0 0.0 {0!r} 0.0 0.0 0.0 {0!r}" '
                     'Properties=species:S:1:pos:R:3 pbc="T T T" frame_id={1} system={2} '
                     'T_target_K={3} step={4} time_fs={5} reason={6}\n'.format(
                         L, fid, sysname, ttag[1:], s, s * DT_FS, reason))
            for e, p in zip(elements, frames[s]):
                fh.write("{:2s} {:16.10f} {:16.10f} {:16.10f}\n".format(e, *p))
            src = origin[s]
            manifest.append([fid, os.path.basename(out_files[split]), n_in[split], sysname,
                             sysname[1] + "." + sysname[2], sysname.split("_", 1)[1],
                             ttag[1:], "prod", s, s * DT_FS, r["T_K"], len(elements),
                             repr(L), r["n_urea_3H"], r["n_urea_5H"], reason, split,
                             "/".join(src.split(os.sep)[-3:]), src_sha[src]])
            n_in[split] += 1
        per_run[name] = {"split": split, "base": len(base), "proton_transfer": len(extra),
                         "total": len(base) + len(extra), "atoms": meta["atoms"], "box_A": L,
                         "pool_json_sha256": sha256(pj)}
        print("{}: {} base + {} proton-transfer = {} frames -> {}".format(
            name, len(base), len(extra), len(base) + len(extra), split))
    for fh in handles.values():
        fh.close()
    man = os.path.join(outdir, "MANIFEST.csv")
    with open(man, "w") as f:
        f.write("frame_id,file,index_in_file,system,ratio,seed,T_target_K,phase,step,time_fs,"
                "T_inst_K,n_atoms,L_A,n_urea_3H,n_urea_5H,reason,split,source_file,"
                "source_sha256\n")
        for m in manifest:
            f.write(",".join(str(x) for x in m) + "\n")
    sel = {"rule": "docs/frames-t333-v1.md", "stride_steps": stride, "stride_fs": stride * DT_FS,
           "enrich_max_per_run": enrich_max, "test_runs": sorted(test_runs),
           "frames": n_in, "runs": per_run, "repo_commit": commit,
           "script_sha256": sha256(os.path.abspath(__file__)),
           "outputs_sha256": {os.path.basename(p): sha256(p)
                              for p in list(out_files.values()) + [man]},
           "numpy": np.__version__, "python": sys.version.split()[0],
           "created": datetime.datetime.now().isoformat(timespec="seconds")}
    with open(os.path.join(outdir, "SELECTION.json"), "w") as f:
        json.dump(sel, f, indent=1, sort_keys=True)
        f.write("\n")
    print("frames: {}; wrote {}".format(n_in, outdir))


def selftest():
    """Known molecules in a box: urea, AlCl4-, AlCl3(urea), uronium; across the boundary."""
    L = 12.0
    urea = [("C", 0, 0, 0), ("O", 0, 1.25, 0), ("N", 1.15, -0.7, 0), ("N", -1.15, -0.7, 0),
            ("H", 2.0, -0.2, 0), ("H", 1.2, -1.7, 0), ("H", -2.0, -0.2, 0),
            ("H", -1.2, -1.7, 0)]
    alcl4 = [("Al", 0, 0, 0), ("Cl", 2.15, 0, 0), ("Cl", -2.15, 0, 0), ("Cl", 0, 2.15, 0),
             ("Cl", 0, -2.15, 0)]
    atoms = []

    def put(mol, shift):
        for e, x, y, z in mol:
            atoms.append((e, np.array([x, y, z]) + shift))

    put(urea, [5.0, 5.0, 5.0])
    put(alcl4, [0.5, 6.0, 0.0])                            # crosses x = 0
    put(urea + [("H", 0, 2.25, 0)], [5.0, 5.0, 9.0])       # uronium (O-protonated)
    adduct = [("Al", 0, 3.15, 0), ("Cl", 2.1, 3.9, 0), ("Cl", -2.1, 3.9, 0),
              ("Cl", 0, 3.9, 2.1)] + urea
    put(adduct, [9.0, 0.5, 2.0])                         # urea crosses y = 0
    elements = np.array([a[0] for a in atoms])
    xyz = np.array([a[1] for a in atoms])
    census, n3, n5, al_cn = describe(elements, xyz, L)
    want = collections.Counter({"urea": 1, "AlCl4_m": 1, "urea_ODD": 1, "AlCl3U": 1})
    ok = census == want and n3 == 0 and n5 == 1 and al_cn == collections.Counter({4: 2})
    acf, tau, _ = acf_time(np.random.default_rng(1).normal(size=20000), 50)
    ok &= abs(tau - 0.5) < 0.1                           # integral of a delta: dt / 2
    print("census {} n3 {} n5 {} al_cn {} tau(white noise) {:.3f}".format(
        dict(census), n3, n5, dict(al_cn), tau))
    steps = list(range(0, 1001, 10))
    states = [(0, 0)] * 101
    for k in (3, 4, 10, 30, 50, 51):                     # steps 30, 40, 100, 300, 500, 510
        states[k] = (1, 1)
    base, extra = pick_frames(steps, states, 100, 20)
    want_extra = [30, 50, 110, 310, 520]                 # changes at 100, 300, 500 are base
    ok &= base == list(range(0, 1001, 100)) and extra == want_extra
    states = [(k % 2, 0) for k in range(101)]            # changes at every step
    base, extra = pick_frames(steps, states, 100, 20)
    ok &= len(extra) == 20 and extra[0] == 10 and extra[-1] == 990 and not set(extra) & set(base)
    print("pick_frames: base {} extra {}".format(len(base), extra[:5]))
    print("selftest", "OK" if ok else "FAILED")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    a = sub.add_parser("analyse")
    a.add_argument("run_dirs", nargs="+")
    a.add_argument("-o", "--outdir", required=True)
    a.add_argument("--T", type=int, default=333)
    s = sub.add_parser("select")
    s.add_argument("pool_dir")
    s.add_argument("-o", "--outdir", required=True)
    s.add_argument("--test", nargs="+", default=[], help="runs held out as test (sys names)")
    s.add_argument("--stride-steps", type=int, default=100)
    s.add_argument("--enrich-max", type=int, default=20)
    sub.add_parser("selftest")
    args = ap.parse_args()
    if args.cmd == "selftest":
        sys.exit(0 if selftest() else 1)
    if args.cmd == "analyse":
        for d in args.run_dirs:
            analyse(d, args.outdir, args.T)
        return
    if args.cmd == "select":
        select(args.pool_dir, args.outdir, set(args.test), args.stride_steps, args.enrich_max)
        return
    ap.print_help()


if __name__ == "__main__":
    main()
