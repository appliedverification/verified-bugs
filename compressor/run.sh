#!/usr/bin/env bash
# Prove one version of Rattle's zlib example, and measure it if the proof passes.
# Needs x86-64 Linux with AVX2, 16 GB of memory, about 10 GB of disk, and Bazel.
# The compiler is an unofficial build, so use a machine that you can throw away.
#
# usage: run.sh original|store-only|cut-short NEW_DIRECTORY
set -euo pipefail
version=${1:?}
work=${2:?}
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
ref=3237c1496bb7566637d2bacf51c67d8c984d4e56
grep -qw avx2 /proc/cpuinfo
mkdir "$work"
cd "$work"

curl -fsSL --retry 3 "https://codeload.github.com/anthropics/rattle/tar.gz/$ref" -o source.tar.gz
echo '4e5d430bc3da0ac290af65d97899923e08cb2941e95258d198666c8b752446f0  source.tar.gz' | sha256sum -c -
tar xzf source.tar.gz --strip-components=1
curl -fsSL --retry 3 https://github.com/aarondcarr/rattle-automata/releases/download/build-3237c1496/rattle-3237c1496-x86_64-linux.tar.gz -o compiler.tar.gz
echo 'b789cff3596df023e9e2111917d9581af5771f19610c300db3619bec0fd88441  compiler.tar.gz' | sha256sum -c -
mkdir -p rattle/build
tar xzf compiler.tar.gz -C rattle/build rattle notices
echo 'f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  rattle/build/rattle' | sha256sum -c -
rm source.tar.gz compiler.tar.gz

cd rattle
[[ $version == original ]] || patch -p1 --fuzz=0 < "$here/$version.patch"
sed -n '/^pub fn deflate/,$p' examples/zlib/deflate/src/lib.rt

# The library first, so that a failure after this is about zlib.
bazel build --jobs=2 //library/std
if bazel build --jobs=2 //examples/zlib/{compress,decompress,round_trip} 2>&1 | tee build.log; then
    echo "RESULT $version: PROVED"
    python3 "$here/measure.py" bazel-bin/examples/zlib/{compress/compress,decompress/decompress}
else
    echo "RESULT $version: REFUSED"
    [[ $version == cut-short ]]
fi
