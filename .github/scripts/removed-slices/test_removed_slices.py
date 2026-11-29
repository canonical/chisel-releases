import subprocess
from pathlib import Path

SCRIPT = Path(__file__).with_name("removed-slices").resolve()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def test_checks_only_changes_since_merge_base(tmp_path):
    git(tmp_path, "init", "-b", "base")
    git(tmp_path, "config", "user.name", "Fixture")
    git(tmp_path, "config", "user.email", "fixture@example.com")
    slices = tmp_path / "slices"
    slices.mkdir()
    original = "package: demo\nslices:\n  libs: {}\n  docs: {}\n"
    (slices / "demo.yaml").write_text(original)
    (slices / "upstream.yaml").write_text("package: upstream\nslices:\n  libs: {}\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-m", "common ancestor")
    git(tmp_path, "branch", "proposal")

    git(tmp_path, "mv", "slices/upstream.yaml", "slices/upstream-renamed.yaml")
    git(tmp_path, "commit", "-m", "rename unrelated upstream file")
    git(tmp_path, "switch", "proposal")
    (slices / "demo.yaml").write_text(original + "  extras: {}\n")
    git(tmp_path, "commit", "-am", "add independent slice")

    def check():
        return subprocess.run([SCRIPT, "base"], cwd=tmp_path, capture_output=True, text=True)

    result = check()
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(tmp_path, "branch", "--show-current") == "proposal"

    (slices / "demo.yaml").write_text("package: demo\nslices:\n  libs: {}\n")
    git(tmp_path, "commit", "-am", "remove docs slice")
    result = check()
    assert result.returncode == 1
    assert "- demo_docs\n" in result.stdout
    assert "upstream" not in result.stdout

    git(tmp_path, "switch", "-c", "merge-result", "base")
    git(tmp_path, "merge", "--no-ff", "proposal")
    result = check()
    assert result.returncode == 1
    assert "- demo_docs\n" in result.stdout
    assert "upstream" not in result.stdout
    git(tmp_path, "switch", "proposal")

    git(tmp_path, "rm", "slices/demo.yaml")
    git(tmp_path, "commit", "-m", "remove file")
    result = check()
    assert result.returncode == 1
    assert "- slices/demo.yaml\n" in result.stdout
