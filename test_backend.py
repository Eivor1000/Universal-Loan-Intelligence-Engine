"""End-to-end backend test: upload → pipeline → chat."""
import requests, json, sys

BASE = "http://127.0.0.1:8000"
PDF  = r"C:\Users\Ayush Raj\Desktop\natwest\backend\test_loan.pdf"

# 1. Health
r = requests.get(f"{BASE}/health"); r.raise_for_status()
print("1. Health:", r.json())

# 2. Upload
with open(PDF, "rb") as f:
    r = requests.post(f"{BASE}/api/upload", files={"files": ("test_loan.pdf", f, "application/pdf")})
r.raise_for_status()
up = r.json()
sid = up["session_id"]
print(f"2. Upload OK  session={sid}  docs={[d['name'] for d in up['documents']]}")

# 3. Pipeline
print("3. Running pipeline (calls Groq, ~30-90 s) ...")
r = requests.post(f"{BASE}/api/pipeline/run", json={"session_id": sid}, timeout=180)
if not r.ok:
    print("Pipeline ERROR", r.status_code, r.text[:400])
    sys.exit(1)
res = r.json()
print("   risk_rating    :", res.get("overall_risk_rating"))
print("   recommendation :", res.get("recommendation"))
print("   loan_type      :", res.get("loan_type"))
print("   borrower       :", res.get("borrower_name"))
ratios = res.get("ratios", [])
print("   RED_FLAGs      :", sum(1 for x in ratios if x.get("risk_flag") == "RED_FLAG"))
print("   WATCHes        :", sum(1 for x in ratios if x.get("risk_flag") == "WATCH"))
secs = [s.get("title") for s in res.get("report_sections", [])]
print("   report sections:", secs)
sf = res.get("specialist_findings") or {}
print("   ESG risk       :", sf.get("greenwashing_risk_rating", "N/A"))
print("   Report excerpt :")
print("  ", (res.get("report_text") or "")[:400])

# 4. Chat
r = requests.post(f"{BASE}/api/chat/query",
                  json={"session_id": sid, "question": "What is the total loan amount?"},
                  timeout=60)
r.raise_for_status()
ch = r.json()
print("4. Chat answer  :", ch.get("answer", "")[:200])
print("   Sources       :", len(ch.get("sources", [])))
