"""Read and populate small synthetic XLSX files using the local backend's openpyxl."""
from base64 import b64decode, b64encode
from io import BytesIO

from openpyxl import load_workbook


def main():
    source = BytesIO(b64decode(payload["workbook"], validate=True))
    action = payload["action"]
    if action not in {"fill", "inspect"}:
        raise ValueError("Unsupported workbook operation")
    workbook = load_workbook(source, data_only=False, keep_links=False)
    try:
        worksheet = workbook.active
        headers = [cell.value for cell in worksheet[1]]
        if action == "fill":
            # Remove the example data from the actual downloaded template.
            if worksheet.max_row > 1:
                worksheet.delete_rows(2, worksheet.max_row - 1)
            for index, row in enumerate(payload["rows"], start=2):
                if not set(row).issubset(headers):
                    raise ValueError("The downloaded template is missing expected headers")
                for col, header in enumerate(headers, start=1):
                    value = row.get(header)
                    cell = worksheet.cell(row=index, column=col, value=value)
                    # Preserve formula-looking synthetic inputs as literal text.
                    if isinstance(value, str):
                        cell.data_type = "s"
            output = BytesIO()
            workbook.save(output)
            result = {"workbook": b64encode(output.getvalue()).decode("ascii")}
        else:
            rows = []
            formula_count = 0
            for row in worksheet.iter_rows(min_row=2):
                formula_count += sum(cell.data_type == "f" for cell in row)
                rows.append(dict(zip(headers, (cell.value for cell in row))))
            result = {
                "sheet": worksheet.title,
                "headers": headers,
                "rows": rows,
                "formulaCount": formula_count,
            }
        print("E2E_WORKBOOK:" + json.dumps(result, default=str))
    finally:
        workbook.close()


main()
