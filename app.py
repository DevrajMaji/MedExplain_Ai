import datetime
import re

import pandas as pd
import streamlit as st

import ai
import style
from sample import sample_reports

LANGUAGES = ["English", "Bengali", "Hindi"]
DISCLAIMERS = {
    "English": "This AI-generated explanation is for educational purposes only. It is not a medical diagnosis or treatment recommendation. Always consult a qualified healthcare professional.",
    "Bengali": "এই AI-তৈরি ব্যাখ্যাটি শুধুমাত্র শিক্ষামূলক উদ্দেশ্যে প্রদান করা হয়েছে। এটি কোনো চিকিৎসাবিজ্ঞানের রোগ নির্ণয় বা চিকিৎসার পরামর্শ নয়। সর্বদা একজন যোগ্য চিকিৎসকের পরামর্শ নিন।",
    "Hindi": "यह AI द्वारा तैयार किया गया विवरण केवल शैक्षिक उद्देश्यों के लिए है। यह कोई चिकित्सीय निदान या उपचार की सलाह नहीं है। हमेशा किसी योग्य चिकित्सक से परामर्श लें।",
}

st.set_page_config(page_title="MedExplain AI", page_icon="🩺", layout="wide")
style.apply()
st.session_state.setdefault("reports", [])
st.session_state.setdefault("doctor_chat", [])


def run(function, *args):
    """Call the AI and show a friendly message if it fails."""
    try:
        with st.spinner("Working on it..."):
            return function(*args)
    except Exception as error:
        message = str(error)
        if "429" in message or "413" in message:
            st.error("Groq's usage limit was reached. Wait a minute and try again.")
        else:
            st.error(f"Something went wrong: {message}")
        return None


def bullets(title, items):
    if items:
        st.subheader(title)
        st.markdown("\n".join(f"- {item}" for item in items))


def current_report():
    index = st.session_state.get("current")
    return st.session_state.reports[index] if index is not None else None


def as_text(report):
    a = report["analysis"]
    lines = [f"MedExplain AI - {a.get('reportType', '')}", "", a.get("summary", ""), "", "TEST RESULTS"]
    lines += [f"- {r.get('testName')}: {r.get('reportedValue')} | range {r.get('referenceRange')} | {r.get('status')}"
              for r in a.get("testResults", [])]
    lines += ["", "QUESTIONS FOR YOUR DOCTOR"] + [f"- {q}" for q in a.get("doctorQuestions", [])]
    lines += ["", DISCLAIMERS[report["language"]]]
    return "\n".join(lines)


def chat_box(history, language, context, key):
    for message in history:
        st.chat_message(message["role"]).write(message["content"])
    question = st.chat_input("Type your question", key=key)
    if question:
        history.append({"role": "user", "content": question[:1000]})
        reply = run(ai.chat, history, language, context)
        if reply:
            history.append({"role": "assistant", "content": reply})
            st.rerun()
        history.pop()


# ---------- pages ----------

def analyze_page(language):
    style.hero("MedExplain AI", "Upload a lab report and get a simple explanation in English, Bengali or Hindi.")

    upload = st.file_uploader("Medical report (PDF, JPG or PNG, up to 10 MB)", type=["pdf", "jpg", "jpeg", "png"])
    left, right = st.columns(2)
    if left.button("Analyze report", type="primary", disabled=upload is None):
        result = run(ai.extract_text, upload.name, upload.getvalue())
        if result:
            text, cut = result
            analysis = run(ai.analyze, text, language)
            if analysis and not analysis.get("isReadable", True):
                st.warning(analysis.get("unreadableReason") or "Please upload a clearer medical report.")
            elif analysis:
                st.session_state.reports.append({
                    "name": upload.name, "date": str(datetime.date.today()), "language": language,
                    "analysis": analysis, "text": text, "chat": [], "cut": cut})
                st.session_state.current = len(st.session_state.reports) - 1
    if right.button("Load sample reports"):
        st.session_state.reports += sample_reports()
        st.session_state.current = len(st.session_state.reports) - 1

    if not st.session_state.reports:
        return

    st.divider()
    st.selectbox("Report", range(len(st.session_state.reports)), key="current",
                 format_func=lambda i: st.session_state.reports[i]["name"])
    report = current_report()

    if report["language"] != language and st.button(f"Translate to {language}"):
        translated = run(ai.translate, report["analysis"], language)
        if translated:
            report["analysis"], report["language"] = translated, language
            st.rerun()

    a = report["analysis"]
    if report.get("cut"):
        st.warning("This report is long, so only the first part was analyzed.")
    st.header(a.get("reportType", "Report"))
    st.info(DISCLAIMERS[report["language"]])
    summary, terms, questions, ask = st.tabs(["Summary & results", "Medical terms", "Doctor questions", "Ask about report"])

    with summary:
        st.write(a.get("summary", ""))
        bullets("Key findings", a.get("importantFindings"))
        if a.get("testResults"):
            st.subheader("Test results")
            style.result_cards(a["testResults"])
            if any(r.get("status") != "normal" for r in a["testResults"]):
                st.caption("Please discuss results that are not normal with your doctor.")
    with terms:
        for item in a.get("medicalTerms", []):
            with st.expander(item.get("term", "Term")):
                st.write(item.get("simpleMeaning", ""))
                st.caption(item.get("whyRelevant", ""))
    with questions:
        bullets("Ask your doctor", a.get("doctorQuestions"))
        st.download_button("Download explanation", as_text(report), "medexplain_report.txt")
    with ask:
        chat_box(report["chat"], language, report["text"], "report_chat")


