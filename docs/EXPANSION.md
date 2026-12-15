# AetherForge expansion

Preserve v0.1 behavior. New contracts express finite, total unsigned bitvector (1..30 bits) and Boolean functions with explicit result types, typed variables and reference semantics. Operations include modular arithmetic, shifts, logic, comparisons and conditionals. No arbitrary Python in the typed optimizer. Reference expressions are executable specifications, not natural-language proof obligations.

Campaign A: typed portable IR and contract checking.
Campaign F: reproducible typed mutation, subtree recombination, simplification and population ranking.
Campaign G: exact exhaustive equivalence for bounded domains, optional QF_BV SMT counterexample search for larger domains. Only proven-equivalent rewrites are promoted. Identity is a trivial proof, not a solver run.
Remaining campaigns add portable emitters, semantic graph retrieval, repository patching, measurement, provider ensembles, persistent evidence and workbench integration.
