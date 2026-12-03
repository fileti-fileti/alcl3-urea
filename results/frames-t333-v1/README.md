# frames-t333-v1 — 333 K AIMD frames for labelling

Unpublished data of the alcl3-urea project: do not share or upload outside the group.

## What
787 configurations from the 333 K AIMD of the seven seeds that so far had AIMD only at 400
and 450 K, for labelling and fine-tuning the MACE model.

| File | Frames | Use |
|---|---|---|
| `frames_trainval.extxyz` | 666 | training / validation (6 runs) |
| `frames_test.extxyz` | 121 | test: the whole r10_fora run, held out |
| `MANIFEST.csv` | 787 rows | one row per frame (see columns below) |
| `SELECTION.json` | | commit, parameters, sha256 of the files above |

## Format
Extended XYZ (ASE: `ase.io.read(path, index=":")`). Cubic periodic cell (`Lattice`,
`pbc="T T T"`), positions in Angstrom as written by CP2K (not wrapped into the cell). Per
frame: `frame_id` (`<system>.T333.s<step>`), `system`, `T_target_K`, `step`, `time_fs`
(production time), `reason` (`stride` or `proton_transfer`). Atom order is the same in every
frame of a run.

**No energies, forces or stress are included.** The AIMD ran at the sampling level
(PBE-D3(BJ)/DZVP-MOLOPT-SR-GTH, GTH-PBE, CUTOFF 350 Ry, REL_CUTOFF 50, EPS_SCF 1e-6);
these numbers are not labels. Label every frame with the same reference input and the same
CP2K version as the frames of the existing training set.

## Runs
CP2K 2024.1 on neumann, NVT 0.5 fs, CSVR massive 10 fs for 1 ps then global 100 fs for
5 ps, frames every 5 fs. Only production frames (steps 0-10000) were used.

| System | r | Start (seed) | Atoms | L (A) | Frames | Split | Production <T> (K) |
|---|---|---|---|---|---|---|---|
| r10_reag | 1.0 | 18 Al2Cl6 + 36 urea | 432 | 19.581168 | 101 + 20 | trainval | 337.4 |
| r10_neut | 1.0 | 36 AlCl3U | 432 | 19.581168 | 101 | trainval | 336.7 |
| r10_fora | 1.0 | 12 AlCl2U2+ + 12 Al2Cl7- + 12 urea | 432 | 19.581168 | 101 + 20 | **test** | 336.1 |
| r13_reag | 1.3 | 19 Al2Cl6 + 1 AlCl3 + 30 urea | 396 | 19.487537 | 101 + 20 | trainval | 339.3 |
| r13_neut | 1.3 | 21 AlCl3U + 9 Al2Cl6U | 396 | 19.487537 | 101 | trainval | 336.2 |
| r15_reag | 1.5 | 24 Al2Cl6 + 32 urea | 448 | 20.550878 | 101 + 20 | trainval | 341.0 |
| r15_neut | 1.5 | 16 AlCl3U + 16 Al2Cl6U | 448 | 20.550878 | 101 | trainval | 341.2 |

The production temperature sits 3-8 K above the 333 K target in every run (also in the
legacy runs); cause not verified.

## Selection
1. Every 50 fs of production (steps 0, 100, ..., 10000): 101 frames per run.
2. Plus up to 20 frames per run where proton transfer between ureas starts or ends: the
   number of ureas with 3 H or with 5 H on their O and N atoms (bond graph of SI S2.2)
   differs from the frame 5 fs before; evenly spread in time over those events. This
   happens in r10_reag, r13_reag, r15_reag and r10_fora; not in the neut runs.
3. Frames of one run are correlated (5 ps each): if you need a validation set, take whole
   runs from `frames_trainval.extxyz`, not random frames.

## MANIFEST.csv columns
`frame_id, file, index_in_file, system, ratio, seed, T_target_K, phase, step, time_fs,
T_inst_K, n_atoms, L_A, n_urea_3H, n_urea_5H, reason, split, source_file, source_sha256`
(`T_inst_K`: instantaneous temperature of the frame; `source_file`: CP2K trajectory file
the frame was read from, with its sha256.)
