import json
import yaml
import requests
from agents.llm_client import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from mock_ehr.database import PATIENT_DB, CLINICAL_GUIDELINES

def fetch_ehr_data(patient_id: str) -> dict:
    """Queries mock EHR APIs (via HTTP) with dynamic fallback to local python module if server is down."""
    base_url = "http://127.0.0.1:8000"
    try:
        p_res = requests.get(f"{base_url}/ehr/patient/{patient_id}", timeout=1.0)
        p_res.raise_for_status()
        patient = p_res.json()
        
        m_res = requests.get(f"{base_url}/ehr/med_orders/{patient_id}", timeout=1.0)
        m_res.raise_for_status()
        meds = m_res.json().get("medications", [])
        
        l_res = requests.get(f"{base_url}/ehr/labs/{patient_id}", timeout=1.0)
        l_res.raise_for_status()
        labs = l_res.json().get("labs", {})
        
        c_res = requests.get(f"{base_url}/ehr/careplan/{patient_id}", timeout=1.0)
        c_res.raise_for_status()
        careplan = c_res.json().get("careplan", {})
        
        return {
            "patient": patient,
            "medications": meds,
            "labs": labs,
            "careplan": careplan,
            "source": "FastAPI REST API"
        }
    except Exception:
        # Dynamic fallback to database JSON or Dict loader
        from mock_ehr.app import load_json_file
        patients = load_json_file("patients.json") or []
        meds_db = load_json_file("meds.json") or {}
        labs_db = load_json_file("labs.json") or {}
        careplans_db = load_json_file("careplans.json") or {}
        
        patient = next((p for p in patients if p["patient_id"] == patient_id), None)
        if patient:
            return {
                "patient": patient,
                "medications": meds_db.get(patient_id, []),
                "labs": labs_db.get(patient_id, {}),
                "careplan": careplans_db.get(patient_id, {}),
                "source": "Local JSON Database"
            }
        
        # Hard fallback to patient dict
        if patient_id in PATIENT_DB:
            data = PATIENT_DB[patient_id]
            return {
                "patient": {
                    "patient_id": data["patient_id"],
                    "name": data["name"],
                    "age": data["age"],
                    "gender": data["gender"],
                    "active_diagnoses": data["active_diagnoses"]
                },
                "medications": data["medications"],
                "labs": data["labs"],
                "careplan": data["careplan"],
                "source": "Local Python Database (Fallback)"
            }
        return {
            "patient": {"patient_id": patient_id, "name": "Unknown Patient"},
            "medications": [],
            "labs": {},
            "careplan": {},
            "source": "Empty EHR Database"
        }

def fetch_guideline_data(diagnosis_code: str) -> dict:
    """Queries guideline pathway endpoint with fallback."""
    base_url = "http://127.0.0.1:8000"
    try:
        res = requests.get(f"{base_url}/guidelines/pathway/{diagnosis_code}", timeout=1.0)
        res.raise_for_status()
        return res.json()
    except Exception:
        code = diagnosis_code.upper().strip()
        if code in CLINICAL_GUIDELINES:
            return CLINICAL_GUIDELINES[code]
        for key in CLINICAL_GUIDELINES.keys():
            if key in code or code in key:
                return CLINICAL_GUIDELINES[key]
        return {"title": "Standard Discharged Care Pathway", "pathway": []}

def dynamic_ehr_comparer(ehr_meds: list, discharge_meds: list) -> list:
    """
    Compares discharge medications vs EHR medications dynamically.
    Identifies omissions and dosage discrepancies.
    """
    discrepancies = []
    
    # 1. Check for Omission discrepancies (EHR meds missing in Discharge)
    for em in ehr_meds:
        em_name = em.get("name", "").lower()
        em_dose = em.get("dosage", "").lower()
        
        # Find matching med in discharge
        found = False
        for dm in discharge_meds:
            dm_name = dm.get("name", "").lower()
            if em_name in dm_name or dm_name in em_name:
                found = True
                break
        if not found:
            discrepancies.append({
                "type": "critical_med_discrepancy",
                "item": em.get("name"),
                "description": f"Patient EHR has active order for {em.get('name')} {em.get('dosage')} once daily, which is completely omitted in the discharge summary.",
                "severity": "HIGH",
                "weight": 5.0
            })
            
    # 2. Check for Dosage Mismatches
    for dm in discharge_meds:
        dm_name = dm.get("name", "").lower()
        dm_dose = dm.get("dosage", "").lower()
        
        # Find matching med in EHR
        for em in ehr_meds:
            em_name = em.get("name", "").lower()
            em_dose = em.get("dosage", "").lower()
            if em_name in dm_name or dm_name in em_name:
                # Compare dosages. Strip whitespace/units to check mismatch
                em_dose_clean = "".join(em_dose.split())
                dm_dose_clean = "".join(dm_dose.split())
                
                # Check for mismatch
                if em_dose_clean and dm_dose_clean and em_dose_clean != dm_dose_clean:
                    # Ignore minor case difference
                    discrepancies.append({
                        "type": "dosage_discrepancy",
                        "item": dm.get("name"),
                        "description": f"Discharge summary prescribes dosage of {dm.get('dosage')}, but EHR active order specifies {em.get('dosage')}. Potential drug dosage hazard.",
                        "severity": "HIGH",
                        "weight": 3.5
                    })
                break
                
    return discrepancies

