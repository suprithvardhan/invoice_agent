# Clinical Discharge Auditor System (Multi-Agent System)

This repository implements a multi-agent patient discharge auditor system built with LangChain and LangGraph. It ingests draft discharge summaries, standardizes medical terminologies (to ICD-10 & RxNorm), cross-checks items against Electronic Health Records (EHR) via REST APIs, computes clinical safety risk scores, triggers Human-in-the-Loop (HITL) overrides, compiles reports, and indexes documents for retrieval in a RAG QA panel.

---

## 📂 Restructured Folder Layout

The project structure is organized as follows:

```
clinical-discharge-auditor/ (Workspace Root)
├── data/
│   ├── incoming/                       # Extracted patient raw drafts
│   └── ehr_mock_data/                  # JSON files for patients, meds, labs, careplans
├── mock_ehr/
│   ├── app.py                          # FastAPI Mock EHR REST API
│   └── data/                           # (Copies of JSON files from data/ehr_mock_data/)
├── agents/
│   ├── __init__.py
│   ├── llm_client.py                   # Centralized model getter with simulated fallback
│   ├── monitor_agent.py                # Ingestion watchdog
│   ├── extractor_agent.py              # Parsers & structures raw content
│   ├── translation_normalization_agent.py # Translates and normalizes vocab
│   ├── completeness_agent.py           # Verification checklist
│   ├── ehr_validation_agent.py         # Cross-references EHR API
│   ├── reporting_agent.py              # Compiles JSON, HTML and PDF reports
│   └── rag_agents/
│       ├── __init__.py
│       ├── indexing_agent.py           # Stores summaries in local document index
│       ├── retrieval_agent.py          # Queries active index for matching context
│       ├── augmentation_agent.py       # Augments prompt context (e.g. re-ranking)
│       ├── generation_agent.py         # Formulates QA replies
│       └── reflection_agent.py         # Evaluates grounding and accuracy (RAG Triad Scoring)
├── configs/
│   ├── persona_clinical_agent.yaml
│   └── rules.yaml
├── ui/
│   └── streamlit_app.py                # Premium dashboard interface
├── langgraph_workflows/
│   ├── __init__.py
│   └── clinical_auditor_workflow.py   # LangGraph StateGraph builder
├── README.md                           # This documentation file
└── requirements.txt                    # Project dependencies
```

---

## 🕸️ LangGraph State Graph & Nodes

The workflow uses a central `AgentState` schema to pipe data through the following agents:
1. **Monitor**: Records file ingestion and registers timed audit trails.
2. **Extractor**: Pulls structured attributes (Patient ID, Name, meds, follows) from files.
3. **Translation & Normalization**: Translates terms to English and normalizes brand names/synonyms to clinical standards.
4. **Completeness Gate**: Checks for missing fields. Re-routes to the Streamlit HITL form if incomplete.
5. **EHR Validate Gate**: Hits the mock EHR REST API, computes discrepancy weights, and triggers Clinician overrides if discrepancies are found.
6. **Summary Generation**: Consolidates final medical parameters into narrative drafts.
7. **Reporting**: Exports JSON audits and styled HTML/PDF documents.

---

## 🧠 Advanced Agentic RAG QA Pipeline

The clinician Q&A panel implements a multi-stage retrieval model:
1. **Retrieve** (`retrieval_agent.py`): Finds relevant summaries in the indexed registry based on patient name/ID matches.
2. **Augment & Re-rank** (`augmentation_agent.py`): Evaluates keyword density to re-rank context logs.
3. **Generate** (`generation_agent.py`): Formulates answers from the re-ranked summary contexts.
4. **Reflect** (`reflection_agent.py`): Runs **RAG Triad Evaluation** evaluating:
   - **Context Relevance**: Relevance of the retrieved documents to the query.
   - **Groundedness**: Accuracy of the answer with respect to the context.
   - **Answer Relevance**: Directly addressing the clinician's prompt.

---

## 🚀 Getting Started

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Launch Streamlit Dashboard**:
   Run the following command from the project root:
   ```bash
   streamlit run ui/streamlit_app.py
   ```
   *Note: The FastAPI Mock EHR server will boot automatically in the background on port 8000 when Streamlit is started.*

3. **High-Fidelity Simulated Sandbox**:
   - Provide an `OPENAI_API_KEY` in the sidebar to execute actual LLM reasoning.
   - If left empty, the application runs in a simulated clinical agent sandbox allowing you to test the complete LangGraph pipeline, database checks, and RAG QA Triad scores.
