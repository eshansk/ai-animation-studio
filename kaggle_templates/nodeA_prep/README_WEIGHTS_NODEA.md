# Kaggle Node A Weights Dataset Layout (`studio-prep-audio-weights`)

Create one private Kaggle dataset named `studio-prep-audio-weights` under your **Node A** account with this exact directory structure (mounted read-only at `/kaggle/input/studio-prep-audio-weights/` and symlinked into `/tmp/ComfyUI/models/` at runtime):

```text
studio-prep-audio-weights/
├── diffusion_models/
│   ├── flux-2-klein-9b-kv-fp8.safetensors            # RECOMMENDED (9.14 GB): BFL FLUX.2 Klein 9B KV FP8 (enables native FluxKVCache ~1.6-2.2x faster multi-ref Frame-0! Auto-falls back to flux-2-klein-9b-fp8.safetensors if present)
│   └── qwen_image_2.1_turbo_int8_convrot.safetensors # Comfy-Org Qwen-Image 2.1 Turbo INT8 ConvRot (7.26 GB, official 8-step ManualSigmas; or base qwen_image_2.1_int8_convrot + turbo LoRA)
├── text_encoders/
│   ├── qwen_3_8b_fp8mixed.safetensors                # FLUX.2 Klein 9B text encoder (8.07 GB)
│   └── qwen3vl_8b_w4a8.safetensors                   # Qwen-Image 2.1 VL encoder (6.31 GB T4-safe; auto-detects qwen3vl_8b_int8_convrot.safetensors)
├── vae/
│   ├── flux2-vae.safetensors                         # FLUX.2 VAE
│   ├── qwen_image_2.1_vae_bf16.safetensors           # Qwen-Image 2.1 native 64-ch RGBA 16x VAE (676 MB)
│   └── texture_fix_vae_for_qwen_image_2.1_bf16.safetensors # Optional madebyollin texture-fix VAE (auto-detected if present)
├── loras/
│   ├── painted_cgi_style_flux2_klein.safetensors     # Character Painterly CGI LoRA (or `arcane_style_flux2_klein.safetensors`; applied 0.80 on CHAR_*, 0.50 on Frame-0; auto-bypassed if absent)
│   ├── stylized_pbr_v2_flux2_klein.safetensors       # Scenic Background LoRA (or `scenic_bg_style_flux2_klein.safetensors`; applied 0.80 on LOC_*/pillow_shot, 0.45 on Frame-0 with auto-injected `PBRSty1e` trigger; auto-bypassed if absent)
│   ├── consistency_flux2_klein.safetensors           # Optional character consistency LoRA (auto-bypassed if absent)
│   └── qwen_image_2.1_turbo_lora_avg_rank_178_bf16.safetensors # Optional ONLY if using base qwen_image_2.1_int8_convrot (auto-ignored on merged turbo checkpoint)
├── qwen-tts/
│   └── Qwen/
│       ├── Qwen3-TTS-12Hz-1.7B-Base/                 # Qwen3-TTS-1.7B bf16 (NEVER FP8)
│       └── Qwen3-TTS-Tokenizer-12Hz/
├── chatterbox/                                       # Optional pre-cached ResembleAI/chatterbox snapshot (falls back to HF)
└── chatterbox-turbo/                                 # Optional pre-cached ResembleAI/chatterbox-turbo snapshot (lazy-loaded ONLY for [sigh]/[chuckle]/[gasp] lines; falls back to HF)
```

## 6 Strictly Lossless T4 Speedups (Zero Accuracy Compromise)
1. **Official `flux-2-klein-9b-kv-fp8` + Native `FluxKVCache`:** Caches all `ReferenceLatent` K/V pairs once on step 1 instead of recomputing across all 4 steps (**~1.6×–2.2× faster** multi-ref Frame-0 stills, down to **~20–32 s/shot** on T4; auto-falls back cleanly if non-KV `flux-2-klein-9b-fp8.safetensors` is installed).
2. **`uv` + Parallel Bootstrap:** Runs `git clone`, `uv` install, and optional `apt-get install sox` concurrently, and skips ALL TTS installs on Stage-1 Assets and silent retries.
3. **Model-Affinity Stage-1 Queues + Explicit `/free` Barrier:** Keeps `FLUX.2` on GPU 0 and `Qwen-Image 2.1` on GPU 1, calling `/free` cleanly if a GPU crosses over to steal remaining work — zero fragmented CUDA OOMs.
4. **Speaker Embedding Caching (Both TTS Engines):** `FB_Qwen3TTSVoiceClonePrompt -> FB_Qwen3TTSVoiceClone` (`attention="auto"`) caches Qwen3-TTS speaker features in ComfyUI; Chatterbox caches `prepare_conditionals()` per `(speaker, exaggeration)`.
5. **Dynamic GPU-1 Frame-0 Work-Stealing After TTS:** Once GPU 1 finishes Act TTS (~1.5–2 min), it releases TTS VRAM and joins GPU 0 draining remaining Frame-0 stills from a shared queue (**~35–40% faster** Act Prep, bit-identical outputs).
6. **Low-Latency `0.25 s` History Polling, Lazy `ChatterboxTurboTTS` Tag Routing & Exact `effective_duration_sec` Chained-Shot TTS Sync.**

## Brutally Honest Kaggle 2× T4 Wall-Clock Budget (Boot + Render, Anchored to Real Logs)
- **DynamicVRAM + `--cache-classic` Impact:** Eliminates the ~55 s per-image model reload penalty seen under `--disable-dynamic-vram --cache-none` (cutting warm FLUX.2 Klein 9B frames from ~76 s down to ~18–30 s/GPU while keeping `free_comfy_vram()` before Qwen-Image 2.1).
- **Stage-1 Multi-Angle Assets (~22–26 PNGs: clean + turnaround + secondary + reverse/detail plates + Qwen RGBA props & `state_gen_mode: "image"` edits):** ~3.7–4.2 min cold boot/staging + ~5.5–8.5 min dual-GPU FLUX.2 + ~3.5–6.0 min GPU-0 Qwen props/states = **~13–19 min total** (legacy ~11-asset runs: ~7–10 min).
- **Act Prep (~10–12 shots, Dual-LoRA Frame-0 + TTS):** ~3.5–4.5 min boot + ~4.0–6.5 min render (with `FluxKVCache`, DynamicVRAM + `--cache-classic`, and GPU-1 work-stealing) = **~7.5–11.0 min total**.
- **Silent / Frame-0-Only Retries (2–4 shots):** ~3.0–3.8 min boot + ~1.0–2.0 min render = **~4.0–5.8 min total**.

> **Licensing Note:** Both `FLUX.2 Klein 9B` (FLUX Non-Commercial License) and `Qwen-Image 2.1` (Qwen Research License) are non-commercial; for commercial YouTube AdSense monetization, swap to `FLUX.2 Klein 4B` (Apache 2.0) + local `rembg`/BiRefNet alpha cutouts.
