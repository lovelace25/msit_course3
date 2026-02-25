import csv
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.contrib import messages
from django.views.generic import ListView, TemplateView, CreateView, UpdateView, DeleteView,DetailView
from django.urls import reverse_lazy, reverse
from django.db.models import Sum, Count, F, Q
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import CustomCreationForm

from .models import Asset, MaintenanceLog
from .mixins import ManagerOrAdminRequiredMixin

# TOPIC 5: Class-Based Views (CBVs) & TOPIC 4: Aggregation
class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "assets/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Aggregation: Calculate total value of all assets
        total_cost = Asset.objects.aggregate(total=Sum('cost'))['total'] or 0
        context['total_asset_value'] = total_cost

        # Annotation/Count: Assets per type
        context['assets_by_type'] = Asset.objects.values('asset_type').annotate(count=Count('id'))
        
        return context

# TOPIC 3: Optimize SQL Queries
class AssetListView(LoginRequiredMixin, ListView):
    model = Asset
    template_name = "assets/asset_list.html"
    context_object_name = "assets"
    paginate_by = 5  # Display only 5 assets per page

    def get_queryset(self):
        # Optimization: Use select_related to fetch the 'assigned_to' User 
        # in the same query, preventing the N+1 problem.
        queryset = Asset.objects.select_related('assigned_to').all()

        asset_type = self.request.GET.get('asset_type')
        search_query = self.request.GET.get('search')

        if asset_type:
            queryset = queryset.filter(asset_type=asset_type)

        if search_query:
            # Q objects allow us to search for the query in the asset name OR the assigned username
            queryset = queryset.filter(
                Q(name__icontains=search_query) | 
                Q(assigned_to__username__icontains=search_query)
            )
            
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['asset_types'] = Asset.ASSET_TYPES
        
        # Add maintenance statistics for the summary card
        # Calculate total maintenance records across all assets
        total_records = MaintenanceLog.objects.count()
        context['total_maintenance_records'] = total_records
        
        # Calculate total maintenance cost across all assets
        total_cost = MaintenanceLog.objects.aggregate(total=Sum('cost'))['total'] or 0
        context['total_maintenance_cost'] = total_cost
        
        # Count assets that have at least one maintenance record
        assets_with_maintenance = Asset.objects.filter(maintenance_logs__isnull=False).distinct().count()
        context['assets_with_maintenance'] = assets_with_maintenance
        
        # Optional: Get recent maintenance activity
        recent_maintenance = MaintenanceLog.objects.select_related('asset').order_by('-service_date')[:5]
        context['recent_maintenance'] = recent_maintenance
        
        return context
    
class AssetCreateView(ManagerOrAdminRequiredMixin, CreateView):
    model = Asset
    template_name = "assets/asset_form.html"
    fields = ['name', 'asset_type', 'cost', 'assigned_to']
    success_url = reverse_lazy('asset-list')

    def form_valid(self, form):
        print(f"Creating asset: {form.instance.name}")
        return super().form_valid(form)

class AssetUpdateView(ManagerOrAdminRequiredMixin, UpdateView):
    model = Asset
    template_name = 'assets/asset_form.html'
    fields = ['name', 'asset_type', 'cost', 'assigned_to']
    success_url = reverse_lazy('asset-list')

class AssetDeleteView(ManagerOrAdminRequiredMixin, DeleteView):
    model = Asset
    template_name = 'assets/asset_confirm_delete.html'
    success_url = reverse_lazy('asset-list')

class AssetHistoryView(ManagerOrAdminRequiredMixin, ListView):
    template_name = "assets/asset_history.html"
    context_object_name = "history_records"

    def get_queryset(self):
        # Fetch the history specifically for this asset
        asset = get_object_or_404(Asset, pk=self.kwargs['pk'])
        return asset.history.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['asset'] = get_object_or_404(Asset, pk=self.kwargs['pk'])
        return context

class AssetRevertView(ManagerOrAdminRequiredMixin, View):
    """Handles the rollback POST request."""
    def post(self, request, pk, history_id):
        asset = get_object_or_404(Asset, pk=pk)
        historical_record = get_object_or_404(asset.history.model, history_id=history_id)
        
        # Taking the historical state and saving it as the current active state
        historical_record.instance.save()
        
        messages.success(request, f"Asset successfully reverted to state from {historical_record.history_date}.")
        return redirect('asset-history', pk=pk)

