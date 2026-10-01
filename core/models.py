from django.db import models


class LegacyModel(models.Model):
    class Meta:
        abstract = True
        managed = False


class User(LegacyModel):
    email = models.CharField(max_length=255, primary_key=True)
    name = models.CharField(max_length=255)
    password = models.CharField(max_length=40)
    type = models.IntegerField()
    creation = models.DateTimeField()
    confirmed = models.BooleanField()
    university_id = models.IntegerField(null=True)
    identifier = models.CharField(max_length=50, null=True)
    source = models.IntegerField()

    class Meta(LegacyModel.Meta):
        db_table = "users"


class University(LegacyModel):
    id = models.AutoField(primary_key=True)
    abbreviation = models.CharField(max_length=20)
    name = models.CharField(max_length=210)
    student_identifier_text = models.CharField(max_length=40, null=True)
    type = models.IntegerField(default=1)
    state = models.CharField(max_length=5, default="BR")

    class Meta(LegacyModel.Meta):
        db_table = "universities"


class Course(LegacyModel):
    id = models.AutoField(primary_key=True)
    code = models.CharField(max_length=16)
    title = models.CharField(max_length=255)
    university_id = models.IntegerField()

    class Meta(LegacyModel.Meta):
        db_table = "courses"


class Offering(LegacyModel):
    id = models.AutoField(primary_key=True)
    course_id = models.IntegerField()
    year = models.IntegerField()
    term = models.IntegerField()
    classroom = models.CharField(max_length=45, null=True)
    end_date = models.DateField()
    visible_to_enroll = models.BooleanField()
    enrollment_code = models.CharField(max_length=10, null=True)
    max_students = models.IntegerField()
    max_exercises = models.IntegerField()

    class Meta(LegacyModel.Meta):
        db_table = "offerings"


class Enrollment(LegacyModel):
    ROLE_STUDENT = 0
    ROLE_ASSISTANT = 1
    ROLE_PROFESSOR = 2

    id = models.AutoField(primary_key=True)
    offering_id = models.IntegerField()
    user_email = models.CharField(max_length=255)
    role = models.IntegerField()
    banned = models.BooleanField()

    class Meta(LegacyModel.Meta):
        db_table = "enrollments"


class AllowedFile(LegacyModel):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200)
    extension = models.CharField(max_length=20)
    compilable = models.BooleanField(null=True)
    compile_command = models.CharField(max_length=255, null=True)
    run_command = models.CharField(max_length=255, null=True)
    available = models.BooleanField()

    class Meta(LegacyModel.Meta):
        db_table = "allowed_files"


class Exercise(LegacyModel):
    TYPE_COMPILABLE = 0

    id = models.AutoField(primary_key=True)
    offering_id = models.IntegerField()
    title = models.CharField(max_length=255)
    description = models.TextField(null=True)
    deadline = models.DateTimeField()
    user_email = models.CharField(max_length=255)
    type = models.IntegerField()
    open_date = models.DateTimeField(null=True)
    show_before_opening = models.BooleanField(null=True)
    cases_change = models.DateTimeField(null=True)
    removed = models.BooleanField()
    ghost = models.BooleanField()
    real_id = models.IntegerField(null=True)
    public = models.BooleanField()
    markdown = models.BooleanField()

    class Meta(LegacyModel.Meta):
        db_table = "exercises"


class AllowedFilesExercise(LegacyModel):
    id = models.AutoField(primary_key=True)
    exercise_id = models.IntegerField()
    allowed_file_id = models.IntegerField(null=True)

    class Meta(LegacyModel.Meta):
        db_table = "allowed_files_exercises"


class ExerciseCase(LegacyModel):
    id = models.AutoField(primary_key=True)
    exercise_id = models.IntegerField()
    input = models.TextField(null=True)
    input_type = models.IntegerField()
    output = models.TextField(null=True)
    output_type = models.IntegerField()
    show_input = models.BooleanField(null=True)
    show_expected_output = models.BooleanField(null=True)
    maxmemsize = models.IntegerField()
    cputime = models.IntegerField()
    stacksize = models.IntegerField()
    show_user_output = models.BooleanField(null=True)
    file_size = models.IntegerField()
    abs_error = models.FloatField(null=True)
    last_update = models.DateTimeField(null=True)
    input_md5 = models.CharField(max_length=40, null=True)
    output_md5 = models.CharField(max_length=40, null=True)

    class Meta(LegacyModel.Meta):
        db_table = "exercise_cases"


