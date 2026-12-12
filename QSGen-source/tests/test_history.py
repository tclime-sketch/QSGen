from qsgen.history import ProjectHistory


def test_history_undo_redo_and_branch():
    history = ProjectHistory("initial")
    history.record("one")
    history.record("two")
    assert history.undo() == "one"
    assert history.redo() == "two"
    assert history.undo() == "one"
    history.record("branch")
    assert not history.can_redo
    assert history.undo() == "one"
    assert history.undo() == "initial"
    assert not history.can_undo
    assert history.undo() == "initial"


def test_history_ignores_noops_bounds_memory_and_resets():
    history = ProjectHistory("initial", limit=3)
    history.record("initial")
    assert not history.can_undo
    for value in ("one", "two", "three"):
        history.record(value)
    assert history.snapshots == ["one", "two", "three"]
    history.undo()
    history.record("two")
    assert history.can_redo
    history.reset("new project")
    assert history.snapshots == ["new project"]
    assert not history.can_undo
    assert not history.can_redo
