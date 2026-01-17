from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('', include('detector.urls')),  # Esto va PRIMERO
    path('admin/', admin.site.urls),
]