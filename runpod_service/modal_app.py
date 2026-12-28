"""Inverse Painting on Modal: the same HTTP service as on the Pod, on a GPU billed only while used.

    pip install modal && modal setup                      # once: signs in through the browser
    modal secret create inverse-painting INVERSE_PAINTING_API_KEY=<the value in .env>
    modal run runpod_service/modal_app.py::download       # once: ~36 GB of weights, no GPU
    modal run runpod_service/modal_app.py::check          # no GPU: checks that everything imports
    modal deploy runpod_service/modal_app.py              # prints the URL to put in .env

One container at most: jobs are queued on one GPU, so the cost cannot multiply, and the job state kept
in memory by server.py stays valid. The app polls every few seconds, which keeps the container
alive during a job; it stops IDLE_S seconds after the last request.
"""

import os
import subprocess
from pathlib import Path

import modal

HERE = Path(__file__).parent
MODELS = "/models"  # Modal volume
WEIGHTS = f"{MODELS}/inverse_painting"
REPO = "/opt/inverse_painting"
IDLE_S = 60
PORT = 8000
VENV = "/opt/venv"
CUDA_LIBS = ":".join(f"{VENV}/lib/python3.10/site-packages/nvidia/{d}/lib" for d in ("cuda_runtime", "cublas", "cusparse"))
PIP = f"{VENV}/bin/pip install -q"
TORCH = "--index-url https://download.pytorch.org/whl/cu118"

app = modal.App("inverse-painting")
volume = modal.Volume.from_name("inverse-painting-models", create_if_missing=True)

# The model needs Python 3.10, which Modal no longer runs: it gets its own environment (VENV) in the
# container, and the service runs there as a separate process.
image = (  # same versions as setup.sh
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git", "libgl1", "libglib2.0-0")
    .run_commands(
        "pip install -q uv",
        "UV_PYTHON_INSTALL_DIR=/opt/python uv venv --seed --python 3.10 " + VENV,
        f"{PIP} --upgrade pip wheel 'setuptools<81'",
        f"git clone --depth 1 https://github.com/ArmastusChen/inverse_painting.git {REPO}",
        "git clone --depth 1 https://github.com/haotian-liu/LLaVA.git /opt/LLaVA",
        f"{PIP} torch==2.1.2 torchvision==0.16.2 {TORCH}",
        f"grep -v -E '^(flash-attn|torch|torchvision|xformers)==' {REPO}/requirements.txt > /tmp/requirements.txt",
        f"{PIP} -r /tmp/requirements.txt",
        f"{PIP} -e /opt/LLaVA",
        f"{PIP} xformers==0.0.23.post1 {TORCH}",
        # bitsandbytes looks for the CUDA 11 libraries on the system, where this slim image has none.
        f"{PIP} nvidia-cuda-runtime-cu11 nvidia-cublas-cu11 nvidia-cusparse-cu11",
        # The weights live on the volume; the official code expects them inside its repo.
        f"rm -rf {REPO}/checkpoints {REPO}/base_ckpt",
        f"ln -s {WEIGHTS}/checkpoints {REPO}/checkpoints && ln -s {WEIGHTS}/base_ckpt {REPO}/base_ckpt",
    )
    .env({
        "HF_HOME": f"{MODELS}/hf_cache", "TORCH_HOME": f"{MODELS}/torch_cache",
        "INVERSE_PAINTING_REPO": REPO, "JOBS_DIR": "/tmp/jobs",
        "MAX_PAINT_STEPS": "70",  # at 50, some paintings stopped with a part of the canvas still bare
    })
    .add_local_file(HERE / "engine.py", "/root/engine.py")
    .add_local_file(HERE / "server.py", "/root/server.py")
)


@app.function(image=image, volumes={MODELS: volume}, timeout=3 * 3600)
def download() -> None:
    """Everything except the training-only annotator and unused Flax/TF weights."""
    script = f"""
from huggingface_hub import snapshot_download
snapshot_download("boweiche/inverse_painting", local_dir="{WEIGHTS}", local_dir_use_symlinks=False,
                  ignore_patterns=["checkpoints/TP_llava_annotator/*", "*.msgpack", "*.h5"])
"""
    subprocess.run([f"{VENV}/bin/python", "-c", script], check=True)
    volume.commit()


@app.function(
    image=image, volumes={MODELS: volume}, secrets=[modal.Secret.from_name("inverse-painting")],
    gpu="A100-40GB", cpu=4, memory=(16384, 49152),
    max_containers=1, scaledown_window=IDLE_S, timeout=1800,
)
@modal.concurrent(max_inputs=50)
@modal.web_server(PORT, startup_timeout=120)
def web() -> None:
    subprocess.Popen([f"{VENV}/bin/python", "/root/server.py"], cwd="/root",
                     env={**os.environ, "PORT": str(PORT), "LD_LIBRARY_PATH": CUDA_LIBS})


@app.function(image=image, volumes={MODELS: volume}, timeout=600, memory=8192)
def check() -> None:
    """Cheap test without a GPU: do the native libraries and the official code import?"""
    script = f"""
import ctypes, glob, os, sys
print(sorted(os.listdir("{VENV}/lib/python3.10/site-packages/nvidia")))
ctypes.CDLL(glob.glob("{VENV}/lib/python3.10/site-packages/bitsandbytes/libbitsandbytes_cuda118.so")[0])
os.chdir("{REPO}"); sys.path.insert(0, "{REPO}")
from utils import inference_helpers
print("checkpoints:", os.listdir("checkpoints"), os.listdir("base_ckpt"))
print("IMPORTS OK")
"""
    subprocess.run([f"{VENV}/bin/python", "-c", script], check=True, env={**os.environ, "LD_LIBRARY_PATH": CUDA_LIBS})
