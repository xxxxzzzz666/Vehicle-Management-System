from rest_framework.exceptions import APIException


class ApplicationConflict(APIException):
    status_code = 409
