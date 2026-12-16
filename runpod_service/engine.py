"""Inverse Painting inference engines.

`InversePaintingEngine` wraps the official repo (https://github.com/ArmastusChen/inverse_painting).
It loads every model ONCE, then reproduces the loop of the official `demo.py` for each request,
additionally saving each step's region mask and text instruction (demo.py only saves them
burnt into a visualisation image). It must run inside the official environment
(Python 3.10, torch 2.1.2 + CUDA 11.8) with the current directory set to the repo root.

`FakeEngine` produces a fake progression with Pillow so the server can be tested without a GPU.

Python 3.10 compatible on purpose (the model's environment).
"""

from __future__ import annotations

import os
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

from PIL import Image, ImageDraw, ImageFilter

ProgressFn = Callable[[int, int], None]  # (step done, max steps)

SHORT_SIDE = 512  # the official code (utils.inference_helpers.pad_to_16) resizes the SHORTEST side to 512
MAX_RATIO = 3.0  # longer panoramas are centre-cropped (VRAM and quality)


@dataclass
class StepOutput:
    index: int
    image_path: Path
    mask_path: Optional[Path]
    prompt: Optional[str]


def reference_size(w: int, h: int) -> tuple:
    """Size the model can use without any resize or padding of its own: shortest side 512 and both
    sides multiples of 16.

    The official pad_to_16() resizes the shortest side to 512 and the loop then crops back to the
    original size. If the image arrived with only its HEIGHT at 512 (a portrait), that resize
    enlarged it, the crop kept only the top-left part, and this repeated at every step: the canvas
    zoomed in progressively and painted areas went backwards. Returning a size that pad_to_16()
    leaves untouched avoids it."""
    short, long_ = min(w, h), max(w, h)
    long_scaled = min(long_ * SHORT_SIDE / short, SHORT_SIDE * MAX_RATIO)
    long_scaled = max(SHORT_SIDE, int(round(long_scaled / 16)) * 16)
    return (long_scaled, SHORT_SIDE) if w >= h else (SHORT_SIDE, long_scaled)


def prepare_reference(src: Path, dst: Path) -> Path:
    """Resize (and centre-crop very long panoramas) to a size the model processes unchanged."""
    img = Image.open(src)
    if img.width * img.height > 40_000_000:
        raise ValueError("Image dimensions exceed the 40 megapixel limit.")
    img = img.convert("RGB")
    w, h = img.size
    tw, th = reference_size(w, h)
    # Crop to the target aspect ratio first (only differs for panoramas beyond MAX_RATIO, plus
    # rounding to multiples of 16), then resize.
    target_ratio = tw / th
    if w / h > target_ratio:
        cw = round(h * target_ratio)
        img = img.crop(((w - cw) // 2, 0, (w - cw) // 2 + cw, h))
    else:
        ch = round(w / target_ratio)
        img = img.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch))
    img = img.resize((tw, th), Image.Resampling.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst)
    return dst


class FakeEngine:
    """GPU-free stand-in with the same interface (for local tests only)."""

    name = "fake"

    def __init__(self, delay_s: float = 0.0):
        self.delay_s = delay_s

    def load(self) -> None:
        pass

    def paint(self, ref_path: Path, out_dir: Path, max_steps: int, seed: int, progress: ProgressFn) -> List[StepOutput]:
        out_dir.mkdir(parents=True, exist_ok=True)
        ref = Image.open(ref_path).convert("RGB")
        w, h = ref.size
        canvas = Image.new("RGB", (w, h), (255, 255, 255))
        steps = []
        n = min(max_steps, 8)
        for i in range(1, n + 1):
            band = Image.new("L", (w, h), 0)
            ImageDraw.Draw(band).rectangle([0, 0, w, int(h * i / n)], fill=255)
            blurred = ref.filter(ImageFilter.GaussianBlur(max(0, (n - i) * 3)))
            canvas = Image.composite(blurred, canvas, band)
            img_p, mask_p = out_dir / f"sample_{i}.png", out_dir / f"mask_{i}.png"
            canvas.save(img_p)
            band.save(mask_p)
            steps.append(StepOutput(i, img_p, mask_p, f"fake region {i}"))
            progress(i, max_steps)
            time.sleep(self.delay_s)
        return steps


