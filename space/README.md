---
title: FosholGhori model service
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
license: mit
short_description: Embeddings and cited answers for FosholGhori
---

Model service for the FosholGhori web app.

- `/embed` runs intfloat/multilingual-e5-small on the CPU (no GPU decorator, no ZeroGPU quota).
- `/answer` runs the Qwen3.5 model named by the `MODEL_ID` variable on ZeroGPU with thinking mode off.

Variables: `MODEL_ID` (Qwen/Qwen3.5-9B or Qwen/Qwen3.5-4B), `MAX_NEW_TOKENS` (default 512), `GPU_DURATION` (seconds, default 60).
