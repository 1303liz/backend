from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from projectname.permissions import IsOwnerOrManagerOrAdmin
from .models import Attendance
from .serializers import (
    AttendanceSerializer, AttendanceMarkSerializer, 
    AttendanceCheckOutSerializer, AttendanceListSerializer
)


class AttendanceViewSet(viewsets.ModelViewSet):
    permission_classes = [IsOwnerOrManagerOrAdmin]

    def get_serializer_class(self):
        if self.action == 'list':
            return AttendanceListSerializer
        elif self.action == 'mark_checkin':
            return AttendanceMarkSerializer
        elif self.action == 'mark_checkout':
            return AttendanceCheckOutSerializer
        return AttendanceSerializer

    def get_queryset(self):
        queryset = Attendance.objects.select_related('employee__user', 'employee__department').all()
        
        # If user is employee, only show their own attendance
        if self.request.user.role == 'employee':
            queryset = queryset.filter(employee__user=self.request.user)
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date', None)
        end_date = self.request.query_params.get('end_date', None)
        
        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)
        
        # Filter by employee
        employee_id = self.request.query_params.get('employee_id', None)
        if employee_id and self.request.user.role in ['admin', 'manager']:
            queryset = queryset.filter(employee_id=employee_id)
        
        # Filter by department
        department = self.request.query_params.get('department', None)
        if department and self.request.user.role in ['admin', 'manager']:
            queryset = queryset.filter(employee__department_id=department)
            
        return queryset.order_by('-date', '-check_in')

    def create(self, request, *args, **kwargs):
        """Only managers and admins can create attendance records manually"""
        if request.user.role not in ['admin', 'manager']:
            return Response(
                {"error": "Only admins and managers can create attendance records manually"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        """Only managers and admins can update attendance records"""
        if request.user.role not in ['admin', 'manager']:
            return Response(
                {"error": "Only admins and managers can update attendance records"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """Only managers and admins can delete attendance records"""
        if request.user.role not in ['admin', 'manager']:
            return Response(
                {"error": "Only admins and managers can delete attendance records"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=['post'])
    def mark_checkin(self, request):
        """Mark check-in for current user"""
        today = timezone.now().date()
        
        # Check if already checked in today
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=request.user)
            existing_attendance = Attendance.objects.get(employee=employee, date=today)
            return Response(
                {"error": "Already checked in today"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        except EmployeeProfile.DoesNotExist:
            return Response(
                {"error": "Employee profile not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )
        except Attendance.DoesNotExist:
            pass  # This is expected, continue with check-in
        
        # Create new attendance record
        data = request.data.copy()
        data['date'] = today
        if 'check_in' not in data:
            data['check_in'] = timezone.now().time()
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        attendance = serializer.save()
        
        return Response(
            AttendanceSerializer(attendance).data, 
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['post'])
    def mark_checkout(self, request):
        """Mark check-out for current user"""
        today = timezone.now().date()
        
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=request.user)
            attendance = Attendance.objects.get(employee=employee, date=today)
            
            if attendance.check_out:
                return Response(
                    {"error": "Already checked out today"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            data = request.data.copy()
            if 'check_out' not in data:
                data['check_out'] = timezone.now().time()
            
            serializer = AttendanceCheckOutSerializer(attendance, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
            attendance = serializer.save()
            
            return Response(AttendanceSerializer(attendance).data)
            
        except EmployeeProfile.DoesNotExist:
            return Response(
                {"error": "Employee profile not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )
        except Attendance.DoesNotExist:
            return Response(
                {"error": "No check-in record found for today"}, 
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'])
    def my_attendance(self, request):
        """Get current user's attendance records"""
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=request.user)
            
            # Get query parameters for date filtering
            start_date = request.query_params.get('start_date', None)
            end_date = request.query_params.get('end_date', None)
            
            queryset = Attendance.objects.filter(employee=employee)
            
            if start_date:
                queryset = queryset.filter(date__gte=start_date)
            if end_date:
                queryset = queryset.filter(date__lte=end_date)
            
            queryset = queryset.order_by('-date')
            
            # Paginate the results
            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = AttendanceSerializer(page, many=True)
                return self.get_paginated_response(serializer.data)
            
            serializer = AttendanceSerializer(queryset, many=True)
            return Response(serializer.data)
            
        except EmployeeProfile.DoesNotExist:
            return Response(
                {"error": "Employee profile not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'])
    def today_status(self, request):
        """Get today's attendance status for current user"""
        today = timezone.now().date()
        
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=request.user)
            
            try:
                attendance = Attendance.objects.get(employee=employee, date=today)
                return Response({
                    "has_checked_in": True,
                    "has_checked_out": attendance.check_out is not None,
                    "attendance": AttendanceSerializer(attendance).data
                })
            except Attendance.DoesNotExist:
                return Response({
                    "has_checked_in": False,
                    "has_checked_out": False,
                    "attendance": None
                })
                
        except EmployeeProfile.DoesNotExist:
            return Response(
                {"error": "Employee profile not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )
