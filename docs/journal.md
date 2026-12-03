# Journal

Append-only. Newest entry first, directly below the marker line.
Title: `## YYYY-MM-DD — <machine> — <short title>`.

```
## YYYY-MM-DD — <machine> — <short title>
- Goal: ...
- Done: ... (each item with its commit hash and job ID)
- Results: the conclusion and the few numbers that carry it, linked to the doc
- Decisions: proposals with the owner's ok; ADRs added or changed (ADR-0017)
- Problems: what failed, with job IDs and error lines (root cause)
- Next: concrete steps
```

<!-- NEW ENTRIES BELOW -->

## 2026-12-03 — neumann — 333 K AIMD complete; 787 frames selected for Davi (frames-t333-v1)
- Goal: check 4532-4534; Davi's proposal (2026-12-03): fine-tune the existing MACE model
  with labels of 333 K frames. Select the frames and bundle them for Davi.
- Done:
  - 4532 r10_neut, 4533 r13_reag, 4534 r13_neut COMPLETED 0:0 (end 09:43:52, 09:34:16,
    11:21:06): `DONE`, "PROGRAM ENDED", no error lines, `.ener` up to step 10000 with 10001
    unique production steps. All seven 333 K runs are complete.
  - `src/frame_pool.py` (`36e27ac`): `analyse` (segments joined keeping the last copy, QC,
    census by the SI S2.2 bond graph, ureas with 3/5 H, Al CN, E_pot autocorrelation, RMS
    displacement vs lag), `select`, `selftest` (OK). Census identical to
    `src/extract_species.py` on 3 frames (r10_fora s7770, r13_reag s5000, r15_reag s2500).
  - Criteria in `docs/frames-t333-v1.md`, fixed with the owner before any pick; `analyse`
    re-run and `select` on the clean tree at `36e27ac`; `runs/frame-pool-t333-v1`.
  - Bundle `data/outbox/frames-t333-v1.tar.gz` (sha256 `57e4ad32…`, full hash in
    `docs/frames-t333-v1.md`): `frames_trainval.extxyz` (666), `frames_test.extxyz` (121),
    `MANIFEST.csv`, `SELECTION.json`, `README.md` (handoff note for Davi). Checked with ASE
    and a separate parser of the sources (doc, Results).
  - Registered `results/frames-t333-v1` (SELECTION.json, MANIFEST.csv, README.md);
    `--check` OK.
  - Ledger: `cost_ledger.py add`: 3 rows (4532 413.2, 4533 395.3, 4534 594.7 core-h); 30
    jobs outside the project skipped. 333 K AIMD set (4421-4427, 4532-4534):
    40 989.2 core-h over 10 jobs (`cost_ledger.py sum`; estimate was ~43 020).
- Results:
  - QC, all seven: 201 + 1001 unique frames, `.ener` covers every step. Production <T>:
    r10_reag 337.4, r10_neut 336.7, r10_fora 336.1, r13_reag 339.3, r13_neut 336.2,
    r15_reag 341.0, r15_neut 341.2 K; first 100 fs of production 337.7-354.5 K;
    conserved-quantity change -0.0003 to -0.0011 Ha.
  - Decorrelation: heavy-atom RMS displacement 0.23-0.24 A at 50 fs, 0.38-0.41 A at 100 fs;
    E_pot autocorrelation 0.30-0.44 at 1 ps.
  - Production frames with a urea of 3 or 5 H: r13_reag 1001, r10_reag 423, r15_reag 274,
    r10_fora 40, neut runs 0.
  - Selection: 787 frames = 7 x 101 (every 50 fs) + 4 x 20 proton-transfer frames; test =
    r10_fora (121).
- Decisions (owner, 2026-12-03): option B (50 fs stride, not 100 fs), with the
  proton-transfer enrichment, r10_fora held out as test; labelling, validation and the
  fine-tune recipe are Davi's ("Davi saberá como fazer"); register the selection
  (SELECTION.json, MANIFEST.csv, README.md). Notes given before the decision (doc,
  Decisions): labels with the input and CP2K version of the existing set; replay old data
  against forgetting; a run held out for the `docs/rdf.md` test.
