from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path("", views.ExpeditionList.as_view(), name="home"),
    path("expeditions/<slug:slug>/", views.ExpeditionDetail.as_view(), name="expedition_detail"),
    path("expeditions/<slug:slug>/reserve/", views.reserve, name="reserve"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="core/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("account/", views.account, name="account"),
    path("reservations/<int:pk>/edit/", views.reservation_edit, name="reservation_edit"),
    path("reservations/<int:pk>/delete/", views.reservation_delete, name="reservation_delete"),
    path("reservations/<int:pk>/cancel/", views.reservation_cancel, name="reservation_cancel"),
    path("reservations/<int:pk>/review/", views.review_create, name="review_create"),
    path("management/", views.management, name="management"),
    path("management/<int:pk>/confirm/", views.management_confirm, name="management_confirm"),
    path("management/sales/", views.sales, name="sales"),
]
