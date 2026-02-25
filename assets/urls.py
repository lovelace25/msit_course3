from django.urls import path
from .views import (
    DashboardView, 
    AssetListView, 
    AssetCreateView, 
    SignUpView, 
    AssetUpdateView,
    AssetDeleteView,
    AssetHistoryView, 
    AssetRevertView,
    AssetDetailView,
    MaintenanceCreateView,
    MaintenanceUpdateView,
    MaintenanceDeleteView,
    ExportAssetsCSVView

)

urlpatterns = [
    path('', DashboardView.as_view(), name='dashboard'),
    path('list/', AssetListView.as_view(), name='asset-list'),
    path('create/', AssetCreateView.as_view(), name='asset-create'),
    path('update/<int:pk>/', AssetUpdateView.as_view(), name='asset-update'),
    path('delete/<int:pk>/', AssetDeleteView.as_view(), name='asset-delete'),
    path('register/', SignUpView.as_view(), name='register'),
    path('<int:pk>/history/', AssetHistoryView.as_view(), name='asset-history'),
    path('<int:pk>/history/<int:history_id>/revert/', AssetRevertView.as_view(), name='asset-revert'),
    path('asset/<int:pk>/', AssetDetailView.as_view(), name='asset-detail'),
    path('asset/<int:pk>/maintenance/add/', MaintenanceCreateView.as_view(), name='maintenance-add'),
    path('maintenance/<int:pk>/update/', MaintenanceUpdateView.as_view(), name='maintenance-update'),
    path('maintenance/<int:pk>/delete/', MaintenanceDeleteView.as_view(), name='maintenance-delete'),
    path('assets/export/csv/', ExportAssetsCSVView.as_view(), name='export-assets-csv')

]