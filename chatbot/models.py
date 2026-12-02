from django.db import models


class Document(models.Model):
    title = models.CharField(max_length=255)

    file = models.FileField(
        upload_to="documents/"
    )

    extracted_text = models.TextField(
        blank=True,
        default="",
    )

    processed = models.BooleanField(
        default=False
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.title

    @property
    def file_extension(self):
        if "." not in self.file.name:
            return ""

        return self.file.name.rsplit(
            ".",
            1
        )[-1].upper()


class ChatMessage(models.Model):
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name="messages",
    )

    question = models.TextField()

    answer = models.TextField(
        blank=True,
        default="",
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.question[:50]