def run_ehr_validation_agent(patient_id: str, extracted_meds: list, extracted_followup: str, normalized_diagnosis: str = "", api_key: str = None) -> dict:
    """
    Validates discharge medications and followups against EHR and clinical guidelines.
    Computes a risk score (0-10) and reports discrepancies.
    """
    # 1. Fetch data from Mock EHR (REST API or Fallback)
    ehr_data = fetch_ehr_data(patient_id)
    
    # 2. Extract clinical code if available in normalized diagnosis
    diag_code = "I10"
    if "K21.9" in normalized_diagnosis or "GERD" in normalized_diagnosis.upper():
        diag_code = "K21.9"
    elif "E78.5" in normalized_diagnosis or "LIPID" in normalized_diagnosis.upper():
        diag_code = "E78.5"
    elif "I10" in normalized_diagnosis or "HYPERTENSION" in normalized_diagnosis.upper():
        diag_code = "I10"
        
    guidelines = fetch_guideline_data(diag_code)
    
    # 3. Load configuration rules & prompts
    with open("configs/rules.yaml", "r", encoding="utf-8") as f:
        rules_config = yaml.safe_load(f)
        
    with open("configs/persona_clinical_agent.yaml", "r", encoding="utf-8") as f:
        persona_config = yaml.safe_load(f)
        
    weights = rules_config.get("risk_scoring_matrix", {}).get("weights", {})
    weights_str = yaml.dump(weights)
    
    system_prompt = persona_config["ehr_validation_agent"]["system_prompt"].format(
        risk_weights=weights_str
    )
    
    llm = get_llm(temperature=0.0, api_key=api_key)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt + "\nYour output MUST be a valid JSON with keys: risk_score, risk_rating, discrepancies. Return ONLY raw JSON. Ensure risk_score is a number between 0 and 10."),
        ("user", "Compare the following data:\n\nActive EHR Patient Record:\n{ehr_json}\n\nEHR Clinical Guidelines:\n{guideline_json}\n\nDischarge Summary Draft:\n- Medications Prescribed: {discharge_meds}\n- Follow-up details: {discharge_followup}")
    ])
    
    chain = prompt | llm | JsonOutputParser()
    
    try:
        report = chain.invoke({
            "ehr_json": json.dumps(ehr_data),
            "guideline_json": json.dumps(guidelines),
            "discharge_meds": json.dumps(extracted_meds),
            "discharge_followup": extracted_followup
        })
        if "risk_score" not in report:
            raise ValueError()
    except Exception as e:
        # Fall back to dynamic rules comparison
        discrepancies = dynamic_ehr_comparer(ehr_data.get("medications", []), extracted_meds)
        
        # Calculate total risk score based on discrepancies
        score = sum(d["weight"] for d in discrepancies)
        score = min(score, 10.0) # Cap at 10.0
        
        report = {
            "risk_score": score,
            "risk_rating": "HIGH" if score > 8.0 else ("MEDIUM" if score > 2.0 else "LOW"),
            "discrepancies": discrepancies
        }
        
    return {
        "ehr_data_source": ehr_data.get("source"),
        "active_ehr_record": {
            "patient": ehr_data.get("patient"),
            "medications": ehr_data.get("medications"),
            "labs": ehr_data.get("labs"),
            "careplan": ehr_data.get("careplan")
        },
        "guidelines": guidelines,
        "risk_score": report.get("risk_score", 0.0),
        "risk_rating": report.get("risk_rating", "LOW"),
        "discrepancies": report.get("discrepancies", []),
        "audit_entry": {
            "agent": "EHR Validation Agent",
            "timestamp": None,
            "action": f"EHR Validation complete. Risk score: {report.get('risk_score')}",
            "details": f"Discrepancies found: {len(report.get('discrepancies', []))}. Source: {ehr_data.get('source')}"
        }
    }
