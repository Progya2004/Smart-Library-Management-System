"""
fines/forms.py
Forms for recording fine payments and waiving fines with audit trail.
"""
from django import forms
from .models import FinePayment


class FinePaymentForm(forms.ModelForm):
    class Meta:
        model = FinePayment
        fields = ['amount_paid', 'payment_method', 'transaction_reference']
        widgets = {
            'amount_paid': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01'}),
            'payment_method': forms.Select(attrs={'class': 'form-input'}),
            'transaction_reference': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Receipt #, UPI UTR, or bank ref'
            }),
        }

    def __init__(self, *args, **kwargs):
        fine = kwargs.pop('fine', None)
        super().__init__(*args, **kwargs)
        self.fine = fine
        if fine and not self.is_bound:
            self.fields['amount_paid'].initial = fine.balance

    def clean_amount_paid(self):
        amount = self.cleaned_data['amount_paid']
        if amount <= 0 or amount > self.fine.balance:
            raise forms.ValidationError('Enter a positive amount within the remaining balance.')
        return amount


class FineWaiveForm(forms.Form):
    reason = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-input',
            'rows': 3,
            'placeholder': 'Enter justification for waiving fine (e.g. Medical emergency verified by HOD)...'
        }),
        help_text="A clear reason is required for administrative audit purposes."
    )
