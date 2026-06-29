import datetime
from typing import List, Dict, Any, TypedDict
from langgraph.graph import StateGraph, END

# Import core agent runners
from agents.extractor_agent import run_extractor_agent
from agents.translation_normalization_agent import run_translation_normalization_agent
from agents.completeness_agent import run_completeness_agent
from agents.ehr_validation_agent import run_ehr_validation_agent
from agents.summary_generation_agent import run_summary_generation_agent
from agents.reporting_agent import run_reporting_agent

# Define AgentState schema using TypedDict
class AgentState(TypedDict):
    file_name: str
    file_bytes: bytes
    ingestion_timestamp: str
    file_size: int
    file_type: str
    
    patient_id: str
    patient_name: str
    diagnosis: str
    medications: List[Dict[str, Any]]
    follow_up: str
    physician_signature: str
    
    raw_document_text: str
    source_language: str
    translated_text: str
    normalized_data: Dict[str, Any]
    
    completeness_report: Dict[str, Any]
    ehr_comparison_report: Dict[str, Any]
    risk_score: float
    status: str
    audit_trail: List[Dict[str, Any]]
    updated_by_user: bool
    api_key: str
    
    # Reports output
    report_json_path: str
    report_html_path: str
    report_pdf_path: str

def add_audit_log(state: AgentState, agent_name: str, action: str, details: str) -> List[Dict[str, Any]]:
    """Helper to append a timed log to the state's audit trail."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs = list(state.get("audit_trail", []))
    logs.append({
        "agent": agent_name,
        "timestamp": timestamp,
        "action": action,
        "details": details
    })
    return logs

# Define Node functions for LangGraph (Monitor node is removed and run externally)
def extractor_node(state: AgentState) -> Dict[str, Any]:
    res = run_extractor_agent(state["file_name"], state["file_bytes"], api_key=state.get("api_key"))
    logs = list(state["audit_trail"])
    res_audit = res["audit_entry"]
    res_audit["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs.append(res_audit)
    
    return {
        "patient_id": res["patient_id"],
        "patient_name": res["patient_name"],
        "diagnosis": res["diagnosis"],
        "medications": res["medications"],
        "follow_up": res["follow_up"],
        "physician_signature": res["physician_signature"],
        "raw_document_text": res["raw_document_text"],
        "audit_trail": logs,
        "status": "extracted"
    }

def translation_normalization_node(state: AgentState) -> Dict[str, Any]:
    extracted = {
        "patient_id": state["patient_id"],
        "patient_name": state["patient_name"],
        "diagnosis": state["diagnosis"],
        "medications": state["medications"],
        "follow_up": state["follow_up"]
    }
    res = run_translation_normalization_agent(extracted, api_key=state.get("api_key"))
    logs = list(state["audit_trail"])
    res_audit = res["audit_entry"]
    res_audit["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs.append(res_audit)
    
    return {
        "source_language": res["source_language"],
        "translated_text": res["translated_text"],
        "normalized_data": {
            "normalized_diagnosis": res["normalized_diagnosis"],
            "normalized_medications": res["normalized_medications"]
        },
        "audit_trail": logs,
        "status": "normalized"
    }

def completeness_node(state: AgentState) -> Dict[str, Any]:
    extracted = {
        "patient_id": state["patient_id"],
        "patient_name": state["patient_name"],
        "diagnosis": state["diagnosis"],
        "medications": state["medications"],
        "follow_up": state["follow_up"],
        "physician_signature": state["physician_signature"]
    }
    normalized = {
        "normalized_diagnosis": state["normalized_data"].get("normalized_diagnosis"),
        "normalized_medications": state["normalized_data"].get("normalized_medications")
    }
    
    res = run_completeness_agent(extracted, normalized, api_key=state.get("api_key"))
    logs = list(state["audit_trail"])
    res_audit = res["audit_entry"]
    res_audit["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs.append(res_audit)
    
    next_status = "checked_completeness"
    if res["completeness_score"] < 100 or not state["patient_id"]:
        next_status = "needs_hitl_completeness"
        
    return {
        "completeness_report": {
            "completeness_score": res["completeness_score"],
            "missing_fields": res["missing_fields"],
            "audit_status": res["audit_status"],
            "recommendations": res["recommendations"]
        },
        "audit_trail": logs,
        "status": next_status
    }

def ehr_validation_node(state: AgentState) -> Dict[str, Any]:
    res = run_ehr_validation_agent(
        patient_id=state["patient_id"],
        extracted_meds=state["medications"],
        extracted_followup=state["follow_up"],
        normalized_diagnosis=state["normalized_data"].get("normalized_diagnosis", ""),
        api_key=state.get("api_key")
    )
    logs = list(state["audit_trail"])
    res_audit = res["audit_entry"]
    res_audit["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs.append(res_audit)
    
    risk_score = res["risk_score"]
    next_status = "validated_ehr"
    if risk_score > 8.0:
        next_status = "needs_hitl_validation_high"
    elif risk_score > 2.0:
        next_status = "needs_hitl_validation_medium"
        
    return {
        "ehr_comparison_report": {
            "ehr_data_source": res["ehr_data_source"],
            "active_ehr_record": res["active_ehr_record"],
            "guidelines": res["guidelines"],
            "discrepancies": res["discrepancies"],
            "risk_rating": res["risk_rating"]
        },
        "risk_score": risk_score,
        "audit_trail": logs,
        "status": next_status
    }

def summary_generation_node(state: AgentState) -> Dict[str, Any]:
    res = run_summary_generation_agent(state, api_key=state.get("api_key"))
    logs = list(state["audit_trail"])
    res_audit = res["audit_entry"]
    res_audit["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs.append(res_audit)
    
    return {
        "final_discharge_summary": res["final_discharge_summary"],
        "audit_trail": logs,
        "status": "summary_generated"
    }

def reporting_node(state: AgentState) -> Dict[str, Any]:
    res = run_reporting_agent(state)
    logs = list(state["audit_trail"])
    res_audit = res["audit_entry"]
    res_audit["timestamp"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs.append(res_audit)
    
    return {
        "report_json_path": res["report_json_path"],
        "report_html_path": res["report_html_path"],
        "report_pdf_path": res["report_pdf_path"],
        "audit_trail": logs,
        "status": "completed"
    }

# Build and compile LangGraph State Graph
def build_workflow_graph() -> StateGraph:
    workflow = StateGraph(AgentState)
    
    # 1. Add Nodes (monitor is removed, now it runs as the external watchdog starter)
    workflow.add_node("extractor", extractor_node)
    workflow.add_node("translation_normalization", translation_normalization_node)
    workflow.add_node("completeness", completeness_node)
    workflow.add_node("ehr_validation", ehr_validation_node)
    workflow.add_node("summary_generation", summary_generation_node)
    workflow.add_node("reporting", reporting_node)
    
    # 2. Set Entry Point directly to extraction
    workflow.set_entry_point("extractor")
    
    # 3. Add Edges
    workflow.add_edge("extractor", "translation_normalization")
    workflow.add_edge("translation_normalization", "completeness")
    workflow.add_edge("completeness", "ehr_validation")
    workflow.add_edge("ehr_validation", "summary_generation")
    workflow.add_edge("summary_generation", "reporting")
    workflow.add_edge("reporting", END)
    
    return workflow.compile()
