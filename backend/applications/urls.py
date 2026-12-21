from django.urls import path
from trips.api import Depart, Return
from .cancellation import RequestCancellation, ResolveCancellation
from .api import ApplicationDetail, ApplicationList, Review
from .recommend import Recommendations

urlpatterns = [
    path("recommendations/", Recommendations.as_view()),
    path("", ApplicationList.as_view()),
    path("<int:pk>/", ApplicationDetail.as_view()),
    path("<int:pk>/review/", Review.as_view()),
    path("<int:pk>/cancel/", RequestCancellation.as_view()),
    path("<int:pk>/cancel/<int:cancellation_id>/review/", ResolveCancellation.as_view()),
    path("<int:pk>/depart/", Depart.as_view()),
    path("<int:pk>/return/", Return.as_view()),
]
