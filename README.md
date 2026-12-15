# AetherForge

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

Open http://127.0.0.1:8765. The workbench runs offline expression synthesis and inspects exported project reports. Live model selection and project execution are CLI-only. Frontend dependencies require a one-time npm install; the Python engine has no third-party dependencies.

For comparative project synthesis, add --candidates 2 (up to 4). Candidates are evaluated on training cases, duplicates are skipped, and viable candidates are selected by AST node count, source bytes and deterministic hash. Held-out cases are evaluated only for the selected candidate. AST size is a structural proxy, not a performance or novelty score.

The qualification suite includes an eight-task integer-function corpus, live loopback HTTP transport tests for both provider protocols (scripted responses), workbench API tests and Docker isolation checks. It does not establish accuracy of any particular LLM.
