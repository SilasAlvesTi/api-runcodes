import hashlib
import re
import secrets
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .exceptions import ExternalIdConflict
from .models import (
    AllowedFile,
    AllowedFilesExercise,
    ApiActivity,
    ApiActivityAttachment,
    ApiClass,
    ApiClient,
    ApiCourse,
    ApiEnrollment,
    ApiParticipant,
    ApiSubmission,
    ApiTestCase,
    ApiUniversity,
    Commit,
    CommitExerciseCase,
    CompilationFile,
    Course,
    Enrollment,
    Exercise,
    ExerciseCase,
    ExerciseFile,
    Offering,
    User,
)
from .services import StorageService, is_compilable_exercise, normalize_allowed_extension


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


class RunCodesDateTimeField(serializers.DateTimeField):
    """Expose an explicit local offset while storing legacy naive local timestamps."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("default_timezone", ZoneInfo(settings.TIME_ZONE))
        super().__init__(*args, **kwargs)

    def to_internal_value(self, value):
        return super().to_internal_value(value).replace(tzinfo=None)

    def to_representation(self, value):
        if value is not None and timezone.is_naive(value):
            value = value.replace(tzinfo=ZoneInfo(settings.TIME_ZONE))
        return super().to_representation(value)


def find_allowed_files(file_types, compilable):
    available = AllowedFile.objects.filter(available=True, compilable=compilable)
    resolved = []
    for file_type in file_types:
        match = available.filter(name__iexact=file_type.strip()).first()
        if match is None:
            match = available.filter(
                extension__iexact=normalize_allowed_extension(file_type)
            ).first()
        if match is None:
            raise serializers.ValidationError(
                {"allowed_files": "Unsupported file type for this exercise type: {}.".format(file_type)}
            )
        if match.id not in [item.id for item in resolved]:
            resolved.append(match)
    if not resolved:
        raise serializers.ValidationError({"allowed_files": "Select at least one allowed file type."})
    return resolved


def ensure_legacy_user(participant):
    user, _created = User.objects.get_or_create(
        email=participant.legacy_user_email,
        defaults={
            "name": participant.display_name,
            "password": short_hash(participant.external_id, 40),
            "type": Enrollment.ROLE_STUDENT,
            "creation": timezone.now(),
            "confirmed": True,
            "university_id": participant.university.legacy_university_id,
            "identifier": participant.external_id[:50],
            "source": 0,
        },
    )
    return user


@transaction.atomic
def ensure_submission_student(client, activity, participant_id, participant_name):
    """Materialize a platform student in the real Run.codes class on first submission."""
    classroom = activity.classroom
    university = classroom.course.university
    participant = ApiParticipant.objects.filter(client=client, external_id=participant_id).first()

    if participant is None:
        if not participant_name:
            raise serializers.ValidationError(
                {"participant_name": "participant_name is required for a student's first submission."}
            )
        participant = ApiParticipant.objects.create(
            client=client,
            external_id=participant_id,
            display_name=participant_name,
            role=ApiParticipant.ROLE_STUDENT,
            university=university,
            legacy_user_email=legacy_email_for(client, participant_id),
        )
        ensure_legacy_user(participant)

    if participant.role != ApiParticipant.ROLE_STUDENT:
        raise serializers.ValidationError({"participant_id": "Participant is not a student."})
    if participant.university_id != university.id:
        raise serializers.ValidationError(
            {"participant_id": "Participant belongs to a different university."}
        )

    enrollment = ApiEnrollment.objects.filter(classroom=classroom, participant=participant).first()
    if enrollment is not None:
        if enrollment.role != ApiEnrollment.ROLE_STUDENT:
            raise serializers.ValidationError(
                {"participant_id": "Participant is not enrolled in this class as student."}
            )
        if Enrollment.objects.filter(id=enrollment.legacy_enrollment_id, banned=True).exists():
            raise serializers.ValidationError({"participant_id": "Participant enrollment is banned."})
        return participant

    with transaction.atomic():
        ensure_legacy_user(participant)
        legacy_enrollment, created = Enrollment.objects.get_or_create(
            offering_id=classroom.legacy_offering_id,
            user_email=participant.legacy_user_email,
            defaults={"role": Enrollment.ROLE_STUDENT, "banned": False},
        )
        if not created and legacy_enrollment.banned:
            raise serializers.ValidationError({"participant_id": "Participant enrollment is banned."})
        ApiEnrollment.objects.create(
            client=client,
            classroom=classroom,
            participant=participant,
            role=ApiEnrollment.ROLE_STUDENT,
            legacy_enrollment_id=legacy_enrollment.id,
        )
    return participant


class RunCodesClassLinkSerializer(serializers.Serializer):
    runcodes_class_id = serializers.IntegerField(min_value=1)

    def validate(self, attrs):
        client = current_client(self.context)
        user = self.context["request"].runcodes_teacher
        try:
            offering = Offering.objects.get(id=attrs["runcodes_class_id"])
            course = Course.objects.get(id=offering.course_id)
        except (Offering.DoesNotExist, Course.DoesNotExist):
            raise serializers.ValidationError({"runcodes_class_id": "Run.codes class not found."})

        if user.university_id != course.university_id:
            raise serializers.ValidationError(
                {"runcodes_class_id": "Professor and class belong to different universities."}
            )
        enrollment = Enrollment.objects.filter(
            offering_id=offering.id,
            user_email__iexact=user.email,
            role=Enrollment.ROLE_PROFESSOR,
            banned=False,
        ).first()
        if enrollment is None:
            raise serializers.ValidationError(
                {"runcodes_class_id": "Professor is not enrolled in this class."}
            )

        mapped_class = ApiClass.objects.filter(legacy_offering_id=offering.id).first()
        if mapped_class is not None and mapped_class.client_id != client.id:
            raise serializers.ValidationError(
                {"runcodes_class_id": "This class is already linked by another API platform."}
            )
        mapped_course = ApiCourse.objects.filter(legacy_course_id=course.id).first()
        if mapped_course is not None and mapped_course.client_id != client.id:
            raise serializers.ValidationError(
                {"runcodes_class_id": "This course is already linked by another API platform."}
            )

        attrs["legacy_user"] = user
        attrs["legacy_offering"] = offering
        attrs["legacy_course"] = course
        attrs["legacy_enrollment"] = enrollment
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        user = validated_data["legacy_user"]
        offering = validated_data["legacy_offering"]
        course = validated_data["legacy_course"]
        enrollment = validated_data["legacy_enrollment"]
        university_external_id = "runcodes-university-{}".format(course.university_id)
        course_external_id = "runcodes-course-{}".format(course.id)
        class_external_id = self.context.get("class_external_id") or "runcodes-class-{}".format(offering.id)
        teacher_external_id = "runcodes-teacher-{}".format(short_hash(user.email, 16))

        with transaction.atomic():
            university = ApiUniversity.objects.filter(
                client=client, legacy_university_id=course.university_id
            ).first()
            if university is None:
                university = ApiUniversity.objects.create(
                    client=client,
                    external_id=university_external_id,
                    legacy_university_id=course.university_id,
                )

            api_course, _created = ApiCourse.objects.get_or_create(
                legacy_course_id=course.id,
                defaults={
                    "client": client,
                    "university": university,
                    "external_id": course_external_id,
                },
            )
            classroom, _created = ApiClass.objects.get_or_create(
                legacy_offering_id=offering.id,
                defaults={
                    "client": client,
                    "course": api_course,
                    "external_id": class_external_id,
                },
            )

            teacher = ApiParticipant.objects.filter(
                client=client, legacy_user_email__iexact=user.email
            ).first()
            if teacher is None:
                teacher = ApiParticipant.objects.create(
                    client=client,
                    university=university,
                    external_id=teacher_external_id,
                    display_name=user.name,
                    role=ApiParticipant.ROLE_TEACHER,
                    legacy_user_email=user.email,
                )

            ApiEnrollment.objects.get_or_create(
                classroom=classroom,
                participant=teacher,
                defaults={
                    "client": client,
                    "role": ApiEnrollment.ROLE_TEACHER,
                    "legacy_enrollment_id": enrollment.id,
                },
            )
        return {
            "classroom": classroom,
            "runcodes_class": {
                "runcodes_class_id": offering.id,
                "classroom": offering.classroom,
                "course_code": course.code,
                "course_title": course.title,
                "university_id": course.university_id,
            },
        }


class RunCodesClassCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    course_id = serializers.IntegerField(min_value=1)
    classroom = serializers.CharField(max_length=45)
    end_date = serializers.DateField()

    def validate(self, attrs):
        user = self.context["request"].runcodes_teacher
        try:
            course = Course.objects.get(id=attrs["course_id"])
        except Course.DoesNotExist:
            raise serializers.ValidationError({"course_id": "Run.codes course not found."})
        if user.university_id != course.university_id:
            raise serializers.ValidationError(
                {"course_id": "Professor and course belong to different universities."}
            )
        return attrs

    def create(self, validated_data):
        request = self.context["request"]
        client = request.api_client
        user = request.runcodes_teacher
        external_id = validated_data["external_id"]

        with transaction.atomic():
            # Serialize competing API creations for this course and platform.
            try:
                course = Course.objects.select_for_update().get(id=validated_data["course_id"])
            except Course.DoesNotExist:
                raise serializers.ValidationError({"course_id": "Run.codes course not found."})
            if user.university_id != course.university_id:
                raise serializers.ValidationError(
                    {"course_id": "Professor and course belong to different universities."}
                )
            ApiClient.objects.select_for_update().get(id=client.id)
            mapped_course = ApiCourse.objects.filter(legacy_course_id=course.id).first()
            if mapped_course is not None and mapped_course.client_id != client.id:
                raise serializers.ValidationError(
                    {"course_id": "This course is already linked by another API platform."}
                )

            existing = ApiClass.objects.filter(client=client, external_id=external_id).first()
            if existing is not None:
                offering = Offering.objects.get(id=existing.legacy_offering_id)
                enrollment = Enrollment.objects.filter(
                    offering_id=offering.id,
                    user_email__iexact=user.email,
                    role=Enrollment.ROLE_PROFESSOR,
                    banned=False,
                ).first()
                if (
                    offering.course_id != course.id
                    or offering.classroom != validated_data["classroom"]
                    or offering.end_date != validated_data["end_date"]
                    or enrollment is None
                ):
                    raise ExternalIdConflict()
                return {
                    "classroom": existing,
                    "runcodes_class": {
                        "runcodes_class_id": offering.id,
                        "classroom": offering.classroom,
                        "course_code": course.code,
                        "course_title": course.title,
                        "university_id": course.university_id,
                    },
                    "created": False,
                    "enrollment_code": offering.enrollment_code,
                }

            if Offering.objects.filter(
                course_id=course.id,
                year=0,
                term=0,
                classroom=validated_data["classroom"],
            ).exists():
                raise serializers.ValidationError(
                    {"classroom": "A class with this name already exists for this course."}
                )

            alphabet = "ABCDEFGHJKLMNPQRSTUVXWYZ123456789"
            while True:
                enrollment_code = "".join(secrets.SystemRandom().sample(alphabet, 4))
                if not Offering.objects.filter(enrollment_code=enrollment_code).exists():
                    break

            offering = Offering.objects.create(
                course_id=course.id,
                year=0,
                term=0,
                classroom=validated_data["classroom"],
                end_date=validated_data["end_date"],
                visible_to_enroll=True,
                enrollment_code=enrollment_code,
                max_students=0,
                max_exercises=0,
            )
            Enrollment.objects.create(
                offering_id=offering.id,
                user_email=user.email,
                role=Enrollment.ROLE_PROFESSOR,
                banned=False,
            )
            serializer = RunCodesClassLinkSerializer(
                data={"runcodes_class_id": offering.id},
                context={"request": request, "class_external_id": external_id},
            )
            serializer.is_valid(raise_exception=True)
            linked = serializer.save()
            return {**linked, "created": True, "enrollment_code": enrollment_code}


class AllowedFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = AllowedFile
        fields = ["id", "name", "extension", "compilable"]


class ActivitySerializer(serializers.ModelSerializer):
    class_id = serializers.CharField(source="classroom.external_id")
    starts_at = RunCodesDateTimeField(read_only=True)
    ends_at = RunCodesDateTimeField(read_only=True)
    created_at = RunCodesDateTimeField(read_only=True)
    allowed_files = serializers.SerializerMethodField()
    exercise_type = serializers.SerializerMethodField()
    show_before_opening = serializers.SerializerMethodField()
    markdown = serializers.SerializerMethodField()
    test_case_count = serializers.SerializerMethodField()

    class Meta:
        model = ApiActivity
        fields = [
            "external_id",
            "class_id",
            "title",
            "description",
            "allowed_files",
            "exercise_type",
            "starts_at",
            "ends_at",
            "show_before_opening",
            "markdown",
            "test_case_count",
            "created_at",
        ]

    def legacy_exercise(self, activity):
        return Exercise.objects.get(id=activity.legacy_exercise_id)

    def get_allowed_files(self, activity):
        return [
            normalize_allowed_extension(extension)
            for extension in AllowedFile.objects.filter(
                id__in=AllowedFilesExercise.objects.filter(exercise_id=activity.legacy_exercise_id)
                .exclude(allowed_file_id__isnull=True)
                .values("allowed_file_id")
            ).values_list("extension", flat=True)
        ]

    def get_exercise_type(self, activity):
        return "compilable" if self.legacy_exercise(activity).type in {0, 2} else "simple_file"

    def get_show_before_opening(self, activity):
        return self.legacy_exercise(activity).show_before_opening

    def get_markdown(self, activity):
        return self.legacy_exercise(activity).markdown

    def get_test_case_count(self, activity):
        return ApiTestCase.objects.filter(activity=activity).count()


class ActivityCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    class_id = serializers.CharField(max_length=255)
    title = serializers.CharField(min_length=5, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    allowed_files = serializers.ListField(
        child=serializers.CharField(max_length=50), min_length=1
    )
    exercise_type = serializers.ChoiceField(
        choices=["compilable", "simple_file"], default="compilable"
    )
    starts_at = RunCodesDateTimeField()
    ends_at = RunCodesDateTimeField()
    show_before_opening = serializers.BooleanField(default=False)
    markdown = serializers.BooleanField(default=True)

    def validate(self, attrs):
        client = current_client(self.context)
        if attrs["ends_at"] <= attrs["starts_at"]:
            raise serializers.ValidationError({"ends_at": "ends_at must be after starts_at."})
        try:
            attrs["classroom"] = ApiClass.objects.select_related("course__university").get(
                client=client, external_id=attrs["class_id"]
            )
        except ApiClass.DoesNotExist:
            raise serializers.ValidationError({"class_id": "Class not found."})
        teacher = self.context["request"].runcodes_teacher
        try:
            attrs["creator"] = ApiParticipant.objects.get(
                client=client,
                legacy_user_email__iexact=teacher.email,
                role=ApiParticipant.ROLE_TEACHER,
            )
        except ApiParticipant.DoesNotExist:
            raise serializers.ValidationError({"class_id": "Link this Run.codes class before creating activities."})
        if not ApiEnrollment.objects.filter(
            classroom=attrs["classroom"],
            participant=attrs["creator"],
            role=ApiEnrollment.ROLE_TEACHER,
        ).exists():
            raise serializers.ValidationError({"class_id": "Teacher token is not enrolled in this class."})
        if attrs["creator"].university_id != attrs["classroom"].course.university_id:
            raise serializers.ValidationError({"class_id": "Teacher belongs to a different university."})
        attrs["allowed_file_records"] = find_allowed_files(
            attrs["allowed_files"], compilable=attrs["exercise_type"] == "compilable"
        )
        existing = ApiActivity.objects.filter(client=client, external_id=attrs["external_id"]).first()
        if existing is not None:
            exercise = Exercise.objects.get(id=existing.legacy_exercise_id)
            existing_file_ids = set(
                AllowedFilesExercise.objects.filter(exercise_id=exercise.id)
                .exclude(allowed_file_id__isnull=True)
                .values_list("allowed_file_id", flat=True)
            )
            if (
                existing.classroom_id != attrs["classroom"].id
                or existing.creator_id != attrs["creator"].id
                or existing.title != attrs["title"]
                or existing.description != attrs["description"]
                or existing.starts_at != attrs["starts_at"]
                or existing.ends_at != attrs["ends_at"]
                or exercise.type != (0 if attrs["exercise_type"] == "compilable" else 1)
                or exercise.show_before_opening != attrs["show_before_opening"]
                or exercise.markdown != attrs["markdown"]
                or existing_file_ids != {record.id for record in attrs["allowed_file_records"]}
            ):
                raise ExternalIdConflict()
            attrs["existing_activity"] = existing
        return attrs

    def create(self, validated_data):
        if "existing_activity" in validated_data:
            return validated_data["existing_activity"]
        client = current_client(self.context)

        creator = validated_data.pop("creator")
        classroom = validated_data.pop("classroom")
        allowed_files = validated_data.pop("allowed_file_records")
        exercise_type = validated_data.pop("exercise_type")
        show_before_opening = validated_data.pop("show_before_opening")
        markdown = validated_data.pop("markdown")
        validated_data.pop("allowed_files", None)
        validated_data.pop("class_id")

        with transaction.atomic():
            exercise = Exercise.objects.create(
                offering_id=classroom.legacy_offering_id,
                title=validated_data["title"],
                description=validated_data["description"],
                deadline=validated_data["ends_at"],
                user_email=creator.legacy_user_email,
                type=0 if exercise_type == "compilable" else 1,
                open_date=validated_data["starts_at"],
                show_before_opening=show_before_opening,
                cases_change=timezone.now(),
                removed=False,
                ghost=False,
                real_id=None,
                public=False,
                markdown=markdown,
            )
            for allowed_file in allowed_files:
                AllowedFilesExercise.objects.create(exercise_id=exercise.id, allowed_file_id=allowed_file.id)
            activity = ApiActivity.objects.create(
                client=client,
                classroom=classroom,
                creator=creator,
                legacy_exercise_id=exercise.id,
                **validated_data,
            )
        return activity


class TestCaseSerializer(serializers.ModelSerializer):
    activity_id = serializers.CharField(source="activity.external_id")
    created_at = RunCodesDateTimeField(read_only=True)

    class Meta:
        model = ApiTestCase
        fields = ["external_id", "activity_id", "created_at"]


class ActivityAttachmentSerializer(serializers.ModelSerializer):
    created_at = RunCodesDateTimeField(read_only=True)

    class Meta:
        model = ApiActivityAttachment
        fields = ["external_id", "kind", "filename", "size_bytes", "created_at"]


class ActivityAttachmentCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    kind = serializers.ChoiceField(choices=[ApiActivityAttachment.KIND_STATEMENT, ApiActivityAttachment.KIND_COMPILATION])
    file = serializers.FileField()

    def validate(self, attrs):
        activity = self.context["activity"]
        uploaded_file = attrs["file"]
        filename = uploaded_file.name
        if (
            not filename
            or filename in {".", ".."}
            or filename != filename.strip()
            or len(filename) > 150
            or any(char in filename for char in "/\\\x00\r\n")
            or any(ord(char) < 32 for char in filename)
        ):
            raise serializers.ValidationError({"file": "Invalid or too long filename (maximum 150 characters)."})
        if uploaded_file.size > 6_000_000:
            raise serializers.ValidationError({"file": "Attachment must not exceed 6000000 bytes."})

        digest = hashlib.sha256()
        for chunk in uploaded_file.chunks():
            digest.update(chunk)
        uploaded_file.seek(0)
        attrs["filename"] = filename
        attrs["content_sha256"] = digest.hexdigest()

        existing = ApiActivityAttachment.objects.filter(
            activity=activity, external_id=attrs["external_id"]
        ).first()
        if existing is not None:
            if (
                existing.kind != attrs["kind"]
                or existing.filename != filename
                or existing.size_bytes != uploaded_file.size
                or existing.content_sha256 != attrs["content_sha256"]
            ):
                raise ExternalIdConflict()
            attrs["existing_attachment"] = existing
        return attrs

    def create(self, validated_data):
        if "existing_attachment" in validated_data:
            return validated_data["existing_attachment"]

        activity = self.context["activity"]
        kind = validated_data["kind"]
        filename = validated_data["filename"]
        legacy_model = ExerciseFile if kind == ApiActivityAttachment.KIND_STATEMENT else CompilationFile

        with transaction.atomic():
            ApiActivity.objects.select_for_update().get(id=activity.id)
            existing = ApiActivityAttachment.objects.filter(
                activity=activity, external_id=validated_data["external_id"]
            ).first()
            if existing is not None:
                if (
                    existing.kind != kind
                    or existing.filename != filename
                    or existing.size_bytes != validated_data["file"].size
                    or existing.content_sha256 != validated_data["content_sha256"]
                ):
                    raise ExternalIdConflict()
                return existing

            if legacy_model.objects.filter(exercise_id=activity.legacy_exercise_id, path=filename).exists():
                raise serializers.ValidationError({"file": "A file with this name already exists for this kind."})

            legacy_file = legacy_model.objects.create(
                exercise_id=activity.legacy_exercise_id, path=filename
            )
            StorageService().save_activity_attachment(
                activity.legacy_exercise_id, kind, filename, validated_data["file"]
            )
            return ApiActivityAttachment.objects.create(
                activity=activity,
                external_id=validated_data["external_id"],
                kind=kind,
                filename=filename,
                size_bytes=validated_data["file"].size,
                content_sha256=validated_data["content_sha256"],
                legacy_file_id=legacy_file.id,
            )


class TestCaseCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    input = serializers.CharField(required=False, allow_blank=True, default="")
    expected_output = serializers.CharField(required=False, allow_blank=True, default="")
    timeout_seconds = serializers.IntegerField(default=5, min_value=1)
    show_input = serializers.BooleanField(default=False)
    show_expected_output = serializers.BooleanField(default=False)
    show_user_output = serializers.BooleanField(default=False)

    def validate(self, attrs):
        activity = self.context["activity"]
        existing = ApiTestCase.objects.filter(activity=activity, external_id=attrs["external_id"]).first()
        if existing is not None:
            legacy_case = ExerciseCase.objects.get(id=existing.legacy_exercise_case_id)
            if (
                legacy_case.input != attrs["input"].replace("\r", "")
                or legacy_case.output != attrs["expected_output"].replace("\r", "")
                or legacy_case.cputime != attrs["timeout_seconds"]
                or legacy_case.show_input != attrs["show_input"]
                or legacy_case.show_expected_output != attrs["show_expected_output"]
                or legacy_case.show_user_output != attrs["show_user_output"]
            ):
                raise ExternalIdConflict()
            attrs["existing_test_case"] = existing
        return attrs

    def create(self, validated_data):
        if "existing_test_case" in validated_data:
            return validated_data["existing_test_case"]
        activity = self.context["activity"]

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
    show_user_output = serializers.SerializerMethodField()
    user_output = serializers.SerializerMethodField()
    user_output_available = serializers.SerializerMethodField()

    def _case(self, result):
        return self.context.get("legacy_cases", {}).get(result.exercise_case_id)

    def get_test_case_id(self, result):
        test_case = self.context.get("api_cases", {}).get(result.exercise_case_id)
        return test_case.external_id if test_case else str(result.exercise_case_id)

    def get_show_user_output(self, result):
        test_case = self._case(result)
        return bool(test_case and test_case.show_user_output is True)

    def get_user_output(self, result):
        if not self.get_show_user_output(result):
            return None
        return self.context.get("user_outputs", {}).get(result.exercise_case_id)

    def get_user_output_available(self, result):
        if not self.get_show_user_output(result):
            return False
        return result.exercise_case_id in self.context.get("user_outputs", {})


class SubmissionSerializer(serializers.ModelSerializer):
    activity_id = serializers.CharField(source="activity.external_id")
    participant_id = serializers.CharField(source="participant.external_id")
    created_at = RunCodesDateTimeField(read_only=True)
    result = serializers.SerializerMethodField()

    class Meta:
        model = ApiSubmission
        fields = ["external_id", "activity_id", "participant_id", "filename", "created_at", "result"]

    def get_result(self, submission):
        commit = Commit.objects.get(id=submission.legacy_commit_id)
        case_results = CommitExerciseCase.objects.filter(commit_id=commit.id).order_by("exercise_case_id")
        case_ids = [result.exercise_case_id for result in case_results]
        legacy_cases = {
            case.id: case
            for case in ExerciseCase.objects.filter(
                exercise_id=submission.activity.legacy_exercise_id,
                id__in=case_ids,
            )
        }
        api_cases = {
            case.legacy_exercise_case_id: case
            for case in ApiTestCase.objects.filter(
                activity=submission.activity,
                legacy_exercise_case_id__in=case_ids,
            )
        }
        permitted_case_ids = [
            case_id
            for case_id, case in legacy_cases.items()
            if case.show_user_output is True
        ]
        user_outputs = StorageService().get_commit_outputs(commit.id, permitted_case_ids)
        serializer_context = {
            "legacy_cases": legacy_cases,
            "api_cases": api_cases,
            "user_outputs": user_outputs,
        }
        return {
            "status": commit.status,
            "corrects": commit.corrects,
            "score": commit.score,
            "compiled": commit.compiled,
            "compiled_message": commit.compiled_message,
            "compiled_error": commit.compiled_error,
            "cases": CommitCaseResultSerializer(
                case_results, many=True, context=serializer_context
            ).data,
        }


class SubmissionCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    activity_id = serializers.CharField(max_length=255)
    participant_id = serializers.CharField(max_length=255)
    participant_name = serializers.CharField(max_length=255, required=False)
    file = serializers.FileField()

    def validate(self, attrs):
        client = current_client(self.context)
        try:
            attrs["activity"] = ApiActivity.objects.select_related("classroom__course__university").get(
                client=client, external_id=attrs["activity_id"]
            )
        except ApiActivity.DoesNotExist:
            raise serializers.ValidationError({"activity_id": "Activity not found."})
        exercise = Exercise.objects.get(id=attrs["activity"].legacy_exercise_id)
        uploaded_file = attrs["file"]
        filename = uploaded_file.name
        if uploaded_file.size > 1_000_000:
            raise serializers.ValidationError(
                {"file": "Compilable submissions must not exceed 1000000 bytes."}
            )

        # Browsers normally provide only a basename, but never allow a client
        # supplied path to become part of storage metadata or the API response.
        filename = Path(filename).name
        if len(filename) > 255:
            raise serializers.ValidationError({"filename": "filename must not exceed 255 characters."})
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

        content_hash = hashlib.sha256()
        for chunk in uploaded_file.chunks():
            content_hash.update(chunk)
        uploaded_file.seek(0)
        attrs["content_sha256"] = content_hash.hexdigest()
        attrs["filename"] = filename

        existing = ApiSubmission.objects.select_related("participant").filter(
            client=client, external_id=attrs["external_id"]
        ).first()
        if existing is not None:
            if (
                existing.activity_id != attrs["activity"].id
                or existing.participant.external_id != attrs["participant_id"]
                or (
                    attrs.get("participant_name")
                    and existing.participant.display_name != attrs["participant_name"]
                )
                or existing.filename != filename
                or existing.content_sha256 != attrs["content_sha256"]
            ):
                raise ExternalIdConflict()
            attrs["existing_submission"] = existing
            return attrs

        if not is_compilable_exercise(exercise):
            raise serializers.ValidationError(
                {"activity_id": "Simple-file activities do not support automatic correction."}
            )
        now = timezone.now()
        if exercise.removed or exercise.open_date is None or now <= exercise.open_date:
            raise serializers.ValidationError({"activity_id": "Activity is not open for submissions."})
        if now >= exercise.deadline:
            raise serializers.ValidationError({"activity_id": "Activity submission deadline has passed."})
        if not ExerciseCase.objects.filter(exercise_id=exercise.id).exists():
            raise serializers.ValidationError({"activity_id": "Activity has no test cases."})

        attrs["participant"] = ensure_submission_student(
            client=client,
            activity=attrs["activity"],
            participant_id=attrs["participant_id"],
            participant_name=attrs.get("participant_name"),
        )
        enrollment = ApiEnrollment.objects.get(
            classroom=attrs["activity"].classroom,
            participant=attrs["participant"],
            role=ApiEnrollment.ROLE_STUDENT,
        )
        if Enrollment.objects.filter(id=enrollment.legacy_enrollment_id, banned=True).exists():
            raise serializers.ValidationError({"participant_id": "Participant enrollment is banned."})

        return attrs

    def create(self, validated_data):
        if "existing_submission" in validated_data:
            return validated_data["existing_submission"]
        client = current_client(self.context)

        activity = validated_data["activity"]
        participant = validated_data["participant"]
        uploaded_file = validated_data["file"]

        with transaction.atomic():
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
                content_sha256=validated_data["content_sha256"],
            )
        return submission
