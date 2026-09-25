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
    ApiClass,
    ApiCourse,
    ApiEnrollment,
    ApiParticipant,
    ApiSubmission,
    ApiTestCase,
    ApiUniversity,
    Commit,
    CommitExerciseCase,
    Course,
    Enrollment,
    Exercise,
    ExerciseCase,
    Offering,
    User,
    University,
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
    available = AllowedFile.objects.filter(available=True, compilable=True)
    for alias in aliases:
        match = available.filter(name__iexact=alias).first()
        if match:
            return match
        match = available.filter(extension__iexact=alias).first()
        if match:
            return match
    raise serializers.ValidationError({"language": "Unsupported language."})


def find_allowed_files(file_types, compilable):
    available = AllowedFile.objects.filter(available=True, compilable=compilable)
    resolved = []
    for file_type in file_types:
        normalized = file_type.strip().lower()
        aliases = LANGUAGE_ALIASES.get(normalized, [normalized])
        match = None
        for alias in aliases:
            match = available.filter(name__iexact=alias).first()
            if match is None:
                match = available.filter(extension__iexact=normalize_allowed_extension(alias)).first()
            if match is not None:
                break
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
            "type": user_type_for(participant.role),
            "creation": timezone.now(),
            "confirmed": True,
            "university_id": participant.university.legacy_university_id,
            "identifier": participant.external_id[:50],
            "source": 0,
        },
    )
    return user


class UniversitySerializer(serializers.ModelSerializer):
    abbreviation = serializers.CharField(source="legacy_university.abbreviation", read_only=True)
    name = serializers.CharField(source="legacy_university.name", read_only=True)
    student_identifier_text = serializers.CharField(source="legacy_university.student_identifier_text", read_only=True)
    type = serializers.IntegerField(source="legacy_university.type", read_only=True)
    state = serializers.CharField(source="legacy_university.state", read_only=True)

    class Meta:
        model = ApiUniversity
        fields = [
            "external_id",
            "abbreviation",
            "name",
            "student_identifier_text",
            "type",
            "state",
            "created_at",
        ]

class UniversityCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    abbreviation = serializers.CharField(min_length=2, max_length=20)
    name = serializers.CharField(min_length=5, max_length=210)
    student_identifier_text = serializers.CharField(max_length=40, required=False, allow_blank=True, allow_null=True)
    type = serializers.ChoiceField(choices=[1, 2, 3, 50], default=1)
    state = serializers.CharField(max_length=5, default="BR")

    def validate(self, attrs):
        client = current_client(self.context)
        if ApiUniversity.objects.filter(client=client, external_id=attrs["external_id"]).exists():
            return attrs
        university = University.objects.filter(
            abbreviation=attrs["abbreviation"], name=attrs["name"]
        ).first()
        if university:
            if ApiUniversity.objects.filter(
                client=client, legacy_university_id=university.id
            ).exists():
                raise serializers.ValidationError(
                    {"external_id": "University is already linked by this API platform."}
                )
            attrs["legacy_university"] = university
            return attrs
        if University.objects.filter(abbreviation=attrs["abbreviation"]).exists():
            raise serializers.ValidationError({"abbreviation": "University abbreviation already exists with a different name."})
        if University.objects.filter(name=attrs["name"]).exists():
            raise serializers.ValidationError({"name": "University name already exists with a different abbreviation."})
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        existing = ApiUniversity.objects.filter(client=client, external_id=validated_data["external_id"]).first()
        if existing:
            return existing
        with transaction.atomic():
            university = validated_data.get("legacy_university")
            if university is None:
                university = University.objects.create(
                    abbreviation=validated_data["abbreviation"],
                    name=validated_data["name"],
                    student_identifier_text=validated_data.get("student_identifier_text"),
                    type=validated_data["type"],
                    state=validated_data["state"],
                )
            return ApiUniversity.objects.create(
                client=client,
                external_id=validated_data["external_id"],
                legacy_university_id=university.id,
            )


class CourseSerializer(serializers.ModelSerializer):
    university_id = serializers.CharField(source="university.external_id")
    code = serializers.CharField(source="legacy_course.code", read_only=True)
    title = serializers.CharField(source="legacy_course.title", read_only=True)

    class Meta:
        model = ApiCourse
        fields = ["external_id", "university_id", "code", "title", "created_at"]

class CourseCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    university_id = serializers.CharField(max_length=255)
    code = serializers.CharField(max_length=16)
    title = serializers.CharField(max_length=255)

    def validate(self, attrs):
        client = current_client(self.context)
        if ApiCourse.objects.filter(client=client, external_id=attrs["external_id"]).exists():
            return attrs
        try:
            attrs["university"] = ApiUniversity.objects.get(client=client, external_id=attrs["university_id"])
        except ApiUniversity.DoesNotExist:
            raise serializers.ValidationError({"university_id": "University not found."})
        if Course.objects.filter(code=attrs["code"], university_id=attrs["university"].legacy_university_id).exists():
            raise serializers.ValidationError({"code": "Course code already exists in this university."})
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        existing = ApiCourse.objects.filter(client=client, external_id=validated_data["external_id"]).first()
        if existing:
            return existing
        university = validated_data["university"]
        with transaction.atomic():
            course = Course.objects.create(
                code=validated_data["code"],
                title=validated_data["title"],
                university_id=university.legacy_university_id,
            )
            return ApiCourse.objects.create(
                client=client,
                university=university,
                external_id=validated_data["external_id"],
                legacy_course_id=course.id,
            )


class ClassSerializer(serializers.ModelSerializer):
    course_id = serializers.CharField(source="course.external_id")
    year = serializers.IntegerField(source="legacy_offering.year", read_only=True)
    term = serializers.IntegerField(source="legacy_offering.term", read_only=True)
    classroom = serializers.CharField(source="legacy_offering.classroom", read_only=True, allow_null=True)
    end_date = serializers.DateField(source="legacy_offering.end_date", read_only=True)
    visible_to_enroll = serializers.BooleanField(source="legacy_offering.visible_to_enroll", read_only=True)
    enrollment_code = serializers.CharField(source="legacy_offering.enrollment_code", read_only=True, allow_null=True)
    max_students = serializers.IntegerField(source="legacy_offering.max_students", read_only=True)
    max_exercises = serializers.IntegerField(source="legacy_offering.max_exercises", read_only=True)

    class Meta:
        model = ApiClass
        fields = [
            "external_id",
            "course_id",
            "year",
            "term",
            "classroom",
            "end_date",
            "visible_to_enroll",
            "enrollment_code",
            "max_students",
            "max_exercises",
            "created_at",
        ]

class ClassCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    course_id = serializers.CharField(max_length=255)
    year = serializers.IntegerField()
    term = serializers.IntegerField()
    classroom = serializers.CharField(max_length=45, required=False, allow_blank=True, allow_null=True)
    end_date = serializers.DateField()
    visible_to_enroll = serializers.BooleanField(default=False)
    enrollment_code = serializers.CharField(max_length=10, required=False, allow_blank=True, allow_null=True)
    max_students = serializers.IntegerField(min_value=0, default=0)
    max_exercises = serializers.IntegerField(min_value=0, default=0)

    def validate(self, attrs):
        client = current_client(self.context)
        if ApiClass.objects.filter(client=client, external_id=attrs["external_id"]).exists():
            return attrs
        try:
            attrs["course"] = ApiCourse.objects.get(client=client, external_id=attrs["course_id"])
        except ApiCourse.DoesNotExist:
            raise serializers.ValidationError({"course_id": "Course not found."})
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        existing = ApiClass.objects.filter(client=client, external_id=validated_data["external_id"]).first()
        if existing:
            return existing
        course = validated_data["course"]
        external_seed = "{}:{}".format(client.id, validated_data["external_id"])
        with transaction.atomic():
            offering = Offering.objects.create(
                course_id=course.legacy_course_id,
                year=validated_data["year"],
                term=validated_data["term"],
                classroom=validated_data.get("classroom"),
                end_date=validated_data["end_date"],
                visible_to_enroll=validated_data["visible_to_enroll"],
                enrollment_code=validated_data.get("enrollment_code") or short_hash(external_seed, 10).upper(),
                max_students=validated_data["max_students"],
                max_exercises=validated_data["max_exercises"],
            )
            return ApiClass.objects.create(
                client=client,
                course=course,
                external_id=validated_data["external_id"],
                legacy_offering_id=offering.id,
            )


class ParticipantSerializer(serializers.ModelSerializer):
    university_id = serializers.CharField(source="university.external_id")
    runcodes_email = serializers.SerializerMethodField()

    class Meta:
        model = ApiParticipant
        fields = ["external_id", "university_id", "display_name", "role", "runcodes_email", "created_at"]

    def get_runcodes_email(self, participant):
        if participant.role == ApiParticipant.ROLE_TEACHER:
            return participant.legacy_user_email
        return None


