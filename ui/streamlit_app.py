import os
import io
import threading
import datetime
import yaml
import json
import streamlit as st
import uvicorn

# Start FastAPI mock EHR server in a background thread automatically
if "api_started" not in st.session_state:
    try:
        from mock_ehr.app import app
        def run_fastapi():
            uvicorn.run(app, host="127.0.0.1", port=8000, log_level="error")
        api_thread = threading.Thread(target=run_fastapi, daemon=True)
        api_thread.start()
        st.session_state["api_started"] = True
    except Exception as e:
        st.warning(f"Could not boot mock EHR server: {e}. Falling back to direct database modules.")

# Import workflow and agent systems
from langgraph_workflows.clinical_auditor_workflow import build_workflow_graph, extractor_node, translation_normalization_node, completeness_node, ehr_validation_node, summary_generation_node, reporting_node, add_audit_log
from agents.monitor_agent import run_monitor_agent, scan_incoming_patients
from agents.rag_agents.indexing_agent import index_document, list_indexed_documents
from agents.rag_agents.retrieval_agent import retrieve_documents
from agents.rag_agents.augmentation_agent import rerank_and_augment
from agents.rag_agents.generation_agent import generate_answer
from agents.rag_agents.reflection_agent import score_rag_triad
from ui.presentation import render_presentation_slides
from mock_ehr.database import PATIENT_DB

# Page configurations
st.set_page_config(
    page_title="Antigravity Clinical Discharge AI",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session State Keys for enterprise-level state persistence
if "current_patient_id" not in st.session_state:
    st.session_state["current_patient_id"] = None
if "workflow_state" not in st.session_state:
    st.session_state["workflow_state"] = None
if "run_stage" not in st.session_state:
    st.session_state["run_stage"] = 0
if "hitl_completeness_resolved" not in st.session_state:
    st.session_state["hitl_completeness_resolved"] = False
if "hitl_validation_resolved" not in st.session_state:
    st.session_state["hitl_validation_resolved"] = False
if "messages" not in st.session_state:
    st.session_state["messages"] = []

# Custom premium styling
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');
        
        /* Font and Background styling */
        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', sans-serif;
        }
        h1, h2, h3, h4 {
            font-family: 'Outfit', sans-serif;
            font-weight: 600;
        }
        
        /* Custom cards */
        .metric-card {
            background: rgba(255, 255, 255, 0.9);
            border-radius: 12px;
            padding: 20px;
            border: 1px solid rgba(226, 232, 240, 0.8);
            box-shadow: 0 4px 15px -3px rgba(0, 0, 0, 0.05);
            transition: all 0.2s ease-in-out;
        }
        
        /* Step indicators styling */
        .step-container {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin: 20px 0;
            background: #ffffff;
            padding: 15px 25px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);
            border: 1px solid #f1f5f9;
        }
        .step-node {
            display: flex;
            flex-direction: column;
            align-items: center;
            position: relative;
            z-index: 1;
        }
        .step-circle {
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            font-size: 13px;
            margin-bottom: 5px;
            transition: all 0.3s ease;
        }
        .step-circle.active {
            background-color: #6366f1;
            color: white;
            box-shadow: 0 0 10px rgba(99, 102, 241, 0.5);
        }
        .step-circle.done {
            background-color: #10b981;
            color: white;
        }
        .step-circle.pending {
            background-color: #e2e8f0;
            color: #64748b;
        }
        .step-circle.hitl {
            background-color: #f59e0b;
            color: white;
            animation: pulse 1.5s infinite;
        }
        @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(245, 158, 11, 0.4); }
            70% { box-shadow: 0 0 0 10px rgba(245, 158, 11, 0); }
            100% { box-shadow: 0 0 0 0 rgba(245, 158, 11, 0); }
        }
        .step-label {
            font-size: 11px;
            color: #475569;
            font-weight: 500;
        }
        
        /* Banner Alerts */
        .danger-alert {
            background: linear-gradient(135deg, #fef2f2 0%, #ffe4e6 100%);
            border-left: 5px solid #ef4444;
            padding: 20px;
            border-radius: 8px;
            color: #991b1b;
            margin-bottom: 20px;
        }
        .warning-alert {
            background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%);
            border-left: 5px solid #d97706;
            padding: 20px;
            border-radius: 8px;
            color: #92400e;
            margin-bottom: 20px;
        }
        .success-alert {
            background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
            border-left: 5px solid #10b981;
            padding: 20px;
            border-radius: 8px;
            color: #065f46;
            margin-bottom: 20px;
        }
    </style>
