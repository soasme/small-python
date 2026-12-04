#!/bin/sh
# Fetch the previous release's spyc into DIR (default .obj/bootstrap): the
# spyc that builds this tree's spyc, which never builds itself
# (docs/build.md 9.1). Each release moves VERSION and the checksums to the
# release before it (Workflow, AGENTS.md).
#
#   tools/bootstrap.sh [DIR]
set -eu
VERSION=0.11.0
DIR=${1:-.obj/bootstrap}
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) platform=linux-x86_64 archive=tar.gz
        sum=184d8ec21d1134cbdf2529db79c3af8fb76801745035fc5b5e689ce2ab93852e ;;
    Linux-aarch64 | Linux-arm64) platform=linux-arm64 archive=tar.gz
        sum=d32013381e8fb2f7a3492ce8c15191938a4a7a9a94dedf4e5d4d52d44d23465a ;;
    Darwin-arm64) platform=macos-arm64 archive=tar.gz
        sum=870b061655f46b080f4ced0120dab28f2ca06dc84445b483f3bf12793285cdd6 ;;
    Darwin-x86_64) platform=macos-x86_64 archive=tar.gz
        sum=20e7e13b48aaad36b70b5f1948b93a425730dfef422208827a274f6f3ce2551c ;;
    MINGW*-x86_64 | MSYS*-x86_64 | CYGWIN*-x86_64) platform=windows-x86_64 archive=zip
        sum=4d0c75a7b731463fc638b01d032d3f602993735d42598e5c391076502a2815f5 ;;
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
