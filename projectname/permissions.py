from rest_framework import permissions


class IsAdminUser(permissions.BasePermission):
    """
    Permission class for admin users only
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'admin'


class IsManagerOrAdmin(permissions.BasePermission):
    """
    Permission class for manager and admin users
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['admin', 'manager']


class IsEmployeeOrAbove(permissions.BasePermission):
    """
    Permission class for all authenticated users (employee, manager, admin)
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated


class IsOwnerOrManagerOrAdmin(permissions.BasePermission):
    """
    Permission class that allows:
    - Admin: Full access
    - Manager: Full access
    - Employee: Only their own records
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admin and manager have full access
        if request.user.role in ['admin', 'manager']:
            return True
        
        # Employee can only access their own records
        if request.user.role == 'employee':
            # Check if the object has an employee field
            if hasattr(obj, 'employee'):
                return obj.employee.user == request.user
            # Check if the object has a user field
            elif hasattr(obj, 'user'):
                return obj.user == request.user
            # Check if the object is the user themselves
            elif hasattr(obj, 'id') and hasattr(request.user, 'id'):
                return obj.id == request.user.id
        
        return False


class IsReadOnlyOrManagerOrAdmin(permissions.BasePermission):
    """
    Permission class that allows:
    - Admin/Manager: Full CRUD access
    - Employee: Read-only access
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        # Admin and manager have full access
        if request.user.role in ['admin', 'manager']:
            return True
        
        # Employee has read-only access
        if request.user.role == 'employee':
            return request.method in permissions.SAFE_METHODS
        
        return False


class CanApproveLeave(permissions.BasePermission):
    """
    Permission for leave approval (admin and manager only)
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['admin', 'manager']


class CanManagePayroll(permissions.BasePermission):
    """
    Permission for payroll management (admin and manager only)
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['admin', 'manager']


class CanManageEmployees(permissions.BasePermission):
    """
    Permission for employee management (admin and manager only)
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['admin', 'manager']


class DynamicPermission(permissions.BasePermission):
    """
    Dynamic permission class that checks permissions based on the action
    """
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        user_role = request.user.role
        action = getattr(view, 'action', None)
        
        # Admin has access to everything
        if user_role == 'admin':
            return True
        
        # Manager permissions
        if user_role == 'manager':
            # Managers can't create/delete other users but can view
            if hasattr(view, 'basename') and view.basename == 'user':
                return action in ['list', 'retrieve']
            return True
        
        # Employee permissions
        if user_role == 'employee':
            # Employees can only access certain actions
            if hasattr(view, 'basename'):
                basename = view.basename
                
                # Users app - only profile access
                if basename == 'user' and action in ['retrieve', 'update', 'partial_update']:
                    return True
                
                # Attendance - can mark their own attendance and view their records
                if basename == 'attendance':
                    return action in ['list', 'retrieve', 'mark_checkin', 'mark_checkout', 'my_attendance', 'today_status']
                
                # Leave - can create, view their own, and get balance
                if basename == 'leave':
                    return action in ['list', 'create', 'retrieve', 'my_requests', 'leave_balance']
                
                # Payroll - can only view their own
                if basename == 'payroll':
                    return action in ['list', 'retrieve', 'my_payroll']
                
                # Employees - can view departments and their own profile
                if basename in ['department', 'employee']:
                    return action in ['list', 'retrieve', 'my_profile']
        
        return False