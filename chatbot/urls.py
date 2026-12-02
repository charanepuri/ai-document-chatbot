from django.urls import path

from . import views


urlpatterns = [
    path(
        "",
        views.home,
        name="home",
    ),

    path(
        "upload/",
        views.upload_document,
        name="upload_document",
    ),

    path(
        "ask/",
        views.ask_question,
        name="ask_question",
    ),

    path(
        "delete/<int:document_id>/",
        views.delete_document,
        name="delete_document",
    ),

    path(
        "clear-chat/<int:document_id>/",
        views.clear_chat,
        name="clear_chat",
    ),

    path(
        "export-chat/<int:document_id>/",
        views.export_chat,
        name="export_chat",
    ),

    path(
        "about/",
        views.about,
        name="about",
    ),
]