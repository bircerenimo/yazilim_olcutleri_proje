#!/usr/bin/env bash
# LangChain4j sürümlerini resmî GitHub deposundaki etiketlerden indirir ve
# yalnızca incelenen iki çekirdek modülün üretim kodunu (src/main/java) açar.
set -euo pipefail
cd "$(dirname "$0")/.."
RAW=data/raw
MODULES=("langchain4j-core" "langchain4j")
mkdir -p "$RAW"
touch data/raw/checksums.txt  # Mevcut indirme kayıtlarını koru.
tail -n +2 data/versions.csv | cut -d, -f1 | while read -r v; do
  dest="$RAW/$v"
  if [ -d "$dest/src" ]; then echo "$v: zaten var"; continue; fi
  rm -rf "${dest:?}/tmp"  # yarım kalmış indirme varsa baştan başla
  mkdir -p "$dest/tmp"
  url="https://github.com/langchain4j/langchain4j/archive/refs/tags/$v.tar.gz"
  curl -sSfL "$url" -o "$dest/tmp/src.tar.gz"
  shasum -a 256 "$dest/tmp/src.tar.gz" | sed "s|$dest/tmp/src.tar.gz|$v.tar.gz|" >> data/raw/checksums.txt
  for m in "${MODULES[@]}"; do
    tar -xzf "$dest/tmp/src.tar.gz" -C "$dest/tmp" "langchain4j-$v/$m/src/main/java"
    mkdir -p "$dest/tmp/src/$m"
    mv "$dest/tmp/langchain4j-$v/$m/src/main/java" "$dest/tmp/src/$m/java"
  done
  mv "$dest/tmp/src" "$dest/src"
  rm -rf "${dest:?}/tmp"
  n=$(find "$dest/src" -name '*.java' | wc -l | tr -d ' ')
  echo "$v: $n .java dosyası"
done
