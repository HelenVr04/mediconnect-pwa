import os
import threading
import time
from dotenv import load_dotenv
import flet as ft
from firebase_service import db
from pages.home_page import HomePage
from pages.pacientes_page import PacientesContent
from pages.citas_page import CitasPage
from pages.historial_citas_page import HistorialCitasPage
from pages.login_page import login_page
from pages.register_page import register_page
from components.connection_banner import ConnectionBadge
from offline_manager import OfflineManager
from notification_manager import NotificationManager

# Cargar variables de entorno desde .env
load_dotenv()

def main(page: ft.Page):
    page.title = "MediConnect"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F5F6FA"
    
    # --- PWA & Mobile Configuration ---
    page.add_web_app_path_prefix = ""
    
    # --- Estado de Usuario ---
    current_user = {"logged_in": False}
    
    # Intentar restaurar sesi├│n
    try:
        saved_email = page.client_storage.get("user_email")
        saved_name = page.client_storage.get("user_name")
        if saved_email and saved_name:
            current_user["logged_in"] = True
            current_user["name"] = saved_name
            print(f"Sesi├│n restaurada para: {saved_name}")
    except Exception as e:
        print(f"Error restaurando sesi├│n: {e}")
    
    sidebar_state = {"pinned": False, "expanded": False}
    sidebar_expanded_width = 200
    sidebar_collapsed_width = 70

    # Referencias
    sidebar_content_ref = ft.Ref[ft.Column]()
    sidebar_container_ref = ft.Ref[ft.Container]()
    app_title_ref = ft.Ref[ft.Text]()
    menu_icon_ref = ft.Ref[ft.IconButton]()
    bottom_nav_ref = ft.Ref[ft.NavigationBar]()

    # Badge de conexi├│n
    connection_badge, update_connection_status, update_badge_visibility = ConnectionBadge(page, expanded=False)
    
    # Gestor Offline
    offline_manager = OfflineManager(page, db)

    # Gestor de Notificaciones
    notification_manager = NotificationManager(page, offline_manager, current_user)
    notification_manager.start_monitoring()

    # --- Browser Notification Bridge ---
    # Load notification bridge script
    page.overlay.append(
        ft.Container(
            content=ft.Markdown(
                value='<script src="/js/notification-bridge.js"></script>',
                extension_set="html",
            ),
            visible=False
        )
    )





    def check_connectivity_and_sync():
        try:
            online = offline_manager.is_online()
            update_connection_status(online)
            if online:
                synced = offline_manager.sync_pending_operations()
                if synced > 0:
                    page.snack_bar = ft.SnackBar(ft.Text(f"Sincronizaci├│n completada: {synced} cambios subidos"), bgcolor="green")
                    page.snack_bar.open = True
                    page.update()
        except Exception as e:
            print(f"Error en check_connectivity_and_sync: {e}")

    def open_dialog(dlg):
        page.dialog = dlg
        dlg.open = True
        page.update()

    def show_view(view_name):
        check_connectivity_and_sync()

        if view_name == "home":
            user_name = current_user.get("name", "Usuario")
            main_content.content.controls = [HomePage(page, db, user_name, open_dialog_callback=open_dialog, offline_manager=offline_manager, notification_manager=notification_manager)]
            notification_manager.request_permission()
            notification_manager.show_next_appointment_notification()
            if bottom_nav_ref.current:
                bottom_nav_ref.current.selected_index = 0
        elif view_name == "pacientes":
            pacientes_view = PacientesContent(page, db, offline_manager=offline_manager)
            main_content.content.controls = [pacientes_view]
            if bottom_nav_ref.current:
                bottom_nav_ref.current.selected_index = 1
        elif view_name == "citas":
            main_content.content.controls = [CitasPage(page, db, offline_manager=offline_manager, notification_manager=notification_manager)]
            if bottom_nav_ref.current:
                bottom_nav_ref.current.selected_index = 2
        elif view_name == "historial":
            main_content.content.controls = [HistorialCitasPage(page, db, offline_manager=offline_manager)]
            if bottom_nav_ref.current:
                bottom_nav_ref.current.selected_index = 3
        
        page.update()

    def logout(e=None):
        current_user["logged_in"] = False
        try:
            page.client_storage.remove("user_email")
            page.client_storage.remove("user_name")
        except:
            pass
        page.go("/")

    def confirm_logout(e):
        def close_dialog(e):
            page.close(dlg)

        def perform_logout(e):
            page.close(dlg)
            logout()

        dlg = ft.AlertDialog(
            title=ft.Text("Cerrar Sesi├│n"),
            content=ft.Text("┬┐Seguro que quieres salir?"),
            actions=[
                ft.TextButton("Cancelar", on_click=close_dialog),
                ft.TextButton("S├¡, salir", on_click=perform_logout, style=ft.ButtonStyle(color=ft.Colors.RED)),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.open(dlg)

    # --- Bottom Navigation Bar (Mobile) ---
    def handle_nav_change(e):
        idx = e.control.selected_index
        if idx == 0: show_view("home")
        elif idx == 1: show_view("pacientes")
        elif idx == 2: show_view("citas")
        elif idx == 3: show_view("historial")

    bottom_nav = ft.NavigationBar(
        ref=bottom_nav_ref,
        selected_index=0,
        on_change=handle_nav_change,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.HOME_OUTLINED, selected_icon=ft.Icons.HOME, label="Inicio"),
            ft.NavigationBarDestination(icon=ft.Icons.PEOPLE_OUTLINED, selected_icon=ft.Icons.PEOPLE, label="Pacientes"),
            ft.NavigationBarDestination(icon=ft.Icons.CALENDAR_MONTH_OUTLINED, selected_icon=ft.Icons.CALENDAR_MONTH, label="Citas"),
            ft.NavigationBarDestination(icon=ft.Icons.HISTORY_OUTLINED, selected_icon=ft.Icons.HISTORY, label="Historial"),
        ],
        bgcolor="#FFFFFF",
        indicator_color=ft.Colors.BLUE_100,
    )

    # --- Sidebar Logic (Desktop) ---
    def create_sidebar_item(icon, text, action, color=None):
        return ft.Container(
            content=ft.Row([
                ft.Icon(icon, color=color or "white", size=24),
                ft.Text(text, color=color or "white", size=16, weight=ft.FontWeight.W_500, 
                    opacity=1 if sidebar_state["expanded"] else 0, 
                    animate_opacity=200)
            ], spacing=15),
            padding=ft.padding.symmetric(horizontal=10, vertical=12),
            border_radius=10,
            on_click=action,
            ink=True,
        )

    def update_sidebar_items():
        if app_title_ref.current:
            app_title_ref.current.opacity = 1 if sidebar_state["expanded"] else 0
            app_title_ref.current.update()
        update_badge_visibility(sidebar_state["expanded"])
        if sidebar_content_ref.current:
            for control in sidebar_content_ref.current.controls:
                if isinstance(control, ft.Container) and isinstance(control.content, ft.Row):
                    if len(control.content.controls) > 1:
                        control.content.controls[1].opacity = 1 if sidebar_state["expanded"] else 0
            sidebar_content_ref.current.update()

    def expand_sidebar(e):
        if not sidebar_state["pinned"] and not sidebar_state["expanded"]:
            sidebar_state["expanded"] = True
            sidebar_container_ref.current.width = sidebar_expanded_width
            sidebar_container_ref.current.update()
            update_sidebar_items()

    def collapse_sidebar(e):
        if not sidebar_state["pinned"] and sidebar_state["expanded"]:
            sidebar_state["expanded"] = False
            sidebar_container_ref.current.width = sidebar_collapsed_width
            sidebar_container_ref.current.update()
            update_sidebar_items()

    def toggle_pin(e):
        sidebar_state["pinned"] = not sidebar_state["pinned"]
        if menu_icon_ref.current:
            menu_icon_ref.current.icon_color = ft.Colors.BLUE_400 if sidebar_state["pinned"] else "white"
            menu_icon_ref.current.update()

    sidebar = ft.Container(
        ref=sidebar_container_ref,
        width=sidebar_collapsed_width,
        bgcolor="#031D47",
        padding=10,
        animate=ft.Animation(300, "easeOut"),
        on_hover=lambda e: expand_sidebar(e) if e.data == "true" else collapse_sidebar(e),
        content=ft.Column(
            ref=sidebar_content_ref,
            spacing=5,
            controls=[
                ft.Row([
                    ft.IconButton(ref=menu_icon_ref, icon=ft.Icons.MENU_OPEN, icon_color="white", on_click=toggle_pin),
                    ft.Text("MediConnect", ref=app_title_ref, size=18, weight=ft.FontWeight.BOLD, color="white", opacity=0, animate_opacity=200)
                ]),
                ft.Divider(color="white", height=20),
                connection_badge,
                create_sidebar_item(ft.Icons.HOME, "Inicio", lambda _: show_view("home")),
                create_sidebar_item(ft.Icons.PEOPLE, "Pacientes", lambda _: show_view("pacientes")),
                create_sidebar_item(ft.Icons.CALENDAR_MONTH, "Agendar citas", lambda _: show_view("citas")),
                create_sidebar_item(ft.Icons.HISTORY, "Historial", lambda _: show_view("historial")),
                ft.Container(expand=True),
                create_sidebar_item(ft.Icons.LOGOUT, "Cerrar Sesión", confirm_logout, color=ft.Colors.RED_200),
            ]
        )
    )

    # Contenedor principal
    main_content = ft.Container(
        content=ft.Column(controls=[], expand=True),
        expand=True
    )

    # --- Responsive Layout ---
    def get_layout():
        # Si es m├│vil (< 768px), usar Bottom Navigation Bar
        if page.width < 768:
            mobile_header = ft.Container(
                content=ft.Row([
                    ft.Text("MediConnect", color="white", weight=ft.FontWeight.BOLD, size=20, expand=True),
                    ft.IconButton(
                        icon=ft.Icons.LOGOUT,
                        icon_color="white",
                        tooltip="Cerrar Sesión",
                        on_click=confirm_logout
                    ),
                    ft.Container(
                        content=ft.Icon(ft.Icons.WIFI if offline_manager.is_online() else ft.Icons.WIFI_OFF, 
                                      color="green" if offline_manager.is_online() else "red", size=20),
                        padding=5
                    )
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                bgcolor="#031D47",
                padding=ft.padding.symmetric(horizontal=15, vertical=12),
            )
            return ft.Column([
                mobile_header,
                main_content,
                bottom_nav
            ], expand=True, spacing=0)
        else:
            # Desktop: Sidebar + Content
            return ft.Row(controls=[sidebar, main_content], expand=True)

    def route_change(route):
        page.views.clear()

        if page.route == "/":
            page.views.append(ft.View("/", [login_page(page, current_user, show_view)]))
        elif page.route == "/register":
            page.views.append(ft.View("/register", [register_page(page, current_user, show_view)]))
        elif current_user["logged_in"]:
            # Dashboard View
            page.views.append(ft.View("/dashboard", [get_layout()]))
            show_view("home")
        else:
            page.go("/")
        page.update()

    def view_pop(view):
        page.views.pop()
        top_view = page.views[-1]
        page.go(top_view.route)

    page.on_route_change = route_change
    page.on_view_pop = view_pop
    
    # Evento de redimensionamiento para cambiar layout din├ímicamente
    def on_resize(e):
        if page.route == "/dashboard" and current_user["logged_in"]:
            route_change(page.route)
            
    page.on_resize = on_resize

    page.go("/")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8550))
    ft.app(target=main, port=port, view=ft.WEB_BROWSER, assets_dir="assets")
