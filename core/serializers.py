import hashlib
import re
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import (
    AllowedFile,
    AllowedFilesExercise,
    ApiActivity,
    ApiParticipant,
    ApiSubmission,
    ApiTestCase,
    Commit,
    CommitExerciseCase,
    Course,
    Enrollment,
    Exercise,
    ExerciseCase,
    Offering,
    User,
)
from .services import StorageService, is_compilable_exercise, normalize_allowed_extension


LANGUAGE_ALIASES = {
    "python": ["python 3", "py"],
    "python3": ["python 3", "py"],
    "c": ["c"],
    "cpp": ["c++", "cpp"],
    "c++": ["c++", "cpp"],
    "java": ["java 17", "java"],
    "rust": ["rust", "rs"],
    "go": ["golang", "go"],
}


def short_hash(value, size=12):
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:size]


def legacy_email_for(client, external_id):
    value = "{}:{}".format(client.id, external_id)
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    if not cleaned:
        cleaned = "participant"
    return "{}-{}@api.local".format(cleaned[:80], short_hash(value))


def current_client(context):
    return context["request"].api_client


def user_type_for(role):
    if role == ApiParticipant.ROLE_TEACHER:
        return 2
    return 0


def find_allowed_file(language):
    normalized = language.strip().lower()
    aliases = LANGUAGE_ALIASES.get(normalized, [normalized])
    available = AllowedFile.objects.filter(available=True)
    for alias in aliases:
        match = available.filter(name__iexact=alias).first()
        if match:
            return match
        match = available.filter(extension__iexact=alias).first()
        if match:
            return match
    raise serializers.ValidationError({"language": "Unsupported language."})


def ensure_legacy_user(participant):
    user, _created = User.objects.get_or_create(
        email=participant.legacy_user_email,
        defaults={
            "name": participant.display_name,
            "password": short_hash(participant.external_id, 40),
            "type": user_type_for(participant.role),
            "creation": timezone.now(),
            "confirmed": True,
            "university_id": 1,
            "identifier": participant.external_id[:50],
            "source": 0,
        },
    )
    return user


def ensure_enrollment(activity, participant, role):
    ensure_legacy_user(participant)
    enrollment, created = Enrollment.objects.get_or_create(
        offering_id=activity.legacy_offering_id,
        user_email=participant.legacy_user_email,
        defaults={"role": role, "banned": False},
    )
    if not created and enrollment.banned:
        enrollment.banned = False
        enrollment.save(update_fields=["banned"])
    return enrollment


class ParticipantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApiParticipant
        fields = ["external_id", "display_name", "role", "created_at"]


class ParticipantCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    display_name = serializers.CharField(max_length=255)
    role = serializers.ChoiceField(choices=[ApiParticipant.ROLE_STUDENT, ApiParticipant.ROLE_TEACHER])

    def create(self, validated_data):
        client = current_client(self.context)
        with transaction.atomic():
            participant, _created = ApiParticipant.objects.get_or_create(
                client=client,
                external_id=validated_data["external_id"],
                defaults={
                    "display_name": validated_data["display_name"],
                    "role": validated_data["role"],
                    "legacy_user_email": legacy_email_for(client, validated_data["external_id"]),
                },
            )
            ensure_legacy_user(participant)
        return participant


class LanguageSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()

    class Meta:
        model = AllowedFile
        fields = ["id", "name", "extension", "compilable"]

    def get_id(self, allowed_file):
        return normalize_allowed_extension(allowed_file.extension)


class ActivitySerializer(serializers.ModelSerializer):
    creator_id = serializers.CharField(source="creator.external_id", allow_null=True)

    class Meta:
        model = ApiActivity
        fields = [
            "external_id",
            "title",
            "description",
            "language",
            "starts_at",
            "ends_at",
            "creator_id",
            "created_at",
        ]


class ActivityCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    language = serializers.CharField(max_length=50)
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    creator_id = serializers.CharField(max_length=255)

    def validate(self, attrs):
        client = current_client(self.context)
        if attrs["ends_at"] <= attrs["starts_at"]:
            raise serializers.ValidationError({"ends_at": "ends_at must be after starts_at."})
        try:
            attrs["creator"] = ApiParticipant.objects.get(client=client, external_id=attrs["creator_id"])
        except ApiParticipant.DoesNotExist:
            raise serializers.ValidationError({"creator_id": "Participant not found."})
        attrs["allowed_file"] = find_allowed_file(attrs["language"])
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        existing = ApiActivity.objects.filter(client=client, external_id=validated_data["external_id"]).first()
        if existing:
            return existing

        creator = validated_data.pop("creator")
        allowed_file = validated_data.pop("allowed_file")
        validated_data.pop("creator_id")
        external_id = validated_data["external_id"]
        external_seed = "{}:{}".format(client.id, external_id)

        with transaction.atomic():
            course = Course.objects.create(
                code=("API" + short_hash(external_seed, 13)).upper()[:16],
                title=validated_data["title"],
                university_id=1,
            )
            offering = Offering.objects.create(
                course_id=course.id,
                year=validated_data["starts_at"].year,
                term=1,
                classroom=("API-" + short_hash(external_seed, 12))[:45],
                end_date=validated_data["ends_at"].date(),
                visible_to_enroll=False,
                enrollment_code=short_hash(external_seed, 10).upper(),
                max_students=0,
                max_exercises=0,
            )
            exercise = Exercise.objects.create(
                offering_id=offering.id,
                title=validated_data["title"],
                description=validated_data["description"],
                deadline=validated_data["ends_at"],
                user_email=creator.legacy_user_email,
                type=0,
                open_date=validated_data["starts_at"],
                show_before_opening=False,
                cases_change=timezone.now(),
                removed=False,
                ghost=False,
                real_id=None,
                public=False,
                markdown=True,
            )
            AllowedFilesExercise.objects.create(exercise_id=exercise.id, allowed_file_id=allowed_file.id)
            activity = ApiActivity.objects.create(
                client=client,
                creator=creator,
                legacy_course_id=course.id,
                legacy_offering_id=offering.id,
                legacy_exercise_id=exercise.id,
                **validated_data,
            )
            ensure_enrollment(activity, creator, Enrollment.ROLE_PROFESSOR)
        return activity


class TestCaseSerializer(serializers.ModelSerializer):
    activity_id = serializers.CharField(source="activity.external_id")

    class Meta:
        model = ApiTestCase
        fields = ["external_id", "activity_id", "created_at"]


class TestCaseCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    input = serializers.CharField(required=False, allow_blank=True, default="")
    expected_output = serializers.CharField(required=False, allow_blank=True, default="")
    timeout_seconds = serializers.IntegerField(default=5)
    show_input = serializers.BooleanField(default=False)
    show_expected_output = serializers.BooleanField(default=False)
    show_user_output = serializers.BooleanField(default=False)

    def validate(self, attrs):
        return attrs

    def create(self, validated_data):
        activity = self.context["activity"]
        existing = ApiTestCase.objects.filter(activity=activity, external_id=validated_data["external_id"]).first()
        if existing:
            return existing

        input_content = validated_data["input"].replace("\r", "")
        output_content = validated_data["expected_output"].replace("\r", "")
        input_md5 = hashlib.md5(input_content.encode("utf-8")).hexdigest()
        output_md5 = hashlib.md5(output_content.encode("utf-8")).hexdigest()

        with transaction.atomic():
            exercise_case = ExerciseCase.objects.create(
                exercise_id=activity.legacy_exercise_id,
                input=input_content,
                input_type=1,
                output=output_content,
                output_type=1,
                show_input=validated_data["show_input"],
                show_expected_output=validated_data["show_expected_output"],
                maxmemsize=4096,
                cputime=validated_data["timeout_seconds"],
                stacksize=2048,
                show_user_output=validated_data["show_user_output"],
                file_size=10000,
                abs_error=None,
                last_update=timezone.now(),
                input_md5=input_md5,
                output_md5=output_md5,
            )
            ApiTestCase.objects.create(
                external_id=validated_data["external_id"],
                activity=activity,
                legacy_exercise_case_id=exercise_case.id,
            )
            Exercise.objects.filter(id=activity.legacy_exercise_id).update(cases_change=timezone.now())
            StorageService().save_case_io(exercise_case.id, input_content, output_content, input_md5, output_md5)
        return ApiTestCase.objects.get(legacy_exercise_case_id=exercise_case.id)


class CommitCaseResultSerializer(serializers.Serializer):
    test_case_id = serializers.SerializerMethodField()
    status = serializers.IntegerField()
    status_message = serializers.CharField(allow_blank=True, allow_null=True)
    cpu_time = serializers.DecimalField(source="cputime", max_digits=15, decimal_places=4)
    memory_used = serializers.IntegerField(source="memused")
    error = serializers.CharField(allow_blank=True)

    def get_test_case_id(self, result):
        test_case = ApiTestCase.objects.filter(legacy_exercise_case_id=result.exercise_case_id).first()
        return test_case.external_id if test_case else str(result.exercise_case_id)


