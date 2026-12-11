from io import BytesIO
from unittest.mock import MagicMock
from zipfile import ZIP_DEFLATED, ZipFile

from django.test import SimpleTestCase, override_settings

from core.services import StorageService


def output_archive(files):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return stream.getvalue()


class CommitOutputStorageTests(SimpleTestCase):
    def service_with_body(self, body, *, content_length=None):
        service = StorageService.__new__(StorageService)
        service.bucket_prefix = "runcodes"
        service.client = MagicMock()
        service.client.get_object.return_value = {
            "Body": BytesIO(body),
            "ContentLength": len(body) if content_length is None else content_length,
        }
        return service

    def test_reads_all_requested_outputs_from_one_zip(self):
        service = self.service_with_body(
            output_archive(
                {
                    "90.output": "Saída com acentuação\n",
                    "91.output": "",
                    "unused.output": "não solicitado",
                }
            )
        )

        outputs = service.get_commit_outputs(1399, [90, 91])

        self.assertEqual(outputs, {90: "Saída com acentuação\n", 91: ""})
        service.client.get_object.assert_called_once_with(
            Bucket="runcodes-outputfiles", Key="1399.zip"
        )

    def test_missing_output_file_is_not_available(self):
        service = self.service_with_body(output_archive({"90.output": "ok"}))

        self.assertEqual(service.get_commit_outputs(1399, [90, 91]), {90: "ok"})

    def test_invalid_archive_is_ignored(self):
        service = self.service_with_body(b"not a zip")

        self.assertEqual(service.get_commit_outputs(1399, [90]), {})

    @override_settings(RUNCODES_OUTPUT_ZIP_MAX_BYTES=4)
    def test_oversized_archive_is_ignored(self):
        service = self.service_with_body(b"12345")

        self.assertEqual(service.get_commit_outputs(1399, [90]), {})
