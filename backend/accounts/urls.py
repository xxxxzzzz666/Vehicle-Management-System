from django.urls import include, path

from trips.history import TripHistory
from violations.api import OwnViolations, SimulateViolationPayment
from .directory import router
from .dashboard import Dashboard, UsageCSV, UsageExcel
from .reminders import Reminders

from . import views

app_name = "accounts"

urlpatterns = [
    path("trip-history/", TripHistory.as_view(), name="trip-history"),
    path("reminders/", Reminders.as_view(), name="reminders"),
    path("manage/dashboard/", Dashboard.as_view(), name="dashboard"),
    path("manage/dashboard/usage.xlsx", UsageExcel.as_view(), name="usage-excel"),
    path("manage/dashboard/usage.csv", UsageCSV.as_view(), name="usage-csv"),
    path("accounts/my-violations/<int:pk>/simulate-payment/", SimulateViolationPayment.as_view(), name="simulate-violation-payment"),
    path("accounts/my-violations/", OwnViolations.as_view(), name="violations"),
    path("manage/", include(router.urls)),
    path("auth/csrf/", views.CSRFView.as_view(), name="csrf"),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/me/", views.MeView.as_view(), name="me"),
    path("auth/profile/", views.ProfileView.as_view(), name="profile"),
    path("auth/change-password/", views.ChangePasswordView.as_view(), name="change-password"),
    path("auth/logout/", views.LogoutView.as_view(), name="logout"),
    path("accounts/", views.AccountListView.as_view(), name="list"),
    path("accounts/my-departments/", views.AssignedDepartmentsView.as_view(), name="departments"),
    path("accounts/my-driver/", views.OwnDriverView.as_view(), name="driver"),
]
