from django.urls import path
from .views import DashboardRHView, EmployeListView, EmployeDetailView, ExportEmployeExcelView, BulletinPaiePDFView

app_name = 'employees'

urlpatterns = [
    path('dashboard/', DashboardRHView.as_view(), name='dashboard'),
    path('', EmployeListView.as_view(), name='employee_list'),
    path('export/', ExportEmployeExcelView.as_view(), name='employee_export'),
    path('<int:pk>/', EmployeDetailView.as_view(), name='employee_detail'),
    path('<int:pk>/bulletin/<int:mois>/<int:annee>/', BulletinPaiePDFView.as_view(), name='bulletin_pdf'),
]
