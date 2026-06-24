import os
import tempfile
import zipfile
import json
from pathlib import Path

import gradio as gr
from openai import OpenAI

from utils import encode_image, parse_llm_response, create_zip
from prompts import SYSTEM_PROMPT_DEFAULT

# ---------------------------------------------------------------------------
# Inference function
# ---------------------------------------------------------------------------
def generate_scaffold(language: str, text_desc: str, image, system_prompt: str):
    """Main generation function. Returns (file_path, preview_text)."""
    # 1. API key check
    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        return None, "⚠️ Set OPENAI_API_KEY in this Space's secrets to enable inference."

    # 2. Build user content
    user_content = []
    user_content.append({
        "type": "text",
        "text": f"Language: {language}\n\nDescription:\n{text_desc}" if text_desc else f"Language: {language}"
    })

    if image is not None:
        # image is a PIL Image (from Gradio upload)
        b64 = encode_image(image)
        user_content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{b64}"}
        })

    if not text_desc and image is None:
        return None, "Please provide either a text description or upload an architecture diagram."

    # 3. Call OpenAI
    try:
        client = OpenAI(api_key=openai_api_key)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        raw = resp.choices[0].message.content
    except Exception as e:
        return None, f"API call failed: {str(e)}"

    # 4. Parse response and create zip
    parsed = parse_llm_response(raw)
    if parsed is None:
        # fallback: return raw text as a .txt file
        tmpdir = tempfile.mkdtemp()
        fallback_path = Path(tmpdir) / "generated_scaffold.txt"
        fallback_path.write_text(raw, encoding="utf-8")
        return str(fallback_path), f"⚠️ Could not parse LLM output as JSON. Raw response saved as .txt file."

    zip_path = create_zip(parsed)
    preview = "✅ Scaffold generated! Download the zip file below.\n\n"
    preview += "Files included:\n"
    for fpath in sorted(parsed.keys()):
        preview += f"  - {fpath}\n"
    return zip_path, preview


# ---------------------------------------------------------------------------
# Build the Gradio interface
# ---------------------------------------------------------------------------
with gr.Blocks(title="Arch2Code - Boilerplate Generator") as demo:
    gr.Markdown("# 🏗️ Arch2Code\nGenerate starter code scaffolding from architecture sketches or prose specs. Upload a whiteboard photo or paste a description, pick your language, and get a downloadable project template.")

    with gr.Row():
        with gr.Column(scale=1):
            lang_dropdown = gr.Dropdown(
                choices=["Python", "JavaScript", "TypeScript", "Go", "Rust", "Java", "C#", "Ruby"],
                value="Python",
                label="Target Language"
            )
            system_prompt_box = gr.Textbox(
                label="System Prompt (optional)",
                value=SYSTEM_PROMPT_DEFAULT,
                lines=4,
                info="Edit the instruction given to the LLM to fine-tune generation."
            )
        with gr.Column(scale=2):
            text_input = gr.Textbox(
                label="Text Description",
                placeholder="Describe your project structure, modules, and relationships...",
                lines=4
            )
            image_input = gr.Image(
                label="Architecture Diagram (optional)",
                type="pil",
                sources=["upload", "clipboard"]
            )

    generate_btn = gr.Button("🚀 Generate Scaffold", variant="primary")

    with gr.Row():
        file_output = gr.File(label="Download Scaffold (.zip)")
        preview_output = gr.Textbox(label="Preview", lines=8, interactive=False)

    # Examples
    gr.Examples(
        examples=[
            ["Python", "A Flask web app with SQLite database, user authentication, and a REST API for todos.", None],
            ["TypeScript", "A React frontend with a Node.js Express backend, MongoDB, and GraphQL API. Include folder structure for components, pages, services, and models.", None],
            ["Go", "A CLI tool that reads CSV files, processes data, and outputs JSON. Use a main.go, a parser package, and a writer package.", None],
        ],
        inputs=[lang_dropdown, text_input, image_input],
        outputs=[file_output, preview_output],
        fn=generate_scaffold,
        cache_examples=False,
        label="Try these examples"
    )

    generate_btn.click(
        fn=generate_scaffold,
        inputs=[lang_dropdown, text_input, image_input, system_prompt_box],
        outputs=[file_output, preview_output]
    )

if __name__ == "__main__":
    demo.launch()
# recheck this
# trying
# good enough
# nudge
# adjust
