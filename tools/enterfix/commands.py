import sys


def _fixed_already(key_press) -> bool:
    """Whether this Serpentine3D has the fix of #188 itself."""
    import inspect
    try:
        return "submit_input" in inspect.getsource(key_press)
    except (OSError, TypeError):
        return False


def serpentine3d_plugin(ctx):
    window = getattr(ctx, "window", None)
    if window is None:
        return
    cls = type(window)
    if getattr(cls, "_labs_enterfix", False) or \
            _fixed_already(cls.keyPressEvent):
        return
    from PySide6.QtCore import Qt
    original = cls.keyPressEvent

    def keyPressEvent(self, ev):
        # what #188 adds to MainWindow.keyPressEvent: an Enter that reaches
        # the window while a command runs (a viewport had the keyboard)
        # answers the prompt, as Enter in the command line does
        if (ev.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                and self.processor.busy
                and not self._text_editor_has_focus()
                and getattr(getattr(self, "command_workspace", None),
                            "mode", None) != "ai"):
            self.command_line.submit_input()
            ev.accept()
            return
        original(self, ev)

    cls.keyPressEvent = keyPressEvent
    cls._labs_enterfix = True
    print("enterfix: Enter in a viewport now answers the running command",
          file=sys.stderr)
