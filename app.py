
import json
import streamlit as st

from tools.pdf_processor import (
    PDFProcessingError,
    extract_pdf_text,
    save_uploaded_pdf,
)

from tools.gemini_extractor import (
    GeminiExtractionError,
    extract_research_details,
)

from tools.methodology_analyzer import (
    analyse_extracted_details,
    generate_reproduction_checklist,
)

from agent.decision_agent import decide_next_action

from human_review.review_manager import (
    create_review_items,
    update_review_item,
    get_review_summary,
    create_review_record,
)

from tools.reproduction_generator import (
    ReproductionGenerationError,
    validate_stage6_approval,
    build_reproduction_plan,
    generate_starter_project,
)
from database.db_manager import (
    initialize_database,
    create_project,
    save_stage_data,
    list_projects,
    get_project,
    delete_project,
)



# ============================================================
# STAGE 1 - PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="ReproducibilityAI",
    page_icon="🧪",
    layout="wide",
)



# ============================================================
# SESSION STATE INITIALIZATION
# ============================================================

SESSION_DEFAULTS = {
    "current_project_id": None,

    "stage2_pdf_result": None,
    "stage2_pdf_name": None,
    "stage2_pdf_path": None,

    "stage3_gemini_result": None,
    "stage3_gemini_name": None,

    "stage4_methodology_result": None,
    "stage4_methodology_name": None,

    "stage5_agent_decision": None,
    "stage5_agent_name": None,

    "stage6_review_items": None,
    "stage6_review_record": None,

    "stage7_reproduction_plan": None,
    "stage7_plan_approved": False,
    "stage7_generated_project": None,
}

# Initialize SQLite database when the application starts.
initialize_database()


for key, default_value in SESSION_DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = default_value


# ============================================================
# RESET FUNCTIONS
# ============================================================
def clear_stage7_results():
    """Clear all Stage 7 information."""
    st.session_state["stage7_reproduction_plan"] = None
    st.session_state["stage7_plan_approved"] = False
    st.session_state["stage7_generated_project"] = None


def clear_stage6_results():
    """Clear Stage 6 and dependent Stage 7 information."""
    st.session_state["stage6_review_items"] = None
    st.session_state["stage6_review_record"] = None

    clear_stage7_results()

def clear_analysis_results():
    """Clear Stage 3 to Stage 6 results after a new PDF is processed."""

    st.session_state["stage3_gemini_result"] = None
    st.session_state["stage3_gemini_name"] = None

    st.session_state["stage4_methodology_result"] = None
    st.session_state["stage4_methodology_name"] = None

    st.session_state["stage5_agent_decision"] = None
    st.session_state["stage5_agent_name"] = None

    clear_stage6_results()


# ============================================================
# COMMON DISPLAY HELPERS
# ============================================================

def display_json_download(data, filename, button_label, key):
    st.download_button(
        label=button_label,
        data=json.dumps(
            data,
            indent=4,
            ensure_ascii=False,
            default=str,
        ),
        file_name=filename,
        mime="application/json",
        key=key,
    )


def display_field_value(value):
    if value is None or value == "":
        st.info("Not specified in the provided paper.")

    elif isinstance(value, (list, dict)):
        st.json(value)

    else:
        st.write(value)


def get_pdf_text(pdf_result):
    """Safely obtain extracted text from the PDF processor result."""

    if isinstance(pdf_result, dict):
        return pdf_result.get("text", "") or ""

    if isinstance(pdf_result, str):
        return pdf_result

    return ""


# ============================================================
# STAGE 2 - PDF UPLOAD AND PROCESSING
# ============================================================


def process_uploaded_pdf(uploaded_file):
    """
    Save the uploaded PDF and extract text.

    Both PDF functions receive bytes, not a file path
    or an UploadedFile object.
    """

    if uploaded_file is None:
        raise ValueError("Please select a PDF file.")

    if not uploaded_file.name.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported.")

    # Read the uploaded PDF as bytes.
    pdf_bytes = uploaded_file.getvalue()

    if not pdf_bytes:
        raise PDFProcessingError("The uploaded PDF is empty.")

    # Save using the original filename.
    saved_path = save_uploaded_pdf(
        pdf_bytes,
        uploaded_file.name,
    )

    # IMPORTANT: extract_pdf_text expects PDF bytes.
    pdf_result = extract_pdf_text(pdf_bytes)

    return saved_path, pdf_result


# ============================================================
# STAGE 3 - GEMINI EXTRACTION DISPLAY
# ============================================================

def show_extraction(data):

    st.subheader("Extracted Research Details")

    paper_title = data.get("paper_title", "Untitled Paper")

    st.markdown(f"### {paper_title}")

    fields = [
        ("Research Objective", "research_objective"),
        ("Research Problem", "research_problem"),
        ("Dataset", "dataset"),
        ("Preprocessing", "preprocessing"),
        ("Model Architecture", "model_architecture"),
        ("Algorithms", "algorithms"),
        ("Hyperparameters", "hyperparameters"),
        ("Training Setup", "training_setup"),
        ("Evaluation Metrics", "evaluation_metrics"),
        ("Reported Results", "reported_results"),
        ("Limitations", "limitations"),
    ]

    for label, key in fields:

        field_data = data.get(key, {})

        if isinstance(field_data, dict):
            value = field_data.get("value", "")
            status = field_data.get("status", "unknown")
            evidence = field_data.get("evidence", [])

        else:
            value = field_data
            status = "available" if value else "missing"
            evidence = []

        with st.expander(label):

            st.write(f"**Extraction status:** {status}")

            display_field_value(value)

            if evidence:

                st.markdown("**Evidence from the paper:**")

                for item in evidence:
                    st.write(f"- {item}")

    display_json_download(
        data,
        "gemini_extracted_research_details.json",
        "Download Extracted Details",
        "download_stage3_extraction",
    )


