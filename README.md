# Universal Loan Intelligence Engine

> NatWest Group — Code for Purpose India Hackathon 2025–2026

---

## Overview

The Universal Loan Intelligence Engine is an AI-powered multi-document analysis platform built for NatWest's corporate and commercial lending division. It automates the end-to-end loan review process — from PDF document ingestion to final risk recommendation — across all major corporate loan types. It accepts financial statement PDFs, a loan agreement, and optional supporting documents for any corporate borrower, automatically identifies the loan type, runs a full credit assessment, applies specialist verification checks where required, and delivers a professional cited credit memo in under 60 seconds.

**Problem solved:** Credit analysts at NatWest currently spend 2–3 working days per application manually extracting financial figures from PDFs, calculating ratios in spreadsheets, sourcing sector benchmarks, reading loan agreements, verifying ESG claims, and writing a structured credit memo. This system eliminates that manual work end-to-end.

**Intended users:** Credit analysts and relationship managers at NatWest reviewing corporate loan applications.

---

## Features

The following features are implemented and working:

- **Multi-document upload interface** — drag-and-drop UI with labelled slots for Financial Statements (up to 3 PDFs), Loan Agreement (1 PDF, required), Supporting Document (1 PDF, optional), and Portfolio CSV (optional)
- **Automated PDF text and table extraction** — extracts full text and tables from every page using pdfplumber, with page-number metadata preserved on every element
- **LLM-based financial data extraction** — extracts 18 defined financial metrics across up to 3 reporting years, with a mandatory page citation for every figure; values that cannot be cited are returned as `null`, never estimated
- **Fixed metric dictionary** — 18 financial terms (Revenue, EBITDA, Net Debt, Interest Expense, Capex, etc.) are defined once and injected into every extraction prompt, ensuring semantic consistency across years and documents
- **Loan type classification** — reads the loan agreement and classifies it into one of 7 types: General Corporate, Green Loan, Social Loan, Real Estate, Trade Finance, SME, or Infrastructure — with the clause reference cited in the output
- **Ratio engine** — pure arithmetic calculation (no LLM) of 10 financial ratios: Debt/EBITDA, Net Debt/EBITDA, Interest Coverage, Current Ratio, FCF Conversion, Gross Margin, EBITDA Margin, Debtor Days, Creditor Days, and Inventory Days
- **Trend analysis and red flag detection** — each ratio is tracked across all available years; deteriorating trends trigger `RED_FLAG` or `WATCH` status with defined thresholds
- **Sector benchmarking** — each ratio compared against Damodaran Online sector medians and 75th percentiles across 10 sectors (Manufacturing, Retail, Technology, Real Estate, Healthcare, Energy, Transport, Construction, Financial Services, Agriculture)
- **Green loan verification module** — activated for Green Loans only; extracts all ESG claims from the sustainability report, checks each against EU Taxonomy technical screening criteria, cross-references monetary claims against financial data, and checks covenant adequacy in the loan agreement
- **Contradiction detection** — identifies mathematical impossibilities between ESG report claims and financial statement data (e.g., a claimed capital investment exceeding total reported capex for that year)
- **Social loan verification module** — activated for Social Loans only; extracts social outcome claims, cross-references financial allocations, and checks each claim for a binding loan covenant
- **Greenwashing risk rating** — produces a HIGH / MEDIUM / LOW greenwashing risk rating based on the proportion of flagged, unverifiable, and fails-taxonomy claims
- **Automated credit memo generation** — 9-section professional report (Executive Summary, Borrower Overview, Financial Performance, Leverage, Liquidity, Debt Service, Specialist Findings, Key Risks, Recommendation) with every number cited to exact document, page, and section
- **Overall risk rating logic** — computed arithmetically before report generation: 2+ RED_FLAG ratios → HIGH RISK; HIGH greenwashing risk escalates the overall rating by one level
- **RAG-based conversational Q&A** — chat interface grounded exclusively in uploaded document content via ChromaDB; the system cannot answer from general training knowledge and says so explicitly when information is not in the documents
- **Live pipeline progress via SSE** — Server-Sent Events stream shows each of 6 pipeline stages completing in real time in the frontend
- **Session isolation** — every upload session has its own UUID-keyed temp directory and ChromaDB collection; results from one session cannot affect another

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend language | Python 3.10+ |
| Backend framework | FastAPI |
| LLM | Groq (`llama-3.3-70b-versatile`) via `groq` Python SDK |
| PDF extraction | pdfplumber, PyMuPDF (pymupdf) |
| Vector database | ChromaDB (local persistent mode) |
| Embeddings | sentence-transformers (`all-MiniLM-L6-v2`) |
| Data processing | pandas, numpy |
| Environment config | python-dotenv |
| Real-time streaming | sse-starlette (Server-Sent Events) |
| Frontend framework | React 18 + Vite |
| Frontend styling | Tailwind CSS, @tailwindcss/typography |
| HTTP client | Axios |
| Icons | lucide-react |
| Sector benchmark data | Damodaran Online (NYU Stern) — static JSON file |

