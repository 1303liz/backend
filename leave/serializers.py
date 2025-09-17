from rest_framework import serializers
from django.utils import timezone
from .models import LeaveRequest
from employees.serializers import EmployeeListSerializer


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_details = EmployeeListSerializer(source='employee', read_only=True)
    approved_by_details = EmployeeListSerializer(source='approved_by', read_only=True)
    duration_days = serializers.ReadOnlyField()

    class Meta:
        model = LeaveRequest
        fields = [
            'id', 'employee', 'employee_details', 'leave_type', 'start_date', 
            'end_date', 'reason', 'status', 'approved_by', 'approved_by_details',
            'approved_at', 'rejection_reason', 'duration_days', 'created_at', 'updated_at'
        ]
        read_only_fields = ['employee', 'status', 'approved_by', 'approved_at', 'created_at', 'updated_at']

    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError("Start date cannot be after end date")
        
        # Check if start date is in the past (only for new requests)
        if not self.instance and data['start_date'] < timezone.now().date():
            raise serializers.ValidationError("Start date cannot be in the past")
        
        return data

    def create(self, validated_data):
        # Get employee profile from the current user
        user = self.context['request'].user
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=user)
            validated_data['employee'] = employee
        except EmployeeProfile.DoesNotExist:
            raise serializers.ValidationError("Employee profile not found for current user")
        
        return super().create(validated_data)


class LeaveRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'start_date', 'end_date', 'reason']

    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError("Start date cannot be after end date")
        
        if data['start_date'] < timezone.now().date():
            raise serializers.ValidationError("Start date cannot be in the past")
        
        return data

    def create(self, validated_data):
        user = self.context['request'].user
        try:
            from employees.models import EmployeeProfile
            employee = EmployeeProfile.objects.get(user=user)
            validated_data['employee'] = employee
        except EmployeeProfile.DoesNotExist:
            raise serializers.ValidationError("Employee profile not found for current user")
        
        return super().create(validated_data)


class LeaveRequestApprovalSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveRequest
        fields = ['status', 'rejection_reason']

    def validate_status(self, value):
        if value not in ['approved', 'rejected']:
            raise serializers.ValidationError("Status must be either 'approved' or 'rejected'")
        return value

    def validate(self, data):
        if data.get('status') == 'rejected' and not data.get('rejection_reason'):
            raise serializers.ValidationError("Rejection reason is required when rejecting a leave request")
        return data

    def update(self, instance, validated_data):
        user = self.context['request'].user
        
        if instance.status != 'pending':
            raise serializers.ValidationError("Can only approve/reject pending leave requests")
        
        try:
            from employees.models import EmployeeProfile
            approver = EmployeeProfile.objects.get(user=user)
            instance.approved_by = approver
            instance.approved_at = timezone.now()
        except EmployeeProfile.DoesNotExist:
            raise serializers.ValidationError("Employee profile not found for current user")
        
        return super().update(instance, validated_data)


class LeaveRequestListSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.user.get_full_name', read_only=True)
    department_name = serializers.CharField(source='employee.department.name', read_only=True)
    duration_days = serializers.ReadOnlyField()

    class Meta:
        model = LeaveRequest
        fields = [
            'id', 'employee_name', 'department_name', 'leave_type', 
            'start_date', 'end_date', 'status', 'duration_days', 'created_at'
        ]