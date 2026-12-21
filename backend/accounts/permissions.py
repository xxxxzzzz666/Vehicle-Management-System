"""仅允许当前接口指定的业务角色。数据范围由视图的查询条件进一步约束。"""

from rest_framework.permissions import BasePermission

from .models import SysUser


class RoleRequired(BasePermission):
    role = None

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and self.role is not None
            and getattr(request.user, "role", None) == self.role
        )


class IsAdministrator(RoleRequired):
    role = SysUser.Role.ADMIN


class IsDepartmentApprover(RoleRequired):
    role = SysUser.Role.APPROVER


class IsDriver(RoleRequired):
    role = SysUser.Role.DRIVER
