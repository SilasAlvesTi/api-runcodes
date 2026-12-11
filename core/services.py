import hashlib
import io
import logging
import mimetypes
import time
import unicodedata
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings


COMPILABLE_EXERCISE_TYPES = {0, 2}
logger = logging.getLogger(__name__)


def ascii_metadata(value):
    """S3 user metadata accepts only ASCII; keep display data unchanged in the database."""
    return unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")


class StorageService:
    def __init__(self, *, ensure_buckets=False):
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.RUNCODES_S3_ENDPOINT,
            region_name=settings.RUNCODES_S3_REGION,
            aws_access_key_id=settings.RUNCODES_S3_CREDENTIALS_KEY,
            aws_secret_access_key=settings.RUNCODES_S3_CREDENTIALS_SECRET,
            config=Config(s3={"addressing_style": "path"}),
        )
        self.bucket_prefix = settings.RUNCODES_S3_BUCKET_PREFIX
        if ensure_buckets:
            self.ensure_buckets()

    @property
    def commits_bucket(self):
        return "{}-commits".format(self.bucket_prefix)

    @property
    def outputfiles_bucket(self):
        return "{}-outputfiles".format(self.bucket_prefix)

    @property
    def files_bucket(self):
        return "{}-files".format(self.bucket_prefix)

    @property
    def cases_bucket(self):
        return "{}-cases".format(self.bucket_prefix)

    @property
    def downloads_bucket(self):
        return "{}-downloads".format(self.bucket_prefix)

    def ensure_buckets(self):
        for bucket in [
            self.commits_bucket,
            self.outputfiles_bucket,
            self.files_bucket,
            self.cases_bucket,
            self.downloads_bucket,
        ]:
            self.ensure_bucket(bucket)

    def ensure_bucket(self, bucket):
        try:
            self.client.head_bucket(Bucket=bucket)
        except ClientError:
            self.client.create_bucket(Bucket=bucket)

    def save_case_io(self, exercise_case_id, input_content, output_content, input_md5, output_md5):
        self.ensure_bucket(self.cases_bucket)
        self.client.put_object(
            Bucket=self.cases_bucket,
            Key="{}/in".format(exercise_case_id),
            Body=input_content or "",
            Metadata={"md5": input_md5},
        )
        self.client.put_object(
            Bucket=self.cases_bucket,
            Key="{}/out".format(exercise_case_id),
            Body=output_content or "",
            Metadata={"md5": output_md5},
        )

    def save_commit_file(self, exercise, commit, uploaded_file):
        self.ensure_bucket(self.commits_bucket)
        extension = Path(uploaded_file.name).suffix.lower().lstrip(".")
        hash_time = hashlib.sha1(
            "{}:{}:{}".format(time.time_ns(), commit.id, uploaded_file.name).encode("utf-8")
        ).hexdigest()
        object_name = "{}-{}.{}".format(commit.id, hash_time, extension)
        key = "{}/{}".format(exercise.id, object_name)

        metadata = {
            "Offering": str(exercise.offering_id),
            "ExerciseTitle": ascii_metadata(exercise.title),
            "CommitId": str(commit.id),
            "CommitDateTime": str(commit.commit_time),
            "User": commit.user_email,
        }
        self.client.put_object(Bucket=self.commits_bucket, Key=key, Body=uploaded_file, Metadata=metadata)
        return key, hash_time, extension

    def open_commit_file(self, key):
        return self.client.get_object(Bucket=self.commits_bucket, Key=key)

    def get_commit_outputs(self, commit_id, case_ids):
        """Read permitted case outputs from the compiler's single ZIP object.

        The compiler stores stdout in ``{commit_id}.zip`` in the outputfiles
        bucket, while the legacy PostgreSQL result rows only contain status
        and metrics. Missing or unreadable output is deliberately treated as
        unavailable so a storage outage does not hide an otherwise valid
        submission result.
        """
        requested_ids = {int(case_id) for case_id in case_ids}
        if not requested_ids:
            return {}

        max_zip_bytes = int(getattr(settings, "RUNCODES_OUTPUT_ZIP_MAX_BYTES", 50 * 1024 * 1024))
        max_output_bytes = int(getattr(settings, "RUNCODES_OUTPUT_MAX_BYTES", 2 * 1024 * 1024))
        key = "{}.zip".format(int(commit_id))
        try:
            stored = self.client.get_object(Bucket=self.outputfiles_bucket, Key=key)
            content_length = stored.get("ContentLength")
            if content_length is not None and content_length > max_zip_bytes:
                logger.warning("Ignoring oversized output archive for commit %s", commit_id)
                return {}
            archive_bytes = stored["Body"].read(max_zip_bytes + 1)
            if len(archive_bytes) > max_zip_bytes:
                logger.warning("Ignoring oversized output archive for commit %s", commit_id)
                return {}
        except (BotoCoreError, ClientError, OSError, ValueError):
            logger.warning("Could not read output archive for commit %s", commit_id, exc_info=True)
            return {}

        outputs = {}
        try:
            with ZipFile(io.BytesIO(archive_bytes)) as archive:
                entries = {
                    "{}.output".format(case_id): case_id
                    for case_id in requested_ids
                }
                for info in archive.infolist():
                    case_id = entries.get(info.filename)
                    if case_id is None or info.is_dir():
                        continue
                    if info.file_size > max_output_bytes:
                        logger.warning(
                            "Ignoring oversized output for commit %s case %s",
                            commit_id,
                            case_id,
                        )
                        continue
                    try:
                        content = archive.read(info)
                    except (OSError, ValueError, BadZipFile):
                        logger.warning(
                            "Could not read output for commit %s case %s",
                            commit_id,
                            case_id,
                            exc_info=True,
                        )
                        continue
                    if len(content) > max_output_bytes:
                        continue
                    outputs[case_id] = content.decode("utf-8", errors="replace")
        except (BadZipFile, OSError, ValueError):
            logger.warning("Invalid output archive for commit %s", commit_id, exc_info=True)
        return outputs

    @staticmethod
    def activity_attachment_key(exercise_id, kind, filename):
        folder = "exercisefiles" if kind == "statement" else "compilationfiles"
        return "{}/{}/{}".format(folder, exercise_id, filename)

    def save_activity_attachment(self, exercise_id, kind, filename, uploaded_file):
        self.ensure_bucket(self.files_bucket)
        key = self.activity_attachment_key(exercise_id, kind, filename)
        self.client.put_object(
            Bucket=self.files_bucket,
            Key=key,
            Body=uploaded_file,
            ContentType=mimetypes.guess_type(filename)[0] or "application/octet-stream",
        )
        return key

    def open_activity_attachment(self, exercise_id, kind, filename):
        key = self.activity_attachment_key(exercise_id, kind, filename)
        return self.client.get_object(Bucket=self.files_bucket, Key=key)


def normalize_allowed_extension(extension):
    return extension.lower().replace("*.", "").replace(".", "")


def is_compilable_exercise(exercise):
    return exercise.type in COMPILABLE_EXERCISE_TYPES
