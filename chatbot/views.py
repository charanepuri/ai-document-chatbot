from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.text import slugify

from .forms import (
    DocumentUploadForm,
    QueryForm,
)
from .models import (
    ChatMessage,
    Document,
)
from .services.document_processor import (
    DocumentProcessingError,
    extract_document_text,
)
from .services.gemini_service import (
    GeminiServiceError,
    generate_document_answer,
)


def _get_document_messages(document):
    """Return ordered chat history for the given document."""
    if not document:
        return []
    return document.messages.order_by("created_at")


def _get_processed_documents():
    """Return all processed documents with message counts, newest first."""
    return (
        Document.objects.filter(processed=True)
        .annotate(message_count=Count("messages"))
        .order_by("-uploaded_at")
    )


def _build_document_stats(text):
    """Compute basic readability metrics for extracted document text."""
    if not text:
        return None
    words = text.split()
    word_count = len(words)
    char_count = len(text)
    line_count = len(text.splitlines())
    reading_minutes = max(1, round(word_count / 200)) if word_count else 0
    return {
        "word_count": word_count,
        "char_count": char_count,
        "line_count": line_count,
        "reading_minutes": reading_minutes,
    }


def _delete_document_and_file(document):
    """Remove both the stored file and database record for a document."""
    if document.file:
        document.file.delete(save=False)
    document.delete()


def home(request):
    documents = _get_processed_documents()

    if request.GET.get("new") == "1":
        document = None
    elif request.GET.get("doc"):
        try:
            doc_id = int(request.GET["doc"])
            document = Document.objects.filter(
                id=doc_id,
                processed=True,
            ).first()
        except (ValueError, TypeError):
            document = None
    else:
        document = documents.first()

    return render(
        request,
        "chatbot/home.html",
        {
            "form": DocumentUploadForm(),
            "query_form": QueryForm(),
            "document": document,
            "documents": documents,
            "doc_stats": _build_document_stats(
                document.extracted_text if document else ""
            ),
            "chat_messages": _get_document_messages(document),
            "success": request.GET.get("uploaded") == "1",
            "removed": request.GET.get("removed") == "1",
            "cleared": request.GET.get("cleared") == "1",
        },
    )


def about(request):
    return render(request, "chatbot/about.html")


def upload_document(request):
    if request.method != "POST":
        return redirect("home")

    form = DocumentUploadForm(
        request.POST,
        request.FILES,
    )

    if not form.is_valid():
        return render(
            request,
            "chatbot/home.html",
            {
                "form": form,
                "query_form": QueryForm(),
                "documents": _get_processed_documents(),
            },
        )

    document = form.save()

    try:
        extracted_text = extract_document_text(
            document.file.path
        )

        if not extracted_text.strip():
            _delete_document_and_file(document)
            form.add_error(
                "file",
                "No readable text was found in this document.",
            )
            return render(
                request,
                "chatbot/home.html",
                {
                    "form": form,
                    "query_form": QueryForm(),
                    "documents": _get_processed_documents(),
                },
            )

        document.extracted_text = extracted_text
        document.processed = True
        document.save(
            update_fields=[
                "extracted_text",
                "processed",
            ]
        )

    except DocumentProcessingError as error:
        _delete_document_and_file(document)
        form.add_error(
            "file",
            str(error),
        )
        return render(
            request,
            "chatbot/home.html",
            {
                "form": form,
                "query_form": QueryForm(),
                "documents": _get_processed_documents(),
            },
        )

    return redirect(
        f"{reverse('home')}?doc={document.id}&uploaded=1"
    )


def ask_question(request):
    if request.method != "POST":
        return redirect("home")

    document_id = request.POST.get("document_id")

    try:
        document = Document.objects.get(
            id=int(document_id),
            processed=True,
        )
    except (Document.DoesNotExist, ValueError, TypeError):
        return render(
            request,
            "chatbot/home.html",
            {
                "form": DocumentUploadForm(),
                "query_form": QueryForm(),
                "documents": _get_processed_documents(),
                "error": (
                    "The selected document could "
                    "not be found."
                ),
            },
        )

    query_form = QueryForm(request.POST)

    if not query_form.is_valid():
        return render(
            request,
            "chatbot/home.html",
            {
                "form": DocumentUploadForm(),
                "query_form": query_form,
                "document": document,
                "documents": _get_processed_documents(),
                "doc_stats": _build_document_stats(document.extracted_text),
                "chat_messages": _get_document_messages(document),
            },
        )

    query = query_form.cleaned_data["query"]

    try:
        answer = generate_document_answer(
            document_text=document.extracted_text,
            user_query=query,
        )
    except GeminiServiceError as error:
        return render(
            request,
            "chatbot/home.html",
            {
                "form": DocumentUploadForm(),
                "query_form": query_form,
                "document": document,
                "documents": _get_processed_documents(),
                "doc_stats": _build_document_stats(document.extracted_text),
                "chat_messages": _get_document_messages(document),
                "error": str(error),
            },
        )

    ChatMessage.objects.create(
        document=document,
        question=query,
        answer=answer,
    )

    return redirect(
        f"{reverse('home')}?doc={document.id}"
    )


def delete_document(request, document_id):
    if request.method != "POST":
        return redirect("home")

    document = Document.objects.filter(id=document_id).first()

    if document:
        _delete_document_and_file(document)

    return redirect(
        f"{reverse('home')}?new=1&removed=1"
    )


def clear_chat(request, document_id):
    if request.method != "POST":
        return redirect("home")

    document = get_object_or_404(
        Document,
        id=document_id,
        processed=True,
    )
    document.messages.all().delete()

    return redirect(
        f"{reverse('home')}?doc={document.id}&cleared=1"
    )


def export_chat(request, document_id):
    document = get_object_or_404(
        Document,
        id=document_id,
        processed=True,
    )
    chat_messages = _get_document_messages(document)
    stats = _build_document_stats(document.extracted_text)

    lines = [
        f"# Chat Transcript: {document.title or 'Document'}",
        "",
        f"- **Format:** {document.file_extension or 'TEXT'}",
    ]
    if stats:
        lines.append(
            f"- **Size:** {stats['word_count']} words "
            f"(~{stats['reading_minutes']} min read)"
        )
    lines.extend(["", "---", ""])

    if not chat_messages:
        lines.append("_No conversation messages recorded yet._")
    else:
        for index, msg in enumerate(chat_messages, start=1):
            lines.extend([
                f"### Q{index}: {msg.question}",
                "",
                msg.answer,
                "",
                "---",
                "",
            ])

    safe_name = slugify(document.title) or f"document-{document.id}"
    response = HttpResponse(
        "\n".join(lines),
        content_type="text/markdown; charset=utf-8",
    )
    response["Content-Disposition"] = (
        f'attachment; filename="{safe_name}-chat.md"'
    )
    return response