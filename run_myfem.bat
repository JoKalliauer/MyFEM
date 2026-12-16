@rem AI created the file
@rem Author: Copilot
@rem Created: 2026-11-22
@rem Last Changes:
@rem 2026-11-22 21:36 CET: Copilot: Added Windows GUI launcher
@rem 2026-12-07 20:00 CET: Claude: Passes file arguments, e.g. from a .mfs association
@rem 2026-12-16 10:30 CET: Claude: Fixes the project path: %~dp0 ends with a
@rem   backslash, and \" escaped the closing quote; "%~dp0." avoids that

@echo off
uv run --project "%~dp0." myfem %*
if errorlevel 1 pause