class SubmissionSerializer(serializers.ModelSerializer):
    activity_id = serializers.CharField(source="activity.external_id")
    participant_id = serializers.CharField(source="participant.external_id")
    result = serializers.SerializerMethodField()

    class Meta:
        model = ApiSubmission
        fields = ["external_id", "activity_id", "participant_id", "filename", "created_at", "result"]

    def get_result(self, submission):
        commit = Commit.objects.get(id=submission.legacy_commit_id)
        case_results = CommitExerciseCase.objects.filter(commit_id=commit.id).order_by("exercise_case_id")
        return {
            "status": commit.status,
            "corrects": commit.corrects,
            "score": commit.score,
            "compiled": commit.compiled,
            "compiled_message": commit.compiled_message,
            "compiled_error": commit.compiled_error,
            "cases": CommitCaseResultSerializer(case_results, many=True).data,
        }


class SubmissionCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    activity_id = serializers.CharField(max_length=255)
    participant_id = serializers.CharField(max_length=255)
    source_code = serializers.CharField(required=False, allow_blank=True)
    filename = serializers.CharField(max_length=255, required=False)
    file = serializers.FileField(required=False)

    def validate(self, attrs):
        client = current_client(self.context)
        try:
            attrs["activity"] = ApiActivity.objects.get(client=client, external_id=attrs["activity_id"])
        except ApiActivity.DoesNotExist:
            raise serializers.ValidationError({"activity_id": "Activity not found."})
        try:
            attrs["participant"] = ApiParticipant.objects.get(client=client, external_id=attrs["participant_id"])
        except ApiParticipant.DoesNotExist:
            raise serializers.ValidationError({"participant_id": "Participant not found."})

        uploaded_file = attrs.get("file")
        source_code = attrs.get("source_code")
        filename = attrs.get("filename")
        if not uploaded_file and source_code is None:
            raise serializers.ValidationError({"source_code": "Provide source_code or file."})
        if uploaded_file:
            filename = uploaded_file.name
        if not filename:
            raise serializers.ValidationError({"filename": "filename is required when using source_code."})

        extension = Path(filename).suffix.lower().lstrip(".")
        if not extension:
            raise serializers.ValidationError({"filename": "filename must have an extension."})

        exercise_id = attrs["activity"].legacy_exercise_id
        allowed_extensions = {
            normalize_allowed_extension(ext)
            for ext in AllowedFile.objects.filter(
                id__in=AllowedFilesExercise.objects.filter(exercise_id=exercise_id)
                .exclude(allowed_file_id__isnull=True)
                .values("allowed_file_id")
            ).values_list("extension", flat=True)
        }
        if allowed_extensions and extension not in allowed_extensions:
            raise serializers.ValidationError({"filename": "File extension is not allowed for this activity."})

        attrs["filename"] = filename
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        existing = ApiSubmission.objects.filter(client=client, external_id=validated_data["external_id"]).first()
        if existing:
            return existing

        activity = validated_data["activity"]
        participant = validated_data["participant"]
        uploaded_file = validated_data.get("file")
        if not uploaded_file:
            uploaded_file = ContentFile(validated_data["source_code"].encode("utf-8"), name=validated_data["filename"])

        with transaction.atomic():
            ensure_enrollment(activity, participant, Enrollment.ROLE_STUDENT)
            exercise = Exercise.objects.get(id=activity.legacy_exercise_id)
            commit = Commit.objects.create(
                user_email=participant.legacy_user_email,
                exercise_id=exercise.id,
                commit_time=timezone.now(),
                status=settings.RUNCODES_COMMIT_STATUS_ERROR,
                hash=None,
                corrects=0,
                score=Decimal("0.00"),
                compiled=None,
                compiled_message=None,
                compilation_started=None,
                compilation_finished=None,
                compiled_signal="",
                compiled_error="",
                ip=self.context["request"].META.get("REMOTE_ADDR"),
                aws_key=None,
            )
            key, hash_time, _extension = StorageService().save_commit_file(exercise, commit, uploaded_file)
            commit.aws_key = key
            commit.hash = hash_time
            commit.status = (
                settings.RUNCODES_COMMIT_STATUS_IN_QUEUE
                if is_compilable_exercise(exercise)
                else settings.RUNCODES_COMMIT_STATUS_WAITING_MANUAL_FEEDBACK
            )
            commit.save(update_fields=["aws_key", "hash", "status"])
            submission = ApiSubmission.objects.create(
                client=client,
                external_id=validated_data["external_id"],
                activity=activity,
                participant=participant,
                legacy_commit_id=commit.id,
                filename=validated_data["filename"],
            )
        return submission