class AssetDetailView(LoginRequiredMixin, DetailView):
    """
    View to display asset details and its maintenance history
    URL: /asset/<pk>/
    """
    model = Asset
    template_name = 'assets/asset_detail.html'
    context_object_name = 'asset'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        asset = self.get_object()
        
        # Get maintenance logs for this asset
        maintenance_logs = asset.maintenance_logs.all()
        context['maintenance_logs'] = maintenance_logs
        
        # Calculate total maintenance cost
        total_cost = maintenance_logs.aggregate(total=Sum('cost'))['total'] or 0
        context['total_maintenance_cost'] = total_cost
        
        # Calculate average maintenance cost
        if maintenance_logs.exists():
            context['avg_cost'] = total_cost / maintenance_logs.count()
        else:
            context['avg_cost'] = 0
        
        # Get last maintenance date
        context['last_maintenance'] = maintenance_logs.order_by('-service_date').first()
        
        return context

class MaintenanceCreateView(ManagerOrAdminRequiredMixin, CreateView):
    """
    View to create a new maintenance log for a specific asset
    URL: /asset/<pk>/maintenance/add/
    """
    model = MaintenanceLog
    template_name = 'assets/maintenance_form.html'
    fields = ['service_date', 'description', 'cost']
    
    def dispatch(self, request, *args, **kwargs):
        # Store the asset PK for later use
        self.asset = get_object_or_404(Asset, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['asset'] = self.asset
        context['title'] = f'Add Maintenance Record for {self.asset.name}'
        return context
    
    def form_valid(self, form):
        # Automatically set the asset for this maintenance log
        form.instance.asset = self.asset
        messages.success(self.request, f'Maintenance record added successfully for {self.asset.name}')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('asset-detail', kwargs={'pk': self.asset.pk})

class MaintenanceUpdateView(ManagerOrAdminRequiredMixin, UpdateView):
    """
    View to update an existing maintenance log
    URL: /maintenance/<pk>/update/
    """
    model = MaintenanceLog
    template_name = 'assets/maintenance_form.html'
    fields = ['service_date', 'description', 'cost']
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['asset'] = self.object.asset
        context['title'] = f'Update Maintenance Record for {self.object.asset.name}'
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Maintenance record updated successfully')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('asset-detail', kwargs={'pk': self.object.asset.pk})

class MaintenanceDeleteView(ManagerOrAdminRequiredMixin, DeleteView):
    """
    View to delete a maintenance log
    URL: /maintenance/<pk>/delete/
    """
    model = MaintenanceLog
    template_name = 'assets/maintenance_confirm_delete.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['asset'] = self.object.asset
        return context
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        asset_name = self.object.asset.name
        success_url = self.get_success_url()
        self.object.delete()
        messages.success(request, f'Maintenance record deleted successfully for {asset_name}')
        return redirect(success_url)
    
    def get_success_url(self):
        return reverse('asset-detail', kwargs={'pk': self.object.asset.pk})

class ExportAssetsCSVView(LoginRequiredMixin, View):
    """
    View to export all assets as a CSV file
    URL: /assets/export/csv/
    """
    def get(self, request):
        messages.success(request, "Asset report generated successfully!")
        # Create the HttpResponse object with CSV header
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="asset_report.csv"'
        
        # Create CSV writer
        writer = csv.writer(response)
        
        # Write header row
        writer.writerow(['Asset Name', 'Type', 'Cost', 'Assigned User'])
        
        # Get all assets with select_related to optimize the assigned_to query
        assets = Asset.objects.select_related('assigned_to').all().order_by('name')
        
        # Write data rows
        for asset in assets:
            writer.writerow([
                asset.name,
                asset.get_asset_type_display(),  # Get the display value, not the code
                str(asset.cost),  # Convert Decimal to string for CSV
                asset.assigned_to.username if asset.assigned_to else 'Unassigned'
            ])
        
        return response


class SignUpView(ManagerOrAdminRequiredMixin, CreateView):
    form_class = CustomCreationForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('dashboard')