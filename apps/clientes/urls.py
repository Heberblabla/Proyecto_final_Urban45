"""
Archivo: apps/clientes/urls.py
Proyecto: Sistema Web Urban 45 - Gimnasio Smart
Autor: Equipo Urban 45 (Heber Condori, Leonardo Arce, Antony Vilcazan)
Descripción: Rutas URL de autenticación, panel principal y CRUD de clientes.
"""

from django.urls import path
from . import views

urlpatterns = [
    path("", views.vista_panel_principal, name="panel_principal"),
    path("login/", views.vista_login, name="login"),
    path("logout/", views.vista_logout, name="logout"),
    path("clientes/", views.vista_lista_clientes, name="lista_clientes"),
    path("clientes/registrar/", views.vista_registrar_cliente, name="registrar_cliente"),
    path("clientes/<int:id_cliente>/", views.vista_detalle_cliente, name="detalle_cliente"),
    path("clientes/<int:id_cliente>/editar/", views.vista_editar_cliente, name="editar_cliente"),
    path("clientes/<int:id_cliente>/eliminar/", views.vista_eliminar_cliente, name="eliminar_cliente"),
]
