"""Fictional sample reports so the app can be demonstrated without uploading anything."""


def _report(date, hb, hb_status, sugar, sugar_status):
    rows = [
        ("Haemoglobin (Hb)", f"{hb} g/dL", "12.0 - 15.5 g/dL", hb_status),
        ("Fasting Blood Glucose", f"{sugar} mg/dL", "70 - 99 mg/dL", sugar_status),
        ("Serum Creatinine", "0.86 mg/dL", "0.60 - 1.20 mg/dL", "normal"),
    ]
    analysis = {
        "isReadable": True,
        "reportType": "Blood Panel (Sample)",
        "summary": "A sample blood panel covering haemoglobin, fasting sugar and kidney function.",
        "importantFindings": [f"{n}: {v} ({s})" for n, v, _, s in rows],
        "medicalTerms": [
            {"term": "Haemoglobin", "simpleMeaning": "The protein in red blood cells that carries oxygen.",
             "whyRelevant": "It is measured in this report."},
            {"term": "Creatinine", "simpleMeaning": "A waste product filtered out by the kidneys.",
             "whyRelevant": "Helps doctors check kidney function."},
        ],
        "testResults": [dict(zip(("testName", "reportedValue", "referenceRange", "status"), r)) for r in rows],
        "doctorQuestions": ["Do any of these values need a repeat test?",
                            "Should I fast before the next test?",
                            "What could explain the flagged values?",
                            "When should I test again?"],
    }
    text = "\n".join(f"{n}: {v} (reference {r}) {s}" for n, v, r, s in rows)
    return {"name": f"Sample report {date}", "date": date, "language": "English",
            "analysis": analysis, "text": text, "chat": []}


def sample_reports():
    return [_report("2026-06-10", 10.8, "low", 118, "high"),
            _report("2026-11-20", 11.4, "low", 112, "high")]
