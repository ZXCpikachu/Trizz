"""Verify the bundled matrix data against locally downloaded references."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import openpyxl
import pdfplumber
from lxml import html

PARAMETERS = list(range(1, 40))
DATA = Path(__file__).resolve().parents[1] / "src/triz_dss/infrastructure/data"


def read_numbers(value: str) -> list[int] | None:
    if re.sub(r"[\d,.\s+\-–]+", "", value):
        return None
    result = sorted(set(map(int, re.findall(r"\d+", value))))
    return result if all(1 <= n <= 40 for n in result) else None


def read_academy(path: Path) -> dict[str, list[int]]:
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(book["German"].iter_rows(min_row=2, max_row=41, max_col=41, values_only=True))
    finally:
        book.close()
    if list(rows[0][2:]) != PARAMETERS or [row[0] for row in rows[1:]] != PARAMETERS:
        raise ValueError("Unexpected TRIZ Akademie axes")
    result = {}
    for i, row in enumerate(rows[1:], 1):
        for j, value in enumerate(row[2:], 1):
            numbers = read_numbers(str(value) if value is not None else "")
            if numbers is None:
                raise ValueError(f"Unrecognized Akademie cell ({i}, {j}): {value!r}")
            result[f"{i},{j}"] = numbers
    return result


def read_kaplan(path: Path) -> dict[str, list[int]]:
    result = {}
    with pdfplumber.open(path) as book:
        for index in range(53, 59):
            page = book.pages[index]
            table = page.find_table()
            values = table.extract()
            headers = list(map(int, values[0][2:]))
            rows = [(int(value[0]), row.cells[0])
                    for row, value in zip(table.rows, values, strict=True)
                    if value[0] and value[0].isdigit()]
            offset = (index - 53) % 3 * 13
            expected_rows = PARAMETERS[:20] if index < 56 else PARAMETERS[20:]
            if headers != PARAMETERS[offset:offset + 13] or [i for i, _ in rows] != expected_rows:
                raise ValueError(f"Unexpected axes on PDF page {index + 1}")
            for i, (_, top, _, bottom) in rows:
                for j, header in zip(headers, table.rows[0].cells[2:], strict=True):
                    left, _, right, _ = header
                    value = page.within_bbox((left, top, right, bottom)).extract_text()
                    numbers = read_numbers(value)
                    if numbers is None:
                        raise ValueError(f"Unrecognized Kaplan cell ({i}, {j}): {value!r}")
                    result[f"{i},{j}"] = numbers
    return result


def read_foundation(path: Path) -> dict[str, list[int] | None]:
    result = {}
    document = html.fromstring(path.read_bytes().decode("cp1251"))
    for table in document.xpath("//table"):
        rows = table.xpath("./tr|./tbody/tr")
        if len(rows) not in (41, 42):
            continue
        columns = [int(c.text_content().strip()) for c in rows[0][1:]]
        for i, row in enumerate(rows[2:41], 1):
            if int(row[0].text_content().split(".", 1)[0]) != i:
                raise ValueError(f"Unexpected Foundation row {i}")
            for j, cell in zip(columns, row[1:], strict=True):
                key = f"{i},{j}"
                if key in result:
                    raise ValueError(f"Duplicate Foundation cell {key}")
                result[key] = read_numbers(cell.text_content())
    if set(result) != {f"{i},{j}" for i in PARAMETERS for j in PARAMETERS}:
        raise ValueError("Incomplete Foundation grid")
    return result


def read_tpu(path: Path, keys: list[str]) -> dict[str, list[int] | None]:
    with pdfplumber.open(path) as book:
        rows = book.pages[0].extract_table()
    headers = list(map(str, PARAMETERS))
    if rows[0][2:41] != headers or [row[0] for row in rows[2:41]] != headers:
        raise ValueError("Unexpected TPU axes")
    result = {}
    for key in keys:
        i, j = map(int, key.split(","))
        result[key] = read_numbers(rows[i + 1][j + 1] or "")
    return result


def verify_review(
    previous: dict[str, list[int]], sources: tuple[dict[str, list[int] | None], ...]
) -> None:
    """Reconstruct the shipped revisions using agreement among at least three publications."""
    empty = []
    revisions = {}
    unresolved = []
    populated = 0
    for i in PARAMETERS:
        for j in PARAMETERS:
            key = f"{i},{j}"
            values = [source[key] for source in sources]
            tallies = Counter(tuple(value) for value in values if value is not None)
            winner, votes = tallies.most_common(1)[0] if tallies else ((), 0)
            verified = list(winner) if votes >= 3 else None
            old = sorted(set(previous[key])) if key in previous else None
            if verified is None:
                unresolved.append(key)
            elif verified:
                populated += 1
                if old is None:
                    raise SystemExit(f"New populated coordinate requires a seed record: {key}")
            else:
                empty.append(key)
            if old is not None and old != verified:
                revisions[key] = {"previous": old, "verified": verified}
                print(f"{key}: {old} -> {verified}; Akademie, Kaplan, Foundation, TPU: {values}")
    expected = json.loads((DATA / "matrix_review.json").read_text(encoding="utf-8"))
    if expected != {"revisions": revisions, "empty": empty}:
        raise SystemExit("The bundled review differs from the verified coordinates")
    print(f"Full grid: {populated} populated, {len(empty)} empty, {len(unresolved)} unresolved")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("academy_xlsx", "kaplan_pdf", "foundation_html", "tpu_pdf"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--full", action="store_true", help="verify all 1,521 coordinates")
    args = parser.parse_args()
    original = json.loads((DATA / "matrix_agreed.json").read_text(encoding="utf-8"))
    supplement = json.loads((DATA / "matrix_corroborated.json").read_text(encoding="utf-8"))
    academy = read_academy(args.academy_xlsx)
    kaplan = read_kaplan(args.kaplan_pdf)
    foundation = read_foundation(args.foundation_html)
    missing = {key: value for key, value in academy.items() if value and key not in original}
    tpu = read_tpu(args.tpu_pdf, list(missing))
    verified = {
        key: value for key, value in missing.items()
        if kaplan[key] == value and (foundation[key] == value or tpu[key] == value)
    }
    for name, reference in (("Foundation", foundation), ("TPU", tpu)):
        print(f"{name} differences in the supplement:",
              [(key, reference[key], value) for key, value in missing.items() if reference[key] != value])
    for key in ("2,21", "7,28"):
        print(f"{key}: Akademie {academy[key]}, Kaplan {kaplan[key]}, Foundation {foundation[key]}")
        if kaplan[key] != foundation[key] or kaplan[key] != sorted(set(original[key])):
            raise SystemExit(f"Previously disputed cell {key} is not corroborated")
    for name, reference in (("Kaplan", kaplan), ("Foundation", foundation)):
        differences = [key for key, value in original.items() if sorted(set(value)) != reference[key]]
        print(f"{name} differences in the original set ({len(differences)}):", " ".join(differences))
    if verified != supplement:
        raise SystemExit("The bundled supplement differs from the verified entries")
    print(f"Verified the bundled supplement: {len(verified)} of {len(missing)} candidate cells")
    if args.full:
        keys = [f"{i},{j}" for i in PARAMETERS for j in PARAMETERS]
        verify_review(original | supplement, (academy, kaplan, foundation, read_tpu(args.tpu_pdf, keys)))


if __name__ == "__main__":
    main()