# ============================================================
# STAGE 4 - PREPARE METHODOLOGY INPUT
# ============================================================

def prepare_methodology_input(gemini_data):

    field_mapping = {
        "title": "paper_title",
        "objective": "research_objective",
        "problem": "research_problem",
        "dataset": "dataset",
        "preprocessing": "preprocessing",
        "model_architecture": "model_architecture",
        "algorithms": "algorithms",
        "hyperparameters": "hyperparameters",
        "training_setup": "training_setup",
        "evaluation_metrics": "evaluation_metrics",
        "results": "reported_results",
        "limitations": "limitations",
    }

    methodology_input = {}

    for target_field, source_field in field_mapping.items():

        value = gemini_data.get(source_field, "")

        if source_field == "paper_title":

            methodology_input[target_field] = {
                "value": value if value else "",
                "status": "available" if value else "missing",
                "evidence": [],
            }

        elif isinstance(value, dict):

            methodology_input[target_field] = {
                "value": value.get("value", ""),
                "status": value.get("status", "missing"),
                "evidence": value.get("evidence", []),
            }

        else:

            methodology_input[target_field] = {
                "value": value if value is not None else "",
                "status": "available" if value else "missing",
                "evidence": [],
            }

    return methodology_input


# ============================================================
# STAGE 4 - METHODOLOGY ANALYSIS DISPLAY
# ============================================================

def show_methodology_analysis(analysis):

    st.subheader("Methodology Analysis")

    status = analysis.get(
        "reproducibility_status",
        "Not evaluated",
    )

    st.markdown(f"**Reproducibility Status:** {status}")

    summary = analysis.get("summary", {})

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Required Fields",
        summary.get("total_required_fields", 0),
    )

    col2.metric(
        "Available",
        summary.get("available_count", 0),
    )

    col3.metric(
        "Missing",
        summary.get("missing_count", 0),
    )

    col4.metric(
        "Ambiguous",
        summary.get("ambiguous_count", 0),
    )

    st.divider()

    st.markdown("### Methodology Workflow")

    methodology_steps = analysis.get("methodology_steps", [])

    if methodology_steps:

        for index, step in enumerate(methodology_steps, start=1):
            st.write(f"{index}. {step}")

    else:
        st.info("No methodology workflow could be identified.")

    st.divider()

    st.markdown("### Available Information")

    available = analysis.get("available_information", [])

    if available:

        for item in available:

            if isinstance(item, dict):

                field = item.get("field", "Research detail")
                value = item.get("value", "")
                evidence = item.get("evidence", [])

                with st.expander(field):

                    display_field_value(value)

                    if evidence:

                        st.markdown("**Evidence:**")

                        for evidence_item in evidence:
                            st.write(f"- {evidence_item}")

            else:
                st.write(f"- {item}")

    else:
        st.info("No available information was identified.")

    st.divider()

    st.markdown("### Missing Information")

    missing = analysis.get("missing_information", [])

    if missing:

        for item in missing:

            if isinstance(item, dict):
                st.warning(
                    item.get("field", "Missing research detail")
                )

            else:
                st.warning(str(item))

    else:
        st.success("No missing information detected.")

    st.divider()

    st.markdown("### Ambiguous Information")

    ambiguous = analysis.get("ambiguous_information", [])

    if ambiguous:

        for item in ambiguous:

            if isinstance(item, dict):

                st.warning(
                    item.get("field", "Ambiguous research detail")
                )

                if item.get("value"):
                    st.write(item["value"])

            else:
                st.warning(str(item))

    else:
        st.success("No ambiguous information detected.")

    st.divider()

    st.markdown("### Potential Contradictions")

    contradictions = analysis.get("potential_contradictions", [])

    if contradictions:

        for item in contradictions:

            if isinstance(item, dict):

                st.warning(
                    item.get("description", str(item))
                )

            else:
                st.warning(str(item))

    else:
        st.success("No potential contradictions detected.")

    st.divider()

    st.markdown("### Reproduction Checklist")

    checklist = generate_reproduction_checklist(analysis)

    if checklist:

        for item in checklist:

            if isinstance(item, dict):

                description = item.get(
                    "description",
                    item.get("field", str(item)),
                )

                st.write(f"- {description}")

            else:
                st.write(f"- {item}")

    else:
        st.info("No checklist items were generated.")

    display_json_download(
        analysis,
        "methodology_analysis.json",
        "Download Methodology Analysis",
        "download_stage4_analysis",
    )


# ============================================================
# STAGE 5 - DECISION AGENT DISPLAY
# ============================================================

