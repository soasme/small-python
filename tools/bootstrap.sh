#!/bin/sh
# Fetch the previous release's spyc into DIR (default .obj/bootstrap): the
# spyc that builds this tree's spyc, which never builds itself
# (docs/build.md 9.1). Each release moves VERSION and the checksums to the
# release before it (Workflow, AGENTS.md).
#
#   tools/bootstrap.sh [DIR]
set -eu
VERSION=0.11.1
DIR=${1:-.obj/bootstrap}
DIR=${DIR%/}
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) platform=linux-x86_64 archive=tar.gz
        sum=1b5b8cb215a0a8b90c61efb5b222f76797b829376e5ade34b52599001489d646 ;;
    Linux-aarch64 | Linux-arm64) platform=linux-arm64 archive=tar.gz
        sum=ebb4ee924835d866da38394b5dff45ecdeeeeab841354a8f7f8d23753a3b5bf8 ;;
    Darwin-arm64) platform=macos-arm64 archive=tar.gz
        sum=291c7e7f48a1c082332b4507a4a9bb080f243219187793826cf9da1ceba571b6 ;;
    Darwin-x86_64) platform=macos-x86_64 archive=tar.gz
        sum=2ffba296cd50c8e8720e09b1a197acd89291f3feefb76ae08b2bca88f2c30197 ;;
    MINGW*-x86_64 | MSYS*-x86_64 | CYGWIN*-x86_64) platform=windows-x86_64 archive=zip
        sum=57af62fcd6deada2b07ff5a486b4e761aed3499949a6f527ac9665cbdfe69bbb ;;
    *) echo "bootstrap: spyc $VERSION has no release for $(uname -sm); build spyc with SPYC_BOOTSTRAP=path/to/spyc" >&2
       exit 1 ;;
esac
if [ "$(cat "$DIR/VERSION" 2>/dev/null)" = "$VERSION" ]; then exit 0; fi
name=small-python-$VERSION-$platform
mkdir -p "$DIR"
curl -sSfL --retry 5 --retry-all-errors -o "$DIR/$name.$archive" "https://github.com/soasme/small-python/releases/download/v$VERSION/$name.$archive"
if command -v sha256sum >/dev/null; then actual=$(sha256sum "$DIR/$name.$archive"); else actual=$(shasum -a 256 "$DIR/$name.$archive"); fi
if [ "${actual%% *}" != "$sum" ]; then
    echo "bootstrap: $name.$archive does not match its checksum" >&2
    rm -f "$DIR/$name.$archive"
    exit 1
fi
case $archive in
    zip) if command -v unzip >/dev/null; then unzip -q "$DIR/$name.$archive" -d "$DIR"
         else powershell -NoProfile -Command "Expand-Archive -Force -Path '$DIR/$name.$archive' -DestinationPath '$DIR'"; fi ;;
    *) tar -xf "$DIR/$name.$archive" -C "$DIR" ;;
esac
for file in "$DIR/$name"/spyc*; do cp "$file" "$DIR/"; done
rm -rf "$DIR/$name" "$DIR/$name.$archive"
echo "$VERSION" > "$DIR/VERSION"
