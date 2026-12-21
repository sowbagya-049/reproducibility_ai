"""
Stage 7: Reproduction Plan and Python Starter Project Generator.

The generator uses only the researcher's Stage 6 reviewed information.
It does not invent missing datasets, hyperparameters, model settings,
or implementation details.
"""

import io
import json
import re
import zipfile
from datetime import datetime
from pathlib import Path


FIELD_LABELS = {
    "paper_title": "Paper Title",
    "research_objective": "Research Objective",
    "research_problem": "Research Problem",
    "dataset": "Dataset",
    "preprocessing": "Preprocessing",
    "model_architecture": "Model Architecture",
    "algorithms": "Algorithms",
    "hyperparameters": "Hyperparameters",
    "training_setup": "Training Setup",
    "evaluation_metrics": "Evaluation Metrics",
    "reported_results": "Reported Results",
    "limitations": "Limitations",
}

REPRODUCTION_STEPS = [
    {
        "step": 1,
        "title": "Understand the research objective",
        "description": "Review the research objective and problem statement.",
        "required_fields": ["research_objective", "research_problem"],
    },
    {
        "step": 2,
        "title": "Prepare the dataset",
        "description": "Identify, obtain and organise the dataset described in the paper.",
        "required_fields": ["dataset"],
    },
    {
        "step": 3,
        "title": "Implement preprocessing",
        "description": "Implement the preprocessing operations reported in the paper.",
        "required_fields": ["preprocessing"],
    },
    {
        "step": 4,
        "title": "Implement the model",
        "description": "Implement the reported model architecture and algorithms.",
        "required_fields": ["model_architecture", "algorithms"],
    },
    {
        "step": 5,
        "title": "Configure the experiment",
        "description": "Configure the reported hyperparameters and training setup.",
        "required_fields": ["hyperparameters", "training_setup"],
    },
    {
        "step": 6,
        "title": "Train and evaluate",
        "description": "Train the model and evaluate it using the reported metrics.",
        "required_fields": ["evaluation_metrics", "reported_results"],
    },
]


class ReproductionGenerationError(Exception):
    """Raised when Stage 7 cannot generate a reproduction project."""


def validate_stage6_approval(review_record):
    """Ensure Stage 6 was approved and every field was reviewed."""

    if not isinstance(review_record, dict):
        raise ReproductionGenerationError(
            "Stage 6 review record is not available."
        )

    if review_record.get("overall_decision") != "Approved":
        raise ReproductionGenerationError(
            "Stage 6 must be approved before Stage 7 can begin."
        )

    review_items = review_record.get("review_items", [])

    if not review_items:
        raise ReproductionGenerationError(
            "No reviewed research information was found."
        )

    allowed_statuses = {"Accepted", "Edited"}
    unresolved = []

    for item in review_items:
        status = item.get("review_status", "Pending")
        label = item.get("label", item.get("field", "Unknown field"))

        if status not in allowed_statuses:
            unresolved.append(f"{label} ({status})")

        if status == "Edited" and not str(
            item.get("reviewed_value", "")
        ).strip():
            unresolved.append(f"{label} (empty edited value)")

    if unresolved:
        raise ReproductionGenerationError(
            "The following fields are not ready for Stage 7: "
            + ", ".join(unresolved)
        )

    return True


def _clean_value(value):
    """Convert a reviewed value into a safe, readable string."""

    if value is None:
        return ""

    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)

    return str(value).strip()


def _make_project_name(paper_title):
    """Create a safe folder name from the paper title."""

    name = re.sub(r"[^a-zA-Z0-9_-]+", "_", paper_title)
    name = name.strip("_")

    return (name[:60] or "research_reproduction").lower()


