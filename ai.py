"""All Groq API calls for MedExplain AI."""
import base64
import io
import json
import os

import pdfplumber
import streamlit as st
from groq import Groq
from PIL import Image

TEXT_MODEL = "openai/gpt-oss-120b"
VISION_MODEL = "qwen/qwen3.8-27b"  # reads photos and scanned PDFs
MAX_REPORT_CHARS = 8000            # keeps requests within free-tier limits
MAX_PAGES = 3

SAFETY = (
    "You are MedExplain AI, a careful healthcare education assistant, not a doctor. "
    "Never diagnose, never prescribe, never suggest starting, stopping or changing any "
    "medicine or dose. Never invent values that are not in the report. If the user "
    "describes urgent warning signs (chest pain, severe breathlessness, sudden weakness "
    "or numbness, fainting, heavy bleeding), tell them first to get emergency care."
)


def get_key():
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return os.getenv("GROQ_API_KEY")


def _call(messages, model=TEXT_MODEL, json_mode=False, max_tokens=4000):
    key = get_key()
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it in the app's Secrets.")
    options = {"reasoning_effort": "none" if model == VISION_MODEL else "low"}
    if json_mode:
        options["response_format"] = {"type": "json_object"}
    response = Groq(api_key=key).chat.completions.create(
        model=model, messages=messages, temperature=0.2,
        max_completion_tokens=max_tokens, **options,
    )
    return (response.choices[0].message.content or "").strip()


def _ask_json(system, user):
    text = _call(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        json_mode=True,
    )
    return json.loads(text)


# ---------- reading the uploaded file ----------

def _read_image(image):
    """Transcribe one page or photo using the vision model."""
    image = image.convert("RGB")
    image.thumbnail((1600, 1600))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    encoded = base64.b64encode(buffer.getvalue()).decode()
    return _call(
        [{"role": "user", "content": [
            {"type": "text", "text": "Transcribe all text in this medical report exactly, "
             "keeping each test, value, unit and reference range on one line. "
             "Do not add or explain anything. If it is unreadable, reply UNREADABLE."},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded}"}},
        ]}],
        model=VISION_MODEL, max_tokens=2000,
    )


def extract_text(file_name, data):
    """Return (text, was_cut_short)."""
    if file_name.lower().endswith(".pdf"):
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages = pdf.pages[:MAX_PAGES]
            too_long = len(pdf.pages) > MAX_PAGES
            text = "\n".join(page.extract_text() or "" for page in pages).strip()
            if len(text) < 50:  # scanned PDF, so read the pages as images
                text = "\n".join(_read_image(p.to_image(resolution=120).original) for p in pages)
    else:
        text, too_long = _read_image(Image.open(io.BytesIO(data))), False
    return text[:MAX_REPORT_CHARS], too_long or len(text) > MAX_REPORT_CHARS


# ---------- features ----------

ANALYSIS_FORMAT = """Reply with only a JSON object with these keys:
"isReadable": true/false (false if this is not a legible medical report),
"unreadableReason": string,
"reportType": string,
"summary": short beginner-friendly string,
"importantFindings": [string],
"medicalTerms": [{"term": string, "simpleMeaning": string, "whyRelevant": string}] (at most 6),
"testResults": [{"testName": string, "reportedValue": string with unit, "referenceRange": string,
  "status": one of "normal","high","low","abnormal","needs_review","unknown"}],
"doctorQuestions": [4 to 6 strings]
Use the reference range only if printed on the report, else "Not provided".
Keep "status" values and all numbers in English."""


def analyze(report_text, language):
    system = f"{SAFETY}\nWrite all explanations in {language}.\n{ANALYSIS_FORMAT}"
    return _ask_json(system, f"REPORT TEXT:\n{report_text}")


def translate(analysis, language):
    system = (f"Translate the string values of this JSON into {language}. Keep every key, number, "
              "unit, reference range and status value unchanged. Reply with only the JSON.")
    return _ask_json(system, json.dumps(analysis, ensure_ascii=False))


def chat(history, language, context=""):
    system = (f"{SAFETY}\nReply in {language} unless asked otherwise. Keep answers short and simple."
              f"\nREPORT CONTEXT:\n{context[:MAX_REPORT_CHARS] or 'No report attached.'}")
    return _call([{"role": "system", "content": system}] + history[-6:], max_tokens=1500)


def explain_medicine(name, language):
    system = (f"{SAFETY}\nExplain the medicine in {language}. Give no personal dosage. If it is not a "
              "recognised medicine, say so in commonUses and leave the lists empty. Reply with only JSON: "
              '{"genericClass": string, "commonUses": string, "howItWorks": string, '
              '"commonSideEffects": [string], "importantPrecautions": [string], '
              '"questionsForDoctor": [string]}')
    return _ask_json(system, f"Medicine: {name}")


def visit_prep(symptoms, duration, severity, report, language):
    system = (f"{SAFETY}\nPrepare a doctor visit sheet in {language}. Reply with only JSON: "
              '{"organizedSummary": string, "discussionTopics": [string], '
              '"urgentWarningSigns": [string], "questionsToAsk": [string], "thingsToBring": [string]}')
    return _ask_json(system, f"Symptoms: {symptoms}\nDuration: {duration}\nSeverity: {severity}\n"
                             f"Report:\n{report[:4000] or 'None'}")
