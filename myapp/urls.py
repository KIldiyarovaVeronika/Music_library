from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("search/", views.search_albums, name="search_albums"),
    path("edit/<int:album_id>/", views.edit_album, name="edit_album"),
    path("delete/<int:album_id>/", views.delete_album, name="delete_album"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="myapp/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("export-xlsx/", views.export_xlsx, name="export_xlsx"),
]
