FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-tk xvfb xauth fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
