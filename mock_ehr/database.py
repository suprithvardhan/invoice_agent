# Static Mock Database Fallbacks

PATIENT_DB = {
    "PAT-101": {
        "patient_id": "PAT-101",
        "name": "James Carter",
        "age": 62,
        "gender": "Male",
        "active_diagnoses": ["Essential hypertension (ICD-10-CM I10)"],
        "medications": [
            {"name": "Lisinopril", "dosage": "10mg", "frequency": "once daily", "purpose": "Hypertension"},
            {"name": "Metformin", "dosage": "500mg", "frequency": "twice daily", "purpose": "Type 2 Diabetes"}
        ],
        "labs": {
            "Potassium": "4.2 mEq/L (Normal: 3.5 - 5.0)",
            "Creatinine": "0.9 mg/dL (Normal: 0.6 - 1.2)",
            "HbA1c": "6.2% (Pre-diabetic)"
        },
        "careplan": {
            "diet": "Low sodium, diabetic-friendly diet",
            "monitoring": "Daily blood pressure monitoring",
            "exercise": "30 mins walking daily"
        }
    },
    "PAT-204": {
        "patient_id": "PAT-204",
        "name": "Eleanor Vance",
        "age": 58,
        "gender": "Female",
        "active_diagnoses": [
            "Gastro-esophageal reflux disease (ICD-10-CM K21.9)",
            "Essential hypertension (ICD-10-CM I10)",
            "Hyperlipidemia, unspecified (ICD-10-CM E78.5)"
        ],
        "medications": [
            {"name": "Metformin", "dosage": "500mg", "frequency": "once daily", "purpose": "Type 2 Diabetes"},
            {"name": "Lisinopril", "dosage": "10mg", "frequency": "once daily", "purpose": "Hypertension"},
            {"name": "Atorvastatin", "dosage": "20mg", "frequency": "once daily", "purpose": "Hyperlipidemia"}
        ],
        "labs": {
            "HbA1c": "6.8% (Elevated)",
            "LDL": "130 mg/dL (High)",
            "BP": "145/90 mmHg (High)"
        },
        "careplan": {
            "diet": "Acid reflux prevention diet (avoid spicy/fatty food), low sodium",
            "monitoring": "Monitor blood pressure and glucose levels",
            "exercise": "Cardiac rehabilitation exercises 3 times weekly"
        }
    },
    "PAT-305": {
        "patient_id": "PAT-305",
        "name": "Arthur Dent",
        "age": 42,
        "gender": "Male",
        "active_diagnoses": ["Hyperlipidemia, unspecified (ICD-10-CM E78.5)"],
        "medications": [
            {"name": "Atorvastatin", "dosage": "20mg", "frequency": "once daily", "purpose": "Hyperlipidemia"}
        ],
        "labs": {
            "Total Cholesterol": "240 mg/dL (High)",
            "LDL": "160 mg/dL (High)",
            "HDL": "45 mg/dL (Normal)"
        },
        "careplan": {
            "diet": "Low cholesterol diet",
            "monitoring": "Lipid profile follow-up in 3 months",
            "exercise": "Moderate aerobic exercises"
        }
    }
}

CLINICAL_GUIDELINES = {
    "I10": {
        "title": "AHA/ACC Hypertension Guidelines",
        "pathway": [
            "Confirm diagnosis of hypertension through multiple readings.",
            "Initiate lifestyle changes (DASH diet, sodium reduction < 1500mg/day).",
            "First-line pharmacological options: ACE inhibitors (e.g. Lisinopril), ARBs, CCBs, or Thiazide diuretics.",
            "Monitor serum potassium and creatinine within 1-2 weeks of initiating ACE inhibitors."
        ]
    },
    "K21.9": {
        "title": "ACG Clinical Guideline for GERD",
        "pathway": [
            "Recommend weight loss for overweight GERD patients.",
            "Avoid meals 2-3 hours before bedtime.",
            "For symptom control, prescribe 8-week course of Proton Pump Inhibitors (PPIs) once daily before first meal.",
            "Perform endoscopy for patients presenting with warning flags (dysphagia, weight loss)."
        ]
    },
    "E78.5": {
        "title": "AHA/ACC Cholesterol Guidelines",
        "pathway": [
            "Initiate moderate-to-high intensity statin therapy (e.g. Atorvastatin 20-40mg daily) for secondary prevention.",
            "Encourage heart-healthy dietary habits and lifestyle modifications.",
            "Assess adherence and percentage reduction in LDL-C with repeat lipid panels 4-12 weeks after initiation."
        ]
    }
}