def show_agent_decision(decision):

    st.subheader("Decision Agent Result")

    st.markdown(
        f"### {decision.get('action_title', 'Agent Decision')}"
    )

    st.write(
        f"**Agent Status:** "
        f"{decision.get('agent_status', 'Unknown')}"
    )

    st.write(
        f"**Recommended Action:** "
        f"{decision.get('recommended_action', 'Not available')}"
    )

    st.markdown("**Reason:**")

    st.write(
        decision.get("reason", "No reason provided.")
    )

    issues = decision.get("issues", [])

    if issues:

        st.markdown("### Identified Issues")

        for issue in issues:
            st.warning(issue)

    questions = decision.get("clarification_questions", [])

    if questions:

        st.markdown("### Clarification Questions")

        for question in questions:
            st.write(f"- {question}")

    st.markdown("### Recommended Next Step")

    st.info(
        decision.get("next_step", "No next step available.")
    )

    st.write(
        "**Human Review Required:** "
        f"{decision.get('requires_human_review', True)}"
    )

    display_json_download(
        decision,
        "decision_agent_result.json",
        "Download Agent Decision",
        "download_stage5_decision",
    )


# ============================================================
# STAGE 6 - HUMAN-IN-THE-LOOP REVIEW
# ============================================================

def show_human_review(extracted_data):

    st.subheader("Stage 6: Human-in-the-Loop Review")

    st.write(
        "Review the information extracted from the research paper. "
        "You can accept, edit, reject or request clarification "
        "for individual details."
    )

    if st.session_state["stage6_review_items"] is None:

        if st.button(
            "Start Human Review",
            key="start_stage6_review",
            type="primary",
        ):

            try:

                st.session_state["stage6_review_items"] = (
                    create_review_items(extracted_data)
                )

                st.session_state["stage6_review_record"] = None

                st.rerun()

            except Exception as error:
                st.error(f"Could not start human review: {error}")

        st.info("Click Start Human Review to begin.")

        return

    review_items = st.session_state["stage6_review_items"]

    summary = get_review_summary(review_items)

    st.markdown("### Review Progress")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Fields",
        summary.get("total_fields", 0),
    )

    col2.metric(
        "Reviewed",
        summary.get("reviewed", 0),
    )

    col3.metric(
        "Pending",
        summary.get("pending", 0),
    )

    total_fields = summary.get("total_fields", 0)
    reviewed_fields = summary.get("reviewed", 0)

    progress = (
        reviewed_fields / total_fields
        if total_fields > 0
        else 0
    )

    st.progress(progress)

    st.divider()

    status_options = [
        "Pending",
        "Accepted",
        "Edited",
        "Incorrect",
        "Needs clarification",
        "Missing - researcher input required",
    ]

    updated_items = []

    with st.form("stage6_review_form"):

        st.markdown("### Review Extracted Research Details")

        for item in review_items:

            field = item["field"]

            st.markdown(f"#### {item['label']}")

            st.caption(
                "Original extraction status: "
                f"{item.get('original_status', 'unknown')}"
            )

            st.caption(
                "Information source: "
                f"{item.get('information_source', 'Paper extraction')}"
            )

            evidence = item.get("evidence", [])

            if evidence:

                with st.expander("View Paper Evidence"):

                    for evidence_item in evidence:
                        st.write(f"- {evidence_item}")

            else:
                st.caption("No evidence snippet was provided.")

            edited_value = st.text_area(
                "Extracted / Reviewed Information",
                value=item.get("reviewed_value", ""),
                key=f"stage6_value_{field}",
                height=100,
            )

            current_status = item.get(
                "review_status",
                "Pending",
            )

            status_index = (
                status_options.index(current_status)
                if current_status in status_options
                else 0
            )

            review_status = st.selectbox(
                "Your Review Decision",
                options=status_options,
                index=status_index,
                key=f"stage6_status_{field}",
            )

            reviewer_comment = st.text_input(
                "Reviewer Comment (Optional)",
                value=item.get("reviewer_comment", ""),
                key=f"stage6_comment_{field}",
            )

            updated_items.append({
                "field": field,
                "reviewed_value": edited_value,
                "review_status": review_status,
                "reviewer_comment": reviewer_comment,
            })

            st.divider()

        st.markdown("### Overall Researcher Decision")

        overall_comment = st.text_area(
            "Overall Comments",
            placeholder=(
                "Explain your decision or mention any "
                "additional information required."
            ),
            key="stage6_overall_comment",
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            approve = st.form_submit_button(
                "Approve Review",
                type="primary",
            )

        with col2:

            reject = st.form_submit_button(
                "Reject Review",
            )

        with col3:

            request_more = st.form_submit_button(
                "Request More Analysis",
            )

    # Save individual review decisions.
    if approve or reject or request_more:

        current_items = review_items

        try:

            for update in updated_items:

                current_items = update_review_item(
                    review_items=current_items,
                    field=update["field"],
                    reviewed_value=update["reviewed_value"],
                    review_status=update["review_status"],
                    reviewer_comment=update["reviewer_comment"],
                )

            st.session_state["stage6_review_items"] = current_items

            if approve:
                decision = "Approved"

            elif reject:
                decision = "Rejected"

            else:
                decision = "More analysis requested"

            record = create_review_record(
                review_items=current_items,
                overall_decision=decision,
                overall_comment=overall_comment,
            )

            st.session_state["stage6_review_record"] = record

            save_stage_data(
                project_id=st.session_state["current_project_id"],
                stage_name="stage6_review",
                stage_data={
                    "review_items": current_items,
                    "review_record": record,
                },
                current_stage="Stage 6",
            )

            st.rerun()

        except ValueError as error:

            st.session_state["stage6_review_record"] = None

            st.error(f"Review validation error: {error}")

        except Exception as error:

            st.error(f"Could not save human review: {error}")

    # Display saved review record.
    saved_record = st.session_state["stage6_review_record"]

    if saved_record:

        st.divider()

        st.markdown("### Saved Human Review")

        decision = saved_record.get(
            "overall_decision",
            "Unknown",
        )

        if decision == "Approved":
            st.success(f"Researcher Decision: {decision}")

        elif decision == "Rejected":
            st.error(f"Researcher Decision: {decision}")

        else:
            st.warning(f"Researcher Decision: {decision}")

        st.write(
            f"**Reviewed At:** "
            f"{saved_record.get('reviewed_at', 'Not available')}"
        )

        overall_comment = saved_record.get("overall_comment", "")

        if overall_comment:
            st.write(f"**Overall Comments:** {overall_comment}")

        display_json_download(
            saved_record,
            "human_review_record.json",
            "Download Human Review Record",
            "download_stage6_review",
        )

        if decision == "Approved":

            st.info(
                "The researcher has approved the reviewed information. "
                "This does not mean that the experiment has been reproduced."
            )

        elif decision == "More analysis requested":

            st.warning(
                "Further analysis has been requested. "
                "Do not proceed to reproduction plan generation yet."
            )

# ============================================================
# STAGE 7 - REPRODUCTION PLAN AND CODE GENERATION
# ============================================================

def show_stage7(review_record, paper_filename=""):

    st.divider()

    st.subheader("Stage 7: Reproduction Plan and Code Generation")

    st.write(
        "Generate a reproduction plan using the information "
        "approved by the researcher in Stage 6."
    )

    # --------------------------------------------------------
    # 1. Check Stage 6 approval
    # --------------------------------------------------------

    if not review_record:
        st.info(
            "Complete the Stage 6 Human Review before proceeding."
        )
        return

    try:
        validate_stage6_approval(review_record)

    except ReproductionGenerationError as error:
        st.warning(str(error))
        st.info(
            "Stage 7 will become available after all Stage 6 "
            "fields have been reviewed and the overall review "
            "has been approved."
        )
        return

    st.success("Stage 6 approval verified.")

    # --------------------------------------------------------
    # 2. Generate reproduction plan
    # --------------------------------------------------------

    if st.session_state["stage7_reproduction_plan"] is None:

        if st.button(
            "Generate Reproduction Plan",
            type="primary",
            key="stage7_generate_plan",
        ):

            try:
                with st.spinner(
                    "Preparing the reproduction plan..."
                ):
                    plan = build_reproduction_plan(
                        review_record=review_record,
                        paper_filename=paper_filename,
                    )

                st.session_state[
                    "stage7_reproduction_plan"
                ] = plan

                save_stage_data(
                    project_id=st.session_state["current_project_id"],
                    stage_name="stage7_reproduction",
                    stage_data={
                        "plan": plan,
                        "plan_approved": False,
                        "generated_files": [],
                    },
                    current_stage="Stage 7",
                )

                st.session_state[
                    "stage7_plan_approved"
                ] = False

                st.session_state[
                    "stage7_generated_project"
                ] = None

                st.success(
                    "Reproduction plan generated successfully."
                )

                st.rerun()

            except ReproductionGenerationError as error:
                st.error(str(error))

            except Exception as error:
                st.error(
                    f"Plan generation failed: {error}"
                )

        return

    plan = st.session_state["stage7_reproduction_plan"]

    # --------------------------------------------------------
    # 3. Display reproduction plan
    # --------------------------------------------------------

    st.markdown("### Reproduction Plan")

    st.write(
        f"**Research Paper:** "
        f"{plan.get('paper_title', 'Untitled Paper')}"
    )

    st.write(
        f"**Generated At:** "
        f"{plan.get('generated_at', 'Not available')}"
    )

    st.write(
        f"**Plan Status:** "
        f"{plan.get('plan_status', 'Not available')}"
    )

    st.markdown("### Reviewed Research Information")

    for field, item in plan.get(
        "reviewed_details", {}
    ).items():

        with st.expander(
            item.get("label", field)
        ):

            st.write(
                "**Reviewed Value:**"
            )

            st.write(
                item.get("reviewed_value")
                or "Not specified."
            )

            st.write(
                f"**Review Status:** "
                f"{item.get('review_status', 'Unknown')}"
            )

            st.write(
                f"**Information Source:** "
                f"{item.get('information_source', 'Unknown')}"
            )

            if item.get("evidence"):

                st.markdown("**Paper Evidence:**")

                for evidence in item["evidence"]:
                    st.write(f"- {evidence}")

            if item.get("reviewer_comment"):
                st.write(
                    f"**Researcher Comment:** "
                    f"{item['reviewer_comment']}"
                )

    # --------------------------------------------------------
    # 4. Display reproduction workflow
    # --------------------------------------------------------

    st.markdown("### Reproduction Workflow")

    for step in plan.get("reproduction_steps", []):

        st.markdown(
            f"**Step {step['step']}: {step['title']}**"
        )

        st.write(step["description"])

    # --------------------------------------------------------
    # 5. Display missing information
    # --------------------------------------------------------

    st.markdown("### Information Still Required")

    missing = plan.get("missing_information", [])

    if missing:

        for item in missing:

            st.warning(
                f"**{item['label']}:** {item['action']}"
            )

    else:
        st.success(
            "No required fields were marked empty in the reviewed record."
        )

    st.markdown("### Assumptions and Suggested Values")

    st.write(
        "No assumptions or suggested experimental values "
        "have been automatically inserted."
    )

    st.json({
        "assumptions": plan.get("assumptions", []),
        "suggested_values": plan.get("suggested_values", []),
    })

    st.warning(
        plan.get(
            "reproducibility_warning",
            "This plan is not a validated reproduction."
        )
    )

    # Download plan JSON.
    st.download_button(
        label="Download Reproduction Plan (JSON)",
        data=json.dumps(
            plan,
            indent=4,
            ensure_ascii=False,
        ),
        file_name="reproduction_plan.json",
        mime="application/json",
        key="stage7_download_plan",
    )

    st.divider()

    # --------------------------------------------------------
    # 6. Separate researcher approval of Stage 7 plan
    # --------------------------------------------------------

    st.markdown("### Researcher Approval of Reproduction Plan")

    st.write(
        "Review the generated plan. This approval is separate "
        "from the Stage 6 approval of extracted research details."
    )

    if not st.session_state["stage7_plan_approved"]:

        plan_confirmation = st.checkbox(
            "I have reviewed the reproduction plan and approve "
            "the generation of the Python starter project.",
            key="stage7_plan_confirmation",
        )

        if st.button(
            "Approve Reproduction Plan",
            type="primary",
            key="stage7_approve_plan",
            disabled=not plan_confirmation,
        ):

            st.session_state[
                "stage7_plan_approved"
            ] = True

            save_stage_data(
                project_id=st.session_state["current_project_id"],
                stage_name="stage7_reproduction",
                stage_data={
                    "plan": st.session_state["stage7_reproduction_plan"],
                    "plan_approved": True,
                    "generated_files": [],
                },
                current_stage="Stage 7",
            )

            st.success(
                "Reproduction plan approved by the researcher."
            )

            st.rerun()

    else:

        st.success(
            "The researcher has approved the Stage 7 reproduction plan."
        )

        if st.button(
            "Revoke Plan Approval",
            key="stage7_revoke_approval",
        ):

            st.session_state[
                "stage7_plan_approved"
            ] = False

            st.session_state[
                "stage7_generated_project"
            ] = None

            st.rerun()

    # --------------------------------------------------------
    # 7. Generate Python starter project
    # --------------------------------------------------------

    if not st.session_state["stage7_plan_approved"]:
        st.info(
            "Approve the reproduction plan before generating "
            "the Python starter project."
        )
        return

    st.divider()

    st.markdown("### Python Starter Project")

    st.write(
        "Generate modular Python files based on the approved plan."
    )

    if st.session_state["stage7_generated_project"] is None:

        if st.button(
            "Generate Python Starter Project",
            type="primary",
            key="stage7_generate_project",
        ):

            try:
                with st.spinner(
                    "Generating Python project files..."
                ):

                    project = generate_starter_project(plan)

                st.session_state[
                    "stage7_generated_project"
                ] = project

                save_stage_data(
                    project_id=st.session_state["current_project_id"],
                    stage_name="stage7_reproduction",
                    stage_data={
                        "plan": st.session_state["stage7_reproduction_plan"],
                        "plan_approved": True,
                        "generated_files": list(project["files"].keys()),
                    },
                    current_stage="Stage 7",
                )

                st.success(
                    "Python starter project generated successfully."
                )

                st.rerun()

            except Exception as error:
                st.error(
                    f"Project generation failed: {error}"
                )

        return

    # --------------------------------------------------------
    # 8. Display files and ZIP download
    # --------------------------------------------------------

    project = st.session_state[
        "stage7_generated_project"
    ]

    st.success(
        f"Project generated: {project['project_name']}"
    )

    st.markdown("#### Generated Files")

    for filename in project["files"]:
        st.write(f"- {filename}")

    st.download_button(
        label="Download Complete Python Project (ZIP)",
        data=project["zip_bytes"],
        file_name=f"{project['project_name']}.zip",
        mime="application/zip",
        type="primary",
        key="stage7_download_project",
    )

    st.info(
        "The ZIP contains starter templates. Complete the TODO "
        "sections and verify missing experimental details before "
        "running an experiment."
    )
# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

st.sidebar.title("ReproducibilityAI")

st.sidebar.caption(
    "Intelligent Research Experiment Planning and Validation Agent"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Home Dashboard",
        "Upload Research Paper",
        "Previous Research Projects",
    ],
)