class InversePaintingEngine:
    """Real model. Default hyper-parameters are those of the official demo.py."""

    name = "inverse_painting"

    def __init__(self, repo_dir: Path):
        self.repo_dir = repo_dir
        self.args = dict(
            ckpt_path="checkpoints/renderer/ckpt/checkpoint-global_step-200000.ckpt",
            RP_path="./checkpoints/RP/checkpoint-global_step-80000.ckpt",
            llava_path="checkpoints/TP_llava",
            pretrained_model_path="base_ckpt/realisticVisionV51_v51VAE",
            pretrained_clip_path="./base_ckpt/clip-vit-base-patch32",
            steps=25, num_actual_inference_steps=50, guidance_scale=2.0, cur_guidance_scale=1.0,
            TP_guidance_scale=5.0, RP_guidance_scale=5.0, PE_guidance_scale=5.0, dilate_RP=True,
            PE_sec=20, binary_threshold=0.2, combine_init=True, combine_init_ratio=0.2, cur_alpha=0.0,
            split="test",
        )
        self._loaded = False

    def load(self) -> None:
        os.chdir(self.repo_dir)  # the official code uses paths relative to the repo root
        sys.path.insert(0, str(self.repo_dir))
        import torch
        from omegaconf import OmegaConf
        import lpips
        from utils import inference_helpers as ih

        a = self.args
        self.torch, self.ih = torch, ih
        self.device = torch.device("cuda:0")
        self.dtype = torch.float16
        config = OmegaConf.load(os.path.join(os.path.dirname(a["ckpt_path"]), "..", "config.yaml"))
        config.update({
            "pretrained_model_path": a["pretrained_model_path"], "split": a["split"], "llava_path": a["llava_path"],
            "binary": a["binary_threshold"] > 0, "binary_threshold": a["binary_threshold"],
            "PE_sec": a["PE_sec"], "RP_path": a["RP_path"],
        })
        self.config = config
        full_state_dict = torch.load(a["ckpt_path"], map_location="cpu")
        self.TP = ih.TP_wrapper(config, full_state_dict, self.device, self.dtype)
        self.RP = ih.RP_wrapper(config, full_state_dict, self.device, self.dtype)
        self.PE = ih.PE_wrapper(config, full_state_dict, self.device, self.dtype)
        with torch.no_grad():
            self.PE_embeddings = self.PE.embed(config["PE_sec"])
        self.negative_TP = self.TP.get_negative_embeddings()
        self.pipeline, self.pipeline_kwargs = ih.load_pipeline(
            config, a["pretrained_model_path"], a["pretrained_clip_path"], full_state_dict, self.dtype, self.device)
        self.lpips = lpips.LPIPS(net="alex", spatial=False).to(self.device)
        del full_state_dict
        self._loaded = True

    def paint(self, ref_path: Path, out_dir: Path, max_steps: int, seed: int, progress: ProgressFn) -> List[StepOutput]:
        """Same algorithm as demo.py's inner loop (including its stopping rules)."""
        import numpy as np
        import matplotlib.pyplot as plt

        assert self._loaded, "call load() first"
        torch, ih, a = self.torch, self.ih, self.args
        out_dir.mkdir(parents=True, exist_ok=True)
        ref_img_path = str(ref_path)
        tmp_cur_img_path = str(out_dir / "_cur.png")
        dist_kwargs = {"rank": 0, "world_size": 1, "dist": False}

        random.seed(1)
        np.random.seed(1)
        torch.manual_seed(1)

        ref_img = np.array(Image.open(ref_img_path).convert("RGB"))
        ori_h, ori_w, _ = ref_img.shape
        ref_img = ih.pad_to_16(ref_img)
        if ref_img.shape[:2] != (ori_h, ori_w):
            raise ValueError(f"Reference {ori_w}x{ori_h} would be resized by the model to "
                             f"{ref_img.shape[1]}x{ref_img.shape[0]}: use prepare_reference() first.")
        cur_img = ih.pad_to_16(np.ones((ori_h, ori_w, 3)) * 255).astype(np.uint8)

        generator = torch.Generator(device=self.device)
        generator.manual_seed(seed)
        state = generator.get_state()
        next_RP_embeddings = None
        next_RP_embeddings_prev = None
        pred_next_latents = None
        cur_next_diffs: list = []
        next_ref_diffs: list = []
        steps: List[StepOutput] = []

        for idx in range(max_steps):
            generator.set_state(state)
            generator_RP = torch.Generator(device=self.device)
            generator_RP.manual_seed(seed + idx)
            H, W, _ = ref_img.shape

            if len(cur_next_diffs) > 3 and cur_next_diffs[-2] < 1e-3 and cur_next_diffs[-1] < 1e-3:
                break
            if len(next_ref_diffs) > 0 and next_ref_diffs[-1] < 1e-1:
                break

            kwargs = {}
            kwargs.update(dist_kwargs)
            kwargs.update(self.pipeline_kwargs)
            kwargs["use_PE"] = self.config["use_PE"]
            kwargs["PE_guidance_scale"] = a["PE_guidance_scale"]
            kwargs["PE_embeddings"] = self.PE_embeddings
            kwargs["negative_PE_embeddings"] = torch.zeros_like(self.PE_embeddings)

            plt.imsave(tmp_cur_img_path, cur_img)
            cache_path = tmp_cur_img_path.replace(".png", "_.png")
            next_text_embeddings, next_prompt = self.TP(tmp_cur_img_path, ref_img_path, cache_path=cache_path)
            kwargs["TP_feature"] = next_text_embeddings
            kwargs["use_TP"] = self.config["use_TP"]
            kwargs["TP_guidance_scale"] = a["TP_guidance_scale"]
            kwargs["negative_TP_feature"] = self.negative_TP

            if next_RP_embeddings is not None:
                next_RP_embeddings_prev = next_RP_embeddings.clone().to(torch.float32)

            if a["dilate_RP"]:
                for threshold in [0.5, 0.4, 0.3, 0.2, 0.1]:
                    next_RP_embeddings, _ = self.RP(tmp_cur_img_path, ref_img_path, next_prompt=next_prompt,
                                                    next_RP_embeddings_prev=None, PE_sec=a["PE_sec"],
                                                    generator=generator_RP, threshold=threshold)
                    if idx == 0:
                        break
                    if next_RP_embeddings.sum() < int(H * W * 0.05):
                        continue
                    iou = (next_RP_embeddings * next_RP_embeddings_prev).sum() / ((next_RP_embeddings + next_RP_embeddings_prev) > 0).sum()
                    if iou < 0.8:
                        break
            else:
                next_RP_embeddings, _ = self.RP(tmp_cur_img_path, ref_img_path, next_prompt=next_prompt,
                                                next_RP_embeddings_prev=None, PE_sec=a["PE_sec"],
                                                generator=generator_RP, threshold=0.5)

            kwargs["RP_guidance_scale"] = a["RP_guidance_scale"]
            kwargs["RP_embeddings"] = next_RP_embeddings.to(self.dtype)
            kwargs["negative_RP_embeddings"] = torch.zeros_like(next_RP_embeddings)
            if a["combine_init"] and idx > 0:
                kwargs["combine_init"] = True
                kwargs["combine_init_ratio"] = a["combine_init_ratio"]
                kwargs["img_init_latents"] = pred_next_latents

            generator = generator.set_state(state)
            outputs = self.pipeline(
                num_inference_steps=a["steps"], guidance_scale=a["guidance_scale"],
                cur_guidance_scale=a["cur_guidance_scale"], width=W, height=H, generator=generator,
                num_actual_inference_steps=a["num_actual_inference_steps"], source_image=ref_img,
                cur_condition=cur_img, cur_alpha=a["cur_alpha"], **kwargs,
            )
            pred_next_latents = outputs.latents
            pred_next_img = np.clip(outputs.images[0].cpu().numpy() * 255, 0, 255).astype(np.uint8)

            def to_t(x):
                return ((torch.tensor(x).permute(2, 0, 1).unsqueeze(0).to(self.dtype).to(self.device) / 255.0) * 2 - 1)
            cur_t, next_t, ref_t = to_t(cur_img), to_t(pred_next_img), to_t(ref_img)
            cur_next_diffs.append(self.lpips(cur_t, next_t).item())
            next_ref_diffs.append(self.lpips(ref_t, next_t).item())

            mask = next_RP_embeddings.detach().float().cpu().numpy()[0, 0]
            mask = (np.clip(mask * 255, 0, 255).astype(np.uint8))[:ori_h, :ori_w]
            img_p, mask_p = out_dir / f"sample_{idx + 1}.png", out_dir / f"mask_{idx + 1}.png"
            Image.fromarray(pred_next_img[:ori_h, :ori_w]).save(img_p)
            Image.fromarray(mask).save(mask_p)
            steps.append(StepOutput(idx + 1, img_p, mask_p, str(next_prompt)))
            progress(idx + 1, max_steps)

            cur_img = ih.pad_to_16(pred_next_img[:ori_h, :ori_w, :]).astype(np.uint8)

        return steps