- Problems:
  - The E_pot autocorrelation never reached zero within 1 ps, so the `tau_int` printed by
    `analyse` (553-687 fs) is truncated at 1 ps (a lower bound); not used for the selection.
  - The bundle for the SDumont project (journal 2026-11-28 deliverables) is still to build.
- Next: owner carries `frames-t333-v1.tar.gz` (+ `.sha256`) to Davi; ask Davi for his
  label input and CP2K version; build the 333 K bundle for the SDumont project.

## 2026-12-03 — neumann — 333 K AIMD: NODE_FAIL of 4425-4427, resumed as 4532-4534
- Goal: finish the last three 333 K runs (`runs/aimd-t333-v1`).
- Done:
  - 4425 r10_neut, 4426 r13_reag, 4427 r13_neut ended NODE_FAIL (2026-12-02 12:03:36,
    n12). Last restart files: production steps 9000, 9000, 8450 (`.ener` reached 9012,
    9027, 8489); trajectories intact (line counts multiple of N + 2), `.restart` files
    complete. `r13_neut-RESTART.wfn` was 0 bytes (written at 11:57:14 as the node died;
    the wfn has no backup copy); r10_neut and r13_reag wfn full size.
  - Owner's ok: `r13_neut-RESTART.wfn` renamed to `r13_neut-RESTART.wfn.empty-20261202`
    (nothing deleted); `sbatch submit.sh` in the three dirs, clean tree at `31ad8a5`
    (inputs unchanged since `c379c52`): jobs 4532 r10_neut, 4533 r13_reag, 4534 r13_neut,
    running on n12 at 06:02. The legacy script resumed production from the `.restart`
    files and kept the previous trajectories as `.part` files.
  - Ledger: `cost_ledger.py add`: 3 rows (4425 5120.2, 4426 4840.0, 4427 4558.1 core-h,
    NODE_FAIL); 31 jobs outside the project skipped.
- Results: r13_neut restart check: CP2K printed "does not exist ... continues using ATOMIC
  GUESS"; step 8451 converged in 2 outer SCF iterations (56 steps, 139 s), step 8452 in 7
  steps (12.9 s). The repeated steps match the pre-crash ones: step 8451 T 341.806612 ->
  341.806727 K, E_pot -3163.518932395 -> -3163.518932566 Ha, conserved -3162.625573072 ->
  -3162.625573027 Ha (differences at the EPS_SCF 1e-6 level).
- Decisions (owner, 2026-12-03): resume the three runs from their restart files; atomic
  guess for r13_neut instead of an old wavefunction.
- Problems:
  - Root cause of the NODE_FAIL: the headnode's previous boot ended abruptly at
    2026-12-02 11:56:30 (journal ends in routine dhcpd lines, no shutdown sequence; last
    clean shutdown 2026-07-13); n09 and n12 rebooted at 12:02, the netbooted nodes froze.
    Same pattern on 2026-10-27. Power issue, owner's admin matter.
  - `commit_at_start.txt` again `unknown` for 4532-4534 (known, Later task).
  - Owner (as admin) reset n01, n02, n04-n06, n08, n10, n11 with xCAT `rpower` at 06:10;
    all back in Slurm by 06:15. n03 (BMC timeout) and n07 (not in Slurm) untouched.
- Next: when 4532-4534 end (estimate ~10-11:30 on 2026-12-03): join + QC, census and
  ureas with 3 or 5 H on all seven runs; manifest, tarball + sha256, handoff note.

## 2026-12-02 — neumann — Progress check of 4425-4427
- Goal: check the last three 333 K runs.
- Done: read-only check at 07:25. No code change (HEAD `dd4d25a`).
  Ledger: `cost_ledger.py add`: 0 rows; 25 jobs outside the project skipped.
- Results: 4425 r10_neut production step 7827 (13.8 s/step, ~8.3 h left), 4426 r13_reag
  7726 (12.5 s/step, ~7.9 h), 4427 r13_neut 7241 (12.7 s/step, ~9.8 h); no error lines;
  production <T> so far 338.4, 339.4, 336.5 K. Expected end 2026-12-02 ~15:30-17:30.
