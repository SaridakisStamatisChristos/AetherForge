# AetherForge — Universal Software Engineering Studio

**General application engineering is the primary workflow.** Build APIs, full-stack web applications, database-backed services, native programs, desktop utilities and scoped repository changes with model-assisted architecture, modular synthesis, independent runtime tests, repair and evidence. The exact symbolic/evolutionary optimizer is a separate subsystem.

Start with [the Studio guide](docs/STUDIO.md) for all 18 built-in runtime profiles, local model configuration, natural-language contract drafting, source bundle export, repository repair and custom toolchain extension.

## Original synthesis subsystem

A local-first, evidence-driven implementation of the Universal Glyphic Code Synthesis Engine. The historical React prototype is preserved byte-for-byte in archive/ (Git blob c9ac07f888ab38e5298874da7bf7b5606ea2407d). It is not the operational engine.

## Run without a model

Requires Python 3.11+. From repository root:

    python -m aetherforge examples/distance.json --out .forge/distance
    python -m unittest discover -s tests -v
    cd .forge/distance
    python -m unittest -v

The first command searches a bounded integer expression grammar, tests the selected expression against independent supplied holdout cases, and writes evidence, Python source and runnable tests only on acceptance. No network or third-party dependency is needed. A fresh output directory is required. Optional --memory .forge/motifs.db persists accepted expressions for re-evaluation on new tasks.

## Optional providers

Pass --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL, or --provider openai --endpoint YOUR_HTTPS_CHAT_COMPLETIONS_URL --model YOUR_MODEL. AETHERFORGE_API_KEY is optional. Only training data is sent to the configured endpoint; use offline mode for private data. Provider outputs are parsed into a restricted IR, never executed as arbitrary code.

## Evidence contract

Stages 𝔓 𝔖 ℜ 𝔠 𝔳 𝔊 ♻ map to specification, semantic retrieval, analogy, search, case verification, measurable scoring and acceptance/refinement. Search budgets are finite. A failed holdout terminates rather than being fed back as training. Results establish finite case agreement, not proof, novelty, performance or general security. Generated functions enforce the IR integer domain and intermediate bounds.

## Status

Initial scope: integer functions of 1–4 arguments, explicit examples and holdout, finite grammar, optional model adapter, SQLite motif memory. General Python CLI projects, isolated execution and the React workbench are implemented; qualification is tracked separately. See docs/CAMPAIGNS.md.


## Multi-file projects (optional model and Docker)

    docker pull python:3.13-slim
    python -m aetherforge.project_cli examples/project.json --out .forge/project --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL

The project path accepts a goal and external stdin/stdout examples. It requests Python standard-library source modules, rejects malformed or unsafe paths, and executes each case in a fresh container with no network, read-only source, resource bounds, dropped capabilities and nonroot UID. No host fallback. Training failures can trigger repairs; holdout failures terminate. Use a trusted Docker installation and trusted preloaded image; a container is not a VM or proof of containment. Generated files may be malicious despite passing tests. Windows/macOS Docker compatibility is unqualified.

## Local workbench

    cd web
    npm install
    npm run build
    cd ..
    python -m aetherforge.web

Open http://127.0.0.1:8765. The workbench runs offline expression synthesis, typed optimization, and inspects exported project reports. Model execution and scoped repository repair can be explicitly enabled by the operator at startup. Frontend dependencies require a one-time npm install; the Python engine has no third-party dependencies.

For comparative project synthesis, add --candidates 2 (up to 4). Candidates are evaluated on training cases, duplicates are skipped, and viable candidates are selected by AST node count, source bytes and deterministic hash. Held-out cases are evaluated only for the selected candidate. AST size is a structural proxy, not a performance or novelty score.

The qualification suite includes an eight-task integer-function corpus, live loopback HTTP transport tests for both provider protocols (scripted responses), workbench API tests and Docker isolation checks. It does not establish accuracy of any particular LLM.

## Typed evolutionary optimizer (offline)

    python -m aetherforge.advanced examples/typed.json --out .forge/advanced --benchmark --memory .forge/verified.db

The input contract specifies a total bitvector or Boolean reference function. Mutation and recombination seek smaller equivalent expressions; finite exhaustive verification or an installed Z3 executable gates promotion. Nine portable emitters lower the chosen IR. Boolean ABI values are 0/1; inputs must satisfy the contract. The optional benchmark measures generated Python versus the original IR's Python lowering, not an external SOTA baseline.

For multi-model proposals pass --providers config.json, a list of 1–4 objects with label, endpoint, model, optional kind and key_env. No provider is needed for offline use.

For existing Python CLI repositories:

    python -m aetherforge.repository YOUR_ROOT examples/project.json --allow main.py --out .forge/patch --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL

This snapshots up to 30 Python files, indexes declarations/imports, sends only allowlisted source and index metadata, tests a candidate snapshot in Docker, and exports a patch without modifying the repository. Review and apply manually. Non-Python resources, dependencies and arbitrary build systems are outside this adapter.

See docs/EXPANSION.md for the twelve-campaign implementation map. CI compiles and executes a deterministic multi-language corpus; the CUDA host-syntax check is not device qualification.

### Explicit textual contracts and independent bundle verification

    python -m aetherforge.dsl --width 4 --variables '{"a":"bv","b":"bv"}' --expression '(a ^ 0) + b' --out contract.json
    python -m aetherforge.advanced contract.json --out .forge/optimized
    python -m aetherforge.recheck .forge/optimized

A bounded semantic-signature enumerator synthesizes expressions on complete small finite domains; its verified result seeds the evolutionary population. Larger domains use evolutionary proposals plus SMT when available. Model-based natural-language contract proposals are explicitly marked as requiring specification review; a proof of implementation equivalence cannot establish that an inferred contract captures human intent. Bundle rechecking regenerates all source files and reruns the equivalence gate.

### Workstation project and repository mode

The loopback workbench can also operate the model-driven Python project and repository paths:

    python -m aetherforge.web --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL

Add --repo-root YOUR_ROOT --allow main.py to enable scoped repair. The browser cannot choose filesystem roots, provider URLs or arbitrary commands. The server operator controls these at launch. A trusted preloaded Docker image is required. Model mode is disabled by default.

## Release candidate qualification

The 1.0.0rc1 implementation includes all twelve expansion campaigns within the documented typed-function and Python project contracts. The original source remains in archive/. See docs/QUALIFICATION.md for acceptance mapping. CI runs all unit tests, real Docker isolation, frontend compilation, cross-language differential execution and SMT checks. It also exports a rechecked optimization evidence bundle.

For a real local model and Docker daemon, run:

    python -m aetherforge.live_qualification --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL --out live-evidence.json

This invokes the actual configured model and checks held-out cases. No provider is contacted by normal offline CI.

For native CUDA compile and device execution on an RTX 4060 (compute capability 8.9):

    python -m tests.cuda_device --arch sm_89

Pass --compile-only for a compiler-equipped CPU-only machine. The normal CI host-semantics test does not substitute for this native GPU test.
