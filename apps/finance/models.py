from django.db import models
from django.contrib.auth.models import User
from encrypted_model_fields.fields import EncryptedCharField
from apps.projects.models import Projet

class CompteComptable(models.Model):
    """
    Plan comptable SCF algérien.
    Exemple: 400000 Fournisseurs, 410000 Clients, 512100 Banque CPA.
    """
    TYPE_COMPTE_CHOICES = (
        ('actif', 'Actif'),
        ('passif', 'Passif'),
        ('charge', 'Charge'),
        ('produit', 'Produit'),
        ('mixte', 'Mixte'),
    )
    numero = models.CharField(max_length=10, unique=True)
    intitule = models.CharField(max_length=200)
    classe = models.PositiveIntegerField() # 1 à 7
    type_compte = models.CharField(max_length=20, choices=TYPE_COMPTE_CHOICES)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.numero} - {self.intitule}"


class CompteBancaire(models.Model):
    """
    Modèle pour gérer les comptes bancaires (Algérie uniquement).
    """
    BANQUE_CHOICES = (
        ('CPA', 'Crédit Populaire d\'Algérie (CPA)'),
        ('BEA', 'Banque Extérieure d\'Algérie (BEA)'),
        ('BNA', 'Banque Nationale d\'Algérie (BNA)'),
        ('BADR', 'Banque de l\'Agriculture et du Développement Rural (BADR)'),
        ('BDL', 'Banque de Développement Local (BDL)'),
        ('CCP_Algerie_Poste', 'CCP Algérie Poste'),
    )
    banque = models.CharField(max_length=50, choices=BANQUE_CHOICES)
    intitule = models.CharField(max_length=200)
    numero_compte = EncryptedCharField(max_length=255) # Chiffré AES-256
    rib = EncryptedCharField(max_length=255)           # Chiffré AES-256
    solde_dzd = models.DecimalField(max_digits=15, decimal_places=2, default=0) # Toujours en DZD
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='comptes_bancaires_crees')

    def __str__(self):
        return f"{self.banque} - {self.intitule}"


class EcritureComptable(models.Model):
    """
    Écritures comptables en partie double.
    """
    STATUT_CHOICES = (
        ('brouillon', 'Brouillon'),
        ('valide', 'Validée'),
        ('lettree', 'Lettrée'),
    )
    reference = models.CharField(max_length=50, unique=True) # auto: ECR-YYYY-XXXX
    date_ecriture = models.DateField()
    libelle = models.CharField(max_length=300)
    compte_debit = models.ForeignKey(CompteComptable, on_delete=models.RESTRICT, related_name='debits')
    compte_credit = models.ForeignKey(CompteComptable, on_delete=models.RESTRICT, related_name='credits')
    montant_dzd = models.DecimalField(max_digits=15, decimal_places=2) # En DZD
    projet = models.ForeignKey(Projet, on_delete=models.SET_NULL, null=True, blank=True)
    piece_justificative = models.FileField(upload_to='finance/pieces/', null=True, blank=True)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='brouillon')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='ecritures_crees')

    def __str__(self):
        return f"{self.reference} - {self.libelle}"
