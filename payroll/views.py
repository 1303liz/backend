from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Count, Q
from django.db import transaction
from django.utils import timezone
from projectname.permissions import IsOwnerOrManagerOrAdmin, CanManagePayroll
from .models import Payroll, PayrollSummary
from .serializers import (
    PayrollSerializer, PayrollCreateSerializer, PayrollListSerializer,
    PayrollGenerateSerializer, PayrollSummarySerializer
)


class PayrollViewSet(viewsets.ModelViewSet):
    permission_classes = [IsOwnerOrManagerOrAdmin]

    def get_serializer_class(self):
        if self.action == 'list':
            return PayrollListSerializer
        elif self.action == 'create':
            return PayrollCreateSerializer
        elif self.action == 'generate_payroll':
            return PayrollGenerateSerializer
        return PayrollSerializer

    def get_queryset(self):
        queryset = Payroll.objects.select_related('employee__user', 'employee__department').all()
        
        # If user is employee, only show their own payroll
        if self.request.user.role == 'employee':
            queryset = queryset.filter(employee__user=self.request.user)
        
        # Filter by month and year
        month = self.request.query_params.get('month', None)
        year = self.request.query_params.get('year', None)
        
        if month:
            queryset = queryset.filter(month=month)
        if year:
            queryset = queryset.filter(year=year)
        
        # Filter by employee (for managers/admins)
        employee_id = self.request.query_params.get('employee_id', None)
        if employee_id and self.request.user.role in ['admin', 'manager']:
            queryset = queryset.filter(employee_id=employee_id)
        
        # Filter by department (for managers/admins)
        department = self.request.query_params.get('department', None)
        if department and self.request.user.role in ['admin', 'manager']:
            queryset = queryset.filter(employee__department_id=department)
            
        return queryset.order_by('-year', '-month', 'employee__user__last_name')

    def create(self, request, *args, **kwargs):
        """Create individual payroll record"""
        if request.user.role not in ['admin', 'manager']:
            return Response(
                {"error": "Only admins and managers can create payroll records"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payroll = serializer.save()
        
        return Response(
            PayrollSerializer(payroll).data, 
            status=status.HTTP_201_CREATED
        )

    def update(self, request, *args, **kwargs):
        """Only managers and admins can update payroll records"""
        if request.user.role not in ['admin', 'manager']:
            return Response(
                {"error": "Only admins and managers can update payroll records"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """Only managers and admins can delete payroll records"""
        if request.user.role not in ['admin', 'manager']:
            return Response(
                {"error": "Only admins and managers can delete payroll records"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=['post'], permission_classes=[CanManagePayroll])
    def generate_payroll(self, request):
        """Generate payroll for multiple employees for a specific month/year"""
        serializer = PayrollGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        month = serializer.validated_data['month']
        year = serializer.validated_data['year']
        employee_ids = serializer.validated_data.get('employee_ids', None)
        overtime_rate = serializer.validated_data.get('overtime_rate', 0)
        tax_rate = serializer.validated_data.get('tax_rate', 0.1)
        
        from employees.models import EmployeeProfile
        
        # Get employees to process
        employees_queryset = EmployeeProfile.objects.select_related('user')
        if employee_ids:
            employees_queryset = employees_queryset.filter(id__in=employee_ids)
        
        employees = list(employees_queryset)
        
        if not employees:
            return Response(
                {"error": "No employees found to process"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Calculate attendance for overtime (simplified - you might want to integrate with attendance app)
        created_payrolls = []
        
        with transaction.atomic():
            for employee in employees:
                # Basic calculations (this could be more sophisticated)
                basic_salary = employee.salary
                
                # Simple overtime calculation (you could integrate with attendance data)
                overtime_hours = 0  # This should come from attendance records
                bonus = 0  # This could be configurable
                
                # Calculate deductions
                tax = basic_salary * tax_rate
                other_deductions = 0  # This could be configurable
                
                payroll = Payroll.objects.create(
                    employee=employee,
                    month=month,
                    year=year,
                    basic_salary=basic_salary,
                    overtime_hours=overtime_hours,
                    overtime_rate=overtime_rate,
                    bonus=bonus,
                    deductions=other_deductions,
                    tax=tax
                )
                created_payrolls.append(payroll)
            
            # Create payroll summary
            total_employees = len(created_payrolls)
            total_gross = sum(p.gross_salary for p in created_payrolls)
            total_net = sum(p.net_salary for p in created_payrolls)
            total_deductions = sum(p.total_deductions for p in created_payrolls)
            
            try:
                processor = EmployeeProfile.objects.get(user=request.user)
            except EmployeeProfile.DoesNotExist:
                processor = None
            
            summary = PayrollSummary.objects.create(
                month=month,
                year=year,
                total_employees=total_employees,
                total_gross_salary=total_gross,
                total_net_salary=total_net,
                total_deductions=total_deductions,
                processed_by=processor
            )
        
        return Response({
            "message": f"Payroll generated successfully for {total_employees} employees",
            "summary": PayrollSummarySerializer(summary).data,
            "payrolls": PayrollListSerializer(created_payrolls, many=True).data
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def my_payroll(self, request):
        """Get current user's payroll records"""
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=request.user)
            
            # Get query parameters for filtering
            month = request.query_params.get('month', None)
            year = request.query_params.get('year', None)
            
            queryset = Payroll.objects.filter(employee=employee)
            
            if month:
                queryset = queryset.filter(month=month)
            if year:
                queryset = queryset.filter(year=year)
            
            queryset = queryset.order_by('-year', '-month')
            
            # Paginate the results
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = PayrollSerializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            
            serializer = PayrollSerializer(queryset, many=True)
            return Response(serializer.data)
            
        except EmployeeProfile.DoesNotExist:
            return Response(
                {"error": "Employee profile not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'], permission_classes=[CanManagePayroll])
    def summary(self, request):
        """Get payroll summary for specific month/year"""
        month = request.query_params.get('month', None)
        year = request.query_params.get('year', None)
        
        if not month or not year:
            return Response(
                {"error": "Month and year parameters are required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            summary = PayrollSummary.objects.get(month=month, year=year)
            return Response(PayrollSummarySerializer(summary).data)
        except PayrollSummary.DoesNotExist:
            # Generate summary from individual payroll records
            payrolls = Payroll.objects.filter(month=month, year=year)
            
            if not payrolls.exists():
                return Response(
                    {"error": "No payroll records found for this month/year"}, 
                    status=status.HTTP_404_NOT_FOUND
                )
            
            aggregated = payrolls.aggregate(
                total_employees=Count('id'),
                total_gross=Sum('gross_salary'),
                total_net=Sum('net_salary'),
                total_deductions=Sum('deductions') + Sum('tax')
            )
            
            return Response({
                "month": int(month),
                "year": int(year),
                "total_employees": aggregated['total_employees'],
                "total_gross_salary": aggregated['total_gross'],
                "total_net_salary": aggregated['total_net'],
                "total_deductions": aggregated['total_deductions'],
                "generated_on_demand": True
            })

    @action(detail=False, methods=['get'], permission_classes=[CanManagePayroll])
    def statistics(self, request):
        """Get payroll statistics"""
        current_year = timezone.now().year
        
        # Get yearly statistics
        yearly_stats = Payroll.objects.filter(year=current_year).aggregate(
            total_paid=Sum('net_salary'),
            total_gross=Sum('gross_salary'),
            total_tax=Sum('tax'),
            total_records=Count('id')
        )
        
        # Get monthly breakdown for current year
        monthly_breakdown = []
        for month in range(1, 13):
            month_data = Payroll.objects.filter(year=current_year, month=month).aggregate(
                total_paid=Sum('net_salary'),
                employee_count=Count('id')
            )
            monthly_breakdown.append({
                "month": month,
                "total_paid": month_data['total_paid'] or 0,
                "employee_count": month_data['employee_count']
            })
        
        return Response({
            "year": current_year,
            "yearly_statistics": yearly_stats,
            "monthly_breakdown": monthly_breakdown
        })