# ============================================================
# PAGE 1 - HOME DASHBOARD
# ============================================================

if page == "Home Dashboard":

    st.title("ReproducibilityAI")

    st.subheader(
        "An Intelligent Research Experiment "
        "Planning and Validation Agent"
    )

    st.write(
        "ReproducibilityAI helps researchers understand, analyse "
        "and prepare machine learning experiments from research papers."
    )

    st.markdown("### Implemented Project Workflow")

    workflow = [
        ("Stage 1", "Basic Streamlit Application"),
        ("Stage 2", "Research Paper Upload and PDF Text Extraction"),
        ("Stage 3", "Gemini-Based Research Detail Extraction"),
        ("Stage 4", "Methodology Analysis and Missing Information Detection"),
        ("Stage 5", "Agent-Based Decision Making"),
        ("Stage 6", "Human-in-the-Loop Review"),
        ("Stage 7", "Reproduction Plan and Python Starter Project Generation"),
        ("Stage 8", "SQLite Database Integration and Project History"),
    ]

    for stage, description in workflow:
        st.markdown(f"**{stage}:** {description}")

    st.divider()

    st.markdown("### Current Project Status")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Current Development Stage",
            "Stage 7",
        )

        st.metric(
            "Uploaded Paper",
            st.session_state["stage2_pdf_name"] or "None",
        )

    with col2:

        st.metric(
            "Methodology Analysis",
            "Completed"
            if st.session_state["stage4_methodology_result"]
            else "Not Started",
        )

        review_record = st.session_state["stage6_review_record"]

        st.metric(
            "Human Review",
            review_record.get("overall_decision", "Not Started")
            if review_record
            else "Not Started",
        )

    st.info(
        "Upload a research paper to begin the reproducibility workflow."
    )


