from django.db import models
from employees.models import EmployeeProfile


class Attendance(models.Model):
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField()
    check_in = models.TimeField()
    check_out = models.TimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['employee', 'date']
        ordering = ['-date', '-check_in']

    def __str__(self):
        return f"{self.employee.user.get_full_name()} - {self.date}"

    @property
    def total_hours(self):
        """Calculate total hours worked"""
        if self.check_out and self.check_in:
            from datetime import datetime, timedelta
            check_in_dt = datetime.combine(self.date, self.check_in)
            check_out_dt = datetime.combine(self.date, self.check_out)
            delta = check_out_dt - check_in_dt
            return delta.total_seconds() / 3600  # Convert to hours
        return None

    @property
    def is_checked_out(self):
        """Check if employee has checked out"""
        return self.check_out is not None
