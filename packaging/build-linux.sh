#!/usr/bin/env bash
# AI created the file
# Author: Claude Opus 5.6
# Copyright, License: GPLv3
# Created: 2026-12-25

# Last Changes:
# YYYY-MM-DD HH:mm CET: Author: Changes
# 2026-12-25 08:26 CET: Claude Opus 5.6: Builds .deb, .rpm, .AppImage, .snap, and .flatpak
# 2026-12-25 14:44 CET: Claude Opus 5.6: Lets the packed program calculate from its window
# 2026-12-26 16:31 CET: Claude Opus 5.6: Opens IQ 100 files (.esw)

# Runs inside the container of packaging/Dockerfile; start it with build-binaries.sh.
# Usage: build-linux.sh <source folder> <output folder>

set -euo pipefail

SOURCE=$1
OUTPUT=$2
WORK=$(mktemp -d)
VERSION=$(sed -n 's/^version = "\(.*\)"/\1/p' "$SOURCE/pyproject.toml")
ID=io.github.jokalliauer.MyFEM
SUMMARY="Structural analysis of beams and frames"
HOMEPAGE=https://github.com/JoKalliauer/MyFEM
NAME=MyFEM-$VERSION-linux-x86_64
ICON="$SOURCE/myfem/gui/icons/myfem.svg"

cd "$SOURCE"
UV_PROJECT_ENVIRONMENT="$WORK/venv" uv run -q --no-dev --python 3.14 --with pyinstaller \
    pyinstaller --noconfirm --log-level WARN --distpath "$WORK/dist" \
    --workpath "$WORK/build" packaging/myfem.spec
BUNDLE="$WORK/dist/myfem"
"$BUNDLE/myfem" packaging/check_calculation.py
rsvg-convert -w 256 -h 256 "$ICON" -o "$WORK/myfem.png"

# desktop_entry <command> <icon>
desktop_entry() {
    cat <<EOF
[Desktop Entry]
Type=Application
Name=MyFEM
Comment=$SUMMARY
Exec=$1 %F
Icon=$2
Terminal=false
StartupWMClass=myfem
Categories=Science;Engineering;
MimeType=application/x-myfem-mfs;application/x-iq100-esw;
EOF
}

# Files below /usr, the same for .deb and .rpm
system_tree() {
    local root=$1
    mkdir -p "$root"/usr/{bin,lib,share/{applications,mime/packages,doc/myfem}} \
        "$root"/usr/share/icons/hicolor/{scalable/{apps,mimetypes},256x256/apps}
    cp -a "$BUNDLE" "$root/usr/lib/myfem"
    ln -s ../lib/myfem/myfem "$root/usr/bin/myfem"
    desktop_entry myfem myfem > "$root/usr/share/applications/myfem.desktop"
    cp "$SOURCE/packaging/myfem-mime.xml" "$root/usr/share/mime/packages/myfem.xml"
    cp "$ICON" "$root/usr/share/icons/hicolor/scalable/apps/myfem.svg"
    cp "$ICON" "$root/usr/share/icons/hicolor/scalable/mimetypes/application-x-myfem-mfs.svg"
    cp "$WORK/myfem.png" "$root/usr/share/icons/hicolor/256x256/apps/myfem.png"
    cp "$SOURCE/LICENSE" "$root/usr/share/doc/myfem/copyright"
    chmod -R u=rwX,go=rX "$root"
}

build_deb() {
    local root="$WORK/deb"
    system_tree "$root"
    mkdir "$root/DEBIAN"
    cat > "$root/DEBIAN/control" <<EOF
Package: myfem
Version: $VERSION
Architecture: amd64
Maintainer: MyFEM <https://github.com/JoKalliauer/MyFEM>
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Depends: ca-certificates, libc6 (>= 2.35), libdbus-1-3, libegl1, libfontconfig1, libfreetype6, libgcc-s1, libgl1, libglib2.0-0, libgssapi-krb5-2, libstdc++6, libwayland-client0, libwayland-cursor0, libwayland-egl1, libx11-6, libx11-xcb1, libxcb1, libzstd1, zlib1g
Recommends: libcups2
Section: science
Priority: optional
Homepage: $HOMEPAGE
Description: $SUMMARY
 MyFEM calculates beams and frames in the plane and in space, with a graphical editor.
 Results must be checked by a qualified person.
EOF
    dpkg-deb --root-owner-group -Zxz -z6 --build "$root" "$OUTPUT/$NAME.deb" > /dev/null
}

