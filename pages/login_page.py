import flet as ft
from firebase_service import authenticate_user
import re

def login_page(page, current_user, show_view):
    email = ft.TextField(label="Correo electrónico", width=250, color=ft.Colors.BLACK, prefix_icon=ft.Icons.EMAIL)
    password = ft.TextField(
        label="Contraseña",
        password=True,
        width=250,
        color=ft.Colors.BLACK,
        prefix_icon=ft.Icons.LOCK
    )
    output = ft.Text(color="red")

    # --- Icono para mostrar/ocultar contraseña dentro del TextField ---
    show_password_icon = ft.IconButton(
        icon=ft.Icons.VISIBILITY_OFF,
        on_click=lambda e: toggle_password(),
    )
    password.suffix = show_password_icon

    def toggle_password():
        password.password = not password.password
        show_password_icon.icon = ft.Icons.VISIBILITY if not password.password else ft.Icons.VISIBILITY_OFF
        page.update()

    def login(e):
        # Regex más robusto para email
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not email.value or not re.match(email_regex, email.value):
            output.value = "Correo inválido"
        elif not password.value or len(password.value) < 6:
            output.value = "La contraseña debe tener al menos 6 caracteres"
        else:
            user_name = authenticate_user(email.value, password.value)
            if user_name:
                current_user["logged_in"] = True
                current_user["name"] = user_name
                # Guardar usuario en almacenamiento local para sesión offline
                page.client_storage.set("user_email", email.value)
                page.client_storage.set("user_name", user_name)
                page.go("/dashboard")
            else:
                output.value = "Correo o contraseña incorrectos"
        page.update()


    def go_to_register(e):
        page.go("/register")

    # --- Contenedor del login ---
    card = ft.Container(
        width=360,
        height=400,
        bgcolor="white",
        border_radius=20,
        padding=30,
        shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.GREY_400),
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
            controls=[
                ft.Text("Iniciar Sesión", size=26, weight=ft.FontWeight.BOLD, color="#031D47"),
                email,
                password,  # el icono ya está dentro
                ft.ElevatedButton("Entrar", on_click=login, bgcolor="#031D47", color="white", width=180),
                ft.TextButton("¿No tienes cuenta? Regístrate aquí", on_click=go_to_register),
                output,
            ],
        ),
    )

    return ft.Container(
        expand=True,
        alignment=ft.alignment.center,
        bgcolor="#F5F6FA",
        content=card
    )
