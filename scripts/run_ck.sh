#!/usr/bin/env bash
# Her sürüm için CK aracını çalıştırır; sınıf düzeyi çıktıyı data/metrics/ck/<sürüm>/class.csv olarak yazar.
set -euo pipefail
cd "$(dirname "$0")/.."
JAVA="${JAVA:-${JAVA_HOME:+$JAVA_HOME/bin/java}}"
JAVA="${JAVA:-java}"
if ! "$JAVA" -version >/dev/null 2>&1; then
  echo "Java 17 veya üzeri bulunamadı. Yolu JAVA değişkeniyle verin: JAVA=/yol/bin/java $0" >&2
  exit 1
fi
JAR=tools/ck-0.7.0-jar-with-dependencies.jar
tail -n +2 data/versions.csv | cut -d, -f1 | while read -r v; do
  work="data/raw/$v/ck_src"
  rm -rf "${work:?}"
  mkdir -p "$work"
  excludes=$(grep -v '^#' scripts/ck_exclude.txt | awk -v v="$v" '$1 == v {print "--exclude=/" $2}')
  # shellcheck disable=SC2086
  rsync -a $excludes "data/raw/$v/src/" "$work/"
  out="data/metrics/ck/$v"
  mkdir -p "$out"
  if ! "$JAVA" -jar "$JAR" "$work" false 0 false "$out/" > "data/raw/$v/ck.log" 2>&1; then
    echo "$v: CK hata verdi, ayrıntı: data/raw/$v/ck.log" >&2
    exit 1
  fi
  rm -f "$out/method.csv"
  # Yerel klasör yolunu çıktıdan çıkar; yalnızca sürüm içindeki göreli yol kalsın.
  "${PYTHON:-python3}" -I scripts/strip_paths.py "$out/class.csv"
  rows=$(($(wc -l < "$out/class.csv") - 1))
  echo "$v: CK $rows sınıf"
done
