ARG NERFSTUDIO_IMAGE=ghcr.io/nerfstudio-project/nerfstudio:latest

FROM ${NERFSTUDIO_IMAGE} AS runtime

ENV PYTHONPATH=/workspace/src \
    PATH=/host-node/bin:${PATH} \
    XDG_RUNTIME_DIR=/tmp \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace

RUN apt-get update \
    && apt-get install -y --no-install-recommends libvulkan1 mesa-vulkan-drivers \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src

ENTRYPOINT ["python", "-m", "gaussian_tour.cli"]
CMD ["validate-env"]
