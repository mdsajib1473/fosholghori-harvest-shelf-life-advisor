"""
FosholGhori model Space (Hugging Face, Gradio SDK, ZeroGPU).

Two API endpoints, called from the Django app with gradio_client:

/embed   CPU only, no GPU decorator, so it uses no ZeroGPU quota. Returns the
         384 dimension multilingual-e5-small vector for "query: " or
         "passage: " text, unit length.
/answer  GPU decorated with a short duration. Runs the Qwen3.5 model set by
         MODEL_ID with thinking mode turned off and returns the model's text,
         which the Django app parses as JSON and validates.

Environment variables (Space settings): MODEL_ID (default Qwen/Qwen3.5-9B,
or Qwen/Qwen3.5-4B), EMBED_MODEL_ID, MAX_NEW_TOKENS, GPU_DURATION.
"""

import json
import os

import gradio as gr
import spaces
import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForMultimodalLM, AutoProcessor

MODEL_ID = os.environ.get("MODEL_ID", "Qwen/Qwen3.5-9B")
EMBED_MODEL_ID = os.environ.get("EMBED_MODEL_ID", "intfloat/multilingual-e5-small")
MAX_NEW_TOKENS = int(os.environ.get("MAX_NEW_TOKENS", "512"))
GPU_DURATION = int(os.environ.get("GPU_DURATION", "60"))
MAX_INPUT_CHARS = 24000

# The embedder stays on the CPU. Embedding never enters a @spaces.GPU function.
embedder = SentenceTransformer(EMBED_MODEL_ID, device="cpu")

# ZeroGPU: load once and place on cuda at module level; the GPU is attached
# only while a @spaces.GPU function runs.
processor = AutoProcessor.from_pretrained(MODEL_ID)
model = AutoModelForMultimodalLM.from_pretrained(MODEL_ID, dtype=torch.bfloat16)
model.to("cuda")
model.eval()


def embed(text: str, mode: str) -> list[float]:
    """E5 embedding on the CPU. mode is "query" or "passage"; the prefix is added here."""
    if mode not in ("query", "passage"):
        raise gr.Error("mode must be query or passage")
    if not text or len(text) > MAX_INPUT_CHARS:
        raise gr.Error("text is empty or too long")
    vector = embedder.encode([f"{mode}: {text}"], normalize_embeddings=True, show_progress_bar=False)[0]
    return [float(x) for x in vector]


def to_chat(messages: list[dict]) -> list[dict]:
    """Plain {"role", "content": str} messages into the processor's text content format."""
    chat = []
    for m in messages:
        if m.get("role") not in ("system", "user", "assistant") or not isinstance(m.get("content"), str):
            raise gr.Error("each message needs a role and text content")
        chat.append({"role": m["role"], "content": [{"type": "text", "text": m["content"]}]})
    return chat


@spaces.GPU(duration=GPU_DURATION)
def answer(messages_json: str, language: str) -> str:
    """
    Generate with thinking off and greedy decoding. Returns the raw text; the
    caller asked for a JSON object and validates it (a malformed reply is a
    provider failure on the Django side).
    """
    if len(messages_json) > MAX_INPUT_CHARS:
        raise gr.Error("prompt too long")
    if language not in ("bn", "en"):
        raise gr.Error("language must be bn or en")
    chat = to_chat(json.loads(messages_json))
    inputs = processor.apply_chat_template(
        chat,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
        enable_thinking=False,
    ).to(model.device)
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS, do_sample=False)
    new_tokens = output[0][inputs["input_ids"].shape[-1] :]
    return processor.decode(new_tokens, skip_special_tokens=True).strip()


with gr.Blocks(title="FosholGhori model service") as demo:
    gr.Markdown(
        "Model service for FosholGhori. The web app calls `/embed` (CPU) and `/answer` (ZeroGPU). "
        f"Answer model: `{MODEL_ID}`. Embedding model: `{EMBED_MODEL_ID}`."
    )
    with gr.Tab("embed"):
        embed_text = gr.Textbox(label="text")
        embed_mode = gr.Radio(["query", "passage"], value="query", label="mode")
        embed_out = gr.JSON(label="vector")
        gr.Button("Embed").click(embed, [embed_text, embed_mode], embed_out, api_name="embed")
    with gr.Tab("answer"):
        answer_messages = gr.Textbox(label="messages (JSON list of role and content)", lines=8)
        answer_language = gr.Radio(["bn", "en"], value="en", label="language")
        answer_out = gr.Textbox(label="model output", lines=8)
        gr.Button("Answer").click(answer, [answer_messages, answer_language], answer_out, api_name="answer")

demo.queue(max_size=16).launch()
