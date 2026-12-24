import csv
import io

from .normalizer import normalize


OUTPUT_COLUMNS = [
    "clean_address",
    "street_number",
    "street_name",
    "unit",
    "warnings",
]


def make_safe(value: str) -> str:
    """Prevent spreadsheet applications from executing formulas."""

    if value.startswith(("=", "+", "-", "@")):
        return "'" + value

    return value


def clean_csv(data: bytes, column: str) -> str:
    """Normalize addresses in a CSV file and return the cleaned CSV."""

    # Read the uploaded CSV.
    text = data.decode("utf-8-sig")

    reader = csv.DictReader(
        io.StringIO(text, newline="")
    )

    # Check that the selected address column exists.
    if column not in (reader.fieldnames or []):
        raise ValueError(f"Column '{column}' not found")

    # Prepare the output columns.
    output_columns = list(reader.fieldnames)

    for name in OUTPUT_COLUMNS:
        if name not in output_columns:
            output_columns.append(name)

    output = io.StringIO()

    writer = csv.DictWriter(
        output,
        fieldnames=output_columns,
        extrasaction="ignore",
    )

    writer.writeheader()

    # Process each address.
    for index, row in enumerate(reader):

        if index >= 5000:
            raise ValueError("Limit is 5000 rows")

        address = row[column] or ""

        result = normalize(address)

        # Add normalized address information.
        row["clean_address"] = result["formatted_address"]
        row["street_number"] = result["street_number"] or ""
        row["street_name"] = result["street_name"] or ""
        row["unit"] = result["unit"] or ""
        row["warnings"] = "; ".join(result["warnings"])

        # Protect output from spreadsheet formulas.
        safe_row = {}

        for key, value in row.items():
            if isinstance(value, str):
                value = make_safe(value)

            safe_row[key] = value

        writer.writerow(safe_row)

    return output.getvalue()