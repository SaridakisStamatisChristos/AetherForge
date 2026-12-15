# AetherForge expansion

Preserve v0.1 behavior. New contracts express finite, total unsigned bitvector (1..30 bits) and Boolean functions with explicit result types, typed variables and reference semantics. Operations include modular arithmetic, shifts, logic, comparisons and conditionals. No arbitrary Python in the typed optimizer. Reference expressions are executable specifications, not natural-language proof obligations.

Campaign A: typed portable IR and contract checking.
Campaign F: reproducible typed mutation, subtree recombination, simplification and population ranking.
Campaign G: exact exhaustive equivalence for bounded domains, optional QF_BV SMT counterexample search for larger domains. Only proven-equivalent rewrites are promoted. Identity is a trivial proof, not a solver run.
Remaining campaigns add portable emitters, semantic graph retrieval, repository patching, measurement, provider ensembles, persistent evidence and workbench integration.

## Implemented expansion map

A: typed total bitvector/Boolean IR.
B: operation-family and operand graph.
C: structural similarity and variable-renamed cross-contract motif transfer (rechecked against the new contract).
D: nine emitters: Python, C, C++, Rust, TypeScript, Go, CUDA, SQLite SQL, WebAssembly WAT.
E: black-box failure feedback and scoped repository repair.
F: typed mutation/recombination with deterministic fitness and proof gate.
G: exhaustive equivalence and actual Z3 QF_BV invocation.
H: paired reference/candidate Python benchmarks and multi-toolchain semantic qualification.
I: SQLite store retaining proof-checked motifs.
J: bounded multi-provider proposal ensemble plus symbolic/evolutionary search.
K: read-only repository AST index, explicit edit allowlist, isolated evaluation and patch export.
L: local React optimizer and previous synthesis/report workbench.

These are deliberately bounded implementations, not claims of arbitrary software synthesis or formal verification of arbitrary programs. CUDA host semantics and actual GPU device execution are distinct. Live LLM generation depends on the configured model. CI results must be checked at the exact commit.

Additional integration: text-to-typed contract compiler, optional model proposal requiring review, semantic-signature enumeration across complete small domains, proof-gated symbolic/evolutionary hybrid, source digest manifest and independent exported-bundle rechecker.

Workstation integration now includes operator-gated model-driven project generation and read-only scoped repository repair, evidence display and patch export. The browser cannot configure arbitrary provider destinations or filesystem roots.
