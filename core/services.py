import hashlib
import mimetypes
import time
import unicodedata
from pathlib import Path

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from django.conf import settings


COMPILABLE_EXERCISE_TYPES = {0, 2}


def ascii_metadata(value):
    """S3 user metadata accepts only ASCII; keep display data unchanged in the database."""
    return unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")


class StorageService:
    def __init__(self):
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.RUNCODES_S3_ENDPOINT,
            region_name=settings.RUNCODES_S3_REGION,
            aws_access_key_id=settings.RUNCODES_S3_CREDENTIALS_KEY,
            aws_secret_access_key=settings.RUNCODES_S3_CREDENTIALS_SECRET,
            config=Config(s3={"addressing_style": "path"}),
        )
        self.bucket_prefix = settings.RUNCODES_S3_BUCKET_PREFIX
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
