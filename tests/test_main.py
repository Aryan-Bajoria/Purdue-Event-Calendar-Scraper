import shutil
import sys
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import scraper

def test_match_search():
    event = {
        "title" : "Linux Distro Ricing Workshop",
        "filters" : {
            "event_types" : [{
                "name" : "Workshop"
            }]
        }
    }
    assert scraper.match_search(["linux"], [], [], event)
    assert not scraper.match_search(["linux"], ["Workshop"], [], event)

def test_attendance(tmp_path, monkeypatch):
    (tmp_path / "src").mkdir()
    (tmp_path / "data").mkdir()
    script = shutil.copy(ROOT / "src/event_attendance_tracker.py", tmp_path / "src")
    (tmp_path / "data/latest_events.csv").write_text("Title\nC Workshop\n")

    answers = iter(["1", "Good"])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    runpy.run_path(script, run_name="__main__")

    assert "C Workshop,Good" in (tmp_path / "data/attendance.csv").read_text()