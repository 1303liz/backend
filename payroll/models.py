from django.db import models
from employees.models import EmployeeProfile
from django.core.validators import MinValueValidator, MaxValueValidator


class Payroll(models.Model):
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name='payrolls')
    month = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    year = models.IntegerField(validators=[MinValueValidator(2000), MaxValueValidator(3000)])
    basic_salary = models.DecimalField(max_digits=10, decimal_places=2)
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    overtime_rate = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    gross_salary = models.DecimalField(max_digits=10, decimal_places=2)
    net_salary = models.DecimalField(max_digits=10, decimal_places=2)
    paid_on = models.DateField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['employee', 'month', 'year']
        ordering = ['-year', '-month', 'employee__user__last_name']

    def __str__(self):
        return f"{self.employee.user.get_full_name()} - {self.month}/{self.year}"

    def save(self, *args, **kwargs):
        # Calculate gross salary
        overtime_amount = self.overtime_hours * self.overtime_rate
        self.gross_salary = self.basic_salary + overtime_amount + self.bonus
        
        # Calculate net salary
        self.net_salary = self.gross_salary - self.deductions - self.tax
        
        super().save(*args, **kwargs)

    @property
    def overtime_amount(self):
        return self.overtime_hours * self.overtime_rate

    @property
    def total_deductions(self):
        return self.deductions + self.tax


class PayrollSummary(models.Model):
    """Summary model for monthly payroll processing"""
    month = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    year = models.IntegerField(validators=[MinValueValidator(2000), MaxValueValidator(3000)])
    total_employees = models.IntegerField(default=0)
    total_gross_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_net_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    processed_at = models.DateTimeField(auto_now_add=True)
    processed_by = models.ForeignKey(EmployeeProfile, on_delete=models.SET_NULL, null=True)

    class Meta:
        unique_together = ['month', 'year']
        ordering = ['-year', '-month']

    def __str__(self):
        return f"Payroll Summary - {self.month}/{self.year}"
