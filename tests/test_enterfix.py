"""enterfix: Enter pressed in a viewport answers the running command."""

import sys
from types import SimpleNamespace

import pytest


@pytest.fixture
def window(loaded):
    from PySide6.QtWidgets import QApplication
    from serpentine3d.app import MainWindow
    app = QApplication.instance() or QApplication([])  # noqa: F841
    w = MainWindow()
    w.resize(1200, 800)
    QApplication.processEvents()
    plugin = next(m for m in list(sys.modules.values())
                  if getattr(m, "__file__", "") and
                  m.__file__.endswith("enterfix.py"))
    plugin.serpentine3d_plugin(SimpleNamespace(window=w, command=None))
    yield w
    w.processor.cancel()
    w.mark_saved()
    w.close()


def test_enter_in_the_viewport_ends_the_picking(window):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from serpentine3d.commands.base import PointReq, SelectReq
    from serpentine3d.core import geometry as g
    box = window.scene.add(g.make_box((0, 0, 0), 10, 10, 10))
    window.command_line.run_command("move")
    assert isinstance(window.processor.request, SelectReq)
    window.processor.click_object(box.id)
    window.viewport.setFocus()
    QTest.keyClick(window.viewport, Qt.Key.Key_Return)
    assert isinstance(window.processor.request, PointReq)


def test_enter_with_no_command_still_repeats_the_last(window):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    window.command_line.run_command("box")
    window.processor.cancel()
    window.viewport.setFocus()
    QTest.keyClick(window.viewport, Qt.Key.Key_Return)
    assert window.processor.busy