build_rpm() {
    local root="$WORK/rpm-files"
    system_tree "$root"
    cat > "$WORK/myfem.spec" <<EOF
Name: myfem
Version: $VERSION
Release: 1
Summary: $SUMMARY
License: GPL-3.0-only
URL: $HOMEPAGE
BuildArch: x86_64
AutoReqProv: no
Requires: ca-certificates, libEGL.so.1()(64bit), libGL.so.1()(64bit), libfontconfig.so.1()(64bit)
Requires: libX11.so.6()(64bit), libX11-xcb.so.1()(64bit), libxcb.so.1()(64bit)
Requires: libdbus-1.so.3()(64bit), libfreetype.so.6()(64bit), libglib-2.0.so.0()(64bit)
Requires: libgssapi_krb5.so.2()(64bit), libstdc++.so.6()(64bit), libz.so.1()(64bit)
Requires: libwayland-client.so.0()(64bit), libwayland-cursor.so.0()(64bit)
Requires: libwayland-egl.so.1()(64bit), libzstd.so.1()(64bit)
Recommends: libcups.so.2()(64bit)
%global debug_package %{nil}
%global __os_install_post %{nil}
%define _build_id_links none
%define _binary_payload w6.xzdio
%description
MyFEM calculates beams and frames in the plane and in space, with a graphical editor.
Results must be checked by a qualified person.
%install
mkdir -p %{buildroot}
cp -a $root/usr %{buildroot}/
%files
/usr/bin/myfem
/usr/lib/myfem
/usr/share/applications/myfem.desktop
/usr/share/doc/myfem
/usr/share/icons/hicolor/256x256/apps/myfem.png
/usr/share/icons/hicolor/scalable/apps/myfem.svg
/usr/share/icons/hicolor/scalable/mimetypes/application-x-myfem-mfs.svg
/usr/share/mime/packages/myfem.xml
EOF
    rpmbuild -bb --quiet --target x86_64 --define "_topdir $WORK/rpmbuild" "$WORK/myfem.spec"
    cp "$WORK"/rpmbuild/RPMS/x86_64/*.rpm "$OUTPUT/$NAME.rpm"
}

build_appimage() {
    local root="$WORK/AppDir"
    mkdir -p "$root/usr/lib"
    cp -a "$BUNDLE" "$root/usr/lib/myfem"
    desktop_entry myfem myfem > "$root/myfem.desktop"
    cp "$WORK/myfem.png" "$root/myfem.png"
    ln -s myfem.png "$root/.DirIcon"
    ln -s usr/lib/myfem/myfem "$root/AppRun"
    mksquashfs "$root" "$WORK/app.squashfs" -root-owned -noappend -quiet -no-progress -comp zstd
    cat "${APPIMAGE_RUNTIME:-/opt/appimage-runtime}" "$WORK/app.squashfs" > "$OUTPUT/$NAME.AppImage"
    chmod +x "$OUTPUT/$NAME.AppImage"
}

# Classic confinement: MyFEM writes its results next to the model, in any folder.
build_snap() {
    local root="$WORK/snap"
    mkdir -p "$root/meta/gui"
    cp -a "$BUNDLE" "$root/myfem"
    # shellcheck disable=SC2016  # snapd replaces ${SNAP}
    desktop_entry myfem '${SNAP}/meta/gui/icon.png' > "$root/meta/gui/myfem.desktop"
    cp "$WORK/myfem.png" "$root/meta/gui/icon.png"
    cat > "$root/meta/snap.yaml" <<EOF
name: myfem
version: '$VERSION'
summary: $SUMMARY
description: |
  MyFEM calculates beams and frames in the plane and in space, with a graphical editor.
  Results must be checked by a qualified person.
license: GPL-3.0-only
architectures: [amd64]
base: core24
confinement: classic
grade: stable
apps:
  myfem:
    command: myfem/myfem
EOF
    chmod -R u=rwX,go=rX "$root"
    mksquashfs "$root" "$OUTPUT/$NAME.snap" -root-owned -noappend -quiet -no-progress \
        -comp xz -no-xattrs -no-fragments
}

build_flatpak() {
    local root="$WORK/flatpak" share
    # Like "flatpak build-init", which needs an installed SDK although nothing is compiled.
    mkdir -p "$root"/{files,var}
    cat > "$root/metadata" <<EOF
[Application]
name=$ID
runtime=org.freedesktop.Platform/x86_64/25.08
sdk=org.freedesktop.Sdk/x86_64/25.08
EOF
    share="$root/files/share"
    mkdir -p "$root/files/bin" "$root/files/lib" "$share"/{applications,mime/packages} \
        "$share"/icons/hicolor/{256x256,scalable}/apps
    cp -a "$BUNDLE" "$root/files/lib/myfem"
    ln -s ../lib/myfem/myfem "$root/files/bin/myfem"
    desktop_entry myfem "$ID" > "$share/applications/$ID.desktop"
    sed "s|application/x-myfem-mfs\">|&\n    <icon name=\"$ID\"/>|" \
        "$SOURCE/packaging/myfem-mime.xml" > "$share/mime/packages/$ID.xml"
    cp "$WORK/myfem.png" "$share/icons/hicolor/256x256/apps/$ID.png"
    cp "$ICON" "$share/icons/hicolor/scalable/apps/$ID.svg"
    flatpak build-finish "$root" --command=myfem --share=ipc --share=network \
        --socket=wayland --socket=fallback-x11 --device=dri --filesystem=host > /dev/null
    flatpak build-export --disable-sandbox "$WORK/repo" "$root" > /dev/null
    flatpak build-bundle "$WORK/repo" "$OUTPUT/$NAME.flatpak" "$ID" \
        --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo
}

desktop_entry myfem myfem > "$WORK/myfem.desktop"
desktop-file-validate "$WORK/myfem.desktop"
mkdir -p "$OUTPUT"
jobs=()
for package in ${PACKAGES:-deb rpm appimage snap flatpak}; do
    # A process of its own, so that "set -e" also works inside the function.
    (set -e; "build_$package") &
    jobs+=("$!")
done
for job in "${jobs[@]}"; do
    wait "$job"
done
rm -rf "$WORK"
