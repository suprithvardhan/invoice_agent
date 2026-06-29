import os
import json
import yaml

def generate_html_report(state: dict, output_dir: str) -> str:
    """Generates a print-friendly HTML report with modern CSS styling."""
    patient_id = state.get("patient_id", "UNKNOWN")
    patient_name = state.get("patient_name", "Unknown Patient")
    risk_score = state.get("risk_score", 0.0)
    risk_rating = state.get("ehr_comparison_report", {}).get("risk_rating", "LOW")
    
    # Map risk colors
    risk_color = "#10b981" # Green
    if risk_rating == "MEDIUM":
        risk_color = "#f59e0b" # Orange
    elif risk_rating == "HIGH":
        risk_color = "#ef4444" # Red
        
    discrepancies = state.get("ehr_comparison_report", {}).get("discrepancies", [])
    disc_rows = ""
    if discrepancies:
        for d in discrepancies:
            disc_rows += f"""
            <tr class="discrepancy-row">
                <td style="color: #ef4444; font-weight: bold;">{d.get('type','')}</td>
                <td>{d.get('item','')}</td>
                <td>{d.get('description','')}</td>
                <td><span class="badge badge-high">{d.get('severity','')}</span></td>
            </tr>
            """
    else:
        disc_rows = "<tr><td colspan='4' style='text-align: center; color: #6b7280;'>No discrepancies detected against active EHR records.</td></tr>"

    audit_logs = ""
    for log in state.get("audit_trail", []):
        audit_logs += f"""
        <div class="log-item">
            <span class="log-time">[{log.get('timestamp','')}]</span>
            <strong>{log.get('agent','')}</strong>: {log.get('action','')} - <span style="color: #6b7280;">{log.get('details','')}</span>
        </div>
        """

    # Formulate medications rows
    med_rows = ""
    meds = state.get("medications", [])
    if meds:
        for m in meds:
            med_rows += f"""
            <tr>
                <td><strong>{m.get('name','')}</strong></td>
                <td>{m.get('dosage','')}</td>
                <td>{m.get('frequency','')}</td>
                <td>{m.get('duration','')}</td>
            </tr>
            """
    else:
        med_rows = "<tr><td colspan='4' style='text-align: center; color: #6b7280;'>No medications prescribed.</td></tr>"

    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Clinical Discharge Summary Audit Report - {patient_id}</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        body {{
            font-family: 'Inter', sans-serif;
            color: #1f2937;
            background-color: #f9fafb;
            margin: 0;
            padding: 40px;
            line-height: 1.6;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: #ffffff;
            padding: 40px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
            border: 1px solid #e5e7eb;
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid #f3f4f6;
            padding-bottom: 24px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            margin: 0;
            font-size: 24px;
            color: #111827;
            font-weight: 700;
        }}
        .badge {{
            padding: 6px 12px;
            border-radius: 9999px;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .badge-risk {{
            background-color: {risk_color}22;
            color: {risk_color};
            border: 1px solid {risk_color}44;
        }}
        .badge-high {{
            background-color: #ef444422;
            color: #ef4444;
        }}
        .grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }}
        .card {{
            background: #f9fafb;
            padding: 20px;
            border-radius: 8px;
            border: 1px solid #f3f4f6;
        }}
        .card h3 {{
            margin-top: 0;
            font-size: 16px;
            color: #374151;
            border-bottom: 1px solid #e5e7eb;
            padding-bottom: 8px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
            font-size: 14px;
        }}
        th, td {{
            text-align: left;
            padding: 12px 14px;
            border-bottom: 1px solid #e5e7eb;
        }}
        th {{
            background-color: #f3f4f6;
            color: #4b5563;
            font-weight: 600;
        }}
        .discrepancy-row {{
            background-color: #fffbeb;
        }}
        .summary-box {{
            background-color: #eff6ff;
            border-left: 4px solid #3b82f6;
            padding: 20px;
            border-radius: 0 8px 8px 0;
            margin-bottom: 30px;
            white-space: pre-wrap;
            font-family: inherit;
        }}
        .log-section {{
            margin-top: 40px;
            border-top: 1px solid #e5e7eb;
            padding-top: 20px;
        }}
        .log-item {{
            font-size: 13px;
            padding: 6px 0;
            border-bottom: 1px dashed #f3f4f6;
        }}
        .log-time {{
            color: #9ca3af;
            font-family: monospace;
        }}
        .footer {{
            text-align: center;
            margin-top: 40px;
            color: #9ca3af;
            font-size: 12px;
        }}
        @media print {{
            body {{ padding: 0; background: none; }}
            .container {{ box-shadow: none; border: none; padding: 0; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1>Clinical Discharge Audit Report</h1>
                <span style="color: #6b7280; font-size: 14px;">Verification Date: {state.get('ingestion_timestamp','')}</span>
            </div>
            <div>
                <span class="badge badge-risk">Risk Score: {risk_score:.1f} ({risk_rating})</span>
            </div>
        </div>
        
        <div class="grid">
            <div class="card">
                <h3>Patient Demographics</h3>
                <p><strong>Patient ID:</strong> {patient_id}</p>
                <p><strong>Patient Name:</strong> {patient_name}</p>
                <p><strong>Discharge Diagnosis:</strong> {state.get('diagnosis','')}</p>
                <p><strong>Normalized:</strong> {state.get('normalized_data',{}).get('normalized_diagnosis','')}</p>
            </div>
            <div class="card">
                <h3>Completeness Checklist</h3>
                <p><strong>Completeness Score:</strong> {state.get('completeness_report', {}).get('completeness_score', 0)}%</p>
                <p><strong>Audit Status:</strong> {state.get('completeness_report', {}).get('audit_status', 'Pending')}</p>
                <p><strong>Missing Fields:</strong> {', '.join(state.get('completeness_report', {}).get('missing_fields', [])) or 'None'}</p>
                <p><strong>Physician Signature:</strong> {state.get('physician_signature', 'Missing')}</p>
            </div>
        </div>

        <h3>Prescribed Discharge Medications</h3>
        <table>
            <thead>
                <tr>
                    <th>Medication Name</th>
                    <th>Dosage</th>
                    <th>Frequency</th>
                    <th>Duration</th>
                </tr>
            </thead>
            <tbody>
                {med_rows}
            </tbody>
        </table>

        <h3>EHR Cross-Reference Discrepancies</h3>
        <table>
            <thead>
                <tr>
                    <th>Discrepancy Type</th>
                    <th>Item</th>
                    <th>Description</th>
                    <th>Severity</th>
                </tr>
            </thead>
            <tbody>
                {disc_rows}
            </tbody>
        </table>

        <h3>Final Discharge Summary Narrative</h3>
        <div class="summary-box">{state.get('final_discharge_summary', 'No summary generated yet.')}</div>

        <div class="log-section">
            <h3>Workflow Audit Trail Logs</h3>
            {audit_logs}
        </div>

        <div class="footer">
            Generated by Antigravity Discharge Monitor &copy; 2026. Confidential Medical Document.
        </div>
    </div>
</body>
</html>
"""
    file_path = os.path.join(output_dir, f"report_{patient_id}_summary.html")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    return file_path

def run_reporting_agent(state: dict) -> dict:
    """
    Saves final JSON audits, generates beautiful HTML summaries.
    """
    # 1. Load Rules for Output Directory
    with open("configs/rules.yaml", "r", encoding="utf-8") as f:
        rules_config = yaml.safe_load(f)
        
    output_dir = rules_config.get("reporting", {}).get("output_directory", "d:/projects/capstone/reports")
    
    # Ensure directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    patient_id = state.get("patient_id", "UNKNOWN")
    
    # 2. Write Audit Trail JSON
    audit_file_path = os.path.join(output_dir, f"report_{patient_id}_audit.json")
    with open(audit_file_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, default=str)
        
    # 3. Write HTML report
    html_file_path = generate_html_report(state, output_dir)
    
    # 4. Generate Mock PDF path (represented as markdown / print-friendly for clinician review)
    pdf_file_path = os.path.join(output_dir, f"report_{patient_id}_summary.pdf")
    # For a real system we would compile this, for this codebase we create a text summary labeled as PDF or a simple file
    with open(pdf_file_path, "w", encoding="utf-8") as f:
        f.write(f"CLINICAL DISCHARGE AUDIT - {patient_id}\n")
        f.write(f"Patient Name: {state.get('patient_name')}\n")
        f.write(f"Risk Rating: {state.get('ehr_comparison_report', {}).get('risk_rating')}\n")
        f.write(f"Risk Score: {state.get('risk_score')}\n")
        f.write(f"Completeness Score: {state.get('completeness_report', {}).get('completeness_score')}\n")
        f.write("\nDISCHARGE SUMMARY NARRATIVE:\n")
        f.write(state.get('final_discharge_summary', ''))
        
    return {
        "report_json_path": audit_file_path.replace("\\", "/"),
        "report_html_path": html_file_path.replace("\\", "/"),
        "report_pdf_path": pdf_file_path.replace("\\", "/"),
        "audit_entry": {
            "agent": "Discharge Summary Generation Agent",
            "timestamp": None,
            "action": "Audit documents exported successfully",
            "details": f"HTML: {html_file_path}, JSON: {audit_file_path}"
        }
    }
