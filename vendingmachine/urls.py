from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),  # the admin panel at /admin/
    path("", include("order.urls")),  # every other address is handled by the order app
]

# While developing (DEBUG = True) also serve the uploaded pictures from /media/
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
