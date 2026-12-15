# Execution trust boundary

Offline expression synthesis parses and interprets a finite integer grammar. It does not evaluate arbitrary provider Python. The project path is different: model-created Python is untrusted and may be malicious.

The Docker runner requires an already trusted local Docker daemon and preloaded image, uses a disposable nonroot container with networking disabled, read-only source, resource bounds, and no host fallback. This is defense in depth, not a guarantee against container escapes, kernel bugs, denial of service or malicious dependencies. Never give it privileged images, sensitive mounts, a Docker socket, host credentials or production secrets. Use a disposable VM for hostile code.

Independent stdout expectations are retained by the host and never passed to the model as holdout data. They establish finite-case agreement only. Do not treat generated source or imported evidence as authenticated or safe. Review code before deployment.

Provider endpoints are explicitly selected by the operator. Remote HTTPS providers receive training examples, goals and training feedback; keep sensitive data offline. Workbench binds only to loopback and has no arbitrary-code or provider endpoint.
