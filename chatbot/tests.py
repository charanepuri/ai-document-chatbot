import tempfile
from pathlib import Path
from unittest.mock import patch

import pymupdf
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from docx import Document as DocxDocument

from .models import ChatMessage, Document
from .services.document_processor import (
    DocumentProcessingError,
    extract_document_text,
)
from .services.gemini_service import (
    GeminiServiceError,
    generate_document_answer,
)


class DocumentProcessorTests(TestCase):
    def test_extract_docx_includes_paragraphs_and_tables(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            docx_path = Path(tmpdir) / "sample.docx"
            doc = DocxDocument()
            doc.add_paragraph("Intro paragraph")
            table = doc.add_table(rows=2, cols=2)
            table.cell(0, 0).text = "Header A"
            table.cell(0, 1).text = "Header B"
            table.cell(1, 0).text = "Val 1"
            table.cell(1, 1).text = "Val 2"
            doc.save(docx_path)

            text = extract_document_text(str(docx_path))

        self.assertIn("Intro paragraph", text)
        self.assertIn("Header A | Header B", text)
        self.assertIn("Val 1 | Val 2", text)

    def test_extract_pdf_text(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = Path(tmpdir) / "sample.pdf"
            pdf = pymupdf.open()
            page = pdf.new_page()
            page.insert_text((72, 72), "Hello PDF world")
            pdf.save(pdf_path)
            pdf.close()

            text = extract_document_text(str(pdf_path))

        self.assertIn("Hello PDF world", text)

    def test_extract_json_and_csv_and_unsupported(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "data.json"
            json_path.write_text('{"key": "value"}', encoding="utf-8")
            self.assertIn('"key": "value"', extract_document_text(str(json_path)))

            csv_path = Path(tmpdir) / "data.csv"
            csv_path.write_text("col1,col2\na,b\n", encoding="utf-8")
            self.assertEqual(extract_document_text(str(csv_path)), "col1 | col2\na | b")

            bad_path = Path(tmpdir) / "file.exe"
            bad_path.write_text("binary", encoding="utf-8")
            with self.assertRaises(DocumentProcessingError):
                extract_document_text(str(bad_path))


class ChatbotViewsTests(TestCase):
    def setUp(self):
        self.temp_media = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_media.cleanup)
        self.override = override_settings(MEDIA_ROOT=self.temp_media.name)
        self.override.enable()
        self.addCleanup(self.override.disable)

    def test_upload_sets_title_and_redirects_to_document(self):
        uploaded = SimpleUploadedFile(
            "notes.txt",
            b"Django project notes.",
            content_type="text/plain",
        )
        response = self.client.post(
            reverse("upload_document"),
            {"file": uploaded},
        )

        document = Document.objects.get()
        self.assertEqual(document.title, "notes.txt")
        self.assertTrue(document.processed)
        self.assertEqual(document.extracted_text, "Django project notes.")
        self.assertRedirects(
            response,
            f"{reverse('home')}?doc={document.id}&uploaded=1",
        )

    def test_upload_empty_text_cleans_up_db_and_file(self):
        uploaded = SimpleUploadedFile(
            "blank.txt",
            b"   \n\t  ",
            content_type="text/plain",
        )
        response = self.client.post(
            reverse("upload_document"),
            {"file": uploaded},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Document.objects.count(), 0)
        docs_dir = Path(self.temp_media.name) / "documents"
        remaining_files = list(docs_dir.glob("*")) if docs_dir.exists() else []
        self.assertEqual(remaining_files, [])
        self.assertContains(
            response,
            "No readable text was found in this document.",
        )

    def test_home_new_param_shows_upload_form(self):
        Document.objects.create(
            title="existing.txt",
            file="documents/existing.txt",
            extracted_text="hello",
            processed=True,
        )

        default_resp = self.client.get(reverse("home"))
        self.assertContains(default_resp, "existing.txt")
        self.assertContains(default_resp, f"{reverse('home')}?new=1")

        new_resp = self.client.get(f"{reverse('home')}?new=1")
        self.assertContains(new_resp, "Upload Your Document")
        self.assertNotContains(new_resp, "Ask About Your Document")

    @patch("chatbot.views.generate_document_answer")
    def test_ask_question_persists_multi_turn_history(self, mock_generate):
        mock_generate.side_effect = ["First answer", "Second answer"]
        doc = Document.objects.create(
            title="guide.txt",
            file="documents/guide.txt",
            extracted_text="Some guide text.",
            processed=True,
        )

        resp1 = self.client.post(
            reverse("ask_question"),
            {"document_id": doc.id, "query": "First question?"},
        )
        self.assertRedirects(resp1, f"{reverse('home')}?doc={doc.id}")

        resp2 = self.client.post(
            reverse("ask_question"),
            {"document_id": doc.id, "query": "Second question?"},
        )
        self.assertRedirects(resp2, f"{reverse('home')}?doc={doc.id}")

        self.assertEqual(ChatMessage.objects.filter(document=doc).count(), 2)

        page = self.client.get(f"{reverse('home')}?doc={doc.id}")
        self.assertContains(page, "First question?")
        self.assertContains(page, "First answer")
        self.assertContains(page, "Second question?")
        self.assertContains(page, "Second answer")

    def test_ask_question_invalid_document_id_shows_error(self):
        response = self.client.post(
            reverse("ask_question"),
            {"document_id": "invalid", "query": "Hello?"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "The selected document could not be found.",
        )

    def test_home_renders_footer_content(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'rel="icon"')
        self.assertContains(response, "AI%20Document%20Chatbot.png")
        self.assertContains(response, 'class="footer-logo"')
        self.assertContains(response, "Built by Epuri Charan Teja")
        self.assertNotContains(response, "Live Demo")
        self.assertContains(
            response,
            "https://github.com/charanepuri/ai-document-chatbot",
        )
        self.assertContains(
            response,
            "AI_Document_Chatbot_Documentation.pdf",
        )
        self.assertContains(response, "https://github.com/charanepuri")
        self.assertContains(
            response,
            "https://www.linkedin.com/in/charan-teja-972aa9231",
        )
        self.assertContains(
            response,
            "https://portfolio-site-django.onrender.com",
        )
        self.assertContains(
            response,
            "https://charan-react-portfolio.vercel.app",
        )

    def test_about_page_renders_all_sections(self):
        response = self.client.get(reverse("about"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Project Overview")
        self.assertContains(response, "Our Mission")
        self.assertContains(response, "Key Features")
        self.assertContains(response, "Project Information")
        self.assertContains(
            response,
            "Everything you need to know about the project.",
        )
        self.assertContains(response, "Meet the Developer")
        self.assertContains(response, "Epuri Charan Teja")
        self.assertContains(response, "Aspiring Full Stack Developer")
        self.assertContains(response, "Core Skills")
        self.assertContains(
            response,
            "https://portfolio-site-django.onrender.com/",
        )

    def test_delete_document_removes_record_and_file(self):
        uploaded = SimpleUploadedFile(
            "remove_me.pdf",
            b"%PDF-1.4\n%fake",
            content_type="application/pdf",
        )
        doc = Document.objects.create(
            title="remove_me.pdf",
            file=uploaded,
            extracted_text="PDF content",
            processed=True,
        )
        ChatMessage.objects.create(
            document=doc,
            question="Q1",
            answer="A1",
        )
        file_path = Path(doc.file.path)
        self.assertTrue(file_path.exists())

        home_resp = self.client.get(f"{reverse('home')}?doc={doc.id}")
        self.assertContains(home_resp, "Remove Document")
        self.assertContains(
            home_resp,
            reverse("delete_document", args=[doc.id]),
        )

        del_resp = self.client.post(
            reverse("delete_document", args=[doc.id]),
        )
        self.assertRedirects(
            del_resp,
            f"{reverse('home')}?new=1&removed=1",
        )
        self.assertEqual(Document.objects.count(), 0)
        self.assertEqual(ChatMessage.objects.count(), 0)
        self.assertFalse(file_path.exists())

        follow_resp = self.client.get(f"{reverse('home')}?new=1&removed=1")
        self.assertContains(follow_resp, "Document removed successfully")

    def test_document_switcher_and_stats_render(self):
        doc1 = Document.objects.create(
            title="first.txt",
            file="documents/first.txt",
            extracted_text="one two three\nfour five",
            processed=True,
        )
        doc2 = Document.objects.create(
            title="second.txt",
            file="documents/second.txt",
            extracted_text="alpha beta gamma",
            processed=True,
        )

        resp = self.client.get(f"{reverse('home')}?doc={doc1.id}")
        self.assertContains(resp, "first.txt")
        self.assertContains(resp, "second.txt")
        self.assertContains(resp, "5 words")
        self.assertContains(resp, "2 lines")
        self.assertContains(resp, "Extracted Document Content")
        self.assertContains(resp, f"?doc={doc2.id}")

    def test_clear_chat_and_export_chat(self):
        doc = Document.objects.create(
            title="Report Notes.txt",
            file="documents/report.txt",
            extracted_text="Annual revenue grew 20 percent.",
            processed=True,
        )
        ChatMessage.objects.create(
            document=doc,
            question="How much did revenue grow?",
            answer="Revenue grew 20 percent.",
        )

        export_resp = self.client.get(reverse("export_chat", args=[doc.id]))
        self.assertEqual(export_resp.status_code, 200)
        self.assertIn(
            'attachment; filename="report-notestxt-chat.md"',
            export_resp["Content-Disposition"],
        )
        self.assertContains(export_resp, "How much did revenue grow?")
        self.assertContains(export_resp, "Revenue grew 20 percent.")

        clear_resp = self.client.post(reverse("clear_chat", args=[doc.id]))
        self.assertRedirects(
            clear_resp,
            f"{reverse('home')}?doc={doc.id}&cleared=1",
        )
        self.assertEqual(ChatMessage.objects.filter(document=doc).count(), 0)
        self.assertTrue(Document.objects.filter(id=doc.id).exists())


class GeminiServiceTests(TestCase):
    @override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="gemini-3.5-flash-lite")
    @patch("chatbot.services.gemini_service.genai.Client")
    def test_api_error_surfaces_status_and_message(self, mock_client_cls):
        from google.genai import errors as genai_errors

        mock_client = mock_client_cls.return_value
        mock_client.models.generate_content.side_effect = genai_errors.ClientError(
            404,
            {"error": {"code": 404, "message": "Model not found"}},
        )

        with self.assertRaises(GeminiServiceError) as ctx:
            generate_document_answer("doc text", "question?")

        self.assertIn("404", str(ctx.exception))
        self.assertIn("Model not found", str(ctx.exception))
