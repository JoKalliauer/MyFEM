#!/usr/bin/env sh
# AI created the file
# Author: Copilot
# Created: 2026-11-27
# Last Changes:
# 2026-12-03 22:22 CET: qwen3.5:9b(local): Added Ubuntu MIME association installer
# 2026-12-22 17:08 CET: Claude Opus 5.6: Uses the MyFEM icon
# 2026-12-23 21:32 CET: Claude Opus 5.6: Shows the icon in the dock and for .mfs files
# 2026-12-26 16:31 CET: Claude Opus 5.6: Opens IQ 100 files (.esw)

set -eu

SCRIPT_DIR=$(CDPATH= cd "$(dirname "$0")" && pwd)
REPOSITORY_DIR=$(CDPATH= cd "$SCRIPT_DIR/.." && pwd)
APPLICATION_DIR="$HOME/.local/share/applications"
MIME_DIR="$HOME/.local/share/mime/packages"

ICON_THEME="$HOME/.local/share/icons/hicolor"
ICON_DIR="$ICON_THEME/scalable/mimetypes"

mkdir -p "$APPLICATION_DIR" "$MIME_DIR" "$ICON_DIR"
cp "$REPOSITORY_DIR/myfem/gui/icons/myfem.svg" "$ICON_DIR/application-x-myfem-mfs.svg"
cp "$SCRIPT_DIR/myfem-mime.xml" "$MIME_DIR/application-x-myfem-mfs.xml"

cat > "$APPLICATION_DIR/myfem.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=MyFEM
Comment=Open and edit MyFEM command scripts
Exec=$REPOSITORY_DIR/run_myfem.sh %F
Icon=$REPOSITORY_DIR/myfem/gui/icons/myfem.svg
Terminal=false
StartupWMClass=myfem
Categories=Science;Engineering;
MimeType=application/x-myfem-mfs;application/x-iq100-esw;
EOF

# Changes the time stamp, so that running programs notice the new icon.
touch "$ICON_THEME"
update-desktop-database "$APPLICATION_DIR"
update-mime-database "$HOME/.local/share/mime"
xdg-mime default myfem.desktop application/x-myfem-mfs
echo "MyFEM is now associated with *.mfs."
