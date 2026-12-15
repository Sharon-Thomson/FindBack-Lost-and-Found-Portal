from django.urls import path
from . import views
urlpatterns = [
    path("", views.item_list, name="item_list"),
    path("new/", views.item_create, name="item_create"),
    path("mine/claims/", views.my_claims, name="my_claims"),
    path("<int:pk>/", views.item_detail, name="item_detail"),
    path("<int:pk>/edit/", views.item_edit, name="item_edit"),
    path("<int:pk>/delete/", views.item_delete, name="item_delete"),
    path("<int:pk>/claim/", views.claim_create, name="claim_create"),
    path("claims/<int:pk>/<str:decision>/", views.claim_decision, name="claim_decision"),
]
