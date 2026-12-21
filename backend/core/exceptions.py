"""统一处理 DRF 视图异常。最外层的 code、message、data、errors 由渲染器生成。"""

import logging

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError as ModelValidationError
from django.db.models.deletion import ProtectedError
from rest_framework import exceptions
from rest_framework.settings import api_settings
from rest_framework.views import exception_handler as drf_exception_handler


logger = logging.getLogger(__name__)


class ResourceInUse(exceptions.APIException):
    """模型使用 PROTECT 时，不能直接删除仍被引用的记录。"""

    status_code = 409
    default_detail = "该记录仍被其他数据引用，不能删除。"
    default_code = "resource_in_use"


MESSAGES = {
    400: "请求参数有误。",
    401: "请先登录。",
    403: "没有权限执行此操作。",
    404: "请求的资源不存在。",
    405: "该接口不支持此请求方法。",
    406: "该接口不支持请求的响应格式。",
    415: "不支持此请求内容类型。",
    429: "请求过于频繁，请稍后重试。",
}


def _validation_details(exc):
    """保留字段名，将 Django 的整体验证错误归入 non_field_errors。"""
    key = api_settings.NON_FIELD_ERRORS_KEY
    if not hasattr(exc, "error_dict"):
        return {key: exc.messages}
    details = exc.message_dict
    if NON_FIELD_ERRORS in details:
        details.setdefault(key, []).extend(details.pop(NON_FIELD_ERRORS))
    return details


def api_exception_handler(exc, context):
    if isinstance(exc, ModelValidationError):
        exc = exceptions.ValidationError(_validation_details(exc))
    elif isinstance(exc, ProtectedError):
        exc = ResourceInUse()

    # 复用 DRF 的事务回滚标记、认证头及限流重试时间。
    response = drf_exception_handler(exc, context)
    if response is None:
        # 只在服务端记录异常，不把堆栈或原始数据库报错发给客户端。
        logger.exception("处理 API 请求时发生未预期的异常")
        response = drf_exception_handler(exceptions.APIException(), context)

    if isinstance(exc, exceptions.ValidationError):
        # 字段错误或嵌套错误按原结构返回，方便前端标注输入项。
        return response

    code = response.status_code
    if code >= 500:
        response.data = None
    elif isinstance(exc, exceptions.ParseError):
        response.data = {"detail": "请求正文格式有误，请检查后重试。"}
    elif isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        # 401 或 403 由实际认证器决定，不在这里强行修改状态码。
        response.data = {"detail": "请先登录或重新登录。"}
    elif code in MESSAGES:
        response.data = {"detail": MESSAGES[code]}

    return response
