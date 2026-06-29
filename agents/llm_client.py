import os
import streamlit as st
from langchain_openai import ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage

class SimulatedChatOpenAI(BaseChatModel):
    """Fallback LLM simulator for demonstration when API Key is missing or invalid."""
    
    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        # We will parse the system prompt or last user prompt to decide which mock response to yield.
        # This keeps the application fully testable without keys.
        system_content = ""
        user_content = ""
        for m in messages:
            if m.type == "system":
                system_content = m.content
            elif m.type == "user":
                user_content = str(m.content)
        
        response_text = ""
        if "extractor" in system_content.lower() or "extract" in system_content.lower():
            response_text = """
            {
              "patient_id": "PAT-204",
              "patient_name": "Eleanor Vance",
              "diagnosis": "Severe acid reflux and high blood pressure",
              "medications": [
                {"name": "tylenol", "dosage": "500mg", "frequency": "twice a day", "duration": "5 days"},
                {"name": "glucophage", "dosage": "500mg", "frequency": "once daily", "duration": "ongoing"},
                {"name": "prinivil", "dosage": "40mg", "frequency": "once daily", "duration": "ongoing"}
              ],
              "follow_up": "Return for clinic follow-up in 2 weeks. Monitor blood pressure daily.",
              "physician_signature": "Dr. Sarah Jenkins, MD"
            }
            """
        elif "normali" in system_content.lower() or "transla" in system_content.lower():
            response_text = """
            {
              "source_language": "Spanish",
              "translated_text": "Severe gastro-esophageal reflux and elevated blood pressure.",
              "normalized_diagnosis": "Gastro-esophageal reflux disease (ICD-10-CM K21.9), Essential hypertension (ICD-10-CM I10)",
              "normalized_medications": [
                {"original": "tylenol", "normalized": "Acetaminophen 500mg Oral Tablet", "dosage": "500mg", "frequency": "twice a day", "duration": "5 days"},
                {"original": "glucophage", "normalized": "Metformin 500mg Oral Tablet", "dosage": "500mg", "frequency": "once daily", "duration": "ongoing"},
                {"original": "prinivil", "normalized": "Lisinopril 10mg Oral Tablet", "dosage": "10mg (Note: EHR ordered 10mg, discharge states 40mg)", "frequency": "once daily", "duration": "ongoing"}
              ]
            }
            """
        elif "completeness" in system_content.lower():
            response_text = """
            {
              "completeness_score": 100,
              "missing_fields": [],
              "audit_status": "Complete",
              "recommendations": "All core clinical fields are present."
            }
            """
        elif "validation" in system_content.lower() or "ehr" in system_content.lower():
            response_text = """
            {
              "risk_score": 8.5,
              "risk_rating": "HIGH",
              "discrepancies": [
                {
                  "type": "dosage_discrepancy",
                  "item": "Lisinopril (Prinivil)",
                  "description": "Discharge summary prescribes 40mg daily, but EHR active order is 10mg daily. Potential overdose hazard.",
                  "severity": "HIGH",
                  "weight": 3.5
                },
                {
                  "type": "critical_med_discrepancy",
                  "item": "Atorvastatin (Lipitor)",
                  "description": "Patient active EHR records order Lipitor 20mg daily for hyperlipidemia, but Lipitor is completely omitted in the discharge summary.",
                  "severity": "HIGH",
                  "weight": 5.0
                }
              ]
            }
            """
        elif "scribe" in system_content.lower() or "discharge_summary_agent" in system_content.lower():
            response_text = """
            # CLINICAL DISCHARGE SUMMARY
            
            ## 1. PATIENT DEMOGRAPHICS
            * **Patient Name:** Eleanor Vance
            * **Patient ID:** PAT-204
            
            ## 2. DISCHARGE DIAGNOSIS
            * Gastro-esophageal reflux disease (ICD-10-CM K21.9)
            * Essential hypertension (ICD-10-CM I10)
            
            ## 3. CLINICAL SYNOPSIS
            The patient presented with symptoms of burning retrosternal chest pain and elevated blood pressure. Evaluation confirmed severe gastro-esophageal reflux. Cardiopulmonary workup was negative for acute ischemia. Blood pressure was stabilized.
            
            ## 4. MEDICATION RECONCILIATION TABLE
            
            | Medication | Source | Action | Dosage / Frequency | Status |
            | :--- | :--- | :--- | :--- | :--- |
            | **Metformin 500mg** | EHR / Discharge | Continued | 500mg once daily | Verified |
            | **Lisinopril 10mg** | EHR | Corrected | 10mg once daily | Adjusted (Discharge 40mg changed to EHR 10mg) |
            | **Atorvastatin 20mg** | EHR | Restored | 20mg once daily | Added back (was omitted in draft) |
            | **Acetaminophen 500mg**| Discharge | Started | 500mg twice daily as needed | Temp - 5 Days |
            
            ## 5. FOLLOW-UP CARE & INSTRUCTIONS
            * Return for clinic follow-up with Primary Care Physician in 2 weeks.
            * Monitor blood pressure daily and maintain low-sodium diet.
            
            ## 6. SIGNATURE BLOCK
            * **Discharging Physician:** Dr. Sarah Jenkins, MD
            * **Date:** June 29, 2026
            """
        else:
            response_text = "Simulated Response: Agent parameters processed successfully."
            
        return AIMessage(content=response_text)

    def _llm_type(self) -> str:
        return "simulated-chat-openai"

    @property
    def _identifying_params(self) -> dict:
        return {"name": "SimulatedChatOpenAI"}

def get_llm(temperature=0.0, api_key=None) -> BaseChatModel:
    """Returns a ChatOpenAI instance, or a SimulatedChatOpenAI instance if no API Key is available."""
    # Check for provided api_key
    key = api_key
    
    # Check Streamlit state if streamlit is running
    if not key:
        try:
            if "openai_api_key" in st.session_state and st.session_state["openai_api_key"]:
                key = st.session_state["openai_api_key"]
        except Exception:
            pass
            
    # Check Environment
    if not key:
        key = os.environ.get("OPENAI_API_KEY")
        
    if key and key.strip() and not key.startswith("sk-mock"):
        return ChatOpenAI(
            model="gpt-4o-mini",
            temperature=temperature,
            openai_api_key=key
        )
    else:
        return SimulatedChatOpenAI()
