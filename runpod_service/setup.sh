#!/usr/bin/env bash
# One-time (idempotent) setup of Inverse Painting on a RunPod Pod.
# Everything lives on the network volume mounted at /workspace, so it survives Pod stops.
# Each finished step writes a marker in /workspace/.setup/ and is skipped on re-run.
#
# Usage (on the Pod):  bash /workspace/service/setup.sh > /workspace/setup.log 2>&1 &
set -euo pipefail

WS=/workspace
REPO=$WS/inverse_painting
VENV=$WS/venv
MARK=$WS/.setup
export HF_HOME=$WS/hf_cache TORCH_HOME=$WS/torch_cache PIP_CACHE_DIR=$WS/pip_cache
mkdir -p "$MARK"

step() {  # step <name> <command...>
  local name=$1; shift
  if [[ -f $MARK/$name ]]; then echo "== skip $name (done)"; return; fi
  echo "== $name: start $(date -u +%T)"
  "$@"
  touch "$MARK/$name"
  echo "== $name: done  $(date -u +%T)"
}

apt_deps() {
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git libgl1 libglib2.0-0 > /dev/null
}

clone_repo() {
  [[ -d $REPO/.git ]] || git clone --depth 1 https://github.com/ArmastusChen/inverse_painting.git "$REPO"
}

make_venv() {
  python3.10 -m venv "$VENV"
  "$VENV/bin/pip" install -q --upgrade pip wheel setuptools
}

torch_install() {
  "$VENV/bin/pip" install -q torch==2.1.2 torchvision==0.16.2 --index-url https://download.pytorch.org/whl/cu118
}

requirements() {
  # flash-attn needs a matching prebuilt wheel or a long compile: installed separately, optional.
  grep -v -E '^(flash-attn|torch|torchvision|xformers)==' "$REPO/requirements.txt" > "$WS/requirements.filtered.txt"
  "$VENV/bin/pip" install -q -r "$WS/requirements.filtered.txt"
}

llava() {
  [[ -d $WS/LLaVA/.git ]] || git clone --depth 1 https://github.com/haotian-liu/LLaVA.git "$WS/LLaVA"
  "$VENV/bin/pip" install -q -e "$WS/LLaVA"
}

xformers() {
  "$VENV/bin/pip" install -q xformers==0.0.23.post1 --index-url https://download.pytorch.org/whl/cu118
}

flash_attn() {
  "$VENV/bin/pip" install -q flash-attn==2.5.6 --no-build-isolation || echo "!! flash-attn not installed (optional for inference)"
}

checkpoints() {
  # ~35 GB: everything except the training-only annotator and unused Flax/TF weights.
  "$VENV/bin/python" - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download(
    repo_id="boweiche/inverse_painting",
    local_dir="/workspace/inverse_painting",
    local_dir_use_symlinks=False,
    ignore_patterns=["checkpoints/TP_llava_annotator/*", "*.msgpack", "*.h5"],
)
PY
}

verify() {
  "$VENV/bin/python" - <<'PY'
import torch, os
assert torch.cuda.is_available(), "CUDA not available"
print("torch", torch.__version__, "cuda", torch.version.cuda, "gpu", torch.cuda.get_device_name(0))
for p in ["checkpoints/renderer/ckpt/checkpoint-global_step-200000.ckpt", "checkpoints/RP/checkpoint-global_step-80000.ckpt",
          "checkpoints/TP_llava/config.json", "base_ckpt/realisticVisionV51_v51VAE/unet/diffusion_pytorch_model.bin",
          "base_ckpt/clip-vit-base-patch32/pytorch_model.bin"]:
    full = os.path.join("/workspace/inverse_painting", p)
    assert os.path.exists(full), f"missing {p}"
print("checkpoints OK")
PY
}

step apt_deps apt_deps
step clone_repo clone_repo
step make_venv make_venv
step torch_install torch_install
step requirements requirements
step llava llava
step xformers xformers
step flash_attn flash_attn
step checkpoints checkpoints
verify
echo "== SETUP COMPLETE $(date -u +%T)"