---

## Install and Run Instructions

### Prerequisites

- Python 3.10 or higher
- Node.js 18 or higher
- A Groq API key (free at [console.groq.com](https://console.groq.com))

### 1. Clone the repository

```bash
git clone <repository-url>
cd loan-intelligence-engine
```

### 2. Set up the backend

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

Open `.env` and set:

```
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

Get a free Groq API key at https://console.groq.com. Do not commit your `.env` file. It is already listed in `.gitignore`. Never include real API keys in any committed file.

### 4. Start the backend server

```bash
cd backend
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`. Verify it is running:

```bash
curl http://localhost:8000/health
# Expected response: {"status": "ok"}
```

### 5. Set up and start the frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:5173`.

---

## Usage Examples

### Running a full loan analysis

1. Open `http://localhost:5173` in your browser.
2. Drag and drop files into the labelled upload slots:
   - **Financial Statements** — annual report PDFs (1–3 years)
   - **Loan Agreement** — the loan agreement PDF (required)
   - **Supporting Document** — ESG report, valuation report, etc. (optional)
3. Click **Run Analysis**.
4. Watch the live pipeline progress through 6 stages.
5. The completed risk report opens automatically when processing is done.
6. Use the chat panel on the right to ask questions about the report.

### Example API calls

**Health check:**

```bash
curl http://localhost:8000/health
```

**Upload documents:**

```bash
curl -X POST http://localhost:8000/api/upload \
  -F "files=@annual_report_2023.pdf" \
  -F "files=@loan_agreement.pdf"
```

Response:

```json
{ "session_id": "3f7a1c2e-8b4d-4e9f-a012-bc3d4e5f6a7b" }
```

**Fetch pipeline results after processing:**

```bash
curl http://localhost:8000/api/pipeline/results/3f7a1c2e-8b4d-4e9f-a012-bc3d4e5f6a7b
```

**Send a chat question:**

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "3f7a1c2e-8b4d-4e9f-a012-bc3d4e5f6a7b", "question": "Why is interest coverage declining?", "conversation_history": []}'
```

### Sample ratio output

```json
{
  "ratio_name": "Debt/EBITDA",
  "values": { "2021": 3.2, "2022": 4.1, "2023": 5.2 },
  "trend": "DETERIORATING",
  "risk_flag": "RED_FLAG",
  "threshold": 4.0,
  "sector_median": 3.1,
  "benchmark_context": "5.2x is above the Manufacturing sector median of 3.1x and above the 75th percentile of 4.8x",
  "input_citations": {
    "debt_source": "Annual Report 2023, Page 58, Balance Sheet",
    "ebitda_source": "Annual Report 2023, Page 42, Income Statement"
  }
}
```

---

## Architecture Notes

The system is a monorepo with a Python FastAPI backend and a React frontend.

```
loan-intelligence-engine/
├── backend/
│   ├── main.py                        # FastAPI entry point, CORS, router mounts
│   ├── routers/
│   │   ├── upload.py                  # Document upload and session creation
│   │   ├── pipeline.py                # Pipeline orchestration and SSE streaming
│   │   └── chat.py                    # RAG-based Q&A endpoint
│   ├── services/
│   │   ├── pdf_extractor.py           # pdfplumber PDF text and table extraction
│   │   ├── financial_extractor.py     # LLM-based financial data extraction
│   │   ├── loan_classifier.py         # LLM-based loan type classification
│   │   ├── ratio_engine.py            # Pure arithmetic ratio calculation
│   │   ├── benchmark_loader.py        # Damodaran sector benchmark loader
│   │   ├── green_verifier.py          # EU Taxonomy claim verification
│   │   ├── social_verifier.py         # Social loan KPI verification
│   │   ├── report_generator.py        # LLM credit memo generation
│   │   ├── vector_store.py            # ChromaDB embedding and retrieval
│   │   └── contradiction_detector.py  # Cross-document contradiction logic
│   ├── models/
│   │   ├── financial_schema.py        # Pydantic models for financial data
│   │   ├── loan_schema.py             # Pydantic models for loan classification
│   │   └── report_schema.py           # Pydantic models for report output
│   ├── constants/
│   │   ├── metric_dictionary.py       # Fixed definitions for all 18 financial terms
│   │   ├── ratio_thresholds.py        # Red flag thresholds per ratio
│   │   └── eu_taxonomy_rules.py       # EU Taxonomy technical screening criteria
│   ├── data/
│   │   └── benchmarks.json            # Damodaran sector benchmark data (static)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── pages/
│   │   │   ├── UploadPage.jsx
│   │   │   ├── ProcessingPage.jsx
│   │   │   └── ReportPage.jsx
│   │   ├── components/
│   │   │   ├── DocumentDropzone.jsx
│   │   │   ├── PipelineProgress.jsx
│   │   │   ├── RatioCard.jsx
│   │   │   ├── RiskBadge.jsx
│   │   │   ├── GreenClaimsTable.jsx
│   │   │   ├── ErrorBoundary.jsx
│   │   │   └── ChatInterface.jsx
│   │   └── services/
│   │       └── api.js
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── .env.example
├── .gitignore
└── README.md
```

**Key design decisions:**

- **Ratio engine is LLM-free** — all 10 ratios and trend analysis are computed arithmetically in Python. LLMs are used only for extraction and narrative generation, not calculation.
- **Citation chain** — the extraction stage requires a page number for every figure. The ratio engine stores source citations from both input figures. The report generator is instructed to cite every number. This creates an unbroken evidence chain from the report output back to the exact source document page.
- **Metric dictionary** — all 18 financial terms are defined once in `constants/metric_dictionary.py` and injected into every extraction prompt. This ensures that `Net Debt` and `EBITDA` mean exactly the same thing across all years and all borrowers, even if a company's own labelling changed between annual reports.
- **RAG grounding** — the chat endpoint retrieves actual document chunks from ChromaDB before calling the LLM. The system prompt explicitly prohibits answering from general knowledge. If no relevant chunk is retrieved, the system tells the user what document to request from the borrower.
- **Specialist modules are conditional** — green verification runs only for Green Loans; social verification runs only for Social Loans. General Corporate loans skip both, reducing processing time and cost.

---

## Technical Depth

### AI and ML technologies used

**Large Language Model — Groq (`llama-3.3-70b-versatile`)**

Groq's hosted LLM inference is used for three distinct tasks: structured financial metric extraction from PDF text, loan type classification from agreement clauses, and credit memo narrative generation. Groq was chosen for its high-throughput free-tier API, which allows a multi-step LLM pipeline to complete within a 60-second target without per-token cost during development and judging. The LLM is explicitly constrained to extraction and narrative tasks — it performs no arithmetic, preventing hallucinated numbers.

**Retrieval-Augmented Generation — ChromaDB + sentence-transformers (`all-MiniLM-L6-v2`)**

The conversational Q&A interface uses RAG to ground every answer exclusively in the uploaded documents. PDF text is chunked, embedded with a lightweight sentence-transformer model, and stored in a per-session ChromaDB vector collection. At query time, the top-k most semantically similar chunks are retrieved and injected into the prompt context. This prevents the LLM from drawing on general training knowledge — a critical requirement in a regulated financial setting where an uncited answer could mislead a credit decision.

**Rule-based EU Taxonomy verification**

Green loan ESG claims are checked against EU Taxonomy technical screening criteria encoded as deterministic Python rules in `constants/eu_taxonomy_rules.py`. A rule-based approach was chosen over an LLM-based one because the criteria are precise and numerical (e.g., ">= 55% revenue from qualifying activities") — not subject to interpretation. This makes the verification fully auditable and reproducible across runs.

**LLM-free ratio engine**

All 10 financial ratios and trend analysis are computed using pure Python arithmetic with no LLM involvement. Removing the LLM from the calculation step eliminates hallucination risk on numerical outputs, which is the highest-stakes component of a credit assessment. The LLM only writes the surrounding narrative after the numbers are already computed and validated.

### Data flow

```
PDF uploads
    │
    ▼
pdf_extractor.py        ← pdfplumber extracts text + tables with page-number metadata
    │
    ▼
financial_extractor.py  ← Groq LLM extracts 18 financial metrics (each with page citation)
    │
    ▼
loan_classifier.py      ← Groq LLM classifies loan type from agreement clauses
    │
    ▼
ratio_engine.py         ← Pure arithmetic: 10 ratios, trend flags, sector benchmarks
    │
    ├─ (Green Loan)  → green_verifier.py   ← EU Taxonomy check + contradiction detection
    └─ (Social Loan) → social_verifier.py  ← KPI + covenant check
    │
    ▼
report_generator.py     ← Groq LLM writes 9-section credit memo with full citations
    │
    ▼
vector_store.py         ← ChromaDB stores document chunks for RAG chat
    │
    ▼
chat.py                 ← RAG Q&A grounded in uploaded documents only
```

---

## Limitations

- PDF extraction depends on the document having a text layer. Scanned image-based PDFs without an embedded OCR layer will return no extracted text.
- All LLM calls require a valid Groq API key. The system uses `llama-3.3-70b-versatile` by default (configurable via `GROQ_MODEL`).
- Session files are stored in the local filesystem under `UPLOAD_DIR`. This is not suitable for multi-server deployment without shared storage.
- ChromaDB runs in local persistent mode. Multi-instance horizontal scaling would require migration to a hosted vector database.
- Sector benchmark data is a static JSON file sourced from Damodaran Online at time of build. It does not auto-update.
- EU Taxonomy screening criteria are encoded as fixed rules in `constants/eu_taxonomy_rules.py`. The system does not connect to live regulatory databases.

---

## Future Improvements

- OCR support (e.g., Tesseract or Azure Document Intelligence) for scanned PDF documents that lack an embedded text layer
- Real Estate, Trade Finance, and Infrastructure specialist verification modules (the architecture is already plug-in compatible via the conditional module pattern)
- Hosted vector database integration (e.g., Pinecone, Weaviate) for multi-instance deployment
- Automated annual refresh of Damodaran sector benchmark data
- Batch processing mode for portfolio-level analysis across multiple borrowers simultaneously

---

## Environment Variables

All required environment variables are listed in `.env.example`:

```
GROQ_API_KEY=            # Your Groq API key — required for all LLM calls (get one free at console.groq.com)
GROQ_MODEL=              # Groq model to use (default: llama-3.3-70b-versatile)
```

Copy `.env.example` to `.env` before running the backend. Never commit `.env` or any file containing real credentials.

---

## Licence and DCO

This project is licensed under the **Apache License 2.0**.

All contributions must comply with the **Developer Certificate of Origin (DCO)**. Sign off every commit:

```bash
git commit -s -m "your commit message"
```

Use a single email address for all Git commits and all hackathon-related communication for the entire duration of the event.
