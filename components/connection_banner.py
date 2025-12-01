import flet as ft

def ConnectionBadge(page, expanded=False):
    """
    Badge que muestra el estado de conexión adaptándose al sidebar.
    - Sidebar colapsado: Solo punto de color
    - Sidebar expandido: Punto + texto
    """
    is_online = True
    
    status_text = ft.Ref[ft.Text]()
    status_icon = ft.Ref[ft.Icon]()
    
    def update_connection_status(online):
        """Actualiza el estado visual del badge"""
        if status_icon.current:
            if online:
                status_icon.current.color = ft.Colors.GREEN_600
            else:
                status_icon.current.color = ft.Colors.RED_600
            
            if status_text.current:
                status_text.current.value = "En línea" if online else "Sin conexión"
                status_text.current.color = ft.Colors.GREEN_600 if online else ft.Colors.RED_600
            
            page.update()
    
    def update_badge_visibility(is_expanded):
        """Actualiza la visibilidad del texto según el estado del sidebar"""
        if status_text.current:
            status_text.current.opacity = 1 if is_expanded else 0
            page.update()
    
    # El badge adaptable
    badge = ft.Container(
        content=ft.Row([
            ft.Icon(
                ref=status_icon,
                name=ft.Icons.CIRCLE,
                color=ft.Colors.GREEN_600,
                size=12
            ),
            ft.Text(
                ref=status_text,
                value="En línea",
                size=12,
                weight=ft.FontWeight.W_500,
                color=ft.Colors.GREEN_600,
                opacity=1 if expanded else 0,
                animate_opacity=200
            ),
        ], spacing=8, tight=True),
        padding=ft.padding.symmetric(horizontal=10, vertical=8),
        border_radius=10,
    )
    
    return badge, update_connection_status, update_badge_visibility
