# Kaggle Node A Audio Weights Layout (Additions to `studio-prep-audio-weights`)

Add these model files into your existing private **`studio-prep-audio-weights`** dataset under your **Node A** Kaggle account (mounted read-only at `/kaggle/input/studio-prep-audio-weights/` and symlinked into `/tmp/ComfyUI/models/` at runtime):

```text
studio-prep-audio-weights/
├── checkpoints/                                     # OPTION A (Single-file AIO — auto-detected!)
│   └── ace_step_1.5_turbo_aio.safetensors           # Official Comfy-Org ACE-Step 1.5 Turbo AIO
├── diffusion_models/                                # OPTION B (Split files — auto-detected!)
│   ├── acestep_v1.5_turbo.safetensors               # Official Comfy-Org ACE-Step 1.5 Turbo (8 steps, cfg=1.0; or acestep_v1.5_xl_turbo_bf16.safetensors)
│   └── ... (Drop 3A FLUX.2 Klein 9B + Qwen-Image 2.1 weights)
├── text_encoders/
│   ├── qwen_0.6b_ace15.safetensors                  # From Comfy-Org/ace_step_1.5_ComfyUI_files
│   ├── qwen_1.7b_ace15.safetensors                  # T4-optimal 1.7B LM (auto-detects qwen_4b_ace15.safetensors if present)
│   └── ... (Drop 3A text encoders)
├── vae/
│   ├── ace_1.5_vae.safetensors                      # Official ACE-Step 1.5 48 kHz stereo audio VAE (~322 MB)
│   └── ... (Drop 3A VAEs)
├── foley/                                           # Symlinked to /tmp/ComfyUI/models/foley/ (phazei/ComfyUI-HunyuanVideo-Foley)
│   ├── hunyuanvideo_foley_fp8_e4m3fn.safetensors    # T4-optimal <8 GB VRAM (from huggingface.co/phazei/HunyuanVideo-Foley; also accepts xl/fp16/bf16/.pth)
│   ├── vae_128d_48k_fp16.safetensors                # 48 kHz DAC-VAE (~743 MB; or vae_128d_48k.pth)
│   └── synchformer_state_dict_fp16.safetensors      # Frame-sync encoder (~475 MB; or synchformer_state_dict.pth)
└── hf_cache/                                        # OPTIONAL SPEEDUP: Pre-cached HF SigLIP2 + CLAP hub snapshots (saves ~30-60s every run!)
```

> **Important Comfy-Org Weight Source Warning:** Download ACE-Step 1.5 weights strictly from **`huggingface.co/Comfy-Org/ace_step_1.5_ComfyUI_files`** (either the single `ace_step_1.5_turbo_aio.safetensors` or the 4 split files — raw weights from `ACE-Step/Ace-Step1.5` crash ComfyUI's `DualCLIPLoader`).

## 6 Strictly Lossless T4 Speedups Built Into `nodeA_audio.ipynb` (Zero Accuracy Trade-Off)
1. **PyTorch-Shielded `uv` Install:** Strips bare `torch`/`torchvision`/`torchaudio` lines across ComfyUI core (`check=True`) and custom-node (`check=False`) requirements — prevents accidental 2.5 GB PyTorch redownloads over Kaggle's CUDA wheel and cuts boot time to **~1.5–2.5 min**.
2. **Overlapped 4-vCPU Pre-Splicing During ComfyUI Boot:** Runs 4-worker FFmpeg multi-take 24 fps pre-splicing **concurrently while ComfyUI servers start up**, writing single-segment cuts directly to `/tmp/ComfyUI/input/` with zero extra disk copy — eliminates **~15–25 s** of idle GPU wait.
3. **Optional Local `hf_cache/` Symlink + Race-Free `HunyuanDependenciesLoader` Barrier:** Pre-populates `/tmp/huggingface/hub/` from `studio-prep-audio-weights/hf_cache/` when present (saves **~30–60 s** of SigLIP2/CLAP downloads), and synchronizes GPU 0's first `HunyuanDependenciesLoader` load before GPU 1 steals Foley (even on short-film BGM or `skip_bgm: true`) so two processes never race on the HF cache.
4. **Parallel GPU 0 (Foley) || GPU 1 (ACE-Step 1.5 BGM -> Dynamic Work-Stealing):** GPU 1 generates `bgm_master.wav` ONCE (~45–90 s), calls `/free`, and immediately joins GPU 0 draining remaining Foley shots (**~45% faster** overall, bit-identical seeds!).
5. **DynamicVRAM + `--cache-classic` + Resident Hot-VRAM (`force_offload=False`) + `--fp32-vae` Turing Guard:** Keeps HunyuanVideo-Foley FP8/FP16 (<8 GB VRAM) and loaders warm across all 28–36 clips (with explicit `/free` after ACE-Step 1.5 BGM), while `--fp32-vae` eliminates Turing `VAEDecodeAudio` half-precision crashes.
6. **Exact `audio_trim_in_sec` Leading Alignment + `+0.25 s` J/L Tail + Silent-Stem Guard + Stem-4 12.0 s Location Room-Tone Loops (`ambience_{LOC_ID}.wav`, ~20 s/location, zero extra weights!).**

## Brutally Honest Kaggle 2× T4 Wall-Clock Budget (Full 2–5 Minute Film)
- **Cold Boot + Weight Staging + Overlapped 4-vCPU Pre-Splicing:** **~3.0–4.5 min** (both GPUs start rendering the instant servers come online).
- **ACE-Step 1.5 Continuous Score (2–5 min track, 8 steps Turbo, GPU 1):** **~1.0–2.0 min** (completely hidden behind Foley!).
- **HunyuanVideo-Foley (~22–36 shots × 5.17 s + location ambience loops, 50 steps Euler across BOTH T4s after BGM finishes):** ~20–35 s/clip/GPU -> **~5.5–10.5 min** total across both T4s.
- **Total Phase-4 Audio Run (Once Per Entire Film):** **~9–15 minutes total** (< 1% of weekly Node A quota).
