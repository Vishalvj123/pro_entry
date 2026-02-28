from django.urls import path
from . import views
from . import api_views

urlpatterns = [

    # ================= AUTH =================
    path("", views.login_view, name="login"),
    path("register/", views.register, name="register"),
    path("logout/", views.logout_view, name="logout"),

    # ================= DASHBOARD =================
    path("dashboard/", views.dashboard, name="dashboard"),
    path("goods/recent/", views.goods_recent, name="goods_recent"),

    # ================= COMPANY =================
    path("company/location/", views.company_location, name="company_location"),
    path("company/location/save/", views.company_location_save, name="company_location_save"),
    path("api/create-company/", views.create_company_api, name="create_company_api"),

    # ================= CATEGORY =================
    path("api/create-category/", views.create_category_api, name="create_category_api"),

    # ================= GOODS =================
    path("goods/add/", views.goods_add, name="goods_add"),
    path("goods/kanban/", views.goods_kanban, name="goods_kanban"),
    path("goods/completed/", views.completed_records, name="completed_records"),

    path("goods/batch/<uuid:batch_id>/", views.batch_items, name="batch_items"),
    path("goods/item/received/<int:id>/", views.mark_received, name="mark_received"),
    path("company/autocomplete/", views.company_autocomplete, name="company_autocomplete"),
    # ================= API =================
    path("api/login/", api_views.api_login, name="api_login"),
    path("api/logout/", api_views.api_logout, name="api_logout"),
    path("api/sync/", api_views.sync_goods, name="api_sync_goods"),
    path("api/goods/recent/", api_views.api_goods_recent, name="api_goods_recent"),
    path("api/create-user/", api_views.create_user_api, name="api_create_user"),
    path("api/item/check/", api_views.api_item_check, name="api_item_check"),
    path("api/batch/delete/<uuid:batch_id>/", api_views.api_delete_batch, name="api_delete_batch"),
    path("api/create-category/", api_views.api_create_category, name="api_create_category"),
    path("api/batch/finalize/", api_views.api_finalize_batch, name="api_finalize_batch"),

    path("gallery/", views.gallery_view, name="gallery"),
]