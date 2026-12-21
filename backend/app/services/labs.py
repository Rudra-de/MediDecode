import re

DISCLAIMER = "This information is for educational purposes only and is not a medical diagnosis. Please consult a qualified healthcare professional for medical interpretation."

NUMBER = r"-?\d+(?:\.\d+)?"
VALUE_RE = re.compile(rf"(?<![A-Za-z0-9])(?:[<>\u2264\u2265]\s*)?(?P<value>{NUMBER})(?![A-Za-z0-9])")
RANGE_RE = re.compile(
    rf"(?<![\w.])(?:[<>\u2264\u2265]\s*{NUMBER}|{NUMBER}\s*(?:-|\u2013|\u2014|\bto\b)\s*{NUMBER})(?![\w.])",
    re.IGNORECASE,
)
HEADER_RE = re.compile(
    r"^(?:test(?:\s+name)?|result(?:s)?|value|unit(?:s)?|reference(?:\s+range)?|range|patient(?:\s+name|\s+id)?|report\s+date|collected|specimen)$",
    re.IGNORECASE,
)
TABLE_HEADER_RE = re.compile(r"\btest\b.*\bresult\b.*\b(?:reference|range)\b", re.IGNORECASE)


def status_for(value, reference):
    if value is None or not reference:
        return "not_available"
    normalized = reference.replace(",", "")
    normalized = re.sub(r"(?<=\d)-(?=\d)", " – ", normalized)
    nums = re.findall(NUMBER, normalized)
    if len(nums) >= 2:
        low, high = map(float, nums[:2])
        return "low" if value < low else "high" if value > high else "normal"
    if len(nums) == 1:
        boundary = float(nums[0])
        if re.match(r"below\b", normalized, re.I):
            return "high" if value >= boundary else "normal"
        if re.match(r"above\b", normalized, re.I):
            return "low" if value <= boundary else "normal"
        if re.search(r"<|\u2264|less than", normalized, re.I):
            return "high" if value > boundary else "normal"
        if re.search(r">|\u2265|greater than", normalized, re.I):
            return "low" if value < boundary else "normal"
    return "not_available"


def _clean_unit(text):
    text = re.sub(r"(?<!\S)(?:H|L|HIGH|LOW|NORMAL|N)(?!\S)", "", text, flags=re.I)
    text = re.sub(r"[()[\]{}:,;|]", " ", text)
    return " ".join(text.split()).strip(" .")


def _row_from_line(line):
    line = line.replace("\u00a0", " ").strip()
    if not line or HEADER_RE.fullmatch(line.strip(" :|")):
        return None
    for match in VALUE_RE.finditer(line):
        name = line[:match.start()].strip(" \t:|-")
        if not (2 <= len(name) <= 70) or not re.search(r"[A-Za-z]", name):
            continue
        if HEADER_RE.fullmatch(name):
            continue
        tail = line[match.end():].strip()
        range_match = RANGE_RE.search(tail)
        reference = range_match.group(0).strip() if range_match else ""
        if range_match:
            unit_text = tail[:range_match.start()]
            trailing = tail[range_match.end():]
            unit = _clean_unit(unit_text) or _clean_unit(trailing)
        else:
            unit = _clean_unit(tail)
        if len(unit) > 40:
            continue
        value = float(match.group("value"))
        status = status_for(value, reference)
        if status == "not_available":
            flag_text = f" {tail} "
            if re.search(r"\b(?:H|HIGH)\b", flag_text, re.I):
                status = "high"
            elif re.search(r"\b(?:L|LOW)\b", flag_text, re.I):
                status = "low"
            elif re.search(r"\b(?:N|NORMAL)\b", flag_text, re.I):
                status = "normal"
        return {
            "test_name": name,
            "value": value,
            "unit": unit,
            "reference_range": reference,
            "status": status,
            "explanation": "",
        }
    return None


def _split_cell_rows(text):
    # Some PDFs emit one line per cell, with an optional fifth flag column.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for i in range(len(lines) - 3):
        if not re.fullmatch(r"test(?: name)? (?:example )?result units? (?:(?:illustrative|example) )?reference (?:interval|range)",
                            " ".join(lines[i:i+4]), re.I):
            continue
        flagged = i+4 < len(lines) and lines[i+4].casefold() in {"flag", "status"}
        width = 5 if flagged else 4
        for j in range(i+width, len(lines)-width+1, width):
            name, raw, unit, reference = lines[j:j+4]
            if not re.fullmatch(r"-?\d+(?:,\d{3})*(?:\.\d+)?", raw):
                break
            if not re.search("[a-z]", name, re.I) or len(name)>70 or len(unit)>40:
                break
            value = float(raw.replace(",", ""))
            flag = lines[j+4].casefold() if flagged else ""
            status = flag if flag in {"normal", "high", "low", "borderline"} else status_for(value, reference)
            yield dict(test_name=name, value=value, unit=unit, reference_range=reference,
                       status=status, explanation="")


def parse_pdf_text(text: str):
    """Extract conservative result rows from common text-based lab table layouts.

    A test value is retained when present even if its reference range is absent.
    No reference interval is inferred or supplied by this parser.
    """
    rows = list(_split_cell_rows(text))
    if rows:
        return rows
    seen = set()
    in_lab_table = False
    lines = text.splitlines()
    has_lab_table = any(TABLE_HEADER_RE.search(" ".join(line.split())) for line in lines)
    for raw_line in lines:
        normalized = " ".join(raw_line.split())
        if TABLE_HEADER_RE.search(normalized):
            in_lab_table = True
            continue
        if re.match(r"^\d+\.\s+", normalized) or re.match(r"^sample notes\b", normalized, re.I):
            in_lab_table = False
            continue
        if has_lab_table and not in_lab_table:
            continue
        # PDF table extraction may separate cells with tabs or several spaces;
        # normal spaces are retained for ordinary inline rows.
        candidates = [raw_line]
        if "\t" in raw_line:
            candidates = [" ".join(part.strip() for part in raw_line.split("\t") if part.strip())]
        for line in candidates:
            row = _row_from_line(line)
            if not row:
                continue
            key = (row["test_name"].casefold(), row["value"], row["unit"].casefold())
            if key not in seen:
                rows.append(row)
                seen.add(key)
            break
    return rows