class ParticipantCreateSerializer(serializers.Serializer):
    external_id = serializers.CharField(max_length=255)
    university_id = serializers.CharField(max_length=255)
    display_name = serializers.CharField(max_length=255)
    role = serializers.ChoiceField(choices=[ApiParticipant.ROLE_STUDENT, ApiParticipant.ROLE_TEACHER])
    runcodes_email = serializers.EmailField(required=False)

    def validate(self, attrs):
        client = current_client(self.context)
        if ApiParticipant.objects.filter(client=client, external_id=attrs["external_id"]).exists():
            return attrs
        try:
            attrs["university"] = ApiUniversity.objects.get(
                client=client, external_id=attrs["university_id"]
            )
        except ApiUniversity.DoesNotExist:
            raise serializers.ValidationError({"university_id": "University not found."})
        if attrs["role"] == ApiParticipant.ROLE_TEACHER:
            user = self.context["request"].runcodes_teacher
            email = attrs.get("runcodes_email")
            if email and email.lower() != user.email.lower():
                raise serializers.ValidationError(
                    {"runcodes_email": "Teacher must match the teacher token."}
                )
            if user.university_id != attrs["university"].legacy_university_id:
                raise serializers.ValidationError(
                    {"university_id": "Teacher belongs to a different university in Run.codes."}
                )
            attrs["legacy_user"] = user
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        existing = ApiParticipant.objects.filter(
            client=client, external_id=validated_data["external_id"]
        ).first()
        if existing:
            return existing
        legacy_user = validated_data.get("legacy_user")
        legacy_user_email = (
            legacy_user.email
            if legacy_user is not None
            else legacy_email_for(client, validated_data["external_id"])
        )
        with transaction.atomic():
            participant = ApiParticipant.objects.create(
                client=client,
                external_id=validated_data["external_id"],
                display_name=validated_data["display_name"],
                role=validated_data["role"],
                university=validated_data["university"],
                legacy_user_email=legacy_user_email,
            )
            if participant.role == ApiParticipant.ROLE_STUDENT:
                ensure_legacy_user(participant)
        return participant


class EnrollmentSerializer(serializers.ModelSerializer):
    class_id = serializers.CharField(source="classroom.external_id")
    participant_id = serializers.CharField(source="participant.external_id")

    class Meta:
        model = ApiEnrollment
        fields = ["class_id", "participant_id", "role", "created_at"]


class EnrollmentCreateSerializer(serializers.Serializer):
    participant_id = serializers.CharField(max_length=255)
    role = serializers.ChoiceField(choices=ApiEnrollment.ROLE_CHOICES)

    def validate(self, attrs):
        client = current_client(self.context)
        classroom = self.context["classroom"]
        try:
            participant = ApiParticipant.objects.select_related("university").get(
                client=client, external_id=attrs["participant_id"]
            )
        except ApiParticipant.DoesNotExist:
            raise serializers.ValidationError({"participant_id": "Participant not found."})

        if participant.university_id != classroom.course.university_id:
            raise serializers.ValidationError({"participant_id": "Participant belongs to a different university."})
        if attrs["role"] == ApiEnrollment.ROLE_TEACHER and participant.role != ApiParticipant.ROLE_TEACHER:
            raise serializers.ValidationError({"role": "Only a teacher participant can be enrolled as teacher."})
        if attrs["role"] == ApiEnrollment.ROLE_STUDENT and participant.role != ApiParticipant.ROLE_STUDENT:
            raise serializers.ValidationError({"role": "Only a student participant can be enrolled as student."})
        attrs["participant"] = participant
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        classroom = self.context["classroom"]
        participant = validated_data["participant"]
        existing = ApiEnrollment.objects.filter(classroom=classroom, participant=participant).first()
        if existing:
            return existing

        legacy_roles = {
            ApiEnrollment.ROLE_STUDENT: Enrollment.ROLE_STUDENT,
            ApiEnrollment.ROLE_ASSISTANT: Enrollment.ROLE_ASSISTANT,
            ApiEnrollment.ROLE_TEACHER: Enrollment.ROLE_PROFESSOR,
        }
        with transaction.atomic():
            ensure_legacy_user(participant)
            enrollment, created = Enrollment.objects.get_or_create(
                offering_id=classroom.legacy_offering_id,
                user_email=participant.legacy_user_email,
                defaults={"role": legacy_roles[validated_data["role"]], "banned": False},
            )
            if not created and enrollment.banned:
                enrollment.banned = False
                enrollment.save(update_fields=["banned"])
            return ApiEnrollment.objects.create(
                client=client,
                classroom=classroom,
                participant=participant,
                role=validated_data["role"],
                legacy_enrollment_id=enrollment.id,
            )


class RunCodesClassLookupSerializer(serializers.Serializer):
    """The professor is now derived from the teacher token, never from query data."""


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
        class_external_id = "runcodes-class-{}".format(offering.id)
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
            "teacher": teacher,
            "runcodes_class": {
                "runcodes_class_id": offering.id,
                "classroom": offering.classroom,
                "course_code": course.code,
                "course_title": course.title,
            },
        }


class LanguageSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()

    class Meta:
        model = AllowedFile
        fields = ["id", "name", "extension", "compilable"]

    def get_id(self, allowed_file):
        return normalize_allowed_extension(allowed_file.extension)


class AllowedFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = AllowedFile
        fields = ["id", "name", "extension", "compilable"]


