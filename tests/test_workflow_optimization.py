"""Optimized design/build workflow (standard 11): preflight + doc.

Counts are derived from the actual tree at runtime, never hardcoded.
"""
import importlib.util
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "workflow_preflight", ROOT / "scripts" / "workflow_preflight.py")
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)


def test_blob_sha_matches_git_hash_object(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("hello workflow\n")
    git = subprocess.run(["git", "hash-object", str(f)],
                         capture_output=True, text=True)
    if git.returncode == 0:
        assert preflight.git_blob_sha(f) == git.stdout.strip()
    else:  # git absent: sha is still a 40-char hex digest
        assert len(preflight.git_blob_sha(f)) == 40


def test_manifest_verify_dynamic(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "b.py").write_text("y = 2\n")
    manifest = tmp_path / "m.txt"
    manifest.write_text(
        f"a.py {preflight.git_blob_sha(tmp_path / 'a.py')}\n"
        f"b.py {'0' * 40}\n"
        f"gone.py {'1' * 40}\n")
    result = preflight.verify_manifest(tmp_path, manifest)
    assert result["matched"] == ["a.py"]
    assert result["mismatched"] == ["b.py"]
    assert result["missing"] == ["gone.py"]
    assert result["total"] == 3


def test_checklist_percent_and_section():
    text = ("# Old batch\n- [x] done\n- [ ] merge go\n\n"
            "# Optimized workflow batch\n- [x] a\n- [x] b\n"
            "- [ ] Single merge on Deo's go\n"
            "- [ ] Live proof on Deo's machine\n"
            "- [ ] Reclaim dojo resources\n")
    result = preflight.parse_checklist(text, "optimized workflow")
    assert result["checked"] == 2
    assert result["total"] == 5
    assert result["percent"] == 40
    assert len(result["unchecked"]) == 3


def test_secret_scan_placeholders_ok_real_flagged(tmp_path):
    (tmp_path / "ok.py").write_text(
        "API_KEY = 'your-api-key-placeholder'\n")
    fake = "sk-live-" + "1234567890abcdef"  # built, never a literal
    (tmp_path / "bad.py").write_text(f"API_KEY = '{fake}'\n")
    hits = preflight.secret_scan(tmp_path, ["ok.py", "bad.py"])
    assert len(hits) == 1 and hits[0].startswith("bad.py")


def test_compile_tree_counts_dynamic_and_catches_errors(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "good.py").write_text("x = 1\n")
    (tmp_path / "app" / "bad.py").write_text("def broken(:\n")
    result = preflight.compile_tree(tmp_path)
    assert result["compiled"] == 2
    assert len(result["errors"]) == 1
    assert "bad.py" in result["errors"][0]


def test_preflight_ready_only_merge_live_reclaim_left(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("def test_x():\n    pass\n")
    (tmp_path / "a.py").write_text("x = 1\n")
    manifest = tmp_path / "m.txt"
    manifest.write_text(f"a.py {preflight.git_blob_sha(tmp_path / 'a.py')}\n")
    checklist = tmp_path / "BUILD_CHECKLIST.md"
    checklist.write_text(
        "# Optimized workflow batch\n- [x] built\n"
        "- [ ] Single merge on Deo's go\n"
        "- [ ] Live proof on Deo's machine\n"
        "- [ ] Reclaim dojo resources\n")
    result = preflight.preflight(tmp_path, manifest, checklist,
                                 "optimized workflow", "/d/repo")
    assert result["ready"] is True
    assert result["approvals_needed"] == 1
    assert result["test_files"] == 1
    assert result["live_proof"] == ['cd "/d/repo"', "git pull origin main",
                                    "./start.sh --build"]


def test_workflow_doc_carries_standard():
    doc = (ROOT / "docs" / "BUILD_WORKFLOW.md").read_text()
    for phrase in ("Fresh main first", "one merge", "Preflight",
                   "Denise", "Live proof is the verdict",
                   "Reclaim last", "next touch", "no sweep",
                   "Metrics", "hardcoded"):
        assert phrase.lower() in doc.lower(), phrase


def test_real_tree_compiles_and_shell_parses():
    compiled = preflight.compile_tree(ROOT)
    assert compiled["errors"] == []
    assert compiled["compiled"] > 0
    shell = preflight.shell_syntax(ROOT)
    assert shell["errors"] == []
