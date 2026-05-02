from django import forms
from .models import CompteBancaire, EcritureComptable, CompteComptable
from apps.projects.models import Projet

class CompteBancaireForm(forms.ModelForm):
    class Meta:
        model = CompteBancaire
        fields = ['banque', 'intitule', 'numero_compte', 'rib', 'solde_dzd']
        widgets = {
            'banque': forms.Select(attrs={'class': 'form-select'}),
            'intitule': forms.TextInput(attrs={'class': 'form-control'}),
            'numero_compte': forms.TextInput(attrs={'class': 'form-control'}),
            'rib': forms.TextInput(attrs={'class': 'form-control'}),
            'solde_dzd': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def clean_solde_dzd(self):
        solde = self.cleaned_data.get('solde_dzd')
        # Django ModelForm with DecimalField automatically returns Decimal
        if solde is None:
            raise forms.ValidationError("Le solde DZD est obligatoire et doit être un nombre décimal valide.")
        return solde

class EcritureComptableForm(forms.ModelForm):
    class Meta:
        model = EcritureComptable
        fields = ['date_ecriture', 'libelle', 'compte_debit', 'compte_credit', 'montant_dzd', 'projet', 'piece_justificative']
        widgets = {
            'date_ecriture': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'libelle': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'compte_debit': forms.Select(attrs={'class': 'form-select'}),
            'compte_credit': forms.Select(attrs={'class': 'form-select'}),
            'montant_dzd': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'projet': forms.Select(attrs={'class': 'form-select'}),
            'piece_justificative': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Group accounts by class or format nicely
        self.fields['compte_debit'].queryset = CompteComptable.objects.filter(is_active=True).order_by('numero')
        self.fields['compte_credit'].queryset = CompteComptable.objects.filter(is_active=True).order_by('numero')

    def clean(self):
        cleaned_data = super().clean()
        compte_debit = cleaned_data.get('compte_debit')
        compte_credit = cleaned_data.get('compte_credit')
        montant_dzd = cleaned_data.get('montant_dzd')

        if compte_debit and compte_credit and compte_debit == compte_credit:
            raise forms.ValidationError("Le compte débit doit être différent du compte crédit.")

        if montant_dzd is not None and montant_dzd <= 0:
            raise forms.ValidationError("Le montant DZD doit être strictement supérieur à 0.")

        return cleaned_data

class FiltreEcritureForm(forms.Form):
    date_debut = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))
    date_fin = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))
    compte = forms.ModelChoiceField(queryset=CompteComptable.objects.filter(is_active=True), required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    statut = forms.ChoiceField(choices=[('', 'Tous')] + list(EcritureComptable.STATUT_CHOICES), required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    projet = forms.ModelChoiceField(queryset=Projet.objects.all(), required=False, widget=forms.Select(attrs={'class': 'form-select'}))
