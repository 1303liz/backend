from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from projectname.permissions import IsReadOnlyOrManagerOrAdmin, CanManageEmployees
from .models import Department, EmployeeProfile
from .serializers import DepartmentSerializer, EmployeeProfileSerializer, EmployeeListSerializer


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsReadOnlyOrManagerOrAdmin]

    def get_queryset(self):
        queryset = Department.objects.all()
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(name__icontains=search)
        return queryset


class EmployeeProfileViewSet(viewsets.ModelViewSet):
    queryset = EmployeeProfile.objects.select_related('user', 'department').all()
    permission_classes = [IsReadOnlyOrManagerOrAdmin]

    def get_serializer_class(self):
        if self.action == 'list':
            return EmployeeListSerializer
        return EmployeeProfileSerializer

    def get_queryset(self):
        queryset = EmployeeProfile.objects.select_related('user', 'department').all()
        
        # If user is employee, only show their own profile in detail views
        if self.request.user.role == 'employee' and self.action in ['retrieve', 'update', 'partial_update', 'destroy']:
            queryset = queryset.filter(user=self.request.user)
        
        # Filter by department
        department = self.request.query_params.get('department', None)
        if department:
            queryset = queryset.filter(department_id=department)
        
        # Search by name or position
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(user__first_name__icontains=search) |
                Q(user__last_name__icontains=search) |
                Q(position__icontains=search)
            )
        
        # Filter by role
        role = self.request.query_params.get('role', None)
        if role:
            queryset = queryset.filter(user__role=role)
            
        return queryset

    @action(detail=True, methods=['get'])
    def profile(self, request, pk=None):
        """Get detailed employee profile"""
        employee = self.get_object()
        
        # Check permissions for employee users
        if request.user.role == 'employee' and employee.user != request.user:
            return Response(
                {"error": "You can only view your own profile"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = EmployeeProfileSerializer(employee)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def my_profile(self, request):
        """Get current user's employee profile"""
        try:
            employee = EmployeeProfile.objects.select_related('user', 'department').get(user=request.user)
            serializer = EmployeeProfileSerializer(employee)
            return Response(serializer.data)
        except EmployeeProfile.DoesNotExist:
            return Response(
                {"error": "Employee profile not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )
