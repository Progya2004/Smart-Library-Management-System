"""
books/forms.py
Forms for managing Books, Physical Copies, Authors, Publishers, and Categories.
Clean styling, validation, and user feedback.
"""
from django import forms
from .models import Book, BookCopy, Author, Publisher, Category


class AuthorForm(forms.ModelForm):
    class Meta:
        model = Author
        fields = ['name', 'bio']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Robert C. Martin'}),
            'bio': forms.Textarea(attrs={'class': 'form-input', 'rows': 4, 'placeholder': 'Brief biographical note...'}),
        }


class PublisherForm(forms.ModelForm):
    class Meta:
        model = Publisher
        fields = ['name', 'address', 'website']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. O\'Reilly Media'}),
            'address': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. 1005 Gravenstein Highway North, Sebastopol, CA'}),
            'website': forms.URLInput(attrs={'class': 'form-input', 'placeholder': 'https://www.oreilly.com'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Software Engineering'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3, 'placeholder': 'Description of this book category...'}),
        }


class BookForm(forms.ModelForm):
    initial_copies = forms.IntegerField(
        min_value=0,
        initial=1,
        required=False,
        label="Initial Copies to Generate",
        help_text="Optional: automatically generate physical copy barcodes (e.g. ISBN-01, ISBN-02).",
        widget=forms.NumberInput(attrs={'class': 'form-input', 'min': 0, 'max': 50})
    )

    class Meta:
        model = Book
        fields = ['isbn', 'title', 'author', 'publisher', 'category', 'publication_year', 'description']
        widgets = {
            'isbn': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. 978-0132350884'}),
            'title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Clean Code'}),
            'author': forms.Select(attrs={'class': 'form-input'}),
            'publisher': forms.Select(attrs={'class': 'form-input'}),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'publication_year': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': 'e.g. 2008'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 4, 'placeholder': 'Synopsis or summary of the book...'}),
        }

    def clean_isbn(self):
        isbn = self.cleaned_data['isbn'].strip().replace('-', '').replace(' ', '')
        # Check uniqueness excluding self
        qs = Book.objects.filter(isbn=isbn)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A book with this ISBN already exists.')
        return isbn


class BookEditForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['isbn', 'title', 'author', 'publisher', 'category', 'publication_year', 'description']
        widgets = {
            'isbn': forms.TextInput(attrs={'class': 'form-input'}),
            'title': forms.TextInput(attrs={'class': 'form-input'}),
            'author': forms.Select(attrs={'class': 'form-input'}),
            'publisher': forms.Select(attrs={'class': 'form-input'}),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'publication_year': forms.NumberInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 4}),
        }

    def clean_isbn(self):
        isbn = self.cleaned_data['isbn'].strip().replace('-', '').replace(' ', '')
        qs = Book.objects.filter(isbn=isbn)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A book with this ISBN already exists.')
        return isbn


class BookCopyForm(forms.ModelForm):
    class Meta:
        model = BookCopy
        fields = ['copy_code', 'condition', 'is_available']
        widgets = {
            'copy_code': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. BK-001-A'}),
            'condition': forms.Select(attrs={'class': 'form-input'}),
            'is_available': forms.CheckboxInput(attrs={'style': 'margin-right: 8px;'}),
        }

    def clean_copy_code(self):
        code = self.cleaned_data['copy_code'].strip().upper()
        qs = BookCopy.objects.filter(copy_code=code)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('A copy with this barcode/code already exists.')
        return code