# ============================================================
# PAGE 2 - UPLOAD RESEARCH PAPER
# ============================================================

elif page == "Upload Research Paper":

    st.title("Upload Research Paper")

    st.write(
        "Upload a PDF research paper to extract and analyse "
        "its machine learning methodology."
    )

    uploaded_file = st.file_uploader(
        "Choose a Research Paper (PDF)",
        type=["pdf"],
        help=(
            "Upload a PDF file within the size limit "
            "configured in the PDF processor."
        ),
        key="research_paper_uploader",
    )

    if uploaded_file is not None:

        st.write(f"**Selected File:** {uploaded_file.name}")

        st.write(
            f"**File Size:** "
            f"{uploaded_file.size / (1024 * 1024):.2f} MB"
        )

        if st.button(
            "Validate and Extract PDF Text",
            type="primary",
            key="stage2_extract_pdf",
        ):

            try:

                with st.spinner(
                    "Saving the PDF and extracting its text..."
                ):

                    saved_path, pdf_result = process_uploaded_pdf(
                        uploaded_file
                    )

                # Update session state only after successful processing.
                # Clear results belonging to the previously processed paper.
                clear_analysis_results()

                # Save the new paper as a separate database project.
                project_id = create_project(
                    paper_filename=uploaded_file.name,
                    paper_path=saved_path,
                    pdf_result=pdf_result,
                )

                # Store the new project ID in the active session.
                st.session_state["current_project_id"] = project_id

                # Update the current session.
                st.session_state["stage2_pdf_result"] = pdf_result
                st.session_state["stage2_pdf_name"] = uploaded_file.name
                st.session_state["stage2_pdf_path"] = str(saved_path)

                st.success(
                    f"Research project created successfully. Project ID: {project_id}"
                )

                st.success(
                    "PDF validated and text extracted successfully."
                )

            except PDFProcessingError as error:

                st.error(f"PDF Processing Error: {error}")

            except ValueError as error:

                st.error(f"Upload Error: {error}")

            except Exception as error:

                st.error(
                    f"Unexpected PDF processing error: {error}"
                )

    # --------------------------------------------------------
    # DISPLAY STAGE 2 RESULT
    # --------------------------------------------------------

    pdf_result = st.session_state["stage2_pdf_result"]

    if pdf_result:

        st.divider()

        st.subheader("Stage 2: PDF Processing Result")

        st.caption(
            f"Currently processed paper: "
            f"{st.session_state['stage2_pdf_name']}"
        )

        if isinstance(pdf_result, dict):

            for key, value in pdf_result.items():

                if key == "text":
                    continue

                if isinstance(value, (dict, list)):

                    st.write(
                        f"**{key.replace('_', ' ').title()}:**"
                    )

                    st.json(value)

                else:

                    st.write(
                        f"**{key.replace('_', ' ').title()}:** {value}"
                    )

        pdf_text = get_pdf_text(pdf_result)

        if pdf_text:

            st.text_area(
                "Extracted PDF Text Preview",
                value=pdf_text[:5000],
                height=250,
                disabled=True,
                key="stage2_text_preview",
            )

            st.download_button(
                label="Download Extracted PDF Text",
                data=pdf_text,
                file_name="extracted_research_paper.txt",
                mime="text/plain",
                key="download_extracted_text",
            )

            # =================================================
            # STAGE 3 - GEMINI EXTRACTION
            # =================================================

            st.divider()

            st.subheader(
                "Stage 3: Gemini Research Detail Extraction"
            )

            st.write(
                "Use Gemini to identify the research objective, "
                "dataset, preprocessing, model, hyperparameters, "
                "training setup and evaluation results."
            )

            if st.button(
                "Extract Research Details with Gemini",
                type="primary",
                key="stage3_extract_gemini",
            ):

                try:

                    with st.spinner(
                        "Gemini is analysing the research paper..."
                    ):

                        gemini_result = extract_research_details(
                            pdf_text
                        )

                    if not isinstance(gemini_result, dict):
                        raise GeminiExtractionError(
                            "Gemini returned an unexpected response format."
                        )

                    st.session_state["stage3_gemini_result"] = gemini_result

                    st.session_state["stage3_gemini_name"] = (
                        st.session_state["stage2_pdf_name"]
                    )

                    save_stage_data(
                        project_id=st.session_state["current_project_id"],
                        stage_name="stage3_extraction",
                        stage_data=gemini_result,
                        current_stage="Stage 3",
                        paper_title=gemini_result.get("paper_title"),
                    )
                                        
                    st.session_state["stage4_methodology_result"] = None
                    st.session_state["stage4_methodology_name"] = None

                    st.session_state["stage5_agent_decision"] = None
                    st.session_state["stage5_agent_name"] = None

                    clear_stage6_results()

                    st.success(
                        "Research details extracted successfully."
                    )

                except GeminiExtractionError as error:

                    st.error(
                        f"Gemini Extraction Error: {error}"
                    )

                except Exception as error:

                    st.error(
                        f"Unexpected Gemini error: {error}"
                    )

            # -----------------------------------------------
            # DISPLAY STAGE 3
            # -----------------------------------------------

            gemini_result = st.session_state["stage3_gemini_result"]

            if gemini_result:

                st.divider()

                show_extraction(gemini_result)

                # =============================================
                # STAGE 4 - METHODOLOGY ANALYSIS
                # =============================================

                st.divider()

                st.subheader(
                    "Stage 4: Methodology Analysis"
                )

                st.write(
                    "Analyse the extracted research details to identify "
                    "available, missing and ambiguous information, "
                    "as well as potential contradictions."
                )

                if st.button(
                    "Analyse Methodology",
                    type="primary",
                    key="stage4_analyse",
                ):

                    try:

                        with st.spinner(
                            "Analysing the research methodology..."
                        ):

                            methodology_input = (
                                prepare_methodology_input(gemini_result)
                            )

                            methodology_result = (
                                analyse_extracted_details(
                                    methodology_input
                                )
                            )

                        st.session_state[
                            "stage4_methodology_result"
                        ] = methodology_result

                        save_stage_data(
                            project_id=st.session_state["current_project_id"],
                            stage_name="stage4_analysis",
                            stage_data=methodology_result,
                            current_stage="Stage 4",
                        )

                        st.session_state[
                            "stage4_methodology_name"
                        ] = st.session_state["stage3_gemini_name"]

                        st.session_state["stage5_agent_decision"] = None
                        st.session_state["stage5_agent_name"] = None

                        clear_stage6_results()

                        st.success(
                            "Methodology analysis completed."
                        )

                    except Exception as error:

                        st.error(
                            f"Methodology Analysis Error: {error}"
                        )

                # -------------------------------------------
                # DISPLAY STAGE 4
                # -------------------------------------------

                methodology_result = st.session_state[
                    "stage4_methodology_result"
                ]

                if methodology_result:

                    st.divider()

                    show_methodology_analysis(methodology_result)

                    # =========================================
                    # STAGE 5 - DECISION AGENT
                    # =========================================

                    st.divider()

                    st.subheader(
                        "Stage 5: Agent-Based Decision Making"
                    )

                    st.write(
                        "The Decision Agent evaluates the methodology "
                        "analysis and recommends the next action."
                    )

                    if st.button(
                        "Run Decision Agent",
                        type="primary",
                        key="stage5_run_agent",
                    ):

                        try:

                            with st.spinner(
                                "Decision Agent is evaluating the analysis..."
                            ):

                                decision = decide_next_action(
                                    methodology_result
                                )

                            st.session_state[
                                "stage5_agent_decision"
                            ] = decision

                            save_stage_data(
                                project_id=st.session_state["current_project_id"],
                                stage_name="stage5_decision",
                                stage_data=decision,
                                current_stage="Stage 5",
                            )
                                                        
                            st.session_state[
                                "stage5_agent_name"
                            ] = st.session_state[
                                "stage4_methodology_name"
                            ]

                            clear_stage6_results()

                            st.success(
                                "Decision Agent completed successfully."
                            )

                        except Exception as error:

                            st.error(
                                f"Decision Agent Error: {error}"
                            )

                    # ---------------------------------------
                    # DISPLAY STAGE 5
                    # ---------------------------------------

                    agent_decision = st.session_state[
                        "stage5_agent_decision"
                    ]

                    if agent_decision:

                        st.divider()

                        show_agent_decision(agent_decision)

                        st.divider()

                        show_human_review(gemini_result)

                        st.divider()

                        show_stage7(
                            review_record=st.session_state[
                                "stage6_review_record"
                            ],
                            paper_filename=st.session_state[
                                "stage2_pdf_name"
                            ] or "",
                        )

        else:

            st.warning(
                "The saved PDF result does not contain readable text."
            )


