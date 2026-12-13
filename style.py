"""Look and feel: CSS, page header and the test result cards."""
import re
from html import escape

import streamlit as st

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Anek+Bangla:wght@600;700&family=Anek+Devanagari:wght@600;700&family=Anek+Latin:wght@600;700&family=Hind:wght@400;500;600&family=Hind+Siliguri:wght@400;500;600&display=swap');
html, body, p, li, label, input, textarea, button p { font-family: 'Hind Siliguri','Hind',sans-serif; }
h1, h2, h3 { font-family: 'Anek Latin','Anek Bangla','Anek Devanagari',sans-serif !important; color: #12343B; }
.block-container { max-width: 980px; padding-top: 3rem; }
.hero { background: #12343B; border-radius: 18px; padding: 28px 32px; margin-bottom: 20px; }
.hero h1 { color: #fff !important; margin: 0; padding: 0; font-size: 2.2rem; }
.hero p { color: #CDE7E8; margin: 8px 0 0; font-size: 1.05rem; }
[data-testid="stSidebar"] { border-right: 1px solid #D5E5E6; }
.stButton button, .stDownloadButton button { border-radius: 999px; padding: .45rem 1.4rem; }
[data-testid="stFileUploaderDropzone"] { background: #fff; border: 2px dashed #0E7C86; border-radius: 14px; }
.result { background: #fff; border: 1px solid #D5E5E6; border-left: 6px solid var(--c); border-radius: 12px; padding: 12px 18px; margin-bottom: 10px; color: #12343B; }
.row { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.name { font-weight: 600; }
.value { font-weight: 600; font-size: 1.15rem; }
.meta { display: flex; justify-content: space-between; font-size: .88rem; color: #51696E; }
.status { color: var(--c); font-weight: 600; }
.track { position: relative; height: 8px; border-radius: 8px; background: #E4EDEE; margin: 10px 0 8px; }
.band { position: absolute; height: 100%; background: #A9D8BE; border-radius: 8px; }
.dot { position: absolute; top: -4px; width: 16px; height: 16px; margin-left: -8px; border-radius: 50%; background: var(--c); border: 3px solid #fff; box-shadow: 0 0 0 1px var(--c); }
</style>"""

COLORS = {"normal": "#2F7D55", "high": "#C2413B", "low": "#B7791F", "abnormal": "#C2413B",
          "needs_review": "#B7791F", "unknown": "#6B7F83"}


def apply():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>',
                unsafe_allow_html=True)


def _numbers(text):
    return [float(n) for n in re.findall(r"\d+(?:\.\d+)?", str(text).replace(",", ""))]


def _bar(value, reference):
    """Draw where the value sits against the normal range, if both are readable."""
    found, limits = _numbers(value), _numbers(reference)
    if not found or not limits:
        return ""
    number, ref = found[0], str(reference).strip()
    if len(limits) == 2:
        low, high = limits
    elif ref.startswith(("<", "≤")):
        low, high = 0, limits[0]
    elif ref.startswith((">", "≥")):
        low, high = limits[0], max(number, limits[0]) * 1.4
    else:
        return ""
    top = max(high, number) * 1.2 or 1

    def pos(x):
        return max(0, min(100, x / top * 100))

    return (f'<div class="track"><div class="band" style="left:{pos(low)}%;width:{pos(high) - pos(low)}%"></div>'
            f'<div class="dot" style="left:{pos(number)}%"></div></div>')


def result_cards(results):
    cards = []
    for r in results:
        status = str(r.get("status", "unknown"))
        value, ref = str(r.get("reportedValue", "")), str(r.get("referenceRange", ""))
        cards.append(
            f'<div class="result" style="--c:{COLORS.get(status, COLORS["unknown"])}">'
            f'<div class="row"><span class="name">{escape(str(r.get("testName", "")))}</span>'
            f'<span class="value">{escape(value)}</span></div>{_bar(value, ref)}'
            f'<div class="meta"><span>Normal range: {escape(ref)}</span>'
            f'<span class="status">{escape(status.replace("_", " ").capitalize())}</span></div></div>')
    st.markdown("".join(cards), unsafe_allow_html=True)
