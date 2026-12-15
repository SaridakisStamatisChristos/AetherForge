# Universal Software Engineering Studio — 1.0.0rc2

The application engine is the primary workflow. The original exact/evolutionary optimizer remains an independent subsystem. General applications are specified by goal, runtime profile, requirements and training/held-out acceptance scenarios. An optional model drafts the contract; review its requirements and expected outputs before using it as an oracle.

## Runtime profiles

| Profile | Operational scope | Acceptance |
|---|---|---|
| python-cli, node-cli | Python and Node CLI applications | stdin/stdout |
| c-native, cpp-native | C17 and C++20 multi-file native software | compilation + stdin/stdout |
| rust-native, rust-cargo | Rust source and offline Cargo builds | compilation + stdin/stdout |
| go-native, cmake-native | Go modules and CMake C/C++ builds | compilation + stdin/stdout |
| python-api, node-api | Standard-library HTTP services | multi-request status/body |
| python-db | Stateful SQLite-backed service | request-sequence persistence |
| python-distributed | Two independent Python service processes | loopback inter-service communication |
| fastapi, flask, express | Mainstream web frameworks | HTTP contract |
| web-fullstack, react-fullstack | Browser applications with backend; React/Vite build | Chromium fill/click/wait/read |
| desktop-tk | Tkinter desktop applications | Xvfb/Tk real widget interactions |

Each scenario receives a fresh isolated container. State survives requests within a scenario. Distributed services share container loopback; this does not emulate multi-host networking or distributed failure conditions. HTTP/browser/desktop drivers receive input actions only; expected values remain in the host. A malicious program may still exploit a shared-runtime driver or container vulnerability; use a disposable VM for hostile code.

## Install and prepare runtimes

    python -m pip install .
    docker pull python:3.13-slim
    docker pull node:22-bookworm
    docker pull gcc:14
    docker pull rust:1.85
    docker pull golang:1.23
    docker build -f studio-images/browser.Dockerfile -t aetherforge/browser:1 studio-images
    docker build -f studio-images/desktop.Dockerfile -t aetherforge/desktop:1 studio-images
    docker build -f studio-images/python-web.Dockerfile -t aetherforge/python-web:1 studio-images
    docker build -f studio-images/native.Dockerfile -t aetherforge/native:1 studio-images

Prepare only the selected runtime images. Image preparation requires network access; evaluation does not. Images are operator-owned trusted toolchains, not model-generated Dockerfiles. Tags are not immutable digests; pin your approved images for reproducibility.

## Natural-language workflow

    aetherforge-plan --goal "A small React notes application backed by an Express API" --profile react-fullstack --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL --out contract.json
    aetherforge-studio contract.json --out .forge/notes --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL --candidates 2 --rounds 3
    aetherforge-check .forge/notes

Architecture planning precedes modular generation (up to 200 files, 1 MB source, eight files per batch). Each candidate has bounded training repair rounds; candidates compete on training success and structural source size. The selected candidate is evaluated once on held-out scenarios. Failure never triggers holdout-informed repair. Optional --memory retains independently rechecked source motifs in local SQLite; recall always re-evaluates against the new contract.

Use --providers config.json for 1–4 named provider entries with label, endpoint, model, optional kind and key_env. Training examples, goals, plans and allowed source can be sent to configured remote providers. Holdout expectations are not sent to implementation or repair prompts. The requirements drafting model necessarily sees the goal and authors the proposed cases.

## Workbench

    cd web && npm install && npm run build
    cd ..
    python -m aetherforge.web --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL

Open http://127.0.0.1:8765. The first panel is general application engineering, with contract drafting, profile selection, model-driven builds, evidence and ZIP export. Specialized symbolic tools remain available underneath. Use --studio-providers for an ensemble and --studio-memory for local reuse.

## Existing repositories

    aetherforge-patch YOUR_ROOT contract.json --allow server.mjs public/index.html --context package.json --out .forge/repair --provider ollama --endpoint http://127.0.0.1:11434/api/chat --model YOUR_MODEL

The engine snapshots supported text source, indexes declarations and hashes, allows explicit file edits/additions/deletions, evaluates baseline and candidate snapshots and exports a patch. Original source is not modified. Hidden files, ignored build directories, symlinks and unsupported resources are not included. Inspect skipped paths before treating a result as repository-wide qualification. Only allowlisted source and explicitly designated context are sent to the model. Add --studio-repo-root and --studio-allow (optional --studio-context) to the workbench to enable this workflow.

## Extending the runtime catalog

Use --profiles FILE on studio, plan, patch and check commands, or --studio-profiles FILE on the workbench. The JSON file is a trusted operator-defined array of profiles, not generated model output. Each entry declares id, image, entrypoint, command array, required path array, kind (stdio/http/browser/desktop), instructions, optional memory and tmp MB, executable flag and compatible trusted driver. Built-in IDs cannot be overridden. Custom profiles must be separately qualified.

Example:

    [{"id":"custom-python","image":"python:3.13-slim","entrypoint":"python","command":["-B","/workspace/main.py"],"required":["main.py"],"kind":"stdio","instructions":"Read stdin and write stdout."}]

This provides a route to additional languages, build systems and operator-curated dependencies without changing the engine. Arbitrary project synthesis remains an evidence-bounded process; passing supplied tests is not a proof of all requirements, usability, deployment readiness or security.

## Qualification

The applications CI matrix uses independent handwritten reference applications through the same architecture→generation→execution pipeline, not fake live-model claims. Real LLM inference depends on the operator's model and is separately qualified. Artifacts include source and test evidence. The offline optimizer and previous Python CLI path remain regression-tested.
