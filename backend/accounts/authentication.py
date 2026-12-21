"""车辆业务账号的会话认证，与 Django 管理站点的用户模型分开。"""

from dataclasses import dataclass

from django.contrib.auth.hashers import check_password, make_password
from django.middleware.csrf import rotate_token
from django.utils.crypto import constant_time_compare, salted_hmac
from rest_framework.authentication import SessionAuthentication

from .models import SysUser


SESSION_KEY = "vehicle_account"


@dataclass(frozen=True)
class AccountIdentity:
    """只把业务需要的身份信息交给 API。"""

    id: int
    username: str
    role: str
    driver_id: int | None
    is_authenticated = True

    @classmethod
    def from_user(cls, user):
        return cls(user.pk, user.username, user.role, user.driver_id)


def valid_role(user):
    if user.role == SysUser.Role.DRIVER:
        return user.driver_id is not None
    return user.role in (SysUser.Role.ADMIN, SysUser.Role.APPROVER) and user.driver_id is None


def account_enabled(user):
    access = getattr(user, "access_state", None)
    return access is None or access.enabled


def verify_account(username, password):
    user = SysUser.objects.select_related('access_state').filter(username=username).first()
    if user is None:
        # 未找到账号时也做一次密码计算。
        make_password(password)
        return None
    if check_password(password, user.password_hash) and valid_role(user) and account_enabled(user):
        return user
    return None


def session_stamp(user):
    # 密码、角色或驾驶员绑定改变后，旧会话不应继承新权限。
    state = f"{user.pk}:{user.role}:{user.driver_id}:{user.password_hash}"
    access = getattr(user, "access_state", None)
    if access and access.revision:
        state += f":{access.revision}"
    return salted_hmac("accounts.vehicle.session", state, algorithm="sha256").hexdigest()


def start_session(request, user):
    request.session.cycle_key()
    request.session[SESSION_KEY] = {"id": user.pk, "stamp": session_stamp(user)}
    request.session.set_expiry(8 * 60 * 60)
    rotate_token(request)


def end_session(request):
    request.session.pop(SESSION_KEY, None)
    request.session.set_expiry(None)
    if request.session.keys():
        request.session.cycle_key()
    else:
        request.session.flush()
    rotate_token(request)


class AccountSessionAuthentication(SessionAuthentication):
    def authenticate(self, request):
        record = request.session.get(SESSION_KEY)
        if not record:
            return None
        user = SysUser.objects.select_related("access_state").filter(pk=record["id"]).first()
        if not user or not valid_role(user) or not account_enabled(user) or not constant_time_compare(
            record["stamp"], session_stamp(user)
        ):
            end_session(request)
            return None
        self.enforce_csrf(request)
        return AccountIdentity.from_user(user), None