class ExerciseCaseFile(LegacyModel):
    id = models.AutoField(primary_key=True)
    exercise_case_id = models.IntegerField()
    path = models.CharField(max_length=150)
    created_at = models.DateTimeField(null=True)

    class Meta(LegacyModel.Meta):
        db_table = "exercise_case_files"


class ExerciseFile(LegacyModel):
    id = models.AutoField(primary_key=True)
    exercise_id = models.IntegerField()
    path = models.CharField(max_length=150)

    class Meta(LegacyModel.Meta):
        db_table = "exercise_files"


class CompilationFile(LegacyModel):
    id = models.AutoField(primary_key=True)
    exercise_id = models.IntegerField()
    path = models.CharField(max_length=150)

    class Meta(LegacyModel.Meta):
        db_table = "compilation_files"


class Commit(LegacyModel):
    STATUS_IN_QUEUE = 0
    STATUS_COMPILING = 1
    STATUS_COMPILED = 2
    STATUS_RUNNING = 3
    STATUS_UNCOMPLETED = 4
    STATUS_COMPLETED = 5
    STATUS_ERROR = 6
    STATUS_WAITING_MANUAL_FEEDBACK = 7
    STATUS_PLAGIARISM = 8
    STATUS_SERVER_ERROR = 9
    STATUS_RUNNING_ALT = 10
    STATUS_INITIALIZING = 11

    id = models.AutoField(primary_key=True)
    user_email = models.CharField(max_length=255)
    exercise_id = models.IntegerField()
    commit_time = models.DateTimeField()
    status = models.IntegerField()
    hash = models.CharField(max_length=150, null=True)
    corrects = models.IntegerField(null=True)
    score = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    compiled = models.BooleanField(null=True)
    compiled_message = models.TextField(null=True)
    compilation_started = models.DateTimeField(null=True)
    compilation_finished = models.DateTimeField(null=True)
    compiled_signal = models.CharField(max_length=50, null=True)
    compiled_error = models.TextField(null=True)
    ip = models.CharField(max_length=30, null=True)
    aws_key = models.CharField(max_length=150, null=True)

    class Meta(LegacyModel.Meta):
        db_table = "commits"


class CommitExerciseCase(LegacyModel):
    id = models.AutoField(primary_key=True)
    commit_id = models.IntegerField()
    exercise_case_id = models.IntegerField()
    cputime = models.DecimalField(max_digits=15, decimal_places=4)
    memused = models.IntegerField()
    output = models.TextField()
    output_type = models.IntegerField()
    status = models.IntegerField()
    status_message = models.TextField(null=True)
    error = models.TextField()

    class Meta(LegacyModel.Meta):
        db_table = "commits_exercise_cases"


class ApiClient(models.Model):
    name = models.CharField(max_length=255)
    api_key_hash = models.CharField(max_length=64, unique=True)
    active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_clients"


class TeacherPlatformCredential(models.Model):
    """Delegated bearer credential: one Run.codes professor authorizes one API platform."""

    platform = models.ForeignKey(ApiClient, db_column="platform_id", on_delete=models.CASCADE)
    teacher_email = models.CharField(max_length=255, db_index=True)
    label = models.CharField(max_length=255, blank=True)
    token_hash = models.CharField(max_length=64, unique=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "integration_teacher_credentials"
        ordering = ["-created_at"]


class ApiParticipant(models.Model):
    ROLE_STUDENT = "student"
    ROLE_TEACHER = "teacher"

    ROLE_CHOICES = (
        (ROLE_STUDENT, "Student"),
        (ROLE_TEACHER, "Teacher"),
    )

    client = models.ForeignKey(ApiClient, on_delete=models.CASCADE)
    university = models.ForeignKey("ApiUniversity", on_delete=models.PROTECT)
    external_id = models.CharField(max_length=255)
    display_name = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    legacy_user_email = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_participants"
        constraints = [
            models.UniqueConstraint(fields=["client", "external_id"], name="unique_api_participant_per_client"),
        ]


class ApiUniversity(models.Model):
    client = models.ForeignKey(ApiClient, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=255)
    legacy_university_id = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_universities"
        constraints = [
            models.UniqueConstraint(fields=["client", "external_id"], name="unique_api_university_per_client"),
        ]

    @property
    def legacy_university(self):
        return University.objects.get(id=self.legacy_university_id)


class ApiCourse(models.Model):
    client = models.ForeignKey(ApiClient, on_delete=models.CASCADE)
    university = models.ForeignKey(ApiUniversity, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=255)
    legacy_course_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_courses"
        constraints = [
            models.UniqueConstraint(fields=["client", "external_id"], name="unique_api_course_per_client"),
        ]

    @property
    def legacy_course(self):
        return Course.objects.get(id=self.legacy_course_id)


class ApiClass(models.Model):
    client = models.ForeignKey(ApiClient, on_delete=models.CASCADE)
    course = models.ForeignKey(ApiCourse, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=255)
    legacy_offering_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_classes"
        constraints = [
            models.UniqueConstraint(fields=["client", "external_id"], name="unique_api_class_per_client"),
        ]

    @property
    def legacy_offering(self):
        return Offering.objects.get(id=self.legacy_offering_id)


class ApiEnrollment(models.Model):
    ROLE_STUDENT = "student"
    ROLE_ASSISTANT = "assistant"
    ROLE_TEACHER = "teacher"

    ROLE_CHOICES = (
        (ROLE_STUDENT, "Student"),
        (ROLE_ASSISTANT, "Assistant"),
        (ROLE_TEACHER, "Teacher"),
    )

    client = models.ForeignKey(ApiClient, on_delete=models.CASCADE)
    classroom = models.ForeignKey(ApiClass, on_delete=models.CASCADE)
    participant = models.ForeignKey(ApiParticipant, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    legacy_enrollment_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_enrollments"
        constraints = [
            models.UniqueConstraint(
                fields=["classroom", "participant"], name="unique_api_enrollment_per_class_participant"
            ),
        ]


class ApiActivity(models.Model):
    client = models.ForeignKey(ApiClient, on_delete=models.CASCADE)
    classroom = models.ForeignKey(ApiClass, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=255)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    creator = models.ForeignKey(ApiParticipant, null=True, blank=True, on_delete=models.SET_NULL)
    legacy_exercise_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_activities"
        constraints = [
            models.UniqueConstraint(fields=["client", "external_id"], name="unique_api_activity_per_client"),
        ]


class ApiTestCase(models.Model):
    external_id = models.CharField(max_length=255)
    activity = models.ForeignKey(ApiActivity, on_delete=models.CASCADE)
    legacy_exercise_case_id = models.IntegerField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_test_cases"
        unique_together = ("activity", "external_id")


class ApiActivityAttachment(models.Model):
    KIND_STATEMENT = "statement"
    KIND_COMPILATION = "compilation"
    KIND_CHOICES = (
        (KIND_STATEMENT, "Statement attachment"),
        (KIND_COMPILATION, "Compilation file"),
    )

    activity = models.ForeignKey(ApiActivity, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=255)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    filename = models.CharField(max_length=150)
    size_bytes = models.PositiveIntegerField()
    content_sha256 = models.CharField(max_length=64)
    legacy_file_id = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_activity_attachments"
        constraints = [
            models.UniqueConstraint(fields=["activity", "external_id"], name="unique_api_attachment_id_per_activity"),
            models.UniqueConstraint(fields=["activity", "kind", "filename"], name="unique_api_attachment_filename_per_kind"),
        ]


class ApiSubmission(models.Model):
    client = models.ForeignKey(ApiClient, on_delete=models.CASCADE)
    external_id = models.CharField(max_length=255)
    activity = models.ForeignKey(ApiActivity, on_delete=models.CASCADE)
    participant = models.ForeignKey(ApiParticipant, on_delete=models.CASCADE)
    legacy_commit_id = models.IntegerField(unique=True)
    filename = models.CharField(max_length=255)
    content_sha256 = models.CharField(max_length=64, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_submissions"
        constraints = [
            models.UniqueConstraint(fields=["client", "external_id"], name="unique_api_submission_per_client"),
        ]
