from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/detectar/', views.detectar_rostros, name='detectar_rostros'),
    path('api/upload/', views.upload_image, name='upload_image'),
    path('api/test/', views.test_api, name='test_api'),
]