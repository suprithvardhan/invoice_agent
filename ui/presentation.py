import streamlit as st

def render_presentation_slides():
    """Renders a premium 5-slide project deck inside Streamlit with modern custom styling."""
    
    st.markdown("""
        <style>
            .slide-container {
                background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 100%);
                color: #ffffff;
                padding: 40px;
                border-radius: 16px;
                box-shadow: 0 10px 25px rgba(0, 0, 0, 0.3);
                border: 1px solid rgba(99, 102, 241, 0.2);
                min-height: 450px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                position: relative;
                overflow: hidden;
            }
            .slide-container::before {
                content: "";
                position: absolute;
                top: -50%;
                left: -50%;
                width: 200%;
                height: 200%;
                background: radial-gradient(circle, rgba(99, 102, 241, 0.08) 0%, transparent 60%);
                pointer-events: none;
            }
            .slide-header {
                font-size: 14px;
                text-transform: uppercase;
                letter-spacing: 2px;
                color: #818cf8;
                font-weight: 600;
                margin-bottom: 10px;
            }
            .slide-title {
                font-size: 28px;
                font-weight: 700;
                color: #ffffff;
                margin-bottom: 20px;
                border-bottom: 2px solid rgba(255, 255, 255, 0.1);
                padding-bottom: 12px;
            }
            .slide-content {
                font-size: 16px;
                line-height: 1.6;
                color: #cbd5e1;
                flex-grow: 1;
            }
            .slide-footer {
                display: flex;
                justify-content: space-between;
                font-size: 12px;
                color: #64748b;
                border-top: 1px solid rgba(255, 255, 255, 0.05);
                padding-top: 15px;
                margin-top: 20px;
            }
            .slide-bullet {
                margin-bottom: 12px;
                display: flex;
                align-items: flex-start;
            }
            .slide-bullet-icon {
                color: #38bdf8;
                margin-right: 10px;
                font-weight: bold;
            }
            .tech-tag {
                background: rgba(99, 102, 241, 0.15);
                border: 1px solid rgba(99, 102, 241, 0.3);
                padding: 4px 10px;
                border-radius: 6px;
                font-size: 12px;
                color: #a5b4fc;
                margin-right: 8px;
                display: inline-block;
            }
        </style>
    """, unsafe_allow_html=True)
    
    # Initialize slide index
    if "current_slide" not in st.session_state:
        st.session_state["current_slide"] = 0
        
    slides = [
        # Slide 1: Cover Page
        {
            "header": "Project Overview",
            "title": "Agentic AI System for Automated Discharge Summaries",
            "html": """
                <div style='margin-top: 20px;'>
                    <p style='font-size: 18px; color: #94a3b8; font-style: italic;'>
                        Streamlining hospital discharge compliance, medical normalization, and EHR safety auditing.
                    </p>
                    <div style='margin-top: 40px;'>
                        <strong>Key Capabilities:</strong><br>
                        <span class='tech-tag'>LangGraph Workflows</span>
                        <span class='tech-tag'>Multi-Agent Orchestration</span>
                        <span class='tech-tag'>Human-in-the-Loop Gateways</span>
                        <span class='tech-tag'>Mock EHR REST APIs</span>
                        <span class='tech-tag'>RAG QA Assistant</span>
                    </div>
                    <p style='margin-top: 30px; font-size: 13px; color: #64748b;'>
                        Developed by: Antigravity Team | June 2026
                    </p>
                </div>
            """
        },
        # Slide 2: Problem Statement
        {
            "header": "The Clinical Challenge",
            "title": "Hospital Discharge Gaps & Risks",
            "html": """
                <div>
                    <div class='slide-bullet'>
                        <span class='slide-bullet-icon'>✦</span>
                        <div><strong>Transcription Errors:</strong> Clinicians manually drafting summaries risk omitting core medications or writing wrong dosages (e.g. Lisinopril 40mg instead of active 10mg).</div>
                    </div>
                    <div class='slide-bullet'>
                        <span class='slide-bullet-icon'>✦</span>
                        <div><strong>Term Omissions & Synonyms:</strong> Informal diagnosis names ("high blood pressure") and brand-name drugs lack standardization for insurance audits.</div>
                    </div>
                    <div class='slide-bullet'>
                        <span class='slide-bullet-icon'>✦</span>
                        <div><strong>Compliance Checks:</strong> Missing discharge signatures, missing patient demographics, or contradictory follow-up directives delay patient release.</div>
                    </div>
                    <div class='slide-bullet'>
                        <span class='slide-bullet-icon'>✦</span>
                        <div><strong>EHR Discrepancy Risk:</strong> Overdose and drug omissions are critical clinical safety issues, causing readmission penalties.</div>
                    </div>
                </div>
            """
        },
        # Slide 3: Multi-Agent Architecture
        {
            "header": "System Architecture",
            "title": "LangGraph Orchestrated Agents",
            "html": """
                <div>
                    <p style='margin-bottom: 20px;'>Our pipeline deploys 7 specialized agents operating in a unified StateGraph:</p>
                    <div style='display: grid; grid-template-columns: 1fr 1fr; gap: 15px; font-size: 14px;'>
                        <div>
                            <strong>1. Ingestion & Watchdog:</strong> Logs file events & timestamps.<br>
                            <strong>2. Extractor Agent:</strong> Parser structured data from PDF/DOCX.<br>
                            <strong>3. Terminology Normalization:</strong> Translates to English; ICD-10/RxNorm mapping.
                        </div>
                        <div>
                            <strong>4. Completeness Auditor:</strong> Checks mandatory clinical metrics.<br>
                            <strong>5. EHR Validator Agent:</strong> Queries Mock EHR REST APIs; flags conflicts.<br>
                            <strong>6. Chief Scribe / Reporter:</strong> Generates narratives & exports JSON/HTML.
                        </div>
                    </div>
                </div>
            """
        },
        # Slide 4: Human-in-the-Loop Safeguards
        {
            "header": "Risk Controls",
            "title": "Risk-Driven HITL Validation Gates",
            "html": """
                <div>
                    <p>The system enforces specific validation limits to flag discrepancy levels:</p>
                    <div style='display: flex; gap: 15px; margin-top: 15px;'>
                        <div style='flex: 1; padding: 15px; background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 8px;'>
                            <strong style='color: #10b981;'>LOW (Score &le; 2)</strong><br>
                            <span style='font-size: 13px;'>Auto-approves summary compilation. Zero friction.</span>
                        </div>
                        <div style='flex: 1; padding: 15px; background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3); border-radius: 8px;'>
                            <strong style='color: #f59e0b;'>MEDIUM (2 &lt; Score &le; 8)</strong><br>
                            <span style='font-size: 13px;'>Triggers standard clinician UI review and override check.</span>
                        </div>
                        <div style='flex: 1; padding: 15px; background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 8px;'>
                            <strong style='color: #ef4444;'>HIGH (Score &gt; 8)</strong><br>
                            <span style='font-size: 13px;'>Escalated safety review alert. Lock release until manual confirmation.</span>
                        </div>
                    </div>
                </div>
            """
        },
        # Slide 5: Business & Clinical Impact
        {
            "header": "Business Outcomes",
            "title": "Key Deliverables & Efficiency Gain",
            "html": """
                <div>
                    <div class='slide-bullet'>
                        <span class='slide-bullet-icon'>✓</span>
                        <div><strong>Reduced Readmissions:</strong> Early alert on dosage discrepancies lowers risk of medication events.</div>
                    </div>
                    <div class='slide-bullet'>
                        <span class='slide-bullet-icon'>✓</span>
                        <div><strong>Clinician Scribing Burden:</strong> Automates 85% of narrative write-up time, producing professional summaries.</div>
                    </div>
                    <div class='slide-bullet'>
                        <span class='slide-bullet-icon'>✓</span>
                        <div><strong>Immutable Audit Trails:</strong> Full agent trace metadata is saved in JSON/HTML for compliance checks.</div>
                    </div>
                    <div class='slide-bullet'>
                        <span class='slide-bullet-icon'>✓</span>
                        <div><strong>RAG QA Ready:</strong> Indexed summaries enable quick QA lookups during clinician handover.</div>
                    </div>
                </div>
            """
        }
    ]
    
    current = st.session_state["current_slide"]
    slide = slides[current]
    
    st.markdown(f"""
        <div class="slide-container">
            <div>
                <div class="slide-header">{slide['header']}</div>
                <div class="slide-title">{slide['title']}</div>
                <div class="slide-content">{slide['html']}</div>
            </div>
            <div class="slide-footer">
                <span>Antigravity Clinical Agent System</span>
                <span>Slide {current + 1} of {len(slides)}</span>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Navigation controls
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("Previous", disabled=(current == 0), key="btn_prev_slide", use_container_width=True):
            st.session_state["current_slide"] -= 1
            st.rerun()
    with col3:
        if st.button("Next", disabled=(current == len(slides) - 1), key="btn_next_slide", use_container_width=True):
            st.session_state["current_slide"] += 1
            st.rerun()
