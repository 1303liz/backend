from rest_framework import serializers
from django.db.models import Sum
from .models import Payroll, PayrollSummary
from employees.serializers import EmployeeListSerializer


class PayrollSerializer(serializers.ModelSerializer):
    employee_details = EmployeeListSerializer(source='employee', read_only=True)
    overtime_amount = serializers.ReadOnlyField()
    total_deductions = serializers.ReadOnlyField()

    class Meta:
        model = Payroll
        fields = [
            'id', 'employee', 'employee_details', 'month', 'year',
            'basic_salary', 'overtime_hours', 'overtime_rate', 'overtime_amount',
            'bonus', 'deductions', 'tax', 'gross_salary', 'net_salary',
            'total_deductions', 'paid_on', 'created_at', 'updated_at'
        ]
        read_only_fields = ['gross_salary', 'net_salary', 'paid_on', 'created_at', 'updated_at']


class PayrollCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payroll
        fields = [
            'employee', 'month', 'year', 'basic_salary', 'overtime_hours', 
            'overtime_rate', 'bonus', 'deductions', 'tax'
        ]

    def validate(self, data):
        # Check if payroll already exists for this employee, month, year
        if Payroll.objects.filter(
            employee=data['employee'], 
            month=data['month'], 
            year=data['year']
        ).exists():
            raise serializers.ValidationError(
                "Payroll already exists for this employee in this month/year"
            )
        return data


class PayrollListSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.user.get_full_name', read_only=True)
    department_name = serializers.CharField(source='employee.department.name', read_only=True)
    overtime_amount = serializers.ReadOnlyField()

    class Meta:
        model = Payroll
        fields = [
            'id', 'employee_name', 'department_name', 'month', 'year',
            'basic_salary', 'overtime_amount', 'bonus', 'gross_salary', 'net_salary', 'paid_on'
        ]


class PayrollGenerateSerializer(serializers.Serializer):
    month = serializers.IntegerField(min_value=1, max_value=12)
    year = serializers.IntegerField(min_value=2000, max_value=3000)
    employee_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="List of employee IDs. If not provided, all employees will be included."
    )
    overtime_rate = serializers.DecimalField(
        max_digits=6, 
        decimal_places=2, 
        default=0,
        help_text="Default overtime rate per hour"
    )
    tax_rate = serializers.DecimalField(
        max_digits=5, 
        decimal_places=4, 
        default=0.1,
        help_text="Tax rate as a decimal (e.g., 0.1 for 10%)"
    )

    def validate(self, data):
        # Check if payroll already exists for this month/year
        existing_payrolls = Payroll.objects.filter(
            month=data['month'], 
            year=data['year']
        )
        
        if data.get('employee_ids'):
            existing_payrolls = existing_payrolls.filter(employee_id__in=data['employee_ids'])
        
        if existing_payrolls.exists():
            raise serializers.ValidationError(
                "Payroll already exists for some employees in this month/year"
            )
        
        return data


class PayrollSummarySerializer(serializers.ModelSerializer):
    processed_by_name = serializers.CharField(source='processed_by.user.get_full_name', read_only=True)

    class Meta:
        model = PayrollSummary
        fields = [
            'id', 'month', 'year', 'total_employees', 'total_gross_salary',
            'total_net_salary', 'total_deductions', 'processed_at',
            'processed_by', 'processed_by_name'
        ]
        read_only_fields = ['processed_at']