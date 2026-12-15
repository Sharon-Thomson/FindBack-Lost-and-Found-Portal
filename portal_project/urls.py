from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from items import views as item_views
urlpatterns = [
    path("admin/", admin.site.urls),
    path("manage/", include("items.admin_urls")),
    path("", item_views.home, name="home"),
    path("accounts/", include("accounts.urls")),
    path("items/", include("items.urls")),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
