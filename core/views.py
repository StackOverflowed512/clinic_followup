from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DetailView, View
from django.urls import reverse_lazy
from django.db.models import Count, Q
from .models import FollowUp, PublicViewLog
from .forms import FollowUpForm, CSVUploadForm
import csv
import io
from datetime import datetime


class DashboardView(LoginRequiredMixin, ListView):
    """Dashboard showing all follow-ups for user's clinic with filters."""
    model = FollowUp
    template_name = 'core/dashboard.html'
    context_object_name = 'followups'
    paginate_by = 50

    def get_queryset(self):
        """Filter follow-ups by user's clinic and apply optional filters."""
        queryset = FollowUp.objects.filter(
            clinic=self.request.user.userprofile.clinic
        ).select_related('created_by', 'clinic').annotate(
            view_count=Count('publicviewlog')
        )

        # Status filter
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)

        # Date range filters
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        if date_from:
            queryset = queryset.filter(due_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(due_date__lte=date_to)

        return queryset

    def get_context_data(self, **kwargs):
        """Add summary counts and filter values to context."""
        context = super().get_context_data(**kwargs)
        clinic_followups = FollowUp.objects.filter(
            clinic=self.request.user.userprofile.clinic
        )
        
        context['total_count'] = clinic_followups.count()
        context['pending_count'] = clinic_followups.filter(status='pending').count()
        context['done_count'] = clinic_followups.filter(status='done').count()
        
        # Preserve filter values
        context['filter_status'] = self.request.GET.get('status', '')
        context['filter_date_from'] = self.request.GET.get('date_from', '')
        context['filter_date_to'] = self.request.GET.get('date_to', '')
        
        return context


class CreateFollowUpView(LoginRequiredMixin, CreateView):
    """Create a new follow-up."""
    model = FollowUp
    form_class = FollowUpForm
    template_name = 'core/followup_form.html'
    success_url = reverse_lazy('dashboard')

    def form_valid(self, form):
        """Set clinic and created_by before saving."""
        form.instance.clinic = self.request.user.userprofile.clinic
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Follow-up created successfully!')
        return super().form_valid(form)


class EditFollowUpView(LoginRequiredMixin, UpdateView):
    """Edit an existing follow-up."""
    model = FollowUp
    form_class = FollowUpForm
    template_name = 'core/followup_form.html'
    success_url = reverse_lazy('dashboard')

    def get_queryset(self):
        """Ensure users can only edit follow-ups from their clinic."""
        return FollowUp.objects.filter(clinic=self.request.user.userprofile.clinic)

    def form_valid(self, form):
        messages.success(self.request, 'Follow-up updated successfully!')
        return super().form_valid(form)


class MarkAsDoneView(LoginRequiredMixin, View):
    """Mark a follow-up as done."""
    
    def post(self, request, pk):
        """Update status to done and redirect."""
        followup = get_object_or_404(
            FollowUp,
            pk=pk,
            clinic=request.user.userprofile.clinic
        )
        followup.status = 'done'
        followup.save()
        messages.success(request, f'Follow-up for {followup.patient_name} marked as done!')
        return redirect('dashboard')


class PublicFollowUpView(DetailView):
    """Public page accessible via token, no authentication required."""
    model = FollowUp
    template_name = 'core/public_followup.html'
    context_object_name = 'followup'
    slug_field = 'public_token'
    slug_url_kwarg = 'public_token'

    def get(self, request, *args, **kwargs):
        """Log the view before rendering."""
        response = super().get(request, *args, **kwargs)
        
        # Create view log
        PublicViewLog.objects.create(
            followup=self.object,
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        return response


class CSVUploadView(LoginRequiredMixin, View):
    """Upload and process CSV files to import follow-ups."""
    
    def get(self, request):
        """Display the upload form."""
        form = CSVUploadForm()
        return render(request, 'core/csv_upload.html', {'form': form})
    
    def post(self, request):
        """Process the uploaded CSV file."""
        form = CSVUploadForm(request.POST, request.FILES)
        
        if not form.is_valid():
            return render(request, 'core/csv_upload.html', {'form': form})
        
        csv_file = request.FILES['csv_file']
        
        # Validate file extension
        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'File must be a CSV file.')
            return render(request, 'core/csv_upload.html', {'form': form})
        
        # Get user's clinic
        clinic = request.user.userprofile.clinic
        
        created_count = 0
        skipped_count = 0
        errors = []
        
        try:
            # Decode and read CSV
            decoded_file = csv_file.read().decode('utf-8')
            io_string = io.StringIO(decoded_file)
            reader = csv.DictReader(io_string)
            
            for row_num, row in enumerate(reader, start=2):
                try:
                    # Validate required fields
                    required_fields = ['patient_name', 'phone', 'language', 'due_date']
                    missing_fields = [field for field in required_fields if not row.get(field)]
                    
                    if missing_fields:
                        errors.append(f'Row {row_num}: Missing fields: {", ".join(missing_fields)}')
                        skipped_count += 1
                        continue
                    
                    # Parse due date
                    try:
                        due_date = datetime.strptime(row['due_date'], '%Y-%m-%d').date()
                    except ValueError:
                        errors.append(f'Row {row_num}: Invalid date format (use YYYY-MM-DD)')
                        skipped_count += 1
                        continue
                    
                    # Validate language
                    if row['language'] not in ['en', 'hi']:
                        errors.append(f'Row {row_num}: Invalid language (use "en" or "hi")')
                        skipped_count += 1
                        continue
                    
                    # Create follow-up
                    FollowUp.objects.create(
                        clinic=clinic,
                        created_by=request.user,
                        patient_name=row['patient_name'],
                        phone=row['phone'],
                        language=row['language'],
                        notes=row.get('notes', ''),
                        due_date=due_date,
                        status=row.get('status', 'pending')
                    )
                    created_count += 1
                    
                except Exception as e:
                    errors.append(f'Row {row_num}: {str(e)}')
                    skipped_count += 1
            
            # Show summary
            if created_count > 0:
                messages.success(request, f'Successfully imported {created_count} follow-ups!')
            if skipped_count > 0:
                messages.warning(request, f'Skipped {skipped_count} rows due to errors.')
            
            # Show detailed errors if any
            if errors and len(errors) <= 10:
                for error in errors:
                    messages.error(request, error)
            elif errors:
                messages.error(request, f'{len(errors)} errors occurred. First 10 shown above.')
            
            if created_count > 0:
                return redirect('dashboard')
                
        except Exception as e:
            messages.error(request, f'Error processing CSV file: {str(e)}')
        
        return render(request, 'core/csv_upload.html', {'form': form})

