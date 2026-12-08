from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from unittest import TestCase
from openpyxl import Workbook, load_workbook

from config.spreadsheet_security import (
    MAX_XLSX_UNCOMPRESSED_BYTES,
    MAX_XLSX_ROWS,
    MAX_XLSX_COLUMNS,
    read_bounded_worksheet,
    validate_xlsx_archive,
)


class XLSXArchiveTests(TestCase):
    def test_valid_workbook_is_rewound(self):
        upload = BytesIO()
        workbook = Workbook()
        workbook.save(upload)

        validate_xlsx_archive(upload)

        self.assertEqual(upload.tell(), 0)

    @patch("config.spreadsheet_security.ZipFile")
    def test_oversized_archive_is_rejected_before_opening_members(self, zip_file):
        archive = zip_file.return_value.__enter__.return_value
        archive.infolist.return_value = [
            SimpleNamespace(file_size=MAX_XLSX_UNCOMPRESSED_BYTES),
            SimpleNamespace(file_size=1),
        ]

        with self.assertRaises(ValueError):
            validate_xlsx_archive(BytesIO())

        archive.open.assert_not_called()


class XLSXWorksheetTests(TestCase):
    def read_rows(self, workbook):
        upload = BytesIO()
        workbook.save(upload)
        validate_xlsx_archive(upload)
        loaded = load_workbook(upload, read_only=True, data_only=True, keep_links=False)
        try:
            return read_bounded_worksheet(loaded.active)
        finally:
            loaded.close()

    def test_write_only_workbook_without_dimensions(self):
        workbook = Workbook(write_only=True)
        sheet = workbook.create_sheet()
        sheet.append(["Marka", "Model"])
        sheet.append(["Ford", "Focus"])
        self.assertEqual(self.read_rows(workbook), [("Marka", "Model"), ("Ford", "Focus")])

    def test_excess_rows_without_dimensions(self):
        workbook = Workbook(write_only=True)
        sheet = workbook.create_sheet()
        for index in range(MAX_XLSX_ROWS + 1):
            sheet.append([index])
        with self.assertRaises(ValueError):
            self.read_rows(workbook)

    def test_excess_columns_without_dimensions(self):
        workbook = Workbook(write_only=True)
        sheet = workbook.create_sheet()
        sheet.append(list(range(MAX_XLSX_COLUMNS + 1)))
        with self.assertRaises(ValueError):
            self.read_rows(workbook)

    def test_exact_row_limit_without_dimensions(self):
        workbook = Workbook(write_only=True)
        sheet = workbook.create_sheet()
        for index in range(MAX_XLSX_ROWS):
            sheet.append([index])
        self.assertEqual(len(self.read_rows(workbook)), MAX_XLSX_ROWS)

    def test_sparse_rows_are_rejected(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.cell(row=MAX_XLSX_ROWS + 1, column=1, value="extra")
        with self.assertRaises(ValueError):
            self.read_rows(workbook)
