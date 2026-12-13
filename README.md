# MedExplain AI (Python + Streamlit)

Explains medical lab reports in simple English, Bengali or Hindi.

## Features
- Upload PDF, JPG or PNG reports: summary, test results, flagged values, medical terms, doctor questions
- Translate an analysis, download it, and chat about it
- AI Health Guide, Health Trends, Medicine Explainer, Doctor Visit Prep
- Sample reports for demonstration

## Tech stack
Python, Streamlit, Groq API (`openai/gpt-oss-120b` for text, `qwen/qwen3.8-27b` for images), pdfplumber, pandas

## Files
- `app.py`: user interface
- `ai.py`: Groq calls, prompts and file reading
- `sample.py`: fictional demo data

## Run on your computer
    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`, add your key, then:

    .venv\Scripts\python -m streamlit run app.py

## Deploy on Streamlit Community Cloud
1. Create a GitHub repository and upload these files. Never upload `secrets.toml`.
2. Go to share.streamlit.io, sign in with GitHub and choose **Create app**.
3. Select the repository and branch, and set the main file to `app.py`.
4. In **Advanced settings > Secrets**, paste: `GROQ_API_KEY = "gsk_your_key"`
5. Click **Deploy**.

## Limits
- Only the first 3 pages of a PDF are read.
- History lasts only for the browser session (no login or database).
- Educational use only. It does not diagnose or prescribe.
