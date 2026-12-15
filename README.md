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

Stages 𝔓 𝔖 ℜ 𝔠 𝔳 𝔊 ♻ map to specification, semantic retrieval, analogy, search, case verification, measurable scoring and acceptance/refinement. Search budgets are finite. A failed holdout terminates rather than being fed back as training. Results establish finite case agreement, not proof, novelty, performance or general security. The generated Python function is ordinary Python and does not enforce the IR's bounded-intermediate policy outside tested inputs.

## Status

Initial scope: integer functions of 1–4 arguments, explicit examples and holdout, finite grammar, optional model adapter, SQLite motif memory. General software projects, isolated execution and UI are separate work packages. See docs/CAMPAIGNS.md.