# ============================================================
# PAGE 3 - PREVIOUS RESEARCH PROJECTS
# ============================================================


elif page == "Previous Research Projects":

    st.title("Previous Research Projects")

    st.write(
        "View, reopen and manage research projects "
        "saved in the SQLite database."
    )

    try:
        projects = list_projects()

        if not projects:

            st.info(
                "No saved research projects are available yet. "
                "Upload a research paper to create your first project."
            )

        else:

            st.success(
                f"{len(projects)} saved research project(s) found."
            )

            st.divider()

            project_options = {
                project["project_id"]: project
                for project in projects
            }

            selected_project_id = st.selectbox(
                "Select a Research Project",
                options=list(project_options.keys()),
                format_func=lambda project_id: (
                    f"{project_options[project_id]['paper_filename']} "
                    f"({project_options[project_id]['current_stage']})"
                ),
                key="previous_project_selector",
            )

            selected_project = project_options[
                selected_project_id
            ]

            st.markdown("### Project Information")

            col1, col2 = st.columns(2)

            with col1:

                st.write(
                    f"**Paper:** "
                    f"{selected_project['paper_filename']}"
                )

                st.write(
                    f"**Paper Title:** "
                    f"{selected_project['paper_title'] or 'Not extracted yet'}"
                )

                st.write(
                    f"**Current Stage:** "
                    f"{selected_project['current_stage']}"
                )

            with col2:

                st.write(
                    f"**Created At:** "
                    f"{selected_project['created_at']}"
                )

                st.write(
                    f"**Last Updated:** "
                    f"{selected_project['updated_at']}"
                )

            st.caption(
                f"Project ID: {selected_project_id}"
            )

            st.divider()

            col1, col2 = st.columns(2)

            # ------------------------------------------------
            # LOAD PROJECT
            # ------------------------------------------------

            with col1:

                if st.button(
                    "Load Research Project",
                    type="primary",
                    use_container_width=True,
                    key="load_previous_project",
                ):

                    try:

                        saved_project = get_project(
                            selected_project_id
                        )

                        if saved_project is None:
                            st.error("Project could not be found.")

                        else:

                            stages = saved_project.get(
                                "stages", {}
                            )

                            # Restore project metadata.
                            st.session_state[
                                "current_project_id"
                            ] = saved_project["project_id"]

                            st.session_state[
                                "stage2_pdf_name"
                            ] = saved_project["paper_filename"]

                            st.session_state[
                                "stage2_pdf_path"
                            ] = saved_project["paper_path"]

                            # Restore Stage 2.
                            st.session_state[
                                "stage2_pdf_result"
                            ] = stages.get("stage2_pdf")

                            # Restore Stage 3.
                            st.session_state[
                                "stage3_gemini_result"
                            ] = stages.get("stage3_extraction")

                            st.session_state[
                                "stage3_gemini_name"
                            ] = saved_project["paper_filename"]

                            # Restore Stage 4.
                            st.session_state[
                                "stage4_methodology_result"
                            ] = stages.get("stage4_analysis")

                            st.session_state[
                                "stage4_methodology_name"
                            ] = saved_project["paper_filename"]

                            # Restore Stage 5.
                            st.session_state[
                                "stage5_agent_decision"
                            ] = stages.get("stage5_decision")

                            st.session_state[
                                "stage5_agent_name"
                            ] = saved_project["paper_filename"]

                            # Restore Stage 6.
                            review_data = stages.get(
                                "stage6_review",
                                {},
                            ) or {}

                            st.session_state[
                                "stage6_review_items"
                            ] = review_data.get("review_items")

                            st.session_state[
                                "stage6_review_record"
                            ] = review_data.get("review_record")

                            # Restore Stage 7.
                            reproduction_data = stages.get(
                                "stage7_reproduction",
                                {},
                            ) or {}

                            st.session_state[
                                "stage7_reproduction_plan"
                            ] = reproduction_data.get("plan")

                            st.session_state[
                                "stage7_plan_approved"
                            ] = reproduction_data.get(
                                "plan_approved",
                                False,
                            )

                            # ZIP bytes are not stored in SQLite.
                            # The starter project can be generated again.
                            st.session_state[
                                "stage7_generated_project"
                            ] = None

                            st.success(
                                "Research project loaded successfully."
                            )

                            st.info(
                                "Open the Upload Research Paper page "
                                "to continue viewing the restored workflow."
                            )

                            st.rerun()

                    except Exception as error:

                        st.error(
                            f"Could not load project: {error}"
                        )

            # ------------------------------------------------
            # DELETE PROJECT
            # ------------------------------------------------

            with col2:

                confirm_delete = st.checkbox(
                    "I confirm that I want to delete this project.",
                    key="confirm_delete_previous_project",
                )

                if st.button(
                    "Delete Research Project",
                    disabled=not confirm_delete,
                    use_container_width=True,
                    key="delete_previous_project",
                ):

                    try:

                        deleted = delete_project(
                            selected_project_id
                        )

                        if deleted:

                            if (
                                st.session_state.get(
                                    "current_project_id"
                                ) == selected_project_id
                            ):

                                st.session_state[
                                    "current_project_id"
                                ] = None

                            st.success(
                                "Research project deleted from the database."
                            )

                            st.rerun()

                        else:

                            st.error(
                                "Project was not found."
                            )

                    except Exception as error:

                        st.error(
                            f"Could not delete project: {error}"
                        )

            # ------------------------------------------------
            # SAVED STAGE DETAILS
            # ------------------------------------------------

            saved_project = get_project(
                selected_project_id
            )

            if saved_project:

                st.divider()

                st.markdown("### Saved Workflow Information")

                stages = saved_project.get("stages", {})

                stage_labels = {
                    "stage2_pdf": "Stage 2 - PDF Processing",
                    "stage3_extraction": "Stage 3 - Gemini Extraction",
                    "stage4_analysis": "Stage 4 - Methodology Analysis",
                    "stage5_decision": "Stage 5 - Decision Agent",
                    "stage6_review": "Stage 6 - Human Review",
                    "stage7_reproduction": "Stage 7 - Reproduction Plan",
                }

                for stage_key, stage_label in stage_labels.items():

                    stage_data = stages.get(stage_key)

                    with st.expander(stage_label):

                        if stage_data is None:

                            st.info(
                                "This stage has not been saved yet."
                            )

                        else:

                            st.json(stage_data)

    except Exception as error:

        st.error(
            f"Could not retrieve saved research projects: {error}"
        )

# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "ReproducibilityAI | Stages 1-8 Prototype"
)
