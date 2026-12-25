# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:26 CET: Claude Opus 5.6: Holds the tools that build the Linux packages and the Windows installer

# Ubuntu 22.04 is the oldest supported system: programs built here run on newer ones.
FROM ubuntu:22.04

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y \
    --no-install-recommends binutils ca-certificates curl desktop-file-utils flatpak \
    librsvg2-bin librsvg2-common nsis ostree rpm squashfs-tools xz-utils \
    libdbus-1-3 libegl1 libfontconfig1 libgl1 libglib2.0-0 libxcb-cursor0 \
    libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 \
    libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libxkbcommon-x11-0 libxkbcommon0 \
    libwayland-client0 libwayland-cursor0 libwayland-egl1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
# Start program of AppImages, https://github.com/AppImage/type2-runtime (MIT license)
RUN curl -fsSL -o /opt/appimage-runtime \
    https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64
RUN uv python install 3.14
