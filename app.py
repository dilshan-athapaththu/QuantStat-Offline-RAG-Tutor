import os
import re
import math
from collections import Counter
import streamlit as st
import ollama

try:
    import docx2txt
except ImportError:
    docx2txt = None

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

st.set_page_config(
    page_title="QuantStat AI Tutor Pro",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Desktop Software CSS Styling
st.markdown("""
<style>
    /* Hide Streamlit web deploy button & top bar for clean Desktop App look */
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Main App Dark Gradient Background */
    .stApp {
        background: linear-gradient(135deg, #0b0f19 0%, #111827 50%, #0f172a 100%);
        color: #f1f5f9;
        font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    }

    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #0d1322;
        border-right: 1px solid #1e293b;
    }

    /* Software Banner Card */
    .app-banner {
        background: linear-gradient(90deg, #1e293b 0%, #0f172a 100%);
        border: 1px solid #334155;
        border-left: 5px solid #38bdf8;
        border-radius: 12px;
        padding: 18px 24px;
        margin-bottom: 18px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.4);
    }
    .app-title {
        font-size: 26px;
        font-weight: 700;
        color: #f8fafc;
        margin: 0;
        letter-spacing: 0.3px;
    }
    .app-subtitle {
        font-size: 13px;
        color: #94a3b8;
        margin-top: 4px;
    }
    .badge {
        display: inline-block;
        background: rgba(56, 189, 248, 0.15);
        color: #38bdf8;
        border: 1px solid rgba(56, 189, 248, 0.3);
        padding: 2px 10px;
        border-radius: 20px;
        font-size: 11px;
        font-weight: 600;
        margin-right: 6px;
        margin-top: 8px;
    }

    /* Quick Action Buttons */
    div.stButton > button {
        background-color: #1e293b;
        color: #e2e8f0;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 13px;
        width: 100%;
        text-align: left;
        transition: all 0.2s ease;
    }
    div.stButton > button:hover {
        background-color: #2563eb;
        border-color: #60a5fa;
        color: #ffffff;
        transform: translateY(-1px);
    }

    /* Chat Message Containers */
    [data-testid="stChatMessage"] {
        background-color: #151e32;
        border: 1px solid #24324d;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 10px;
    }

    /* Sidebar Metric Box */
    .stat-card {
        background-color: #151e32;
        border: 1px solid #24324d;
        border-radius: 10px;
        padding: 12px;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

SYSTEM_PROMPT = """You are an expert Microsoft Excel and IBM SPSS tutor for BSc Financial Mathematics & Applied Statistics students.
Answer the user's question accurately using ONLY the provided study notes below.
- Give exact Excel formulas (starting with =) or exact SPSS menu paths (e.g., Analyze > Compare Means > ...).
- Include exam interpretation rules (like p-value < 0.05) when relevant.
- Respond clearly in English or Sinhala matching the user's language.
- Keep answers concise, structured, and exam-focused."""

def tokenize(text):
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())

@st.cache_resource
def build_knowledge_base():
    folder = os.path.dirname(os.path.abspath(__file__))
    raw_texts = []
    loaded_files = []

    for fname in sorted(os.listdir(folder)):
        fpath = os.path.join(folder, fname)
        if not os.path.isfile(fpath):
            continue
        lower = fname.lower()
        try:
            if lower.endswith(".txt") and lower not in ("requirements.txt",):
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    raw_texts.append(f.read())
                loaded_files.append(fname)
            elif lower.endswith(".docx") and docx2txt is not None:
                raw_texts.append(docx2txt.process(fpath))
                loaded_files.append(fname)
            elif lower.endswith(".pdf") and PdfReader is not None:
                reader = PdfReader(fpath)
                pages = [p.extract_text() or "" for p in reader.pages]
                raw_texts.append("\n".join(pages))
                loaded_files.append(fname)
        except Exception:
            pass

    full_text = "\n\n".join(raw_texts)
    sections = [s.strip() for s in re.split(r"\n(?====)|(?:\n\s*\n)", full_text) if len(s.strip()) > 30]

    chunks = []
    current = ""
    for sec in sections:
        if sec.startswith("===") or len(current) > 700:
            if current.strip():
                chunks.append(current.strip())
            current = sec
        else:
            current = (current + "\n" + sec).strip()
    if current.strip():
        chunks.append(current.strip())

    doc_tokens = [tokenize(c) for c in chunks]
    num_docs = len(chunks)
    df = Counter()
    for tokens in doc_tokens:
        df.update(set(tokens))

    idf = {word: math.log((num_docs + 1) / (freq + 1)) + 1.0 for word, freq in df.items()}

    tfidf_vectors = []
    norms = []
    for tokens in doc_tokens:
        tf = Counter(tokens)
        total = len(tokens) or 1
        vec = {w: (count / total) * idf.get(w, 1.0) for w, count in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        tfidf_vectors.append(vec)
        norms.append(norm)

    return chunks, tfidf_vectors, norms, idf, loaded_files

def retrieve_top_chunks(query, chunks, tfidf_vectors, norms, idf, top_k=2):
    if not chunks:
        return "No study notes found."
    q_tokens = tokenize(query)
    q_tf = Counter(q_tokens)
    q_total = len(q_tokens) or 1
    q_vec = {w: (c / q_total) * idf.get(w, 1.0) for w, c in q_tf.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scored = []
    for idx, d_vec in enumerate(tfidf_vectors):
        dot = sum(q_val * d_vec.get(w, 0.0) for w, q_val in q_vec.items())
        score = dot / (q_norm * norms[idx])
        scored.append((score, chunks[idx]))

    scored.sort(key=lambda x: x[0], reverse=True)
    return "\n\n---\n\n".join(text for _, text in scored[:top_k])

chunks, tfidf_vectors, norms, idf, loaded_files = build_knowledge_base()

if "messages" not in st.session_state:
    st.session_state.messages = []

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("### 📊 QuantStat Tutor Pro")
    st.caption("v2.0 • Offline Academic Edition")
    st.markdown("---")

    st.markdown(f"""
    <div class="stat-card">
        <div style="font-size:12px; color:#94a3b8;">KNOWLEDGE INDEX</div>
        <div style="font-size:22px; font-weight:700; color:#38bdf8;">{len(chunks)} Sections</div>
        <div style="font-size:11px; color:#64748b; margin-top:4px;">Files: {len(loaded_files)} loaded</div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("📂 Loaded Study Files", expanded=False):
        for f in loaded_files:
            st.markdown(f"- `{f}`")

    st.markdown("**⚡ Quick Exam Prompts**")
    quick_prompts = [
        "SPSS 1-tailed p-value rule?",
        "Levene's test interpretation?",
        "Excel 95% VaR & CVaR formulas?",
        "SPSS MANOVA Pillai's vs Wilks'?",
        "Black-Scholes Option Greeks?"
    ]
    selected_quick = None
    for qp in quick_prompts:
        if st.button(f"🔍 {qp}", key=qp):
            selected_quick = qp

    st.markdown("---")
    if st.button("🗑️ Clear Chat History"):
        st.session_state.messages = []
        st.rerun()

# --- MAIN SOFTWARE HEADER ---
st.markdown("""
<div class="app-banner">
    <div class="app-title">📊 Excel & SPSS Offline AI Tutor</div>
    <div class="app-subtitle">BSc (Hons) Financial Mathematics & Applied Statistics • Curriculum & Exam Assistant</div>
    <div>
        <span class="badge">● 100% Offline Engine</span>
        <span class="badge">Custom TF-IDF + Cosine Similarity</span>
        <span class="badge">Qwen 2.5 (0.5B) Streaming</span>
    </div>
</div>
""", unsafe_allow_html=True)

# Display Chat History
for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="🧑‍🎓" if msg["role"] == "user" else "🤖"):
        st.markdown(msg["content"])

# Handle either Quick Button click or Chat Input
chat_input_val = st.chat_input("Excel හෝ SPSS ගැන ප්‍රශ්නයක් අහන්න (e.g., XIRR formula, SPSS ROC curve)...")
user_query = selected_quick if selected_quick else chat_input_val

if user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(user_query)

    context = retrieve_top_chunks(user_query, chunks, tfidf_vectors, norms, idf, top_k=2)
    prompt = f"STUDY NOTES:\n{context}\n\nQUESTION:\n{user_query}"

    with st.chat_message("assistant", avatar="🤖"):
        try:
            def stream_response():
                stream = ollama.chat(
                    model="qwen2.5:0.5b",
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt}
                    ],
                    stream=True,
                    options={
                        "temperature": 0.1,
                        "num_ctx": 1024,
                        "num_predict": 300,
                        "num_thread": 4
                    }
                )
                for chunk in stream:
                    yield chunk["message"]["content"]

            reply = st.write_stream(stream_response)
            with st.expander("📄 Matched Study Note (Source Verification)"):
                st.text(context)
            st.session_state.messages.append({"role": "assistant", "content": reply})
        except Exception as e:
            st.error(f"දෝෂයකි: {e}")