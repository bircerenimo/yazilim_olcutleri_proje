"""CK çıktısındaki 'file' sütunundan yerel klasör yolunu siler; sürüm içindeki göreli yol kalır."""
import csv
import sys

path = sys.argv[1]
with open(path, newline="", encoding="utf-8") as f:
    rows = list(csv.reader(f))
for row in rows[1:]:
    if "/ck_src/" in row[0]:
        row[0] = row[0].split("/ck_src/", 1)[1]
with open(path, "w", newline="", encoding="utf-8") as f:
    csv.writer(f, lineterminator="\n").writerows(rows)
