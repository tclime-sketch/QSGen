"""Bounded project-level undo/redo; never undoes filesystem operations."""


class ProjectHistory:
    def __init__(self, snapshot, limit=100):
        self.limit = limit
        self.reset(snapshot)

    def reset(self, snapshot):
        self.snapshots = [snapshot]
        self.index = 0

    @property
    def can_undo(self):
        return self.index > 0

    @property
    def can_redo(self):
        return self.index < len(self.snapshots) - 1

    def record(self, snapshot):
        if snapshot == self.snapshots[self.index]:
            return
        self.snapshots = self.snapshots[:self.index + 1]
        self.snapshots.append(snapshot)
        if len(self.snapshots) > self.limit:
            self.snapshots.pop(0)
        self.index = len(self.snapshots) - 1

    def undo(self):
        if self.can_undo:
            self.index -= 1
        return self.snapshots[self.index]

    def redo(self):
        if self.can_redo:
            self.index += 1
        return self.snapshots[self.index]
