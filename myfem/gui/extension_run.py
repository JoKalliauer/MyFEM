# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 18:14 CET: Claude Opus 5.6: Runs the scripts of extensions

"""Run the script of an extension while a dialog allows to cancel it."""

import sys
from pathlib import Path

from PySide6.QtCore import QEventLoop, QProcess, QProcessEnvironment, Qt
from PySide6.QtWidgets import QProgressDialog, QWidget

from myfem.extensions import Extension

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ExtensionError(RuntimeError):
    """The extension could not do its work."""


def run_extension(
    parent: QWidget, extension: Extension, arguments: list[str], text: str
) -> bool:
    """Run an extension to its end; return False if the user cancels it."""
    process = QProcess(parent)
    environment = QProcessEnvironment.systemEnvironment()
    environment.insert("PYTHONPATH", str(_PROJECT_ROOT))
    environment.insert("PYTHONIOENCODING", "utf-8")
    process.setProcessEnvironment(environment)
    process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
    loop = QEventLoop()
    process.finished.connect(loop.quit)
    process.errorOccurred.connect(loop.quit)
    dialog = QProgressDialog(text, "Cancel", 0, 0, parent)
    dialog.setWindowTitle(extension.name)
    dialog.setWindowModality(Qt.WindowModality.WindowModal)
    dialog.setMinimumDuration(0)
    dialog.canceled.connect(process.kill)
    process.start(sys.executable, [str(extension.script), *arguments])
    dialog.show()
    if process.state() != QProcess.ProcessState.NotRunning:
        loop.exec()
    canceled = dialog.wasCanceled()
    dialog.canceled.disconnect()
    dialog.close()
    dialog.deleteLater()
    process.waitForFinished(5000)
    output = process.readAll().data().decode("utf-8", "replace").strip()
    started = process.error() != QProcess.ProcessError.FailedToStart
    failed = process.exitStatus() != QProcess.ExitStatus.NormalExit
    code = process.exitCode()
    process.deleteLater()
    if canceled:
        return False
    if not started or failed or code:
        # argparse writes how to use the script before the error.
        problem = output.rpartition(": error: ")[2] or "The extension does not start."
        if problem.startswith("Traceback"):
            problem = problem.splitlines()[-1]
        raise ExtensionError(f"{extension.name}: {problem}")
    return True
