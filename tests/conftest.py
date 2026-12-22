# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-22

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-22 15:55 CET: Claude Opus 5.6: Keeps GUI tests away from the user configuration

"""Shared pytest setup."""

import os
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def temporary_user_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Store the user configuration of GUI tests in a temporary directory."""
    # Tests of the model and solver layers do not load Qt.
    main_window = sys.modules.get("myfem.gui.main_window")
    if main_window is None:
        return
    paths = main_window.QStandardPaths
    original = paths.writableLocation
    config_directory = str(tmp_path_factory.mktemp("user_config"))

    def writable_location(location: object) -> str:
        if location == paths.StandardLocation.AppConfigLocation:
            return config_directory
        return original(location)

    monkeypatch.setattr(paths, "writableLocation", staticmethod(writable_location))
