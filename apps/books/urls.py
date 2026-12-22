from django.urls import path
from . import views

app_name = 'books'

urlpatterns = [
    # Book catalogue & CRUD
    path('',                        views.book_list,     name='book_list'),
    path('add/',                    views.book_add,      name='book_add'),
    path('<int:pk>/',               views.book_detail,   name='book_detail'),
    path('<int:pk>/edit/',          views.book_edit,     name='book_edit'),
    path('<int:pk>/delete/',        views.book_delete,   name='book_delete'),
    # Book copies
    path('<int:book_pk>/copies/add/', views.copy_add,   name='copy_add'),
    path('copies/<int:pk>/repaired/', views.copy_repaired, name='copy_repaired'),
    path('copies/<int:pk>/delete/',   views.copy_delete, name='copy_delete'),
    # Authors
    path('authors/',                views.author_list,   name='author_list'),
    path('authors/add/',            views.author_add,    name='author_add'),
    path('authors/<int:pk>/edit/',  views.author_edit,   name='author_edit'),
    path('authors/<int:pk>/delete/', views.author_delete, name='author_delete'),
    # Publishers
    path('publishers/',                 views.publisher_list,   name='publisher_list'),
    path('publishers/add/',             views.publisher_add,    name='publisher_add'),
    path('publishers/<int:pk>/edit/',   views.publisher_edit,   name='publisher_edit'),
    path('publishers/<int:pk>/delete/', views.publisher_delete, name='publisher_delete'),
    # Categories
    path('categories/',                 views.category_list,   name='category_list'),
    path('categories/add/',             views.category_add,    name='category_add'),
    path('categories/<int:pk>/edit/',   views.category_edit,   name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
]
