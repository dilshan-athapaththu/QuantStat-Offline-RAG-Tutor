# 📊 QuantStat AI Tutor Pro — Offline Excel & SPSS RAG Assistant

![App Preview](preview.png)

## 💡 Origin Story
During my **1st Year, 2nd Semester (Statistical Packages — MA1091)** final exam, students were permitted to bring digital reference sheets on their laptops without internet access. Searching through hundreds of pages of SPSS menu paths, hypothesis test rules, and Excel financial formulas under exam pressure was slow and error-prone. 

I originally built a prototype for that exam, and later engineered it into **QuantStat AI Tutor Pro** — a zero-dependency, standalone desktop AI assistant tailored for **BSc (Hons) Financial Mathematics & Applied Statistics** students.

## 🚀 Key Technical Highlights
- **100% Offline & Privacy-First:** Powered locally by Ollama (`qwen2.5:0.5b`) with zero cloud API calls or internet dependency.
- **Custom Pure-Python Retrieval Engine:** Built from scratch using **TF-IDF (Term Frequency–Inverse Document Frequency)** and **Cosine Similarity**, eliminating heavy vector-database overhead so it runs smoothly even on **4GB RAM** laptops.
- **Multi-Format Knowledge Base:** Automatically parses and indexes `.txt`, `.docx`, and `.pdf` lecture notes and exam cheat sheets.
- **Standalone Desktop Application UX:** Custom dark-mode CSS interface launched via Windows App Mode (`--app`) with automated background server lifecycle management (`start /wait` + `taskkill`).

## 📚 Curriculum Coverage
- **Quantitative Finance & Excel:** Black-Scholes Option Greeks, Portfolio Variance (`MMULT`), CAPM Beta/Alpha, VaR & Expected Shortfall (CVaR), Loan Amortization, `XIRR`/`XNPV`, Power Query, and VBA automation.
- **Applied Statistics & IBM SPSS:** Parametric & Non-Parametric Tests, MANOVA (Pillai's Trace vs. Wilks' Lambda), Binary/Multinomial/Ordinal Logistic Regression, Generalized Estimating Equations (GEE), ROC/AUC Curves, and Output Interpretation Rules (Levene's, Shapiro-Wilk, Mauchly's, Box's M).

## 🛠️ Installation & Usage
1. Install Ollama from https://ollama.com/ and download the lightweight model:
   `ollama pull qwen2.5:0.5b`
2. Clone this repository and install dependencies:
   `git clone https://github.com/dilshan-athapaththu/QuantStat-Offline-RAG-Tutor.git`
   `cd QuantStat-Offline-RAG-Tutor`
   `pip install -r requirements.txt`
3. Launch the standalone desktop app (Windows) or run via Streamlit:
   `streamlit run app.py`
