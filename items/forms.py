from django import forms
from .models import ItemReport, ClaimRequest
class ItemReportForm(forms.ModelForm):
    class Meta:
        model = ItemReport
        fields = ["title", "item_type", "category", "description", "location", "event_date", "contact_email", "image"]
        widgets = {"event_date": forms.DateInput(attrs={"type": "date"}), "description": forms.Textarea(attrs={"rows": 4})}
    def clean_event_date(self):
        from django.utils import timezone
        value = self.cleaned_data["event_date"]
        if value > timezone.localdate():
            raise forms.ValidationError("The date cannot be in the future.")
        return value
class ClaimRequestForm(forms.ModelForm):
    class Meta:
        model = ClaimRequest
        fields = ["message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 3, "placeholder": "Describe a detail that helps verify this is yours..."})}