- Decisions (owner, 2026-12-02): wait for all seven runs to end before writing and running
  the join + QC script.
- Problems: none.
- Next: when 4425-4427 end: join + QC, census, ureas with 3 or 5 H on all seven; manifest,
  tarball + sha256, handoff note.

## 2026-12-01 — neumann — 333 K AIMD: 4 of 7 runs complete, 3 running
- Goal: check the 333 K runs (`runs/aimd-t333-v1`) and when they end.
- Done: read-only check at 09:55. No code change (HEAD `6942334`).
  Ledger: `cost_ledger.py add`: 4 rows (4421-4424); 31 jobs outside the project skipped.
- Results:
  - Complete (COMPLETED 0:0, `DONE`, no error lines): 4424 r10_fora (end 2026-11-30
    14:20, 5837.4 core-h), 4423 r10_reag (16:50, 6117.6), 4422 r15_neut (19:21, 6399.6),
    4421 r15_reag (22:09, 6713.2); 25 067.8 core-h together. Each has 2001 + 10001 unique
    steps in the `.ener` files and 201 + 1001 unique frames in the trajectory parts.
  - Production <T> (unique steps): r10_fora 336.1 K, r10_reag 337.4 K, r15_neut 341.2 K,
    r15_reag 341.0 K; conserved-quantity change -0.0008, -0.0011, -0.0007, -0.0004 Ha.
  - Running: 4425 r10_neut (production step 2316, 14.2 s/step), 4426 r13_reag (2002,
    13.8 s/step), 4427 r13_neut (1584, 13.1 s/step); rough end of all three 2026-12-02
    ~17-18 h (remaining steps x speed of the last 200 steps, plus ~1 h of segment restarts).
- Decisions: none.
- Problems: production <T> sits above the target in every run checked, legacy included:
  333 K legacy r10_ion 334.9, r10_mist 335.7, r13_ionA 335.8, r13_mist 335.4 K; 400 K legacy
  r15_* 407.8-409.8 K, r10_reag 405.7 K. The new r15 runs at 341 K match the legacy r15
  offset (+2-2.5 %): same protocol, cause not verified. Goes into the handoff note.
- Next: join + QC script on the 4 complete runs (keep the last copy of steps repeated at
  segment restarts), census and ureas with 3 or 5 H; the 3 running runs when they end;
  then manifest, tarball + sha256 and handoff note.

## 2026-11-28 — neumann — Progress check of the 333 K AIMD (jobs 4421-4427)
- Goal: check the 333 K runs (`runs/aimd-t333-v1`) against the legacy T333 runs.
- Done: read-only check at 11:17 h elapsed (21:31). No code change (HEAD `e922bfb`).
  Ledger: `cost_ledger.py add`: 0 rows; 22 jobs outside the project skipped.
- Results (from the `.ener` files):
  - 4423 r10_reag and 4424 r10_fora: equilibration complete (2000 steps; <T> 328.9 and
    329.5 K; conserved-quantity change 0.0024 and 0.0026 Ha); production at steps 93 and
    166, 15.5 and 15.2 s/step.
  - 4421 r15_reag and 4422 r15_neut: equilibration at steps 1983 and 1756 (<T> 329.9 and
    327.7 K; 21.7 and 19.7 s/step).
  - Same pattern as the legacy T333 r10_ion / r10_mist on n12: equilibration <T> 328.1 /
    328.6 K, conserved-quantity change 0.0020 / 0.0025 Ha; production <T> over the first
    94 steps 353.9 / 346.6 K (new: 357.3 / 343.4 K), whole production 335.0 / 335.9 K.
  - No error lines; the 6 h segment restart worked in all four (16:13).
  - 4425, 4426, 4427 pending (n12 full, 448/448).
