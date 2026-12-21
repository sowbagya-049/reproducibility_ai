import pytest
from database import db_manager as db

@pytest.fixture
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATABASE_DIR", tmp_path)
    monkeypatch.setattr(db, "DATABASE_PATH", tmp_path / "test.db")
    db.initialize_database()
    return db

def test_create_save_load_delete_project(isolated_database):
    project_id = isolated_database.create_project("paper.pdf", pdf_result={"text": "hello"})
    isolated_database.save_stage_data(project_id, "stage3_gemini", {"paper_title": "Example"}, current_stage="Stage 3", paper_title="Example")
    project = isolated_database.get_project(project_id)
    assert project["paper_filename"] == "paper.pdf"
    assert project["paper_title"] == "Example"
    assert project["stages"]["stage2_pdf"]["text"] == "hello"
    assert project["stages"]["stage3_gemini"]["paper_title"] == "Example"
    assert any(p["project_id"] == project_id for p in isolated_database.list_projects())
    assert isolated_database.delete_project(project_id) is True
    assert isolated_database.get_project(project_id) is None

def test_save_unknown_project_fails(isolated_database):
    with pytest.raises(ValueError):
        isolated_database.save_stage_data("not-a-project", "stage", {})
