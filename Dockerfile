# Offline POC: build once (needs network to pull the base image and make), then run with --network none.
#   docker build -t handle-identity .
#   docker run --rm --network none handle-identity
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends make && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 TMPDIR=/tmp
WORKDIR /app
COPY . .
CMD ["make", "all"]
