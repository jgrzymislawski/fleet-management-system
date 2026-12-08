from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase
from openpyxl import Workbook

from config.spreadsheet_security import (
    MAX_XLSX_UNCOMPRESSED_BYTES,
    validate_xlsx_archive,
)


class XLSXArchiveTests(SimpleTestCase):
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