def build_reproduction_plan(review_record, paper_filename=""):
    """
    Build a plan exclusively from Stage 6 reviewed values.

    Original extraction and evidence are retained for traceability.
    """

    validate_stage6_approval(review_record)

    reviewed_fields = {}

    for item in review_record["review_items"]:
        field = item.get("field")

        if not field:
            continue

        reviewed_fields[field] = {
            "label": item.get(
                "label",
                FIELD_LABELS.get(field, field),
            ),
            "reviewed_value": _clean_value(
                item.get("reviewed_value", "")
            ),
            "original_value": _clean_value(
                item.get("original_value", "")
            ),
            "original_status": item.get(
                "original_status",
                "unknown",
            ),
            "review_status": item.get(
                "review_status",
                "unknown",
            ),
            "information_source": item.get(
                "information_source",
                "Paper extraction",
            ),
            "evidence": item.get("evidence", []),
            "reviewer_comment": item.get(
                "reviewer_comment",
                "",
            ),
        }

    title = reviewed_fields.get(
        "paper_title",
        {},
    ).get("reviewed_value", "")

    if not title:
        title = "Untitled Research Paper"

    missing_fields = []

    for field, label in FIELD_LABELS.items():
        if field == "limitations":
            continue

        value = reviewed_fields.get(
            field,
            {},
        ).get("reviewed_value", "")

        if not value:
            missing_fields.append({
                "field": field,
                "label": label,
                "status": "Not provided",
                "action": (
                    "Obtain this information from the paper, "
                    "supplementary material, or researcher."
                ),
            })

    return {
        "schema_version": "1.0",
        "generated_at": datetime.now().isoformat(
            timespec="seconds"
        ),
        "paper_filename": paper_filename,
        "paper_title": title,
        "researcher_review": {
            "overall_decision": review_record.get(
                "overall_decision"
            ),
            "overall_comment": review_record.get(
                "overall_comment",
                "",
            ),
            "reviewed_at": review_record.get(
                "reviewed_at",
                "",
            ),
        },
        "reviewed_details": reviewed_fields,
        "reproduction_steps": REPRODUCTION_STEPS,
        "missing_information": missing_fields,
        "assumptions": [],
        "suggested_values": [],
        "plan_status": "Awaiting separate researcher approval",
        "reproducibility_warning": (
            "This plan is based on the reviewed information available "
            "from the research paper. Missing details have not been "
            "guessed. The generated files are starter templates and "
            "do not represent a validated reproduction."
        ),
    }


def _python_config_value(value):
    """Represent a value safely in generated Python configuration."""

    if value is None or value == "":
        return "None"

    return repr(value)


def _generate_config(plan):
    details = plan["reviewed_details"]

    def value(field):
        return details.get(field, {}).get("reviewed_value", "")

    config = {
        "PAPER_TITLE": value("paper_title"),
        "DATASET_DESCRIPTION": value("dataset"),
        "PREPROCESSING_DESCRIPTION": value("preprocessing"),
        "MODEL_ARCHITECTURE": value("model_architecture"),
        "ALGORITHMS": value("algorithms"),
        "HYPERPARAMETERS": value("hyperparameters"),
        "TRAINING_SETUP": value("training_setup"),
        "EVALUATION_METRICS": value("evaluation_metrics"),
    }

    lines = [
        '"""',
        "Experiment configuration.",
        "Values below are taken from Stage 6 reviewed information.",
        "None means that the paper/review did not provide the value.",
        '"""',
        "",
    ]

    for key, val in config.items():
        lines.append(f"{key} = {_python_config_value(val)}")

    lines.extend([
        "",
        "# Implementation settings not specified by the paper.",
        "DATA_DIR = None",
        "RANDOM_SEED = None",
        "BATCH_SIZE = None",
        "LEARNING_RATE = None",
        "EPOCHS = None",
        "DEVICE = None",
        "",
        "# Fill these only after verifying the missing details.",
    ])

    return "\n".join(lines)


def _generate_dataset():
    return '''"""
Dataset loading module.

Complete this file after identifying the dataset location,
file format, labels and split strategy.
"""


def load_dataset():
    """
    TODO:
    1. Set the verified dataset path.
    2. Load the dataset.
    3. Apply the paper's train/validation/test split.
    4. Return the required dataset objects.

    Do not assume a dataset format or split that the paper
    does not specify.
    """
    raise NotImplementedError(
        "Dataset loading details must be implemented."
    )
'''


def _generate_preprocessing():
    return '''"""
Data preprocessing module.

Implement only the preprocessing operations confirmed
by the research paper or researcher.
"""


def preprocess_data(data):
    """
    TODO:
    Implement the verified preprocessing pipeline.

    Do not add resizing, normalization, augmentation,
    filtering or other operations without confirmation.
    """
    raise NotImplementedError(
        "Preprocessing steps must be implemented."
    )
'''


