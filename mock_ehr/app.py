import os
import json
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Mock Clinical EHR & Guidelines System")

# Helper to read JSON data safely
def load_json_file(filename: str):
    # Try different potential locations to be robust
    paths = [
        os.path.join("mock_ehr", "data", filename),
        os.path.join("data", "ehr_mock_data", filename),
        filename
    ]
    for path in paths:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return None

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

@app.get("/")
def read_root():
    return {"status": "running", "service": "Mock EHR Backend"}

@app.get("/ehr/patient/{patient_id}")
def get_patient(patient_id: str):
    patients = load_json_file("patients.json")
    if not patients:
        raise HTTPException(status_code=500, detail="Database patients file missing")
        
    patient = None
    for p in patients:
        if p["patient_id"] == patient_id:
            patient = p
            break
            
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
        
    return patient

@app.get("/ehr/med_orders/{patient_id}")
def get_med_orders(patient_id: str):
    meds = load_json_file("meds.json")
    if not meds:
        raise HTTPException(status_code=500, detail="Database meds file missing")
        
    if patient_id not in meds:
        raise HTTPException(status_code=404, detail=f"Meds for patient {patient_id} not found")
        
    return {"patient_id": patient_id, "medications": meds[patient_id]}

@app.get("/ehr/labs/{patient_id}")
def get_labs(patient_id: str):
    labs = load_json_file("labs.json")
    if not labs:
        raise HTTPException(status_code=500, detail="Database labs file missing")
        
    if patient_id not in labs:
        raise HTTPException(status_code=404, detail=f"Labs for patient {patient_id} not found")
        
    return {"patient_id": patient_id, "labs": labs[patient_id]}

@app.get("/ehr/careplan/{patient_id}")
def get_careplan(patient_id: str):
    careplans = load_json_file("careplans.json")
    if not careplans:
        raise HTTPException(status_code=500, detail="Database careplans file missing")
        
    if patient_id not in careplans:
        raise HTTPException(status_code=404, detail=f"Careplan for patient {patient_id} not found")
        
    return {"patient_id": patient_id, "careplan": careplans[patient_id]}

@app.get("/guidelines/pathway/{diagnosis_code}")
def get_guideline_pathway(diagnosis_code: str):
    code = diagnosis_code.upper().strip()
    if code not in CLINICAL_GUIDELINES:
        matched_key = None
        for key in CLINICAL_GUIDELINES.keys():
            if key in code or code in key:
                matched_key = key
                break
        if matched_key:
            return CLINICAL_GUIDELINES[matched_key]
        raise HTTPException(status_code=404, detail=f"Clinical pathway guideline for code {diagnosis_code} not found")
    return CLINICAL_GUIDELINES[code]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
