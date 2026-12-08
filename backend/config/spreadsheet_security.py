"""Ochrona plikow XLSX przed wstrzykiwaniem formul w danych tekstowych.

Wszystkie eksporty Flotish sa arkuszami danych, a nie arkuszami
z obliczeniami. Nie zapisujemy w nich aktywnych formul.
"""

from contextlib import closing
from zipfile import ZipFile

DANGEROUS_FORMULA_PREFIXES = ("=", "+", "-", "@")
MAX_XLSX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_XLSX_MEMBERS = 256
MAX_XLSX_ROWS = 5001  # naglowek + 5000 rekordow
MAX_XLSX_COLUMNS = 64

# Biale znaki i niewidoczne prefiksy przed formulami.
LEADING_IGNORABLE = " \t\r\n\v\f\ufeff\u200b\u200c\u200d"


def validate_xlsx_archive(uploaded_file):
    with ZipFile(uploaded_file) as archive:
        members = archive.infolist()
        if (
            len(members) > MAX_XLSX_MEMBERS
            or sum(member.file_size for member in members) > MAX_XLSX_UNCOMPRESSED_BYTES
        ):
            raise ValueError("Archiwum XLSX przekracza dozwolony rozmiar.")
    uploaded_file.seek(0)



def read_bounded_worksheet(worksheet):
    """Sprawdz rzeczywiste wiersze przed jakimkolwiek zapisem do bazy."""
    if worksheet.max_row is not None and worksheet.max_row > MAX_XLSX_ROWS:
        raise ValueError("Arkusz moze zawierac maksymalnie 5000 rekordow.")
    if worksheet.max_column is not None and worksheet.max_column > MAX_XLSX_COLUMNS:
        raise ValueError("Arkusz moze zawierac maksymalnie 64 kolumny.")

    # W trybie read_only deklarowane wymiary moga byc bledne lub nieobecne.
    worksheet.reset_dimensions()
    result = []
    with closing(worksheet.iter_rows(values_only=True)) as rows:
        for row in rows:
            if len(result) >= MAX_XLSX_ROWS:
                raise ValueError("Arkusz moze zawierac maksymalnie 5000 rekordow.")
            if len(row) > MAX_XLSX_COLUMNS:
                raise ValueError("Arkusz moze zawierac maksymalnie 64 kolumny.")
            result.append(tuple(row))
    if not result:
        raise ValueError("Arkusz jest pusty.")
    return result


def sanitize_spreadsheet_value(value):
    """Zachowaj oryginalne typy danych; niebezpieczny tekst oznacz apostrofem."""
    if not isinstance(value, str):
        return value

    if value.lstrip(LEADING_IGNORABLE).startswith(
        DANGEROUS_FORMULA_PREFIXES
    ):
        return "'" + value

    return value


def sanitize_workbook(workbook):
    """Neutralizuj wszystkie komorki tekstowe przed zapisaniem XLSX."""
    for worksheet in workbook.worksheets:
        for row in worksheet.iter_rows():
            for cell in row:
                if isinstance(cell.value, str):
                    safe_value = sanitize_spreadsheet_value(cell.value)
                    if safe_value != cell.value:
                        cell.value = safe_value

    return workbook