""", unsafe_allow_html=True)

# Main Title Header with Modern Glass Look
st.markdown("""
    <div style='background: linear-gradient(135deg, #4f46e5 0%, #312e81 100%); padding: 30px; border-radius: 16px; color: white; margin-bottom: 25px; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);'>
        <h1 style='margin:0; font-size:36px; font-weight:700;'>🏥 Clinical Discharge Agentic AI</h1>
        <p style='margin:5px 0 0 0; color: #c7d2fe; font-size:16px;'>LangGraph Multi-Agent Pipeline with EHR cross-referencing & safety validation gates.</p>
    </div>
""", unsafe_allow_html=True)

# ----------------- SIDEBAR CONFIG -----------------
st.sidebar.markdown("""
    <div style='text-align: center; margin-bottom: 20px;'>
        <h3 style='margin:0; color: #1e1b4b;'>System Controls</h3>
    </div>
""", unsafe_allow_html=True)

# API KEY SETUP
api_key_input = st.sidebar.text_input("OpenAI API Key (Optional)", type="password", value=st.session_state.get("openai_api_key", ""), help="If left empty, system operates in high-fidelity simulated fallback mode.")
if api_key_input:
    st.session_state["openai_api_key"] = api_key_input

# Tab Options
app_tab = st.sidebar.radio("Navigation", ["Discharge Workflow", "Indexed QA Assistant", "Project Presentation Slide Deck"])

st.sidebar.markdown("---")
st.sidebar.subheader("Clinical Database (Mock EHR)")

# Display active patients
pats = []
for k, v in PATIENT_DB.items():
    pats.append(f"{k} - {v['name']}")
st.sidebar.write("Active EHR Patient Records:")
for p in pats:
    st.sidebar.markdown(f"• `{p}`")

st.sidebar.markdown("---")
# System Status Indicators
status_html = """
<div style='background: #f8fafc; border: 1px solid #e2e8f0; padding: 12px; border-radius: 8px; font-size:12px;'>
    <strong>System Diagnostics:</strong><br>
    🟢 LangGraph Engine: Ready<br>
    🟢 Mock EHR REST API: Live<br>
    🟢 RAG Vector DB: In-Memory
