import os
import datetime

REQUIRED_FILES = ["bills.txt", "doctor_report.txt", "lab_report.txt"]

def scan_incoming_patients(data_dir: str = "data/incoming") -> dict:
    """
    Scans the incoming data folder and checks the status of patient subfolders.
    """
    patient_status = {}
    if not os.path.exists(data_dir):
        return patient_status
        
    for item in os.listdir(data_dir):
        item_path = os.path.join(data_dir, item)
        if os.path.isdir(item_path):
            patient_id = item
            present_files = os.listdir(item_path)
            missing = [f for f in REQUIRED_FILES if f not in present_files]
            
            patient_status[patient_id] = {
                "patient_id": patient_id,
                "folder_path": item_path.replace("\\", "/"),
                "files_present": present_files,
                "missing_files": missing,
                "ready": len(missing) == 0
            }
    return patient_status

def run_monitor_agent(patient_id: str, data_dir: str = "data/incoming") -> dict:
    """
    Ingests and validates the 3 mandatory files for a given patient.
    If all three files are present, returns metadata and unified raw context text.
    """
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    folder_path = os.path.join(data_dir, patient_id)
    
    if not os.path.exists(folder_path) or not os.path.isdir(folder_path):
        return {
            "ready_for_graph": False,
            "error": f"Patient folder {patient_id} does not exist.",
            "missing_files": REQUIRED_FILES
        }
        
    present_files = os.listdir(folder_path)
    missing = [f for f in REQUIRED_FILES if f not in present_files]
    
    if missing:
        audit_entry = {
            "agent": "Discharge Monitor Agent",
            "timestamp": timestamp,
            "action": "Ingestion Blocked - Missing Files",
            "details": f"Patient ID {patient_id} has missing documents: {missing}."
        }
        return {
            "ready_for_graph": False,
            "patient_id": patient_id,
            "missing_files": missing,
            "audit_trail": [audit_entry]
        }
        
    # Read files
    file_contents = {}
    total_size = 0
    for filename in REQUIRED_FILES:
        filepath = os.path.join(folder_path, filename)
        total_size += os.path.getsize(filepath)
        with open(filepath, "r", encoding="utf-8") as f:
            file_contents[filename] = f.read()
            
    # Combine texts
    raw_document_text = (
        f"=== CLINICAL REPORT ===\n{file_contents['doctor_report.txt']}\n\n"
        f"=== LABORATORY REPORT ===\n{file_contents['lab_report.txt']}\n\n"
        f"=== BILLING RECORD ===\n{file_contents['bills.txt']}"
    )
    
    audit_entry = {
        "agent": "Discharge Monitor Agent",
        "timestamp": timestamp,
        "action": "Clinical document folder validated",
        "details": f"Ingested all 3/3 records for {patient_id} (Total Size: {total_size} bytes)."
    }
    
    return {
        "ready_for_graph": True,
        "patient_id": patient_id,
        "file_name": patient_id, # Folder acts as name
        "ingestion_timestamp": timestamp,
        "file_size": total_size,
        "file_type": "folder/patient",
        "doctor_report_text": file_contents["doctor_report.txt"],
        "lab_report_text": file_contents["lab_report.txt"],
        "bills_text": file_contents["bills.txt"],
        "raw_document_text": raw_document_text,
        "audit_trail": [audit_entry]
    }
