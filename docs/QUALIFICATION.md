# Release candidate qualification map

Version 1.0.0rc1 targets a coherent local-first engineering engine within explicit, falsifiable contracts. These are acceptance targets and evidence locations, not claims that a gate passed without a matching CI run.

| Campaign | Five implemented gate surfaces | Evidence |
|---|---|---|
| A | width, variables, sorts, total operations, textual compiler | test_typed; test_symbolic |
| B | AST nodes, operand edges, family edges, features, similarity | test_portable |
| C | retrieval, type compatibility, alpha-renaming, scoring, revalidation | test_portable; proof |
| D | lowering, ABI, compilation, differential execution, backend boundaries | portable_toolchains; cuda_device |
| E | training feedback, repair, duplicate handling, holdout terminal, error paths | test_project; test_repository |
| F | seeded mutation, recombination, ranking, symbolic enumeration, proof gating | test_typed; test_symbolic |
| G | exhaustive domain, refutation, SMT query, solver invocation, bundle recheck | test_typed; portable_toolchains; test_symbolic |
| H | equivalent baseline, seeded inputs, paired trials, timings, compiler corpus | test_repository; portable_toolchains |
| I | SQLite retention, proof check, retrieval, reuse, rejection of false motifs | test_portable |
| J | provider protocols, model proposals, ensemble, deterministic search, live qualification entry point | test_integrations; test_portable; live_qualification |
| K | source snapshot, AST index, edit allowlist, isolated evaluation, patch export | test_repository; test_workbench_project |
| L | offline synthesis, typed optimization, language selection, project mode, repository mode | frontend build; workbench API tests |

Acceptance states depend on the exact commit and actual execution. The native CUDA device and live-model commands require an operator's runtime; mock-provider protocol tests and CUDA host semantics are distinct evidence. Cross-language typed functions are not arbitrary multi-language application generation. The repository adapter targets standard-library Python CLI projects only. No claim of general formal verification, novelty, production security certification or global performance superiority.

The generated bundle can be independently checked with python -m aetherforge.recheck. CI artifacts preserve source and evidence; source hashes are recomputed by the verifier. Main's historical archive remains untouched until explicit promotion.
