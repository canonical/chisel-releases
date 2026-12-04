import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).with_name("pkg-deps").resolve()


def test_alternatives_and_slice_dependencies(tmp_path, monkeypatch):
    slices = tmp_path / "slices"
    slices.mkdir()
    definition = slices / "demo.yaml"
    definition.write_text(
        "package: demo\nslices:\n  bins:\n    essential: [demo_libs, chosen_libs, extra_libs]\n"
        "  libs:\n    essential: [bridge_libs]\n"
    )
    (slices / "bridge.yaml").write_text(
        "package: bridge\nslices:\n  libs:\n    essential:\n      transitive_libs: {}\n"
        "      bridge_other: {}\n  other:\n    essential:\n      bridge_libs: {}\n      absent-a_libs: {arch: [arm64]}\n"
    )
    # Exercise the real apt parser without using or changing the host package database.
    status = tmp_path / "status"
    records = {
        "demo": "Pre-Depends: transitive\nDepends: chosen:any | not-chosen, absent-a | absent-b, virtual-api",
        "chosen": "Multi-Arch: allowed\nProvides: virtual-api",
        "transitive": "",
    }
    status.write_text(
        "".join(
            f"Package: {pkg}\nStatus: install ok installed\nArchitecture: amd64\n"
            f"Version: 1\nDescription: Fixture\n{fields + chr(10) if fields else ''}\n"
            for pkg, fields in records.items()
        )
    )
    sources = tmp_path / "sources.list"
    sources.touch()
    monkeypatch.setenv("FIXTURE_STATUS", str(status))
    monkeypatch.setenv("FIXTURE_SOURCES", str(sources))
    docker = tmp_path / "docker"
    docker.write_text(
        "#!/bin/sh\n"
        'if [ "$1 $2 $3 $4" = "exec ubuntu dpkg --print-architecture" ]; then echo amd64; fi\n'
        'if [ "$1 $2 $3 $4 $5 $6" = "exec -e LC_ALL=C ubuntu apt depends" ]; then\n'
        "  shift 6\n"
        '  exec apt -o Dir::State::status="$FIXTURE_STATUS" '
        '-o Dir::Etc::sourcelist="$FIXTURE_SOURCES" -o Dir::Etc::sourceparts=/dev/null '
        'depends "$@"\n'
        "fi\n"
    )
    docker.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setenv("branch", "ubuntu-24.04")
    monkeypatch.setenv("msg_file", str(tmp_path / "report.md"))
    result = subprocess.run([SCRIPT, definition], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = (tmp_path / "report.md").read_text()
    assert "-absent-a | absent-b\n" in report
    assert "+extra\n" in report
    assert "diff\n-absent-a | absent-b" in report
    assert "-not-chosen" not in report
    assert "-transitive" not in report
    assert "-virtual-api" not in report
