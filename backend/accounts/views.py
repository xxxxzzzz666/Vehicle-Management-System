"""登录、退出、当前身份以及三类角色各自可读取的业务资料。"""

from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils.crypto import constant_time_compare
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework.exceptions import NotAuthenticated, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from core.listing import StandardListView
from drivers.models import Driver
from .authentication import (
    SESSION_KEY, AccountSessionAuthentication, end_session, session_stamp, start_session, verify_account,
)
from .models import AccountProfile, Department, SysUser
from .permissions import IsAdministrator, IsDepartmentApprover, IsDriver
from .serializers import AccountSerializer, ChangePasswordSerializer, LoginSerializer, ProfileSerializer


class LoginThrottle(AnonRateThrottle):
    scope = "vehicle_login"
    rate = "20/min"


@method_decorator(never_cache, name="dispatch")
class PublicView(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)


class CSRFView(PublicView):
    def get(self, request):
        return Response({"csrf_token": get_token(request)})


class LoginView(PublicView):
    throttle_classes = (LoginThrottle,)

    def post(self, request):
        # 登录也要求 CSRF 校验，此时还没有已认证身份。
        AccountSessionAuthentication().enforce_csrf(request)
        form = LoginSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        user = verify_account(**form.validated_data)
        if not user:
            raise ValidationError({"non_field_errors": ["账号或密码不正确。"]})
        start_session(request, user)
        return Response({"user": AccountSerializer(user).data, "csrf_token": get_token(request)})


@method_decorator(never_cache, name="dispatch")
class AccountViewMixin:
    authentication_classes = (AccountSessionAuthentication,)
    permission_classes = (IsAuthenticated,)

    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)


class MeView(AccountViewMixin, APIView):
    def get(self, request):
        return Response(AccountSerializer(request.user).data)


class LogoutView(AccountViewMixin, APIView):
    def post(self, request):
        end_session(request)
        return Response({"logged_out": True})


class AccountListView(AccountViewMixin, StandardListView):
    permission_classes = (IsAdministrator,)
    serializer_class = AccountSerializer
    queryset = SysUser.objects.only("id", "username", "role", "driver_id")
    search_fields = ("username", "role")
    ordering_fields = ("id", "username", "role")
    ordering = ("id",)


class AssignedDepartmentsView(AccountViewMixin, APIView):
    permission_classes = (IsDepartmentApprover,)

    def get(self, request):
        rows = Department.objects.filter(approver_id=request.user.id).order_by("id")
        return Response(list(rows.values("id", "name")))


class OwnDriverView(AccountViewMixin, APIView):
    permission_classes = (IsDriver,)

    def get(self, request):
        driver = get_object_or_404(
            Driver.objects.select_related("department"), pk=request.user.driver_id
        )
        return Response({
            "id": driver.pk,
            "name": driver.name,
            "department": driver.department.name,
            "license_type": driver.license_type,
        })


class ProfileView(AccountViewMixin, APIView):
    def get(self, request):
        user = request.user
        profile = AccountProfile.objects.filter(account_id=user.id).first()
        data = {key: getattr(profile, key, None) for key in ("name", "gender", "phone", "email")}
        data.update(departments=[], license_type=None)
        if user.role == SysUser.Role.DRIVER:
            driver = get_object_or_404(Driver.objects.select_related("department"), pk=user.driver_id)
            data.update(name=driver.name, gender=driver.gender, phone=driver.phone,
                        departments=[driver.department.name], license_type=driver.license_type)
        elif user.role == SysUser.Role.APPROVER:
            departments = Department.objects.filter(approver_id=user.id).order_by("id")
            data["departments"] = list(departments.values_list("name", flat=True))
        return Response({**AccountSerializer(user).data, **data})


    @transaction.atomic
    def patch(self, request):
        user = get_object_or_404(SysUser.objects.select_for_update(), pk=request.user.id)
        if not constant_time_compare(request.session[SESSION_KEY]["stamp"], session_stamp(user)):
            raise NotAuthenticated("登录状态已变化，请重新登录。")
        form = ProfileSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        values = dict(form.validated_data)
        if user.role == SysUser.Role.DRIVER:
            fields = {key: values.pop(key) for key in ("name", "gender", "phone") if key in values}
            if fields:
                Driver.objects.filter(pk=user.driver_id).update(**fields)
        if values:
            AccountProfile.objects.update_or_create(account_id=user.id, defaults=values)
        return self.get(request)


class ChangePasswordView(AccountViewMixin, APIView):
    def post(self, request):
        with transaction.atomic():
            user = get_object_or_404(SysUser.objects.select_for_update(), pk=request.user.id)
            record = request.session.get(SESSION_KEY, {})
            if not constant_time_compare(record.get("stamp", ""), session_stamp(user)):
                raise NotAuthenticated("登录状态已变化，请重新登录。")
            form = ChangePasswordSerializer(data=request.data, context={"account": user})
            form.is_valid(raise_exception=True)
            current = form.validated_data["current_password"]
            new = form.validated_data["new_password"]
            if not check_password(current, user.password_hash):
                raise ValidationError({"current_password": ["当前密码不正确。"]})
            if current == new:
                raise ValidationError({"new_password": ["新密码应与当前密码不同。"]})
            user.password_hash = make_password(new)
            user.save(update_fields=["password_hash"])
        start_session(request, user)
        return Response({"changed": True})
