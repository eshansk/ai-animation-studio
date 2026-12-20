# Local C++20 Box-Layout Previs Contract (Replaces Legacy Blender/Chinese Spec)

- **Engine:** `cpp_engine/rasterizer.cpp` + `cpp_engine/camera_presets.h` (C++20 OpenMP -> `ffmpeg` `libx264`). Zero Blender, zero rigged stick skeletons.
- **Stand-Ins:** Color-coded 3D bounding boxes (`ORANGE`=Lead A, `BLUE`=Lead B, `BLACK`/`WHITE`=rivals, `RED`=crowd, `PURPLE`=trigger extra, `GREEN`/`PINK`=hero prop/vehicle).
- **Outputs per C++-tagged shot (`cpp_layout` or `cpp_choreo_dump`):**
  1. `layout_{shot_id}.mp4` (color-coded 3D boxes + environment)
  2. `env_depth_{shot_id}.mp4` / `env_wire_{shot_id}.mp4` (characters hidden; includes dark foreground silhouette framing)
  3. `placement_map_{shot_id}.png` (2D color-dot map whenever 3+ characters overlap)
  4. `contact_sheet_{shot_id}.png` (6 evenly spaced frames for pre-Kaggle visual QC)
- **Camera Contract:** Camera moves and lens rationale come from `.agents/skills/shot-director`, mapped to universal primitives (`static`, `dolly`, `truck`, `pedestal`, `pan`, `tilt`, `orbit`, `crane`, `tracking`, `whip_pan`, `crash_zoom`, `handheld_drift`, `custom_keyframes`) and exact `lens_mm <-> diagonal FOV` math (36mm full-frame).
