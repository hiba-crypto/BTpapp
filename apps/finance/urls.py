from django.urls import path
from .views import (
    CompteBancaireListView, CompteBancaireCreateView, CompteBancaireUpdateView,
    EcritureComptableListView, EcritureComptableCreateView, EcritureValidateView,
    GrandLivreView, ExportFinanceExcelView
)

app_name = 'finance'

urlpatterns = [
    # Comptes bancaires
    path('comptes/', CompteBancaireListView.as_view(), name='compte_list'),
    path('comptes/nouveau/', CompteBancaireCreateView.as_view(), name='compte_create'),
    path('comptes/<int:pk>/modifier/', CompteBancaireUpdateView.as_view(), name='compte_update'),
    
    # Écritures comptables
    path('ecritures/', EcritureComptableListView.as_view(), name='ecriture_list'),
    path('ecritures/nouvelle/', EcritureComptableCreateView.as_view(), name='ecriture_create'),
    path('ecritures/<int:pk>/valider/', EcritureValidateView.as_view(), name='ecriture_validate'),
    
    # Grand livre
    path('grand-livre/', GrandLivreView.as_view(), name='grand_livre'),
    
    # Export
    path('export/excel/', ExportFinanceExcelView.as_view(), name='export_excel'),
]
