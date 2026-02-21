from django import forms
from .models import Contact

class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = ['name', 'email', 'profession', 'message', 'resume']

    def clean_resume(self):
        resume = self.cleaned_data.get('resume')
        if resume:
            # File size check (max 5MB)
            if resume.size > 5 * 1024 * 1024:
                raise forms.ValidationError("File size must be ≤ 5MB.")
            # File extension check
            ext = resume.name.split('.')[-1].lower()
            if ext not in ['pdf', 'doc', 'docx']:
                raise forms.ValidationError("Only PDF, DOC, DOCX files are allowed.")
        return resume