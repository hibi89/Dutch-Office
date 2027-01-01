"""Read selected counts from the public official 2025p business demography release.
Never execute embedded objects or extract the archive into the working tree.
"""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import urllib.request
from xml.etree import ElementTree
from zipfile import ZipFile

SOURCE = "https://www.korea.kr/common/download.do?fileId=198575450&tblKey=GMN"
SHA256 = "c873a9fef11c1a343ed63a3bba38c1d352db43b910da199eb5aa468f19dc54fa"
FIELDS = ("scope", "group", "active_2024", "active_2025p", "birth_2024",
          "birth_2025p", "death_2023", "death_2024p")


def counts(row):
    return [int(v.replace(",", "")) if v else None for v in row]


def extract(raw):
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("Release changed. Check source, date, units and schema before updating.")
    with ZipFile(io.BytesIO(raw)) as doc:
        xml = ElementTree.fromstring(doc.read("Contents/section1.xml"))
    tables = xml.findall(".//{*}tbl")

    def table(i):
        return [["".join(t.text or "" for t in c.findall(".//{*}t")).strip()
                 for c in row.findall("{*}tc")] for row in tables[i].findall("{*}tr")]

    region = table(99)
    if region[1] != ["지역", "", "활동", "신생", "소멸"] or region[2][1:] != [
            "2024", "2025p", "2024", "2025p", "2023", "2024p"]:
        raise ValueError("unexpected columns")
    where, = [i for i, row in enumerate(region) if row[0] == "부산"]
    data = region[where:where+3]
    if [x[0] for x in data] != ["부산", "개인", "법인"]:
        raise ValueError("unexpected organization types")
    results = [["부산", key, *counts(row[-6:])]
               for key, row in zip(("전체", "개인", "법인"), data)]
    if any(all_n != solo + corp for all_n, solo, corp in zip(*(r[2:] for r in results))):
        raise ValueError("organization subtotals differ")
    region_check, = [row for row in table(98) if row[0] == "부산"]
    if counts(region_check[1:]) != results[0][2:]:
        raise ValueError("regional statistics differ")
    national = table(70)
    if national[2] != ["2025p", "", "2025p", "", "2024p", ""]:
        raise ValueError("unexpected industry periods")
    for name in ("J 정보통신업", "M 전문·과학·기술"):
        row, = [row for row in national if row[0] == name]
        results.append(["전국", name, None, int(row[1].replace(",", "")), None,
                        int(row[3].replace(",", "")), None, int(row[5].replace(",", ""))])
    return results


def render(rows):
    f = io.StringIO()
    csv.writer(f, lineterminator="\n").writerows([FIELDS, *rows])
    return f.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", type=Path, help="local HWPX, otherwise fetch official release")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.file:
        raw = args.file.read_bytes()
    else:
        with urllib.request.urlopen(SOURCE, timeout=30) as response:
            raw = response.read(8_000_000)
    args.out.write_bytes(render(extract(raw)).encode("utf8"))