- Decisions: none.
- Problems: none. Each segment restart rewrites the steps after the last restart: r10_reag
  equilibration trajectory is steps 0-1120 in `*_eq-pos-1.part20261128161354.xyz` and
  1110-2000 in `*_eq-pos-1.xyz`; its `.ener` has 2030 rows for 2001 steps. The legacy runs
  show the same (r10_ion production: 10164 rows for 10001 steps).
- Next: the join keeps the last copy of each repeated step (the continuation), then checks
  201 + 1001 frames; write and test it on the complete r10_reag / r10_fora equilibrations
  while the jobs run. Rough end of r10_reag / r10_fora production: ~2026-11-30 afternoon
  (~42-43 h at 15 s/step); r15 production speed not measured yet.

## 2026-11-28 — neumann — 333 K AIMD for 7 seeds submitted (request of the SDumont project)
- Goal: request of the SDumont project `alcl3-urea-mlmd` (2026-11-28): AIMD at 333 K for
  the 7 seeds that lack it (r10_reag, r10_neut, r10_fora, r13_reag, r13_neut, r15_reag,
  r15_neut), protocol identical to the legacy T333 runs. Deliverables after the runs, per
  seed: init.xyz, equil.inp, prod.inp, eq_pos.xyz (201 frames), prod_pos.xyz (1001 frames),
  eq.ener, prod.ener, prod_final.restart; QC, census, manifest rows, tarball + sha256,
  handoff note with the commit.
