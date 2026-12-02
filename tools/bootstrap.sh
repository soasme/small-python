#!/bin/sh
# Fetch the previous release's spyc into DIR (default .obj/bootstrap): the
# spyc that builds this tree's spyc, which never builds itself
# (docs/build.md 9.1). Each release moves VERSION and the checksums to the
# release before it (Workflow, AGENTS.md).
#
#   tools/bootstrap.sh [DIR]
set -eu
VERSION=0.10.0
DIR=${1:-.obj/bootstrap}
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) platform=linux-x86_64 archive=tar.gz
        sum=0a3f16c9ff45b4be85ab6045977f190147b5adc2c2a46df55205580a20409483 ;;
    Linux-aarch64 | Linux-arm64) platform=linux-arm64 archive=tar.gz
        sum=2cd7735cb414e35c739a955353b143fdc30898237516806a7770287982270090 ;;
    Darwin-arm64) platform=macos-arm64 archive=tar.gz
        sum=3a94dc237e7ab41d6c099073f1ed26669f19f45d7e036da940c43b9089d87952 ;;
    Darwin-x86_64) platform=macos-x86_64 archive=tar.gz
        sum=711f19f440b34745ac681dba9c4b71846274b2bfd65f89abfe6cd401e884f52b ;;
    MINGW*-x86_64 | MSYS*-x86_64 | CYGWIN*-x86_64) platform=windows-x86_64 archive=zip
        sum=0b43a42af655d5820436050fdbd96c33202f591de39fa90ea3807d729274592f ;;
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
    zip) unzip -q "$DIR/$name.$archive" -d "$DIR" ;;
    *) tar -xf "$DIR/$name.$archive" -C "$DIR" ;;
esac
for file in "$DIR/$name"/spyc*; do cp "$file" "$DIR/"; done
rm -rf "$DIR/$name" "$DIR/$name.$archive"
echo "$VERSION" > "$DIR/VERSION"