class ActivitySerializer(serializers.ModelSerializer):
    class_id = serializers.CharField(source="classroom.external_id")
    creator_id = serializers.CharField(source="creator.external_id", allow_null=True)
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
            "language",
            "allowed_files",
            "exercise_type",
            "starts_at",
            "ends_at",
            "show_before_opening",
            "markdown",
            "test_case_count",
            "creator_id",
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
    # `language` remains accepted for integrations built on the first API contract.
    language = serializers.CharField(max_length=50, required=False)
    allowed_files = serializers.ListField(
        child=serializers.CharField(max_length=50), min_length=1, required=False
    )
    exercise_type = serializers.ChoiceField(
        choices=["compilable", "simple_file"], default="compilable"
    )
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    show_before_opening = serializers.BooleanField(default=False)
    markdown = serializers.BooleanField(default=True)
    creator_id = serializers.CharField(max_length=255, required=False)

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
        if attrs.get("creator_id") and attrs["creator_id"] != attrs["creator"].external_id:
            raise serializers.ValidationError({"creator_id": "Creator must match the teacher token."})
        if not ApiEnrollment.objects.filter(
            classroom=attrs["classroom"],
            participant=attrs["creator"],
            role=ApiEnrollment.ROLE_TEACHER,
        ).exists():
            raise serializers.ValidationError({"class_id": "Teacher token is not enrolled in this class."})
        if attrs["creator"].university_id != attrs["classroom"].course.university_id:
            raise serializers.ValidationError({"creator_id": "Creator belongs to a different university."})
        if ApiActivity.objects.filter(client=client, external_id=attrs["external_id"]).exists():
            return attrs
        requested_files = attrs.get("allowed_files")
        if requested_files is None:
            if not attrs.get("language"):
                raise serializers.ValidationError({"allowed_files": "Select at least one allowed file type."})
            requested_files = [attrs["language"]]
        attrs["allowed_file_records"] = find_allowed_files(
            requested_files, compilable=attrs["exercise_type"] == "compilable"
        )
        attrs["language"] = normalize_allowed_extension(attrs["allowed_file_records"][0].extension)
        return attrs

    def create(self, validated_data):
        client = current_client(self.context)
        existing = ApiActivity.objects.filter(client=client, external_id=validated_data["external_id"]).first()
        if existing:
            return existing

        creator = validated_data.pop("creator")
        classroom = validated_data.pop("classroom")
        allowed_files = validated_data.pop("allowed_file_records")
        exercise_type = validated_data.pop("exercise_type")
        show_before_opening = validated_data.pop("show_before_opening")
        markdown = validated_data.pop("markdown")
        validated_data.pop("allowed_files", None)
        validated_data.pop("creator_id", None)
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
        teacher = self.context["request"].runcodes_teacher
        if not ApiEnrollment.objects.filter(
            classroom=attrs["activity"].classroom,
            participant__legacy_user_email__iexact=teacher.email,
            role=ApiEnrollment.ROLE_TEACHER,
        ).exists():
            raise serializers.ValidationError({"activity_id": "Teacher token is not authorized for this activity."})
        enrollment = ApiEnrollment.objects.filter(
            classroom=attrs["activity"].classroom,
            participant=attrs["participant"],
            role=ApiEnrollment.ROLE_STUDENT,
        ).first()
        if enrollment is None:
            raise serializers.ValidationError({"participant_id": "Participant is not enrolled in this class as student."})
        if Enrollment.objects.filter(id=enrollment.legacy_enrollment_id, banned=True).exists():
            raise serializers.ValidationError({"participant_id": "Participant enrollment is banned."})

        exercise = Exercise.objects.get(id=attrs["activity"].legacy_exercise_id)
        if not is_compilable_exercise(exercise):
            raise serializers.ValidationError(
                {"activity_id": "Simple-file activities do not support automatic correction."}
            )

        uploaded_file = attrs.get("file")
        source_code = attrs.get("source_code")
        filename = attrs.get("filename")
        if not uploaded_file and source_code is None:
            raise serializers.ValidationError({"source_code": "Provide source_code or file."})
        if uploaded_file:
            filename = uploaded_file.name
        if not filename:
            raise serializers.ValidationError({"filename": "filename is required when using source_code."})

        # The portal allows at most 1 MB for a compilable exercise.  Keep the
        # same rule for both multipart uploads and the JSON convenience form.
        content_size = (
            uploaded_file.size
            if uploaded_file is not None
            else len(source_code.encode("utf-8"))
        )
        if content_size > 1_000_000:
            field = "file" if uploaded_file is not None else "source_code"
            raise serializers.ValidationError(
                {field: "Compilable submissions must not exceed 1000000 bytes."}
            )

        # Browsers normally provide only a basename, but never allow a client
        # supplied path to become part of storage metadata or the API response.
        filename = Path(filename).name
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