def doctor_page(language):
    style.hero("AI Health Guide", "Educational answers only. In an emergency, contact local emergency services.")
    topic = st.selectbox("Focus area", ["General health", "Lab and blood work", "Heart and lipids",
                                        "Blood sugar and thyroid", "Nutrition and lifestyle"])
    context = f"Focus area: {topic}"
    report = current_report()
    if report and st.checkbox(f"Use my report: {report['name']}"):
        context += "\n" + report["text"]
    if st.button("New chat"):
        st.session_state.doctor_chat = []
    chat_box(st.session_state.doctor_chat, language, context, "guide_chat")


def trends_page(language):
    style.hero("Health Trends", "See how a test value changes between reports.")
    rows = []
    for report in st.session_state.reports:
        for r in report["analysis"].get("testResults", []):
            match = re.search(r"(-?\d+(?:\.\d+)?)\s*(.*)", str(r.get("reportedValue", "")).replace(",", ""))
            if match:
                test = f"{r.get('testName')} ({match.group(2)})"
                rows.append({"Test": test, "Date": report["date"], "Value": float(match.group(1)),
                             "Report": report["name"]})
    if not rows:
        st.info("Analyze some reports (or load the samples) to see trends.")
        return
    data = pd.DataFrame(rows)
    test = st.selectbox("Test", sorted(data["Test"].unique()))
    chosen = data[data["Test"] == test].sort_values("Date")
    if len(chosen) > 1:
        change = chosen["Value"].iloc[-1] - chosen["Value"].iloc[-2]
        st.metric("Latest value", chosen["Value"].iloc[-1], f"{change:+.2f}", delta_color="off")
        st.line_chart(chosen, x="Date", y="Value")
    else:
        st.info("Only one report has this test. Add another to compare.")
    st.dataframe(chosen, hide_index=True)
    st.caption("Uploaded reports are dated by upload day. Compare only reports of the same person.")


def medicine_page(language):
    style.hero("Medicine Explainer", "Learn what a medicine is generally used for.")
    name = st.text_input("Medicine name", placeholder="e.g. Metformin").strip()
    if st.button("Explain", type="primary") and len(name) >= 2:
        info = run(ai.explain_medicine, name[:140], language)
        if info:
            st.header(name)
            st.caption(info.get("genericClass", ""))
            st.write(info.get("commonUses", ""))
            st.write(info.get("howItWorks", ""))
            bullets("Common side effects", info.get("commonSideEffects"))
            bullets("Precautions", info.get("importantPrecautions"))
            bullets("Ask your doctor", info.get("questionsForDoctor"))
            st.info(DISCLAIMERS[language])


def visit_page(language):
    style.hero("Doctor Visit Prep", "Organise your symptoms and questions before you see a doctor.")
    symptoms = st.text_area("Your symptoms or concerns", max_chars=1200)
    duration = st.text_input("How long?", placeholder="e.g. 2 weeks")
    severity = st.select_slider("Severity", ["Mild", "Moderate", "Severe"], "Moderate")
    report = current_report()
    use_report = bool(report) and st.checkbox(f"Include my report: {report['name']}")
    if st.button("Create sheet", type="primary") and len(symptoms.strip()) >= 3:
        sheet = run(ai.visit_prep, symptoms, duration, severity,
                    report["text"] if use_report else "", language)
        if sheet:
            st.write(sheet.get("organizedSummary", ""))
            parts = [("Topics to discuss", "discussionTopics"), ("Get care promptly if", "urgentWarningSigns"),
                     ("Questions to ask", "questionsToAsk"), ("Things to bring", "thingsToBring")]
            text = sheet.get("organizedSummary", "")
            for title, key in parts:
                bullets(title, sheet.get(key))
                text += f"\n\n{title}\n" + "\n".join(f"- {x}" for x in sheet.get(key, []))
            st.info(DISCLAIMERS[language])
            st.download_button("Download sheet", text + "\n\n" + DISCLAIMERS[language], "visit_sheet.txt")


PAGES = {"Analyze Report": analyze_page, "AI Health Guide": doctor_page, "Health Trends": trends_page,
         "Medicine Explainer": medicine_page, "Visit Prep": visit_page}

with st.sidebar:
    st.header("MedExplain AI")
    page = st.radio("Menu", list(PAGES))
    language = st.selectbox("Language", LANGUAGES)
    st.caption("Reports are sent to Groq for processing and are not saved by this app after your session.")

# keep the selected report when switching pages
if "current" in st.session_state:
    st.session_state.current = st.session_state.current

PAGES[page](language)
