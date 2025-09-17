from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from projectname.permissions import IsOwnerOrManagerOrAdmin, CanApproveLeave
from .models import LeaveRequest
from .serializers import (
    LeaveRequestSerializer, LeaveRequestCreateSerializer, 
    LeaveRequestApprovalSerializer, LeaveRequestListSerializer
)


class LeaveRequestViewSet(viewsets.ModelViewSet):
    permission_classes = [IsOwnerOrManagerOrAdmin]

    def get_serializer_class(self):
        if self.action == 'list':
            return LeaveRequestListSerializer
        elif self.action == 'create':
            return LeaveRequestCreateSerializer
        elif self.action in ['approve', 'reject']:
            return LeaveRequestApprovalSerializer
        return LeaveRequestSerializer

    def get_queryset(self):
        queryset = LeaveRequest.objects.select_related(
            'employee__user', 'employee__department', 'approved_by__user'
        ).all()
        
        # If user is employee, only show their own leave requests
        if self.request.user.role == 'employee':
            queryset = queryset.filter(employee__user=self.request.user)
        
        # Filter by status
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by employee (for managers/admins)
        employee_id = self.request.query_params.get('employee_id', None)
        if employee_id and self.request.user.role in ['admin', 'manager']:
            queryset = queryset.filter(employee_id=employee_id)
        
        # Filter by department (for managers/admins)
        department = self.request.query_params.get('department', None)
        if department and self.request.user.role in ['admin', 'manager']:
            queryset = queryset.filter(employee__department_id=department)
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        
        if start_date:
            queryset = queryset.filter(start_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(end_date__lte=end_date)
        
        # Filter by leave type
        leave_type = self.request.query_params.get('leave_type', None)
        if leave_type:
            queryset = queryset.filter(leave_type=leave_type)
            
        return queryset.order_by('-created_at')

    def create(self, request, *args, **kwargs):
        """Create a new leave request"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leave_request = serializer.save()
        
        return Response(
            LeaveRequestSerializer(leave_request).data, 
            status=status.HTTP_201_CREATED
        )

    def update(self, request, *args, **kwargs):
        """Only allow updating if user owns the request and it's still pending"""
        leave_request = self.get_object()
        
        if request.user.role == 'employee':
            if leave_request.employee.user != request.user:
                return Response(
                    {"error": "You can only update your own leave requests"}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            if leave_request.status != 'pending':
                return Response(
                    {"error": "You can only update pending leave requests"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """Only allow deletion if user owns the request and it's still pending"""
        leave_request = self.get_object()
        
        if request.user.role == 'employee':
            if leave_request.employee.user != request.user:
                return Response(
                    {"error": "You can only delete your own leave requests"}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            if leave_request.status != 'pending':
                return Response(
                    {"error": "You can only delete pending leave requests"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'], permission_classes=[CanApproveLeave])
    def approve(self, request, pk=None):
        """Approve a leave request"""
        leave_request = self.get_object()
        data = {'status': 'approved'}
        
        serializer = LeaveRequestApprovalSerializer(
            leave_request, data=data, partial=True, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        leave_request = serializer.save()
        
        return Response(LeaveRequestSerializer(leave_request).data)

    @action(detail=True, methods=['post'], permission_classes=[CanApproveLeave])
    def reject(self, request, pk=None):
        """Reject a leave request"""
        leave_request = self.get_object()
        data = {
            'status': 'rejected',
            'rejection_reason': request.data.get('rejection_reason', '')
        }
        
        serializer = LeaveRequestApprovalSerializer(
            leave_request, data=data, partial=True, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        leave_request = serializer.save()
        
        return Response(LeaveRequestSerializer(leave_request).data)

    @action(detail=False, methods=['get'])
    def my_requests(self, request):
        """Get current user's leave requests"""
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=request.user)
            
            # Get query parameters for filtering
            status_filter = request.query_params.get('status', None)
            start_date = request.query_params.get('start_date', None)
            end_date = request.query_params.get('end_date', None)
            
            queryset = LeaveRequest.objects.filter(employee=employee)
            
            if status_filter:
                queryset = queryset.filter(status=status_filter)
            if start_date:
                queryset = queryset.filter(start_date__gte=start_date)
            if end_date:
                queryset = queryset.filter(end_date__lte=end_date)
            
            queryset = queryset.order_by('-created_at')
            
            # Paginate the results
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = LeaveRequestSerializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            
            serializer = LeaveRequestSerializer(queryset, many=True)
            return Response(serializer.data)
            
        except EmployeeProfile.DoesNotExist:
            return Response(
                {"error": "Employee profile not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'], permission_classes=[CanApproveLeave])
    def pending_requests(self, request):
        """Get pending leave requests (for managers/admins)"""
        queryset = LeaveRequest.objects.filter(status='pending').select_related(
            'employee__user', 'employee__department'
        ).order_by('-created_at')
        
        # Paginate the results
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = LeaveRequestSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = LeaveRequestSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def leave_balance(self, request):
        """Get leave balance for current user (simplified version)"""
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=request.user)
            
            # Calculate leave taken this year
            current_year = timezone.now().year
            approved_leaves = LeaveRequest.objects.filter(
                employee=employee,
                status='approved',
                start_date__year=current_year
            )
            
            total_days_taken = sum(leave.duration_days for leave in approved_leaves)
            
            # Assuming 20 days annual leave (this could be configurable)
            annual_leave_entitlement = 20
            remaining_days = annual_leave_entitlement - total_days_taken
            
            return Response({
                "annual_entitlement": annual_leave_entitlement,
                "days_taken": total_days_taken,
                "remaining_days": max(0, remaining_days),
                "year": current_year
            })
            
        except EmployeeProfile.DoesNotExist:
            return Response(
                {"error": "Employee profile not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )
