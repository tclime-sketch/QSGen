import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from qsgen.generator import generate
from qsgen.model import Project
from qsgen.preview import Preview
from qsgen.services import apply, clean_process_environment, install


def test_apply_backup_and_no_process(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Apply may not spawn processes")
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    project = Project()
    target, backup = apply(project, tmp_path)
    assert backup is None
    assert (target / "shell.qml").is_file()
    (target / "user-file").write_text("precious")
    project.height = 42
    _, backup = apply(project, tmp_path)
    assert backup.name.startswith("qsgen.backup-")
    assert (backup / "user-file").read_text() == "precious"
    assert "implicitHeight: 42" in (target / "Bar.qml").read_text()
    assert not (target / "user-file").exists()
    assert not list(tmp_path.glob(".*.stage-*"))


def test_transaction_failure_preserves_existing(tmp_path, monkeypatch):
    import qsgen.services as services
    target = tmp_path / "bar"
    target.mkdir()
    (target / "shell.qml").write_text("original")
    monkeypatch.setattr(services, "_sync", lambda _: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(OSError):
        install(generate(Project()), target)
    assert (target / "shell.qml").read_text() == "original"
    assert list(tmp_path.iterdir()) == [target]


def test_backup_failure_rolls_back(tmp_path, monkeypatch):
    import qsgen.services as services
    target = tmp_path / "bar"
    target.mkdir()
    (target / "shell.qml").write_text("original")
    original = services.os.rename
    def fail_backup(source, destination):
        if ".backup-" in str(destination):
            raise OSError("backup failed")
        original(source, destination)
    monkeypatch.setattr(services.os, "rename", fail_backup)
    with pytest.raises(OSError):
        install(generate(Project()), target)
    assert (target / "shell.qml").read_text() == "original"


def test_symlink_rejected(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    with pytest.raises(ValueError):
        install(generate(Project()), link)


def test_apply_honors_xdg(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    target, _ = apply(Project())
    assert target == tmp_path / "quickshell/qsgen"


def test_preview_isolated_restart_cleanup(tmp_path, monkeypatch):
    # A dummy executable, never the host's quickshell or real display.
    executable = tmp_path / "quickshell"
    executable.write_text(f"#!{sys.executable}\nimport time\nprint('preview ready', flush=True)\ntime.sleep(60)\n")
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("WAYLAND_DISPLAY", "test-only")
    config = tmp_path / "config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    preview = Preview()
    try:
        preview.start(Project())
        first = preview.process
        directory = preview.directory
        assert (directory / "shell.qml").is_file()
        assert not config.exists()
        preview.start(Project(height=40))
        assert first.poll() is not None
        assert not directory.exists()
        second = preview.process
        directory = preview.directory
    finally:
        preview.stop()
    assert second.poll() is not None
    assert not directory.exists()
    assert not config.exists()
    preview.stop()


def test_preview_kills_descendants_even_after_leader_exits(tmp_path):
    preview = Preview()
    child_pid_file = tmp_path / "pid"
    script = (
        "import subprocess,sys;"
        "child=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']);"
        f"open({str(child_pid_file)!r},'w').write(str(child.pid))"
    )
    preview.process = subprocess.Popen([sys.executable, "-c", script], start_new_session=True)
    preview.process.wait(timeout=5)
    child = int(child_pid_file.read_text())
    preview.stop()
    # A killed orphan can briefly remain as a zombie until the host reaps it.
    for _ in range(100):
        status = Path(f"/proc/{child}/stat")
        if not status.exists() or status.read_text().split()[2] == "Z":
            break
        time.sleep(0.01)
    else:
        os.kill(child, signal.SIGKILL)
        pytest.fail("preview descendant survived")


def test_preview_restart_keeps_saved_scratch_tasks_but_stop_discards_them(tmp_path, monkeypatch):
    executable = tmp_path / "quickshell"
    executable.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(60)\n")
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("WAYLAND_DISPLAY", "test-only")
    preview = Preview()
    try:
        preview.start(Project())
        first = preview.directory
        tasks = b'[{"text":"Saved in preview","done":false}]'
        (first / "desktop-todos.json").write_bytes(tasks)
        native = Path("darkshadow/dssNotes_2/note.txt")
        (first / native).parent.mkdir(parents=True)
        (first / native).write_text("Scratch note")
        (first / "desktop-layout-todos.json").write_text('{"x":0}')
        preview.start(Project(height=40))
        assert not first.exists()
        assert (preview.directory / "desktop-todos.json").read_bytes() == tasks
        assert (preview.directory / native).read_text() == "Scratch note"
        assert not (preview.directory / "desktop-layout-todos.json").exists()
        preview.stop()
        preview.start(Project())
        assert not (preview.directory / "desktop-todos.json").exists()
        assert not (preview.directory / native).exists()
        (preview.directory / "todos.json").write_bytes(tasks)
        preview.start(Project(name="another"))
        assert not (preview.directory / "todos.json").exists()
    finally:
        preview.stop()


def test_clean_host_environment(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("QT_PLUGIN_PATH", "/bundled/qt/plugins")
    monkeypatch.setenv("LD_LIBRARY_PATH", "/bundled/libs")
    monkeypatch.setenv("LD_LIBRARY_PATH_ORIG", "/host/libs")
    env = clean_process_environment()
    assert "QT_PLUGIN_PATH" not in env
    assert env["LD_LIBRARY_PATH"] == "/host/libs"
