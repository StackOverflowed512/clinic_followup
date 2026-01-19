import re
from django import forms
from django.utils import timezone
from .models import FollowUp


class FollowUpForm(forms.ModelForm):
    """Form for creating and editing follow-ups with validation."""
    
    class Meta:
        model = FollowUp
        fields = ['patient_name', 'phone', 'language', 'notes', 'due_date', 'status']
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 4}),
        }

    def clean_phone(self):
        """Validate phone number format."""
        phone = self.cleaned_data.get('phone')
        pattern = r'^\+?[\d\s-]{10,15}$'
        if not re.match(pattern, phone):
            raise forms.ValidationError(
                'Phone number must be 10-15 digits, optionally starting with + and may contain spaces or dashes.'
            )
        return phone

    def clean_due_date(self):
        """Ensure due date is not in the past."""
        due_date = self.cleaned_data.get('due_date')
        if due_date and due_date < timezone.now().date():
            raise forms.ValidationError('Due date cannot be in the past.')
        return due_date


class CSVUploadForm(forms.Form):
    """Form for uploading CSV files to import follow-ups."""
    csv_file = forms.FileField(
        label='CSV File',
        help_text='Upload a CSV file with columns: patient_name, phone, language, due_date, notes, status',
        widget=forms.FileInput(attrs={'accept': '.csv'})
    )

