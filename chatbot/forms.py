from pathlib import Path

from django import forms

from .models import Document


class DocumentUploadForm(forms.ModelForm):

    class Meta:
        model = Document
        fields = ["file"]

        widgets = {
            "file": forms.ClearableFileInput(
                attrs={
                    "accept": (
                        ".pdf,.txt,.docx,.csv,.json,"
                        ".md,.py,.js,.jsx,.ts,.tsx,"
                        ".html,.css,.xml,.yaml,.yml,"
                        ".sql,.log"
                    ),
                }
            )
        }

    def clean_file(self):
        uploaded_file = self.cleaned_data["file"]

        max_size = 10 * 1024 * 1024

        if uploaded_file.size > max_size:
            raise forms.ValidationError(
                "File size must be 10 MB or less."
            )

        supported_extensions = {
            ".pdf",
            ".txt",
            ".docx",
            ".csv",
            ".json",
            ".md",
            ".py",
            ".js",
            ".jsx",
            ".ts",
            ".tsx",
            ".html",
            ".css",
            ".xml",
            ".yaml",
            ".yml",
            ".sql",
            ".log",
        }

        extension = Path(
            uploaded_file.name
        ).suffix.lower()

        if extension not in supported_extensions:
            raise forms.ValidationError(
                "This file type is not supported."
            )

        return uploaded_file

    def save(self, commit=True):
        """Populate document title from the uploaded filename if unset."""
        instance = super().save(commit=False)
        uploaded_file = self.cleaned_data.get("file")

        if not instance.title and uploaded_file:
            instance.title = Path(uploaded_file.name).name[:255]

        if commit:
            instance.save()

        return instance


class QueryForm(forms.Form):

    query = forms.CharField(
        max_length=5000,
        required=True,
        widget=forms.Textarea(
            attrs={
                "rows": 5,
                "placeholder": (
                    "Ask something about your document..."
                ),
            }
        ),
    )

    def clean_query(self):
        query = self.cleaned_data["query"].strip()

        if not query:
            raise forms.ValidationError(
                "Please enter a question."
            )

        return query