def _generate_model():
    return '''"""
Model implementation module.

The architecture and framework must be confirmed before
implementing the research model.
"""


def build_model():
    """
    TODO:
    Implement the model architecture described in the
    reviewed reproduction plan.

    Do not silently substitute another architecture.
    """
    raise NotImplementedError(
        "Model architecture implementation is pending."
    )
'''


def _generate_train():
    return '''"""
Training entry point.

This is a starter template, not a complete training script.
"""


def train():
    """
    TODO:
    1. Load the verified dataset.
    2. Apply the confirmed preprocessing pipeline.
    3. Build the confirmed model.
    4. Configure the reported training parameters.
    5. Train and save the model.
    6. Record the experiment configuration.

    Training cannot start until the required implementation
    details and hyperparameters have been verified.
    """
    raise NotImplementedError(
        "Complete the dataset, preprocessing, model and "
        "training configuration before running training."
    )


if __name__ == "__main__":
    train()
'''


def _generate_evaluate():
    return '''"""
Evaluation module.
"""


def evaluate(model, test_data):
    """
    TODO:
    Implement the evaluation metrics reported in the paper.

    Record the metric definitions, test split and final results.
    Do not compare results until the evaluation protocol is verified.
    """
    raise NotImplementedError(
        "Evaluation implementation is pending."
    )
'''


def _generate_readme(plan):
    title = plan.get("paper_title", "Untitled Research Paper")

    missing = plan.get("missing_information", [])

    missing_text = (
        "\n".join(
            f"- {item['label']}: {item['action']}"
            for item in missing
        )
        if missing
        else "- No required fields were marked empty in the reviewed record."
    )

    return f"""# Research Reproduction Starter Project

## Research paper

{title}

## Purpose

This project contains a reproduction plan and starter Python modules
based on the researcher's Stage 6 reviewed information.

## Project files

- `reproduction_plan.json` – reviewed research details and reproduction plan.
- `config.py` – configuration values extracted from the reviewed record.
- `dataset.py` – dataset loading template.
- `preprocessing.py` – preprocessing template.
- `model.py` – model implementation template.
- `train.py` – training entry point.
- `evaluate.py` – evaluation template.

## Important

This is a starter project, not a completed or validated reproduction.

Missing information is intentionally left as `None` or as a TODO.
No dataset path, framework, architecture, hyperparameter or training
setting has been invented.

## Information to verify

{missing_text}

## Before running an experiment

1. Read `reproduction_plan.json`.
2. Verify the dataset and its access permissions.
3. Confirm the preprocessing pipeline.
4. Implement the exact model architecture.
5. Verify all training parameters.
6. Implement the reported evaluation protocol.
7. Record software versions, random seeds and hardware.
8. Run the experiment and compare results with the paper.

The generated files contain `NotImplementedError` placeholders.
Complete the implementation before attempting to train or evaluate.
"""


def generate_starter_project(plan):
    """
    Generate project files in memory and return a ZIP archive.

    Returns:
        project_name: safe project folder name
        files: dictionary containing file names and contents
        zip_bytes: ZIP archive as bytes
    """

    if not isinstance(plan, dict):
        raise ReproductionGenerationError(
            "A valid reproduction plan is required."
        )

    if not plan.get("reviewed_details"):
        raise ReproductionGenerationError(
            "The reproduction plan contains no reviewed details."
        )

    project_name = _make_project_name(
        plan.get("paper_title", "")
    )

    files = {
        "reproduction_plan.json": json.dumps(
            plan,
            indent=4,
            ensure_ascii=False,
        ),
        "config.py": _generate_config(plan),
        "dataset.py": _generate_dataset(),
        "preprocessing.py": _generate_preprocessing(),
        "model.py": _generate_model(),
        "train.py": _generate_train(),
        "evaluate.py": _generate_evaluate(),
        "README.md": _generate_readme(plan),
    }

    memory_file = io.BytesIO()

    with zipfile.ZipFile(
        memory_file,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
    ) as archive:

        for filename, content in files.items():
            archive.writestr(
                f"{project_name}/{filename}",
                content,
            )

    memory_file.seek(0)

    return {
        "project_name": project_name,
        "files": files,
        "zip_bytes": memory_file.getvalue(),
    }