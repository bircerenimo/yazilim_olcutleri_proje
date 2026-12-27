#!/usr/bin/env bash
# CK metrik aracını (0.7.0, bağımlılıklarıyla birlikte) Maven Central'dan indirir ve SHA-1 özetini doğrular.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p tools
BASE=https://repo1.maven.org/maven2/com/github/mauricioaniche/ck/0.7.0
JAR=ck-0.7.0-jar-with-dependencies.jar
SHA1=4c6e012e0fe3525c98f4cd4794336ed93faa1378
if [ ! -f "tools/$JAR" ]; then
  curl -sSfL "$BASE/$JAR" -o "tools/$JAR"
fi
actual=$(shasum -a 1 "tools/$JAR" | cut -c1-40)
if [ "$SHA1" != "$actual" ]; then
  echo "SHA-1 uyuşmuyor: $actual != $SHA1. tools/$JAR dosyasını silip yeniden deneyin." >&2
  exit 1
fi
echo "CK hazır: tools/$JAR (SHA-1 $actual)"
