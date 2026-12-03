# Frames of the 333 K AIMD for relabelling (frames-t333-v1)

Dataset generation (ADR-0017: exempt from the reading rule, no claim). Selection rule fixed
2026-12-03 before any frame was picked; owner's answers in "Decisions".

## Question
Davi's proposal (2026-12-03): fine-tune the existing MACE model by labelling frames of the
seven 333 K AIMD runs (`runs/aimd-t333-v1`, jobs 4421-4424, 4532-4534). Those seeds (reag,
neut, fora at r1.0/1.3/1.5) had AIMD only at 400 and 450 K; the legacy 333 K runs cover the
ion/mist seeds only. Pick the frames, ship them to Davi, who labels and trains.

## Pool and QC (`src/frame_pool.py analyse`)
- Seven runs, production steps 0-10000 every 10 (1001 frames, 5 ps each); steps written
  twice by restarts: the last written copy is kept. QC passed in all seven: 201 + 1001
  unique frames, `.ener` covers every step, same atom order, finite coordinates.
- Descriptors (selection only, not results): species census by the bond graph of SI S2.2
  (checked identical to `src/extract_species.py` on 3 frames), ureas with 3 or 5 H on their
  O and N atoms (proton transfer, including an H shared by two ureas), Al CN, T, E_pot.
- Decorrelation (production): RMS displacement of heavy atoms 0.24 A at 50 fs, 0.40 A at
  100 fs (H: 0.45 / 0.65 A); E_pot autocorrelation 0.30-0.44 at 1 ps (slow drift), so no
  two frames of a 5 ps run are independent: the stride sets local diversity only.
- Proton-transfer frames in production: r13_reag every frame, r10_reag 423, r15_reag 274,
  r10_fora 40, neut runs none.
- Output: `runs/frame-pool-t333-v1/<sys>.T333.frames.csv` and `.pool.json`.

## Selection rule (fixed 2026-12-03, owner)
1. Pool: production only (equilibration excluded: it starts from the GEO_OPT structure
   shared with the 400 and 450 K runs of the same seed).
2. Base: steps 0, 100, ..., 10000 (every 50 fs): 101 frames per run, 707 in all.
3. Proton-transfer enrichment: candidates are the production frames whose state
   (number of ureas with 3 H, number with 5 H) differs from the previous frame (5 fs before)
   and that are not base frames; up to 20 per run, evenly spread over the candidates in
   time order (indices round(linspace(0, n - 1, 20))).
4. Split (by trajectory): r10_fora is the test run, every frame of it in the test file;
   the six other runs are train/validation, validation chosen by Davi by trajectory from
   that side.
5. No energies or forces from the AIMD in the files: the AIMD ran at the sampling level
   (350 Ry, REL_CUTOFF 50, EPS_SCF 1e-6); the labels come from Davi's reference
   calculation, the same input and CP2K version for every frame of the training set.

## Decisions
- Owner, 2026-12-03: option B (50 fs stride), with the proton-transfer enrichment, r10_fora
  held out as test; how to label, validate and fine-tune is Davi's ("Davi saberá como
  fazer"). Not chosen: option A (100 fs stride, 437 frames); a larger pool for selection by
  committee disagreement.
- Agent's notes passed to the owner before the decision: labels must use the input and
  CP2K version of the existing dataset; a fine-tune on 333 K frames alone risks forgetting
  400/450 K and the other seeds; `docs/rdf.md` needs a run held out of training for the
  MLMD-vs-AIMD test.
- Label cost estimate on neumann (n12, 112 MPI, reference-like single points of the
  convergence stages A at 1000 Ry and D at EPS_SCF 1e-7, means 1126 and 700 s wall):
  22-35 core-h per frame, 17k-27.5k core-h for 787 frames. Davi's machine: TODO(owner).

## How to run
- Clean tree, interpreter `/home/eudes/miniforge3/envs/analysis/bin/python -I` (numpy, scipy).
- `src/frame_pool.py analyse runs/aimd-t333-v1/<sys>... -o runs/frame-pool-t333-v1`
- `src/frame_pool.py select runs/frame-pool-t333-v1 --test r10_fora -o data/outbox/frames-t333-v1`
  (reads the run dirs named in the `.pool.json` files; writes the extxyz files, manifest,
  README and SELECTION.json)
- `tar -czf data/outbox/frames-t333-v1.tar.gz -C data/outbox frames-t333-v1`, sha256.

## Results
- 2026-12-03, commit `36e27ac` (analyse re-run on the clean tree, then select):
  787 frames, 666 train/validation (r10_neut, r13_neut, r15_neut 101 each; r10_reag,
  r13_reag, r15_reag 101 + 20) and 121 test (r10_fora 101 + 20).
- Bundle `data/outbox/frames-t333-v1.tar.gz` (7.0 MB), sha256
  `57e4ad32e9f96e0df8121a17c681a41f0b09e52d825981a2dcaf0d666d7088c6`: `README.md`,
  `frames_trainval.extxyz`, `frames_test.extxyz`, `MANIFEST.csv`, `SELECTION.json`.
- Checks (ASE read in `deepmd_intel`, separate parser of the source trajectories): 787
  unique frame IDs; frame counts match the manifest; cubic cell and pbc; no energy, force or
  stress fields; positions identical to the kept copy of each step (max difference 0);
  test file holds r10_fora only and no r10_fora frame is in train/validation; the 80
  enrichment frames are all state changes off the stride; sha256 of the 53 source files and
  of the extracted tarball files match `SELECTION.json`.
