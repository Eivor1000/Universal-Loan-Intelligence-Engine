import base64
import io
import json
import os

import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from PIL import Image

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

API_KEY = os.getenv("GROQ_API_KEY", "").strip()
PREFERRED_CHAT = [os.getenv("GROQ_CHAT_MODEL", ""), "openai/gpt-oss-120b", "llama-3.3-70b-versatile", "openai/gpt-oss-20b"]
PREFERRED_VISION = [os.getenv("GROQ_VISION_MODEL", ""), "qwen/qwen3.8-27b", "meta-llama/llama-4-scout-17b-16e-instruct"]
NON_CHAT_HINTS = ("whisper", "tts", "guard", "playai", "orpheus", "embed", "distil-whisper")
FRUIT_CLASSES = ["apple", "banana", "orange", "grapes", "strawberry", "mango", "pineapple", "watermelon", "other"]

st.set_page_config(page_title="Groq AI Toolkit", page_icon="⚡", layout="centered")
st.title("⚡ Groq AI Toolkit")
st.caption("Fruit classifier, chatbot and text summarizer, all powered by Groq.")

# ---------- Sidebar: configuration ----------
@st.cache_resource(show_spinner=False)
def get_client(key: str) -> Groq:
    return Groq(api_key=key)


@st.cache_data(show_spinner=False, ttl=600)
def list_models(key: str) -> list[str]:
    return sorted(m.id for m in get_client(key).models.list().data)


def pick(preferred: list[str], available: list[str]) -> int:
    for p in preferred:
        if p and p in available:
            return available.index(p)
    return 0


def client_or_stop() -> Groq:
    return get_client(API_KEY)


if not API_KEY:
    st.error("GROQ_API_KEY not found. Add it to the `.env` file next to app.py and restart.")
    st.stop()

try:
    all_models = list_models(API_KEY)
except Exception as e:
    st.error(f"Could not fetch models from Groq (check the API key in .env): {e}")
    st.stop()

text_models = [m for m in all_models if not any(h in m for h in NON_CHAT_HINTS)] or all_models
vision_candidates = [m for m in text_models if "llama-4" in m or "vision" in m or "qwen" in m] or text_models

with st.sidebar:
    st.header("Settings")
    st.caption("API key loaded from .env ✅")
    chat_model = st.selectbox("Text model", text_models, index=pick(PREFERRED_CHAT, text_models))
    vision_model = st.selectbox("Vision model", vision_candidates, index=pick(PREFERRED_VISION, vision_candidates))
    st.caption("Models are fetched live from your Groq account.")


def image_to_data_url(file) -> str:
    img = Image.open(file).convert("RGB")
    img.thumbnail((1024, 1024))  # keeps the request well under Groq's image size limit
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


tab_img, tab_chat, tab_sum = st.tabs(["🍎 Fruit Classifier", "💬 Chatbot", "📝 Text Summarizer"])

# ---------- Tab 1: image classifier ----------
with tab_img:
    st.subheader("Fruit image classifier")
    st.write("Upload a photo of a fruit and a Groq vision model will classify it.")
    upload = st.file_uploader("Fruit image", type=["jpg", "jpeg", "png", "webp"])

    if upload:
        st.image(upload, width=320)
        if st.button("Classify", type="primary"):
            client = client_or_stop()
            prompt = (
                "Classify the main fruit in this image. Choose the label from: "
                f"{', '.join(FRUIT_CLASSES)}. Use 'other' if it is not one of these fruits "
                "or there is no fruit. Reply ONLY with JSON: "
                '{"label": str, "confidence": number between 0 and 1, "reason": short string}'
            )
            try:
                with st.spinner("Analysing image..."):
                    resp = client.chat.completions.create(
                        model=vision_model,
                        messages=[
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt},
                                    {"type": "image_url", "image_url": {"url": image_to_data_url(upload)}},
                                ],
                            }
                        ],
                        temperature=0,
                        response_format={"type": "json_object"},
                    )
                result = json.loads(resp.choices[0].message.content)
                st.success(f"Prediction: **{str(result.get('label', 'unknown')).title()}**")
                conf = float(result.get("confidence", 0))
                st.progress(min(max(conf, 0.0), 1.0), text=f"Confidence: {conf:.0%}")
                st.write(result.get("reason", ""))
            except Exception as e:
                st.error(f"Classification failed: {e}")

# ---------- Tab 2: chatbot ----------
with tab_chat:
    st.subheader("Chatbot")
    system_prompt = st.text_input(
        "Personality", value="You are a friendly, concise assistant.", key="sys_prompt"
    )
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if st.button("Clear conversation"):
        st.session_state.messages = []

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if user_msg := st.chat_input("Say something..."):
        client = client_or_stop()
        st.session_state.messages.append({"role": "user", "content": user_msg})
        with st.chat_message("user"):
            st.markdown(user_msg)

        with st.chat_message("assistant"):
            try:
                stream = client.chat.completions.create(
                    model=chat_model,
                    messages=[{"role": "system", "content": system_prompt}] + st.session_state.messages,
                    stream=True,
                )
                reply = st.write_stream(
                    chunk.choices[0].delta.content or "" for chunk in stream
                )
                st.session_state.messages.append({"role": "assistant", "content": reply})
            except Exception as e:
                st.error(f"Chat failed: {e}")
                st.session_state.messages.pop()

# ---------- Tab 3: text summarizer ----------
with tab_sum:
    st.subheader("Text summarizer")
    text = st.text_area("Paste the text to summarize", height=250)
    col1, col2 = st.columns(2)
    style = col1.selectbox("Format", ["Short paragraph", "Bullet points", "One sentence"])
    length = col2.select_slider("Length", ["Very short", "Short", "Medium"], value="Short")

    if st.button("Summarize", type="primary"):
        if len(text.split()) < 30:
            st.warning("Please paste at least ~30 words so there is something to summarize.")
        else:
            client = client_or_stop()
            try:
                with st.spinner("Summarizing..."):
                    resp = client.chat.completions.create(
                        model=chat_model,
                        messages=[
                            {
                                "role": "system",
                                "content": "You summarize text faithfully without adding facts that are not in it.",
                            },
                            {
                                "role": "user",
                                "content": f"Summarize the text below. Format: {style}. Length: {length}.\n\n{text}",
                            },
                        ],
                        temperature=0.3,
                    )
                summary = resp.choices[0].message.content
                st.markdown("### Summary")
                st.write(summary)
                st.caption(f"{len(text.split())} words → {len(summary.split())} words")
            except Exception as e:
                st.error(f"Summarization failed: {e}")
