# Groq AI Toolkit

A single-page [Streamlit](https://streamlit.io) app with three tabs, all powered by the
[Groq](https://groq.com) API — fast, free-tier LLM inference.

| Tab | What it does | Model type |
|---|---|---|
| 🍎 Fruit Classifier | Upload a fruit photo → get a label, confidence score and reason | Groq vision model |
| 💬 Chatbot | Streaming multi-turn chat with an editable system prompt / personality | Groq text model |
| 📝 Text Summarizer | Summarize pasted text as a paragraph, bullet points, or one sentence | Groq text model |

> The classifier uses a pretrained multimodal LLM on Groq instead of a custom-trained CNN,
> so there's no dataset or training step — it just asks the model to classify the image.

---

## Prerequisites

- **Python 3.9 or higher** — [download here](https://www.python.org/downloads/)
- **A free Groq API key** — see [Getting a Groq API key](#getting-a-groq-api-key) below

---

## Getting a Groq API key

Groq's API has a free tier, no credit card required to start.

1. Go to **[console.groq.com](https://console.groq.com)** and sign up or sign in (Google/GitHub/email).
2. Once logged in, go to **[console.groq.com/keys](https://console.groq.com/keys)**.
3. Click **Create API Key**, give it a name (e.g. `groq-ai-toolkit`), and click **Submit**.
4. **Copy the key immediately** — it starts with `gsk_` and is only shown once. If you lose it,
   delete it from the dashboard and create a new one.
5. Keep it secret: don't paste it into chat, commit it to git, or share a screenshot that shows it.

Useful Groq reference links:

- [Groq Console](https://console.groq.com) — dashboard, API keys, usage
- [API quickstart](https://console.groq.com/docs/quickstart)
- [Available models](https://console.groq.com/docs/models) — model IDs change over time; if a
  model below is retired, pick a current one from this page
- [Rate limits](https://console.groq.com/docs/rate-limits) — the free tier has per-minute limits
- [Vision / image input docs](https://console.groq.com/docs/vision)
- [`groq` Python SDK on PyPI](https://pypi.org/project/groq/)

---

## Running it end to end

```bash
# 1. Go to the project folder
cd Projects

# 2. (Recommended) create and activate a virtual environment
python -m venv .venv

# Windows (PowerShell / cmd):
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API key — copy the example file and fill it in
#    Windows:
copy .env.example .env
#    macOS/Linux:
cp .env.example .env
```

Open the new `.env` file and set:

```
GROQ_API_KEY=gsk_your_real_key_here
```

(You can also skip the `.env` step and paste the key directly into the app's sidebar once it's
running — it just won't be remembered between restarts.)

```bash
# 5. Start the app
streamlit run app.py
```

Streamlit will open your browser automatically. If it doesn't, go to:

**http://localhost:8501**

To stop the app, press `Ctrl+C` in the terminal.

---

## Configuration

Set these in `.env` (or just change the dropdowns in the sidebar once the app is running —
the sidebar fetches the live list of models available to your account):

| Variable | Required | Default used by the app | Purpose |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | — | Your Groq API key |
| `GROQ_CHAT_MODEL` | No | `openai/gpt-oss-120b` | Preferred model for chat/summarizer tabs |
| `GROQ_VISION_MODEL` | No | `qwen/qwen3.8-27b` | Preferred model for the image classifier (must support image input) |

If a preferred model name isn't available on your account (Groq retires and adds models over
time), the app automatically falls back to the first available model in that category — it
won't crash, but check the sidebar to see which model actually got selected. The current list
of model IDs is always at [console.groq.com/docs/models](https://console.groq.com/docs/models).

---

## Troubleshooting

| Problem | Fix |
|---|---|
| **"GROQ_API_KEY not found"** | Add it to `.env` next to `app.py` and restart, or paste it into the sidebar. |
| **"Could not fetch models from Groq"** | Your key is likely invalid, revoked, or mistyped. Check [console.groq.com/keys](https://console.groq.com/keys). |
| **Classifier errors / bad predictions** | Confirm the selected vision model supports images (see [vision docs](https://console.groq.com/docs/vision)), and that the upload is JPG/PNG/WEBP. |
| **`model_not_found` / "model does not exist"** | Groq retired that model ID. Pick a current one from the sidebar dropdown or [the models page](https://console.groq.com/docs/models). |
| **Rate limit errors (429)** | Wait a moment — the free tier has per-minute request and token limits ([details](https://console.groq.com/docs/rate-limits)). |
| **Port 8501 already in use** | Run `streamlit run app.py --server.port 8502` and open that port instead. |

---

## Security notes

- **Never commit `.env`** — it holds your real API key. This folder has its own `.gitignore`
  that excludes it, but always double-check with `git status` before committing.
- If a key is ever exposed (committed, pasted in a chat, shared in a screenshot), revoke it
  immediately at [console.groq.com/keys](https://console.groq.com/keys) and create a new one.
- `.env.example` contains no real values and is safe to commit.
