# Django Imports
from django.urls import include, path

from . import views


urlpatterns = [
    path("new/", views.new_list, name="new_list"),
    path("groups/", include("lists.group_urls")),
    # Wishlist Lists
    path("lists/", views.view_my_lists, name="view_my_lists"),
    path("lists/archived/", views.view_archived_lists, name="view_archived_lists"),
    path("lists/<int:user_id>/", views.view_users_lists, name="view_users_lists"),
    # Users
    path("users/", views.view_users, name="view_users"),
    # Wishlist Items
    path("<uuid:wishlist_uuid>/", views.view_list, name="view_list"),
    path("<uuid:wishlist_uuid>/archive/", views.archive_list, name="archive_list"),
    path("<uuid:wishlist_uuid>/unarchive/", views.unarchive_list, name="unarchive_list"),
    path("<uuid:wishlist_uuid>/edit/", views.edit_list, name="edit_list"),
    path("<uuid:wishlist_uuid>/privacy/", views.edit_wishlist_privacy, name="edit_wishlist_privacy"),
    path("<uuid:wishlist_uuid>/share/", views.edit_wishlist_privacy, name="share_list"),
    path(
        "<uuid:wishlist_uuid>/item/create/",
        views.create_list_item,
        name="create_list_item",
    ),
    # Items
    path("item/<uuid:item_uuid>/", views.view_list_item, name="view_list_item"),
    path("item/<uuid:item_uuid>/buy/", views.buy_list_item, name="buy_list_item"),
    path("item/<uuid:item_uuid>/return/", views.return_list_item, name="return_list_item"),
    path("item/<uuid:item_uuid>/edit/", views.edit_list_item, name="edit_list_item"),
    path("item/<uuid:item_uuid>/save/", views.save_list_item, name="save_list_item"),
    path("items/return/", views.return_bought_items, name="return_bought_items"),
    path("items/archive/", views.archive_bought_items, name="archive_bought_items"),
    path("items/", views.view_all_bought_items, name="bought_items"),
]
