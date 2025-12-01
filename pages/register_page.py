import flet as ft
from firebase_service import register_user
import re

def register_page(page, current_user, show_view):
    nombre = ft.TextField(label="Nombre Completo", width=250, color=ft.Colors.BLACK, prefix_icon=ft.Icons.PERSON)
    telefono = ft.TextField(label="Teléfono (10 dígitos)", width=250, color=ft.Colors.BLACK, prefix_icon=ft.Icons.PHONE)
    email = ft.TextField(label="Correo electrónico", width=250, color=ft.Colors.BLACK, prefix_icon=ft.Icons.EMAIL)
    password = ft.TextField(
        label="Contraseña",
        password=True,
        width=250,
        color=ft.Colors.BLACK,
        prefix_icon=ft.Icons.LOCK
    )
    output = ft.Text(color="red")

    # Validar que solo sean números en el teléfono
    def telefono_on_change(e):
        e.control.value = ''.join(filter(str.isdigit, e.control.value))
        page.update()
    telefono.on_change = telefono_on_change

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

    def register(e):
        if not nombre.value:
            output.value = "Por favor ingresa tu nombre"
        elif not telefono.value or not telefono.value.isdigit() or len(telefono.value) != 10:
            output.value = "El teléfono debe tener exactamente 10 dígitos"
        elif not email.value or not re.match(r'^[^@]+@[^@]+\.[^@]+', email.value):
            output.value = "Correo inválido"
        elif not password.value or len(password.value) < 6:
            output.value = "La contraseña debe tener al menos 6 caracteres"
        else:
            # Pasar nombre y teléfono a register_user
            result = register_user(email.value, password.value, nombre.value, telefono.value)
            if result:
                current_user["logged_in"] = True
                current_user["name"] = nombre.value
                current_user["phone"] = telefono.value
                page.client_storage.set("user_email", email.value)
                page.client_storage.set("user_name", nombre.value)
                page.client_storage.set("user_phone", telefono.value)
                page.go("/dashboard")
            else:
                output.value = "El correo ya está registrado"
        page.update()


    # --- Contenedor del registro ---
    card = ft.Container(
        width=360,
        height=550, # Aumentado para el campo de teléfono
        bgcolor="white",
        border_radius=20,
        padding=30,
        shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.GREY_400),
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
            controls=[
                ft.Text("Crear Cuenta", size=26, weight=ft.FontWeight.BOLD, color="#031D47"),
                nombre,
                telefono,
                email,
                password,
                ft.ElevatedButton("Registrar", on_click=register, bgcolor="#031D47", color="white", width=180),
                ft.TextButton("¿Ya tienes cuenta? Inicia sesión", on_click=lambda _: page.go("/")),
                output
            ],
        ),
    )

    return ft.Container(
        expand=True,
        alignment=ft.alignment.center,
        bgcolor="#E6EAF0",
        content=card
    )