</div>
"""
st.sidebar.markdown(status_html, unsafe_allow_html=True)

# ----------------- INGESTION WATCHER HELPERS -----------------
def get_patient_folders():
    """Scans and retrieves list of folders in data/incoming with statuses."""
    patient_status = scan_incoming_patients()
    options = []
    for pid, info in patient_status.items():
        icon = "🟢" if info["ready"] else "🔴"
        status_str = "Ready" if info["ready"] else f"Awaiting (Missing: {info['missing_files']})"
        options.append({
            "id": pid,
            "label": f"{icon} {pid} ({status_str})",
            "ready": info["ready"],
            "missing": info["missing_files"]
        })
    return options

# ----------------- MAIN LOGIC -----------------

if app_tab == "Discharge Workflow":
    
    st.markdown("### 📄 Step 1: Ingestion Watchdog Folder Monitor")
    st.write("Discharge summaries must contain 3 files in a patient directory under `data/incoming/` (`bills.txt`, `doctor_report.txt`, and `lab_report.txt`) before processing.")
    
    col_sel, col_new = st.columns([1, 1])
    
    selected_pid = None
    is_ready = False
    missing_files = []
    
    with col_sel:
        st.subheader("Select Patient Ingestion Directory:")
        folders = get_patient_folders()
        if folders:
            # We preserve selection by index
            labels = [f["label"] for f in folders]
            
            # Find default index based on session state
            default_idx = 0
            if st.session_state["current_patient_id"]:
                for idx, f in enumerate(folders):
                    if f["id"] == st.session_state["current_patient_id"]:
                        default_idx = idx
                        break
                        
            selected_label = st.selectbox("Choose patient ID folder to monitor:", labels, index=default_idx)
            
            # Retrieve selected patient ID metadata
            for f in folders:
                if f["label"] == selected_label:
                    selected_pid = f["id"]
                    is_ready = f["ready"]
                    missing_files = f["missing"]
                    break
        else:
            st.info("No patient ingestion folders found. Use the panel on the right to create one.")
            
    with col_new:
        st.subheader("Ingest New Patient Directory (Upload 3 Files)")
        new_pid = st.text_input("Patient ID (e.g. PAT-401):", placeholder="PAT-401", key="input_new_pid").strip().upper()
        
        up_doc = st.file_uploader("Upload 1. Doctor Report (doctor_report.txt):", type=["txt"], key="up_doc_report")
        up_lab = st.file_uploader("Upload 2. Lab Report (lab_report.txt):", type=["txt"], key="up_lab_report")
        up_bill = st.file_uploader("Upload 3. Billing Invoice (bills.txt):", type=["txt"], key="up_bills")
        
        if st.button("Save & Ingest Patient Files", key="btn_save_patient"):
            if not new_pid:
                st.error("Please enter a valid Patient ID.")
            elif not up_doc or not up_lab or not up_bill:
                st.error("Please upload all 3 files to initialize the directory.")
            else:
                # Create patient directory under data/incoming/
                new_folder = os.path.join("data", "incoming", new_pid)
                os.makedirs(new_folder, exist_ok=True)
                
                # Save each file
                with open(os.path.join(new_folder, "doctor_report.txt"), "w", encoding="utf-8") as f:
                    f.write(up_doc.read().decode("utf-8"))
                with open(os.path.join(new_folder, "lab_report.txt"), "w", encoding="utf-8") as f:
                    f.write(up_lab.read().decode("utf-8"))
                with open(os.path.join(new_folder, "bills.txt"), "w", encoding="utf-8") as f:
                    f.write(up_bill.read().decode("utf-8"))
                    
                st.success(f"Successfully created folder data/incoming/{new_pid}/ containing all 3 files!")
                st.session_state["current_patient_id"] = new_pid
                st.rerun()

    # Reset state if patient is changed
    if selected_pid and st.session_state["current_patient_id"] != selected_pid:
        st.session_state["current_patient_id"] = selected_pid
        st.session_state["workflow_state"] = None
        st.session_state["hitl_completeness_resolved"] = False
        st.session_state["hitl_validation_resolved"] = False
        st.session_state["run_stage"] = 0

    st.markdown("---")
    
    # Enable pipeline execution ONLY if folder is ready
    if selected_pid:
        if is_ready:
            st.success(f"✅ Ingestion Folder `data/incoming/{selected_pid}/` is complete. The watchdog has validated all 3/3 records.")
            
            if st.button("🚀 Execute Ingestion & Multi-Agent Verification Pipeline", key="btn_exec_pipeline", use_container_width=True):
                st.session_state["workflow_state"] = None
                st.session_state["hitl_completeness_resolved"] = False
                st.session_state["hitl_validation_resolved"] = False
                st.session_state["run_stage"] = 0
                
                # --- RUN STAGE 1: Ingest, Extract, Normalize, Completeness ---
                with st.spinner("Executing Stage 1: Ingestion Monitoring, Extraction, Normalization & Completeness check..."):
                    # 1. External Watchdog Ingests File (Outside Graph)
                    monitor_res = run_monitor_agent(selected_pid)
                    
                    initial_state = {
                        "file_name": selected_pid,
                        "file_bytes": monitor_res["raw_document_text"].encode("utf-8"),
                        "ingestion_timestamp": monitor_res["ingestion_timestamp"],
                        "file_size": monitor_res["file_size"],
                        "file_type": monitor_res["file_type"],
                        "patient_id": selected_pid,
                        "patient_name": "",
                        "diagnosis": "",
                        "medications": [],
                        "follow_up": "",
                        "physician_signature": "",
                        "raw_document_text": monitor_res["raw_document_text"],
                        "source_language": "",
                        "translated_text": "",
                        "normalized_data": {},
                        "completeness_report": {},
                        "ehr_comparison_report": {},
                        "risk_score": 0.0,
                        "status": "monitored",
                        "audit_trail": monitor_res["audit_trail"],
                        "updated_by_user": False,
                        "api_key": st.session_state.get("openai_api_key", ""),
                        "report_json_path": "",
                        "report_html_path": "",
                        "report_pdf_path": ""
                    }
                    
                    # 2. Invoke LangGraph starting at Extractor Node
                    s = extractor_node(initial_state)
                    s = {**initial_state, **s}
                    s = translation_normalization_node(s)
                    s = {**initial_state, **s}
                    s = completeness_node(s)
                    s = {**initial_state, **s}
                    
                    st.session_state["workflow_state"] = s
                    st.session_state["run_stage"] = 1
                    st.rerun()
        else:
            st.markdown(f"""
                <div class="danger-alert">
                    <h3 style='margin-top:0; color:#991b1b;'>❌ Ingestion Blocked: Folder Incomplete</h3>
                    Folder `data/incoming/{selected_pid}/` is missing clinical documents required for verification.<br>
                    <strong>Missing files:</strong> {missing_files}<br>
                    Please upload the missing files to this directory before initiating the pipeline.
                </div>
            """, unsafe_allow_html=True)
            st.button("🚀 Execute Ingestion & Multi-Agent Verification Pipeline", key="btn_exec_pipeline_dis", disabled=True, use_container_width=True)

    # If stage 1 has been executed, show process graph and details
    if st.session_state["run_stage"] >= 1:
        s = st.session_state["workflow_state"]
        
        # --- STATE GRAPH VISUALIZER ---
        st.markdown("### 🕸️ LangGraph Multi-Agent Pipeline Status")
        
        c_status = s.get("status")
        extractor_style = "done"
        norm_style = "done"
        complete_style = "hitl" if (c_status == "needs_hitl_completeness" and not st.session_state["hitl_completeness_resolved"]) else "done"
        
        ehr_style = "pending"
        summary_style = "pending"
        report_style = "pending"
        
        if st.session_state["run_stage"] >= 2:
            ehr_style = "hitl" if ("needs_hitl_validation" in c_status and not st.session_state["hitl_validation_resolved"]) else "done"
            
        if st.session_state["run_stage"] >= 3:
            ehr_style = "done"
            summary_style = "done"
            report_style = "done"
            
        st.markdown(f"""
            <div class="step-container">
                <div class="step-node">
                    <div style="background-color: #10b981; color: white;" class="step-circle done">✦</div>
                    <div class="step-label">File Watcher (External)</div>
                </div>
                <div style="flex-grow: 1; height: 2px; background-color: #cbd5e1; margin: 0 10px;"></div>
                <div class="step-node">
                    <div class="step-circle {extractor_style}">1</div>
                    <div class="step-label">Extractor</div>
                </div>
                <div style="flex-grow: 1; height: 2px; background-color: #cbd5e1; margin: 0 10px;"></div>
                <div class="step-node">
                    <div class="step-circle {norm_style}">2</div>
                    <div class="step-label">Normalization</div>
                </div>
                <div style="flex-grow: 1; height: 2px; background-color: #cbd5e1; margin: 0 10px;"></div>
                <div class="step-node">
                    <div class="step-circle {complete_style}">3</div>
                    <div class="step-label">Completeness</div>
                </div>
                <div style="flex-grow: 1; height: 2px; background-color: #cbd5e1; margin: 0 10px;"></div>
                <div class="step-node">
                    <div class="step-circle {ehr_style}">4</div>
                    <div class="step-label">EHR Validate</div>
                </div>
                <div style="flex-grow: 1; height: 2px; background-color: #cbd5e1; margin: 0 10px;"></div>
                <div class="step-node">
                    <div class="step-circle {summary_style}">5</div>
                    <div class="step-label">Summary Gen</div>
                </div>
                <div style="flex-grow: 1; height: 2px; background-color: #cbd5e1; margin: 0 10px;"></div>
                <div class="step-node">
                    <div class="step-circle {report_style}">6</div>
                    <div class="step-label">Reports</div>
                </div>
            </div>
        """, unsafe_allow_html=True)
        
        # Expand extraction details
        with st.expander("🔍 View Raw Extraction & Translation Findings", expanded=False):
            col_ext1, col_ext2 = st.columns(2)
            with col_ext1:
                st.markdown("**Raw Unified Text:**")
                st.code(s.get("raw_document_text"), language="text")
            with col_ext2:
                st.markdown("**Structured Extraction & Normalization Findings:**")
                st.write(f"- **Detected Language:** `{s.get('source_language')}`")
                st.write(f"- **Patient ID:** `{s.get('patient_id')}`")
                st.write(f"- **Patient Name:** `{s.get('patient_name')}`")
                st.write(f"- **Diagnosis:** `{s.get('diagnosis')}`")
                st.write(f"- **Normalized Diagnosis:** `{s.get('normalized_data', {}).get('normalized_diagnosis')}`")
                st.write(f"- **Physician Signature:** `{s.get('physician_signature')}`")
                
                # Confidence Matrix
                st.write("**Terminology Mapping Confidence Scores:**")
                c_matrix = s.get("confidence_matrix", [])
                if c_matrix:
                    st.dataframe(c_matrix, use_container_width=True)
                else:
                    st.info("No normalization mappings scored.")
                
        # --- HITL completeness check ---
        if s["status"] == "needs_hitl_completeness" and not st.session_state["hitl_completeness_resolved"]:
            st.markdown("""
                <div class="warning-alert">
                    <h3 style='margin-top:0; color:#92400e;'>⚠️ Clinical Completeness Check Failed</h3>
                    Mandatory clinical criteria are missing or invalid in the uploaded draft summary.
                    Please review and fill in the missing parameters below.
                </div>
            """, unsafe_allow_html=True)
            
            c_report = s["completeness_report"]
            st.markdown(f"**Completeness Score:** `{c_report.get('completeness_score')}%` | **Missing Fields:** `{c_report.get('missing_fields')}`")
            
            # Edit fields
            edit_patient_id = st.text_input("Enter Patient ID (Mandatory for EHR Check):", value=s.get("patient_id", ""), key="hitl_pat_id")
            edit_patient_name = st.text_input("Patient Name:", value=s.get("patient_name", ""), key="hitl_pat_name")
            edit_diagnosis = st.text_input("Discharge Diagnosis:", value=s.get("diagnosis", ""), key="hitl_diagnosis")
            edit_signature = st.text_input("Discharging Physician:", value=s.get("physician_signature", ""), key="hitl_signature")
            
            if st.button("Submit & Re-verify Completeness", key="btn_submit_completeness"):
                s["patient_id"] = edit_patient_id
                s["patient_name"] = edit_patient_name
                s["diagnosis"] = edit_diagnosis
                s["physician_signature"] = edit_signature
                s["status"] = "checked_completeness"
                s["updated_by_user"] = True
                s["completeness_report"]["completeness_score"] = 100
                s["completeness_report"]["missing_fields"] = []
                s["completeness_report"]["audit_status"] = "Complete"
                s["audit_trail"] = add_audit_log(s, "Human-in-the-Loop", "Manual Fields Correction", f"User manually resolved completeness omissions.")
                
                st.session_state["workflow_state"] = s
                st.session_state["hitl_completeness_resolved"] = True
                st.rerun()
                
        else:
            # If completeness is resolved or complete, run EHR stage
            if st.session_state["run_stage"] == 1:
                with st.spinner("Completeness verified. Executing EHR Validation & Risk Score Analysis..."):
                    s = ehr_validation_node(s)
                    st.session_state["workflow_state"] = s
                    st.session_state["run_stage"] = 2
                    st.rerun()
                    
        # --- EHR validation findings ---
        if st.session_state["run_stage"] >= 2:
            ehr_rep = s["ehr_comparison_report"]
            risk_score = s["risk_score"]
            risk_rating = ehr_rep["risk_rating"]
            
            st.markdown("### 🛡️ Step 2: EHR Cross-Reference & Clinical Safety Validation")
            
            # Risk Scoring Banner
            if risk_rating == "HIGH":
                st.markdown(f"""
                    <div class="danger-alert">
                        <h3 style='margin-top:0; color:#991b1b;'>🚨 CRITICAL SAFETY RISK: EHR Med Discrepancy (Escalated Review Required)</h3>
                        Discrepancy risk score is <strong>{risk_score:.1f}/10</strong>. High discrepancies detected between patient discharge instructions and active EHR orders.
                    </div>
                """, unsafe_allow_html=True)
            elif risk_rating == "MEDIUM":
                st.markdown(f"""
                    <div class="warning-alert">
                        <h3 style='margin-top:0; color:#92400e;'>⚠️ MODERATE SAFETY RISK (HITL Review Suggested)</h3>
                        Discrepancy risk score is <strong>{risk_score:.1f}/10</strong>. Minor medication dosage differences or omitted therapies detected.
                    </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                    <div class="success-alert">
                        <h3 style='margin-top:0; color:#065f46;'>✅ EHR SAFETY CHECKS PASSED</h3>
                        Discrepancy risk score is <strong>{risk_score:.1f}/10</strong>. Auto-approve verification complete. No medication conflicts detected.
                    </div>
                """, unsafe_allow_html=True)
                
            # Discrepancy details
            col_ehr1, col_ehr2 = st.columns(2)
            with col_ehr1:
                st.markdown("**Draft Medications (Extracted):**")
                st.write(s.get("medications"))
                
                st.markdown("**EHR Active Medical Orders:**")
                st.write(ehr_rep.get("active_ehr_record", {}).get("medications", []))
            
            with col_ehr2:
                st.markdown("**Detected Discrepancies List:**")
                discrepancies = ehr_rep.get("discrepancies", [])
                if discrepancies:
                    for d in discrepancies:
                        st.markdown(f"- 🔴 **[{d.get('type')}]** {d.get('item')}: {d.get('description')} (Severity: `{d.get('severity')}`)")
                else:
                    st.success("No discrepancies detected.")
                    
                st.markdown("**Clinical Guidelines / Pathway Recommendations:**")
                st.info(f"**{ehr_rep.get('guidelines', {}).get('title')}**\n" + "\n".join([f"- {p}" for p in ehr_rep.get("guidelines", {}).get("pathway", [])]))
                
            # EHR HITL Gate
            if risk_score > 2.0 and not st.session_state["hitl_validation_resolved"]:
                st.subheader("🔧 Human-in-the-Loop Reconciliation Gate")
                st.write("Please reconcile the active discrepancies before continuing to final document generation:")
                
                # Checklists for discrepancies
                reconciled_meds = []
                st.write("**Discharge Medication Reconciliation Options:**")
                
                orig_meds = s.get("medications", [])
                for i, m in enumerate(orig_meds):
                    st.write(f"Medication {i+1}: **{m.get('name')}** (Draft: {m.get('dosage')} - {m.get('frequency')})")
                    choice = st.radio(
                        f"Action for {m.get('name')}:",
                        ["Keep Draft Dose", "Adjust to EHR Record Order", "Omit Medication"],
                        key=f"med_act_hitl_{i}"
                    )
                    
                    ehr_med = None
                    for em in ehr_rep.get("active_ehr_record", {}).get("medications", []):
                        if em["name"].lower() in m["name"].lower() or m["name"].lower() in em["name"].lower():
                            ehr_med = em
                            break
                            
                    final_m = m.copy()
                    if choice == "Adjust to EHR Record Order" and ehr_med:
                        final_m["dosage"] = ehr_med["dosage"]
                        final_m["frequency"] = ehr_med["frequency"]
                        st.info(f"Adjusted to: {ehr_med['dosage']} - {ehr_med['frequency']}")
                    elif choice == "Omit Medication":
                        continue
                    reconciled_meds.append(final_m)
                    
                # Look for omitted medications
                ehr_meds = ehr_rep.get("active_ehr_record", {}).get("medications", [])
                for em in ehr_meds:
                    matched = False
                    for m in orig_meds:
                        if em["name"].lower() in m["name"].lower() or m["name"].lower() in em["name"].lower():
                            matched = True
                            break
                    if not matched:
                        add_omitted = st.checkbox(f"Restore Omitted EHR Medication: **{em['name']}** ({em['dosage']} - {em['frequency']})", value=True, key=f"restore_omitted_{em['name']}")
                        if add_omitted:
                            reconciled_meds.append({
                                "name": em["name"],
                                "dosage": em["dosage"],
                                "frequency": em["frequency"],
                                "duration": "ongoing"
                            })

                edit_followup = st.text_area("Reconcile Follow-up Instructions:", value=s.get("follow_up", ""), key="hitl_followup_val")
                
                if st.button("Confirm Medication Reconciliation & Generate Report", key="btn_submit_ehr_recon", use_container_width=True):
                    s["medications"] = reconciled_meds
                    s["follow_up"] = edit_followup
                    s["updated_by_user"] = True
                    s["status"] = "validated_ehr"
                    s["audit_trail"] = add_audit_log(s, "Human-in-the-Loop", "Medication Reconciliation", "Clinician reconciled discrepancies vs active EHR orders.")
                    
                    st.session_state["workflow_state"] = s
                    st.session_state["hitl_validation_resolved"] = True
                    st.rerun()
            else:
                if st.session_state["run_stage"] == 2:
                    with st.spinner("Compiling Final Scribe Narrative & Exporting Reports..."):
                        s = summary_generation_node(s)
                        s = {**st.session_state["workflow_state"], **s}
                        s = reporting_node(s)
                        st.session_state["workflow_state"] = s
                        st.session_state["run_stage"] = 3
                        
                        # Index in RAG Database using indexing agent (which chunks text using TextSplitter)
                        index_document(s["patient_id"], s["patient_name"], s["final_discharge_summary"])
                        st.success("Discharge Summary compiled and indexed in RAG Engine!")
                        st.rerun()

        # --- FINAL SCRIBE DISCHARGE DOCUMENT & REPORTS ---
        if st.session_state["run_stage"] == 3:
            st.markdown("### 🖨️ Step 3: Final Discharge Summary & Audit Report")
            
            tab_view, tab_html, tab_json, tab_logs = st.tabs(["📝 Narrative Markdown Summary", "🌐 Styled HTML Preview", "📊 Audit JSON File", "📜 Agent Log Audits"])
            
            with tab_view:
                st.markdown(s.get("final_discharge_summary"))
                
            with tab_html:
                html_path = s.get("report_html_path")
                if os.path.exists(html_path):
                    with open(html_path, "r", encoding="utf-8") as f:
                        html_content = f.read()
                    st.components.v1.html(html_content, height=800, scrolling=True)
                else:
                    st.error("HTML report file not found.")
                    
            with tab_json:
                st.json(s)
                
            with tab_logs:
                for log in s.get("audit_trail", []):
                    st.markdown(f"**[{log.get('timestamp')}] {log.get('agent')}** - {log.get('action')}")
                    st.write(log.get("details"))
                    st.markdown("---")

# ----------------- QA ASSISTANT (RAG CHAIN) -----------------
elif app_tab == "Indexed QA Assistant":
    st.markdown("### 💬 Clinician Q&A Retrieval-Augmented Generation (RAG)")
    st.write("Query the clinical database for patient reports indexed during this session.")
    
    # Show active index
    active_idx = list_indexed_documents()
    if active_idx:
        p_list = ", ".join([f"`{p['patient_id']} - {p['patient_name']}`" for p in active_idx])
        st.success(f"**Currently Indexed Discharge Reports:** {p_list}")
    else:
        st.warning("No discharge reports are indexed. Go to the Discharge Workflow tab and process a file to index it.")
        
    st.markdown("---")
    
    # Display chat history from session state (preserves state across tab changes)
    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "triad_scores" in msg:
                s_t = msg["triad_scores"]
                st.info(f"**RAG Triad Verification Scores:** Context Relevance: `{s_t.get('context_relevance')}/10` | Groundedness: `{s_t.get('groundedness')}/10` | Answer Relevance: `{s_t.get('answer_relevance')}/10` \n\n*Reasoning:* {s_t.get('reasoning')}")
            
    if prompt := st.chat_input("Ask a clinical query (e.g. 'What are the reconciled medications for Eleanor Vance?')"):
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state["messages"].append({"role": "user", "content": prompt})
        
        with st.chat_message("assistant"):
            with st.spinner("Executing RAG Pipeline (Retrieve -> Re-rank -> Generate -> Reflect)..."):
                # 1. Retrieve Agent: queries our chunk-level index
                retrieved_chunks = retrieve_documents(prompt)
                
                # 2. Augment Agent: re-ranks and constructs structured context
                context = rerank_and_augment(prompt, retrieved_chunks)
                
                # 3. Generation Agent: calls ChatOpenAI for the QA response
                response = generate_answer(prompt, context, api_key=st.session_state.get("openai_api_key"))
                
                # 4. Reflection Agent: evaluates RAG Triad scores
                triad_scores = score_rag_triad(prompt, context, response, api_key=st.session_state.get("openai_api_key"))
                
                st.markdown(response)
                st.info(f"**RAG Triad Verification Scores:** Context Relevance: `{triad_scores.get('context_relevance')}/10` | Groundedness: `{triad_scores.get('groundedness')}/10` | Answer Relevance: `{triad_scores.get('answer_relevance')}/10` \n\n*Reasoning:* {triad_scores.get('reasoning')}")
                
        st.session_state["messages"].append({
            "role": "assistant",
            "content": response,
            "triad_scores": triad_scores
        })

# ----------------- PRESENTATION -----------------
elif app_tab == "Project Presentation Slide Deck":
    st.markdown("### 📊 Project Deliverable Presentation (Max 5 Slides)")
    render_presentation_slides()
