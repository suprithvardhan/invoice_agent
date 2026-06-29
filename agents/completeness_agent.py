import json
import yaml
from agents.llm_client import get_llm
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

def run_completeness_agent(extracted_data: dict, normalized_data: dict, api_key: str = None) -> dict:
    """
    Evaluates whether the clinical document has all mandatory fields and computes completeness score.
    Fails validation if any mandatory fields are missing.
    """
    # 1. Load Rules and Personas
    with open("configs/rules.yaml", "r", encoding="utf-8") as f:
        rules_config = yaml.safe_load(f)
        
    with open("configs/persona_clinical_agent.yaml", "r", encoding="utf-8") as f:
        persona_config = yaml.safe_load(f)
        
    mandatory_fields = rules_config.get("mandatory_clinical_fields", [])
    mandatory_fields_str = yaml.dump(mandatory_fields)
    
    system_prompt = persona_config["completeness_agent"]["system_prompt"].format(
        mandatory_fields=mandatory_fields_str
    )
    
    llm = get_llm(temperature=0.0, api_key=api_key)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt + "\nYour output MUST be a valid JSON with keys: completeness_score, missing_fields, audit_status, recommendations. Return ONLY raw JSON."),
        ("user", "Here is the extracted and normalized clinical data:\nExtracted:\n{extracted_json}\n\nNormalized:\n{normalized_json}")
    ])
    
    chain = prompt | llm | JsonOutputParser()
    
    try:
        report = chain.invoke({
            "extracted_json": json.dumps(extracted_data),
            "normalized_json": json.dumps(normalized_data)
        })
        if "completeness_score" not in report:
            raise ValueError()
    except Exception as e:
        # Fall back to dynamic checklist evaluator (no hardcoding)
        missing = []
        # Bundle data
        full_data = {**extracted_data, **normalized_data}
        
        # Check presence of each mandatory field
        for field_info in mandatory_fields:
            field_name = field_info.get("field")
            val = full_data.get(field_name)
            if not val:
                # If checking medications/normalized meds
                if field_name == "medications" and not normalized_data.get("normalized_medications"):
                    missing.append(field_name)
                elif field_name == "diagnosis" and not normalized_data.get("normalized_diagnosis"):
                    missing.append(field_name)
                elif field_name not in ["medications", "diagnosis"]:
                    missing.append(field_name)
                    
        score = int((len(mandatory_fields) - len(missing)) / len(mandatory_fields) * 100)
        report = {
            "completeness_score": score,
            "missing_fields": missing,
            "audit_status": "Complete" if score == 100 else "Incomplete",
            "recommendations": f"Provide values for missing mandatory fields: {missing}." if missing else "All fields verified."
        }
        
    return {
        "completeness_score": report.get("completeness_score", 100),
        "missing_fields": report.get("missing_fields", []),
        "audit_status": report.get("audit_status", "Complete"),
        "recommendations": report.get("recommendations", ""),
        "audit_entry": {
            "agent": "Clinical Data Completeness Agent",
            "timestamp": None,
            "action": f"Completeness check complete. Status: {report.get('audit_status')}",
            "details": f"Score: {report.get('completeness_score')}%. Missing fields: {report.get('missing_fields')}"
        }
    }
