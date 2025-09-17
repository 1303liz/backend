from rest_framework import serializers
from .models import Attendance
from employees.serializers import EmployeeListSerializer


class AttendanceSerializer(serializers.ModelSerializer):
    employee_details = EmployeeListSerializer(source='employee', read_only=True)
    total_hours = serializers.ReadOnlyField()
    is_checked_out = serializers.ReadOnlyField()

    class Meta:
        model = Attendance
        fields = [
            'id', 'employee', 'employee_details', 'date', 'check_in', 
            'check_out', 'notes', 'total_hours', 'is_checked_out',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, data):
        # Check if check_out is after check_in
        if data.get('check_out') and data.get('check_in'):
            if data['check_out'] <= data['check_in']:
                raise serializers.ValidationError("Check out time must be after check in time")
        return data


class AttendanceMarkSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ['date', 'check_in', 'notes']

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


class AttendanceCheckOutSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ['check_out', 'notes']

    def validate_check_out(self, value):
        if value <= self.instance.check_in:
            raise serializers.ValidationError("Check out time must be after check in time")
        return value


class AttendanceListSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.user.get_full_name', read_only=True)
    department_name = serializers.CharField(source='employee.department.name', read_only=True)
    total_hours = serializers.ReadOnlyField()
    is_checked_out = serializers.ReadOnlyField()

    class Meta:
        model = Attendance
        fields = [
            'id', 'employee_name', 'department_name', 'date', 
            'check_in', 'check_out', 'total_hours', 'is_checked_out'
        ]