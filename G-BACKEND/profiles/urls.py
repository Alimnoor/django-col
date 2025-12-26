from django.urls import path
from .views import MyProfileCreateView, MyProfileDetailUpdateView, MyProfileQuestionsView

urlpatterns = [
    path("profile/create/", MyProfileCreateView.as_view(), name="profile-create"),
    path("profile/", MyProfileDetailUpdateView.as_view(), name="profile"),
    path("profile/questions/", MyProfileQuestionsView.as_view(), name="my-profile-questions"),
]
