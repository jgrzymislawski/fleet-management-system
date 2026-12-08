"""Ochrona plikow XLSX przed wstrzykiwaniem formul w danych tekstowych.

Wszystkie eksporty Flotish sa arkuszami danych, a nie arkuszami
z obliczeniami. Nie zapisujemy w nich aktywnych formul.
"""

from zipfile import ZipFile

DANGEROUS_FORMULA_PREFIXES = ("=", "+", "-", "@")
MAX_XLSX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024
MAX_XLSX_MEMBERS = 256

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