- Done:
  - `src/setup_aimd_runs.py` (`c379c52`, stdlib only). Inputs come from the template
    T333/r10_ion with only header comment, PROJECT and ABC changed; check: they differ from
    T400/<seed> only in the comment and TEMPERATURE lines. init.xyz = T400/<seed>/init.xyz,
    checked byte-identical to the last GEO_OPT frame and to every other T*/<seed>/init.xyz.
    Wavefunction guess from `01_geo`; legacy `submit.sh` with job name, ID and GEO path
    changed; `SETUP.json` (commit, sources, sha256 of every file written).
  - `runs/aimd-t333-v1/<seed>/` for the 7 seeds (r1.0: 432 atoms, L 19.581168 A; r1.3: 396,
    19.487537 A; r1.5: 448, 20.550878 A).
  - Submitted (owner's ok) from the run dirs, clean tree at `c379c52`, n12 layout of the
    legacy T333 runs: jobs 4421 r15_reag, 4422 r15_neut, 4423 r10_reag, 4424 r10_fora
    (running on n12); 4425 r10_neut, 4426 r13_reag, 4427 r13_neut (pending; n12 full).
  - Ledger: `cost_ledger.py add`: 0 rows; 22 jobs outside the project skipped.
- Results: none yet. At 1:39 h elapsed the 4 running jobs were at equilibration steps
  194-316, with no error lines in their outputs.
- Decisions (owner's ok, 2026-11-28):
  - r13_reag starts from its init.xyz as is: the same start as its 400 and 450 K runs; it
    already holds one ureate/uronium pair (one urea with 3 H, one with 5 H), formed at
    GEO_OPT step 201.
  - Setup by a script (above).
  - Cost estimate from the ledger (same seeds at T400 on n12): 4960-7147 core-h and
    44-64 h wall per run, ~43 020 core-h in all.
  - All 7 stay on n12 ("deixa como está"). Moving r13_reag/r13_neut to n09/n10 (legacy
    64 MPI x 2 threads layout) was estimated to end the set ~15 h earlier (~98 vs ~113 h)
    for ~+7 000 core-h (legacy r13 runs there took 67-74 h).
- Problems: `commit_at_start.txt` (a line the setup script adds to submit.sh) wrote
  `commit unknown` in the 4 jobs that started: `git -C <repo> rev-parse HEAD` failed on
  n12 (stderr discarded; cause not verified). The commit is in each `SETUP.json`
  (`c379c52`) and the tree was clean at submission.
- Next: watch 4421-4427. When they end: join segments; QC (contiguous steps every 10,
  constant atom count, finite coordinates, 201 + 1001 frames, mean T, drift of the
  conserved quantity); census with `extract_species.py` on the production frames plus
  ureas with 3 or 5 H; manifest rows, tarball + sha256, handoff note.

## 2026-11-28 — neumann — Third r1.0 start box (neutro) for the SDumont pilot
- Goal: answer the request of the SDumont project `alcl3-urea-mlmd` (2026-11-28): an
  r1.0 `neutro` box ([AlCl3(urea)] x 126) with the v2 recipe, shipped as PDB.
- Done:
  - `data/boxes/mlmd-v2/r1.0/neutro`: `repack_radii.py` on the v1 input with
    `radii_r1.0.json` (Packmol seed of v1), Packmol 21.2.1 (26.7 s, max violation of target
    distance 0); `build_mlmd_boxes.py check/export --ratios r1.0`.
  - Bundle `data/outbox/mlmd-boxes-r1.0-neutro-v2.tar.gz` (sha256 `6a919bab…`, full hash in
    `docs/mlmd-boxes.md`): `r1.0_neutro.pdb`, `MANIFEST.csv` (v2 columns),
    `contacts_check.txt`. Delivery note and transfer commands (neumann -> Mac -> SDumont)
    given in chat. No code change (HEAD `38e4eb4`).
  - Ledger: `cost_ledger.py add`: 0 rows; 21 jobs outside the project skipped.
- Results: neutro v1 -> v2 contacts below the AIMD r1.0 minimum 343 -> 0, smallest Cl...Cl
  2.193 -> 3.105 A; `extract_species.py` on the shipped PDB: 126 AlCl3U and nothing else,
  Al CN 4 for all; rigid molecules (RMSD <= 0.0006 A); shipped reagentes/ionico files
  unchanged (sha256 before/after). `docs/mlmd-boxes.md`.
- Decisions (owner's ok, 2026-11-28): adduct geometry from the v1 species PDB
  (`AlCl3U.pdb`, from the DTU SI `Starting_Configuration_Model_P3.xyz`, same source family
  as reagentes and ionico), not from the r10_neut GEO_OPT; bundle name
  `mlmd-boxes-r1.0-neutro-v2` (recipe version, seed name).
- Problems: none. The `alcl3-urea-mlmd` path on SDumont is inferred from ADR-0012
  (`/prj/acmes/eudes.fileti3/<repo>`), not verified.
- Next: owner carries the bundle to SDumont `data/inbox/` and checks the sha256 there;
  which steps stay here (frame selection, labels, training).

## 2026-11-24 — neumann — Clash-free r1.0 MLMD start boxes (v2); MLMD moves to SDumont
- Goal: MLMD start boxes without bad contacts; decide how many MLMD runs are needed.
- Done:
  - start-session: GitHub origin reachable (repo renamed by the owner; pushed 06:32,
    `origin/main` = `885174e`).
  - v1 diagnosis on job 4401 (`sp.out`, `init.xyz`; scratch script): the 134 atoms with
    |F| > 5 eV/A are all Cl, nearest atom of another molecule at 2.19-2.40 A (Cl 82, H 32,
    C 7, N 7, O 6); 707 heavy atoms have a heavy intermolecular neighbour < 3.0 A. Cause:
    `build_seeds.py` gives Al radius 1.8 A and every other atom 1.0 A (tolerance 2.0).
  - `932e404` `src/contacts.py` (AIMD contact reference, radii by linear program, box check);
    `cba72d4` `src/repack_radii.py`; `555c757` `--margin`; `acbf11b` `src/export_box_pdb.py`;
    `169885d` `docs/mlmd-boxes.md`.
  - Contact references: r1.0 (7 runs, 7007 frames, 16.6 min), r1.3 (7 runs), r1.5 (5 runs,
    400 K only); radii with margin 0.01 A for all three.
  - r1.0 `reagentes` and `ionico` rebuilt in `data/boxes/mlmd-v2` (Packmol 21.2.1, conda
    env `packmol`); shipped as `data/outbox/mlmd-boxes-r1.0-v2.tar.gz` (sha256 `b38c48db…`,
    full hash in `docs/mlmd-boxes.md`). Context text for the SDumont session given in chat.
  - Ledger: `cost_ledger.py add`: 0 rows; 6 jobs outside the project skipped.
- Results: v1 -> v2 contacts below the AIMD minimum 387 -> 0 (reagentes), 280 -> 0 (ionico);
  smallest Cl...Cl 2.188 -> 3.106 A and 2.198 -> 2.825 A; census unchanged; molecules rigid
  (RMSD <= 0.0006 A). `docs/mlmd-boxes.md`.
- Decisions (owner's ok, 2026-11-24):
  - No DFT GEO_OPT of the boxes; rebuild with one Packmol radius per element (P1); no DFT
    check of v2.
  - MLMD pilot (P2): r1.0 `reagentes` vs `ionico` at 400 K; in MLMD the seeds are opposite
    starts for the convergence check, not hypotheses; the pilot's time to equal speciation
    sizes the production matrix.
  - Initial test r1.0 only; r1.3/r1.5 boxes not built (references and radii ready).
  - MACE and MLMD run in another project on SDumont; this project builds the boxes and ships
    them as PDB (the machines do not connect; the owner carries them).
  - Agent's build choice: radius margin 0.01 A after the first ionico build failed by
    <= 0.0008 A; the acceptance rule was kept.
- Problems:
  - First v2 ionico build (margin 0): 11 contacts up to 0.0008 A below the AIMD minimum
    (Packmol: max violation of target distance 0.009 A).
  - `contacts.py ref` for r1.0 ran with numpy's default threads (~4.5 headnode cores); later
    runs with `OMP_NUM_THREADS=1`.
  - A Monitor waited on `pgrep -f`, which matched its own command line; stopped by hand.
  - For pairs that can bond (Al-Cl, Al-O, Al-N, N-H, O-H) the AIMD minimum sits at the
    bond-graph cutoff, so those limits are loose (the census covers accidental bonds).
  - Packmol >= 20.15 (pbc) is only in conda env `packmol`, not in `configs/machines/neumann.yaml`;
    module `packmol/20.14.3` is too old.
  - The owner declined two files (bundle README, SDumont context file); context given in chat.
- Next: owner carries the bundle to SDumont; settle which steps stay here (labels, training);
  reference-level decision.

## 2026-11-24 — neumann — Check of the 08_mlmd_boxes copy; two sessions at once
- Goal: start-session; bring the 2026-11-21 work into the project (owner's request).
- Done:
  - The request had already been carried out by another session running at the same time
    (`23fa66e`, `bf437c6`, 06:18-06:22); nothing redone.
  - Independent check: 419 of the 420 files of `08_mlmd_boxes` are identical (sha256) in
    `data/boxes/mlmd-v1` + `runs/sp-boxes-v1`; the one left out is
    `r1.0/neutro/sp/sp_r10_neutro-RESTART.wfn`; the only file in the copies not in the
    original is `runs/sp-boxes-v1/sp_report.csv`. The 5 scripts in `src/` are identical to
    those in `~/alcl3_urea_data/scripts/` (`cmp`).
  - Ledger: `cost_ledger.py add`: 0 rows; 6 ended jobs outside the project skipped
    (Eudes-Jordan, hidrotopia-co2).
- Results: job 4401: CP2K total time 2973.96 s (`sp.out`, line `CP2K 1 1.0`); sacct
  Elapsed 2981 s. Energy, ranks, node and forces as in the 2026-11-21 entry.
- Decisions: none.
- Problems:
  - Two Claude sessions worked in this repo at the same time; this one found the task done
    only by reading `git log`. Risk of conflicting commits.
  - GitHub origin still unreachable: `git ls-remote origin` gives "Repository not found";
    `ssh -T git@github-alcl3-urea` greets `fileti-fileti/alcl3-urea-`.
- Next: owner fixes the GitHub repo name, then `git push -u origin main`; one session per
  repo at a time.

## 2026-11-24 — neumann — MLMD boxes into the project; GitHub never pushed
- Goal: find the large boxes, bring the 2026-11-21 work into the project, close the session.
- Done:
  - Searched `~` (names, and contents of ~12.9k structure/input files): Al exists only in
    `~/alcl3_urea_data`; the only large boxes are its `08_mlmd_boxes`; the only GEO_OPT
    inputs are the 15 seeds in `01_geo` (396-432 atoms). No geopt of the large boxes on
    neumann.
  - Copied `08_mlmd_boxes` (original untouched) to `data/boxes/mlmd-v1` (311 files: boxes,
    manifest, README, Packmol inputs and logs) and `runs/sp-boxes-v1` (108 files:
    `submit_sp.sh`, `*/*/sp/`; the 361 MB `.wfn` restart left out); sha256 of every copied
    file matches the original.
  - `23fa66e`: `build_mlmd_boxes.py`, `make_sp_boxes.py` and their imports (`build_seeds.py`,
    `extract_species.py`, `config.py`) into `src/`, verbatim; `make_sp_boxes.py report -o
    runs/sp-boxes-v1` (deepmd_intel env) reproduces job 4401.
  - Ledger: jobs 4400 and 4401 added with `--jobs` (submitted outside `runs/`).
  - `CLAUDE.md`: data line (project copies are the live ones); confidentiality line allows
    the private GitHub origin.
- Results: none registered (the SP test supports no claim).
- Decisions (owner's ok, 2026-11-24): copy, not move, `08_mlmd_boxes` into the project,
  without the `.wfn`; the legacy dir stays read-only. Code, docs and derived results may go
  to the private GitHub origin.
- Problems:
  - GitHub origin never pushed: no `origin/*` ref; the deploy key `~/.ssh/github_alcl3-urea`
    reaches `fileti-fileti/alcl3-urea-` (trailing hyphen, `ssh -T` greeting), which is
    empty; `git ls-remote origin` gives "Repository not found". The 2026-11-18 status line
    "pushed to origin" was wrong. Unchanged after the owner reported the rename.
  - The 2026-11-21 work was done in the legacy dir, outside the repo, with no record until
    today; no session transcript of it on neumann.
- Next: owner fixes the GitHub repo name, then `git push -u origin main`; decide the other 34
  single points vs MACE minimisation; adapt `src/make_sp_boxes.py` (status block, Later).

## 2026-11-21 — neumann — MLMD boxes and single-point test (recorded 2026-11-24)
- Goal: ~1500-atom boxes for MLMD, and a CP2K single point to see how clashed they are.
- Done (in `~/alcl3_urea_data`, outside the repo; reconstructed on 2026-11-24 from the
  files, their times and sacct):
  - `scripts/build_mlmd_boxes.py` → `08_mlmd_boxes/`: 35 cubic boxes, r in {1.0, 1.2, 1.3,
    1.4, 1.5, 1.6, 1.7} x 5 seeds (r1.0: reagentes, neutro, ionico, misto, fora_eq; others:
    reagentes, neutro, ionicoA, ionicoB, misto), 1428-1536 atoms, Packmol at the
    experimental density at 333 K (r = 1.3 provisional), not equilibrated; `manifest.csv`
    (L, density, min intermolecular distance, census). r 1.2, 1.4, 1.6, 1.7 (20 boxes):
    `trained_composition=False`.
  - `scripts/make_sp_boxes.py setup` → 35 ENERGY_FORCE inputs, FORCE_EVAL copied from an AIMD
    `md.inp` (which one: unknown): CUTOFF 350 / REL_CUTOFF 50, EPS_SCF 1e-6, OT DIIS,
    SCF_GUESS ATOMIC, MAX_SCF 100 x 20 outer; CP2K module cp2k/2024.1-gcc-12.2.0-iy4ur5k.
  - Jobs 4400 (FAILED) and 4401 (COMPLETED), both r1.0/neutro; the other 34 not submitted.
- Results: job 4401 (n12, 112 ranks, 2981 s, 92.7422 core-hours): SCF converged in outer
  cycle 2 (189 steps; the first inner loop stopped at 100); E = -11485.838865 Ha
  (-206.7101 eV/atom); |F| max 9.64 eV/A (Cl), rms 2.529 eV/A, 134 atoms above 5 eV/A,
  none above 10 (`make_sp_boxes.py report`).
- Problems: job 4400 failed at start, partition `batch`, no node assigned. `config.py` puts
  `--partition=batch` with `--nodelist=n12` (n12 is in `EPYC_9734`); the 35 `submit.sh` carry
  `EPYC_9734` and were rewritten at 13:22, after the failure (cause inferred from sacct and
  file times; the job log was not kept).
- Next: see 2026-11-24.

## 2026-11-18 — neumann — Project start
- Goal: create alcl3-urea from lab-template and record the interview.
- Done:
  - `~/alcl3-urea` cloned from lab-template `24e4016`; `origin` = GitHub
    `fileti-fileti/alcl3-urea` (private; deploy key `~/.ssh/github_alcl3-urea`, ssh alias
    `github-alcl3-urea`); remote `template`; pre-commit hook on; store
    `~/alcl3-urea-store/{data,runs,logs}`; tests 52 OK.
  - Ledger: 104 ended jobs submitted under `~/alcl3_urea_data` since 2026-10-13 added with
    `--workdir` (GEO_OPT, AIMD, convergence tests; failed and cancelled included):
    145219.4400 core-hours. The jobs run on SDumont are not in it.
  - Interview: question and set-up from the SI draft v0.3 (2026-10-14) and the dataset
    report for Davi (2026-10-24); legacy dir read-only (ADR-0008), frame pool onward in
    this repo; confidential (unpublished).
  - Legacy dir (read-only look; no output analysed): 20 of 30 AIMD runs have `DONE` on
    neumann; the 10 without are those run on SDumont with CP2K 2024.3 (T333 r13_ionB,
    r15_ionA, r15_ionB, r15_mist; T450 r10_fora, r10_neut, r10_reag, r13_neut, r15_neut,
    r15_reag). Convergence stages A, B, D ended 2026-10-26 (jobs 4250-4261); C and E not
    run. `conv_test/sp_template.inp`: PBE-D3(BJ)/DZVP-MOLOPT-SR-GTH, CUTOFF 1000, REL_CUTOFF
    60, EPS_SCF 1e-7, analytical stress. `03_pool` to `07_external` and `inbox/` empty.
- Results: none.
- Decisions: legacy dir read-only, frame pool onward in this repo; legacy jobs charged with
  `--workdir`; SI and report kept outside git in `data/docs/` (owner's ok, 2026-11-18).
- Problems:
  - Reference level not validated: S7 (DLPNO-CCSD(T) clusters) not done, `06_clusters/`
    empty, basis stage E not run, while `sp_template.inp` is ready for labelling.
  - `traj_check.txt` (2026-10-24 06:21) skipped the 10 runs without `DONE`; the report of
    the same day says all 30 were checked (TODO(owner): where that check ran).
  - `runs.csv` (2026-10-13) predates the two-stage AIMD protocol (e.g. 16000 AIMD steps).
  - SI file named `SI_AlCl3urea_v0.1.pdf`; its text says draft v0.3.
  - Report: ~8-20 s per MD step; SI A.2: ~30 s on n09/n10.
  - GitHub repo first created as `alcl3-urea-` (trailing hyphen); renamed before the first
    push.
- Next: reference-level decision; SDumont runs to neumann; experiment doc for selection
  and labelling.

## 2026-11-18 — neumann — ADR-0017 carried over from hidrotopia-co2
- Goal: drop the teach-back in the template before the aimd-xgnt project starts from it.
- Done: ADR-0017 (lighter decision process) added with the number it has in
  hidrotopia-co2; ADR-0001 accepted; CLAUDE.md hard rules and task loop, experiment
  template, glossary, ADR index and the new-project ADR numbering updated (this commit).
- Results: none.
- Decisions: ADR-0017 (owner's ok, 2026-11-18); project ADRs numbered from 0101 (owner's
  ok, 2026-11-18).
- Problems: none.
- Next: `git pull template main` in aimd-xgnt before its first push.
