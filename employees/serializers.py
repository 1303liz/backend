from rest_framework import serializers
from .models import Department, EmployeeProfile
from users.serializers import UserProfileSerializer


class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ['id', 'name', 'employee_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def get_employee_count(self, obj):
        return obj.employees.count()


class EmployeeProfileSerializer(serializers.ModelSerializer):
    user_details = UserProfileSerializer(source='user', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    user_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = EmployeeProfile
        fields = [
            'id', 'user_id', 'user_details', 'department', 'department_name',
            'position', 'salary', 'hire_date', 'phone', 'address',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']

    def validate_user_id(self, value):
        from users.models import User
        try:
            user = User.objects.get(id=value)
            if hasattr(user, 'employee_profile'):
                raise serializers.ValidationError("User already has an employee profile")
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("User does not exist")

    def create(self, validated_data):
        user_id = validated_data.pop('user_id')
        from users.models import User
        user = User.objects.get(id=user_id)
        validated_data['user'] = user
        return super().create(validated_data)


class EmployeeListSerializer(serializers.ModelSerializer):
    user_details = UserProfileSerializer(source='user', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)

    class Meta:
        model = EmployeeProfile
        fields = [
            'id', 'user_details', 'department_name', 'position', 'salary', 'hire_date'
        ]