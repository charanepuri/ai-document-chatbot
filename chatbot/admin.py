from django.contrib import admin

from .models import (
    ChatMessage,
    Document,
)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "file_extension",
        "processed",
        "uploaded_at",
    )

    list_filter = (
        "processed",
        "uploaded_at",
    )

    search_fields = (
        "title",
        "extracted_text",
    )

    readonly_fields = (
        "extracted_text",
        "uploaded_at",
    )

    ordering = (
        "-uploaded_at",
    )


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):

    list_display = (
        "document",
        "question_preview",
        "created_at",
    )

    list_filter = (
        "created_at",
    )

    search_fields = (
        "question",
        "answer",
    )

    readonly_fields = (
        "created_at",
    )

    ordering = (
        "-created_at",
    )

    @admin.display(
        description="Question"
    )
    def question_preview(self, obj):
        return obj.question[:70]