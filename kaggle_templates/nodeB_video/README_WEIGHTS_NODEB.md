# Kaggle Node B Weights Dataset Layout (`studio-video-h3-weights`)

Create one private Kaggle dataset named **`studio-video-h3-weights`** under your **Node B** account and **share it read-only with your Node A account** (so `--failover-to-a` works seamlessly with zero weight duplication). Mounted at `/kaggle/input/studio-video-h3-weights/` and symlinked into `/tmp/ComfyUI/models/` at runtime:

```text
studio-video-h3-weights/
├── diffusion_models/
│   └── minimax_h3_ref2va_pruned_int8_convrot.safetensors    # Comfy-Org MiniMax H3 Ref2VA INT8 ConvRot (20.97 GB, T4-safe)
├── text_encoders/
│   └── qwen3vl_32b_minimax_h3_int8_convrot.safetensors      # T4-SAFE ONLY (int8_convrot / GGUF Q4_K_M / W4A8 — NEVER nvfp4!)
├── vae/
│   ├── minimax_h3_video_vae_fp16.safetensors                # Native MiniMax H3 Video VAE (~5.2 GB; or int8_convrot)
│   ├── minimax_h3_audio_vae_fp32.safetensors                # REQUIRED for all Ref2VA graphs (~600 MB)
│   ├── taeh3.safetensors                                    # Optional encoder+decoder TAE-H3 (used only if H3FastDerope requests it)
│   └── sol_h3_vae.safetensors                               # NOT REQUIRED on 15 GB T4 (H3RelayHires bypassed in favor of ColorMatchV2 + batched RealESRGAN_x2plus)
├── loras/
│   └── pika_h3_flex_ref2va_v1_bf16.safetensors              # Pika H3 Flex (Ref2VA ONLY — 1.96 GB, NEVER FL2VA LoRA, NEVER stack a 2nd turbo LoRA!)
├── model_patches/                                           # NEVER models/controlnet/!
│   └── minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors  # Fun ControlNet Union 2.0 (2.3 GB, loaded via ModelPatchLoader -> MiniMaxH3FunControlNetApply)
├── upscale_models/
│   └── RealESRGAN_x2plus.pth                                # Painted CGI upscaler (NEVER animesr_v1!)
└── relayvsr/                                                # Optional kopperx/RelayVSR checkpoints (`flash.safetensors` + `wan.safetensors`)
```

## Verified 2026 ComfyUI Contracts Enforced by `nodeB_video.ipynb`
1. **Exact `LTXVSeparateAVLatent` Split:** MiniMax H3 `SamplerCustomAdvanced` emits a combined NestedTensor AV latent — every workflow splits `[0] video_latent -> VAEDecode` via ComfyUI's built-in `LTXVSeparateAVLatent` (skipping wasted 32 kHz `VAEDecodeAudio` in Pass 1 while keeping `audio_vae` loaded for Ref2VA + lip-sync conditioning).
2. **Exact Pika H3 Flex 6-Step Contract:** Uses `MiniMaxH3SigmaShift(shift_video=12.0, shift_audio=3.0)` + `pika_h3_flex_ref2va_v1_bf16.safetensors` (`strength=1.0`) + `KSamplerSelect(lcm)` + exact published `ManualSigmas`:
   `1.0, 0.972973, 0.923077, 0.8, 0.571429, 0.333333, 0.0` + `BasicGuider`.
3. **Live `/object_info` Auto-Adaptation (Zero Schema Crashes):**
   - Auto-detects whether the installed ComfyUI `MiniMaxH3ReferenceToVideo` build uses **0-based (`ref_image_0`)** or **1-based (`ref_image_1`)** `COMFY_AUTOGROW_V3` socket keys!
   - Wires built-in **`MiniMaxH3FunControlNetApply`** (exact 6+1 documented inputs, zero invalid keys) + `--disable-comfy-compiler` (fixes #16230).
   - Actively wires **2× T4 `Raylight`** (`RayInitializerAdvanced -> RayUNETLoader -> RayLoraLoader` when `RayUNETLoader` returns `MODEL`) OR falls back cleanly to single-GPU Turing FP16 exact execution (`star7code/minimax-h3-fp16-exact-star7`, `force_cast_weights=False`).
4. **Uniform `1920×1088` 24 fps Painted CGI Finish + Drop 4B Color Lock & Anti-OOM Batching:** Runs pre-upscale **`ColorMatchV2`** (`kijai/ComfyUI-KJNodes`, `mkl`, strength `0.50`, anchored to `frame0_SXX.png` or chained tail's last frame — zero cut-to-cut tint drift while preserving Act `#HEX` Color Scripts!), upscales safely via **`ImageUpscaleWithModelBatched(RealESRGAN_x2plus.pth, per_batch=8, precision=float16, downscale_ratio=0.72 on route_B_hero)`** on `route_A_relay`/fallback (preventing `175f`/`209f` 15 GB T4 OOMs; `H3RelayHires` is intentionally bypassed on 15 GB T4 because it requires a second DMAD LoRA + resident 21 GB H3 UNET at `1920×1088`), prepends exact `0.9167 s` (`22f`) silence to Pass-1 lip-sync WAVs on chained shots, keeps `AnimeCadence` **OFF**, `animesr_v1` **banned**, `nvfp4` **banned**, and deletes temp files immediately after each shot.

## Brutally Honest Kaggle 2× T4 Wall-Clock Timing Expectations
- **Cold Boot (once per Kaggle run):** ~3.5–5.5 min (single-pass PyTorch-shielded `uv`).
- **Stage-1 Living Assets (`job_assets_nodeB.json`, 0.5 MP `864×480`):** ~3–6 min per `124f` clip (~12–22 min total across 2× T4 for 2 leads × `split_124x2` + Wind-Test clips).
- **Act-1 2-Shot Pilot Gate (`--pilot`, 2 shots × 2 takes = 4 renders):** ~20–40 min total including boot & `1920×1088` finish pass.
- **Full Act (~10–12 shots × 2 takes = 20–24 renders in `--route hybrid`):** ~2.5–4.5 hours per Act with `Raylight` 2× T4 active (~4.5–6.5 hours on single-GPU CPU-offloaded `Star7` fallback; checkpointed per take to `/kaggle/working/` so completed takes survive disconnects).
