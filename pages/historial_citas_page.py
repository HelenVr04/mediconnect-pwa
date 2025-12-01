import flet as ft
from datetime import datetime, timedelta

NAVY = "#031D47"
NAVY_LIGHT = "#0A2C66"

class HistorialCitasPage(ft.Container):
    def __init__(self, page: ft.Page, db, offline_manager=None):
        super().__init__()
        self.page_ref = page
        self.db = db
        self.offline_manager = offline_manager
        self.expand = True
        self.bgcolor = "#F6F7FB"
        self.padding = 20

        # Detectar móvil
        self.is_mobile = page.width < 768 if page.width else False

        # Estado de filtros
        self.filtro_actual = {"tipo": "todas", "paciente": None}
        self.citas_filtradas = []

        # Referencias
        self.search_field = ft.Ref[ft.TextField]()
        self.citas_container = ft.Ref[ft.Column]()
        self.paciente_dropdown = ft.Ref[ft.Dropdown]()
        self.filtro_buttons_container = ft.Ref[ft.Row]()

        self.setup_ui()

    def did_mount(self):
        # Cargar datos iniciales
        self.cargar_citas()

    def setup_ui(self):
        # Crear botones iniciales
        filtro_buttons = self.crear_filtro_buttons()
        
        # Barra de búsqueda y filtro por paciente
        search_bar = ft.TextField(
            ref=self.search_field,
            hint_text="Buscar por paciente o fecha...",
            prefix_icon=ft.Icons.SEARCH,
            border_color="#C3CCDB",
            focused_border_color=NAVY,
            on_change=self.buscar,
            expand=True,
        )
        
        paciente_filter = ft.Dropdown(
            ref=self.paciente_dropdown,
            label="Filtrar por paciente",
            options=self.cargar_pacientes_opciones(),
            on_change=self.cambiar_paciente,
            width=250 if not self.is_mobile else None, # Full width on mobile
            expand=True if self.is_mobile else False,
            border_color="#C3CCDB",
            focused_border_color=NAVY,
        )
        
        # Contenedor de citas
        citas_column = ft.Column(
            ref=self.citas_container,
            controls=[ft.ProgressRing()], # Placeholder
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        
        # Layout de filtros adaptativo
        filtros_layout = ft.Row([search_bar, paciente_filter], spacing=10)
        if self.is_mobile:
            filtros_layout = ft.Column([search_bar, paciente_filter], spacing=10)

        # Contenido principal
        self.content = ft.Column([
            # Header
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.HISTORY, color=NAVY, size=32),
                    ft.Text("Historial de Citas", size=28, weight=ft.FontWeight.BOLD, color=NAVY),
                ], spacing=10),
                padding=ft.padding.only(bottom=20),
            ),
            
            # Filtros
            ft.Container(
                content=ft.Column([
                    ft.Text("Filtrar por:", size=16, weight=ft.FontWeight.BOLD, color=NAVY),
                    filtro_buttons,
                ], spacing=10),
                padding=ft.padding.only(bottom=15),
            ),
            
            # Búsqueda y filtro por paciente
            filtros_layout,
            
            ft.Divider(height=20),
            
            # Lista de citas
            citas_column,
        ], spacing=10, expand=True)

    def cargar_pacientes_opciones(self):
        try:
            if self.offline_manager:
                from firebase_service import get_pacientes
                pacientes_list = get_pacientes(self.offline_manager)
                opciones = [ft.dropdown.Option("Todos")]
                for p in pacientes_list:
                    opciones.append(ft.dropdown.Option(p.get("nombre", "")))
                return opciones
            
            pacientes = self.db.collection("pacientes").stream()
            opciones = [ft.dropdown.Option("Todos")]
            for p in pacientes:
                data = p.to_dict()
                opciones.append(ft.dropdown.Option(data.get("nombre", "")))
            return opciones
        except:
            return [ft.dropdown.Option("Todos")]

    def crear_filtro_buttons(self):
        return ft.Row([
            ft.ElevatedButton(
                "Todas",
                icon=ft.Icons.ALL_INCLUSIVE,
                on_click=lambda e: self.cambiar_filtro("todas"),
                bgcolor=NAVY_LIGHT if self.filtro_actual["tipo"] == "todas" else ft.Colors.GREY_400,
                color="white",
            ),
            ft.ElevatedButton(
                "Día",
                icon=ft.Icons.TODAY,
                on_click=lambda e: self.cambiar_filtro("dia"),
                bgcolor=NAVY if self.filtro_actual["tipo"] == "dia" else ft.Colors.GREY_400,
                color="white",
            ),
            ft.ElevatedButton(
                "Semana",
                icon=ft.Icons.DATE_RANGE,
                on_click=lambda e: self.cambiar_filtro("semana"),
                bgcolor=NAVY if self.filtro_actual["tipo"] == "semana" else ft.Colors.GREY_400,
                color="white",
            ),
            ft.ElevatedButton(
                "Mes",
                icon=ft.Icons.CALENDAR_MONTH,
                on_click=lambda e: self.cambiar_filtro("mes"),
                bgcolor=NAVY if self.filtro_actual["tipo"] == "mes" else ft.Colors.GREY_400,
                color="white",
            ),
        ], ref=self.filtro_buttons_container, spacing=10, wrap=True)

    def cambiar_filtro(self, tipo):
        self.filtro_actual["tipo"] = tipo
        self.filtro_actual["paciente"] = None
        if self.paciente_dropdown.current:
            self.paciente_dropdown.current.value = None
        self.cargar_citas()
        
        # Actualizar estilos de botones existentes
        if self.filtro_buttons_container.current:
            for btn in self.filtro_buttons_container.current.controls:
                if isinstance(btn, ft.ElevatedButton):
                    # El texto del botón determina el tipo
                    btn_tipo = "todas"
                    if btn.text == "Día": btn_tipo = "dia"
                    elif btn.text == "Semana": btn_tipo = "semana"
                    elif btn.text == "Mes": btn_tipo = "mes"
                    
                    if btn_tipo == tipo:
                        btn.bgcolor = NAVY if tipo != "todas" else NAVY_LIGHT
                    else:
                        btn.bgcolor = ft.Colors.GREY_400
            self.filtro_buttons_container.current.update()

    def cambiar_paciente(self, e):
        self.filtro_actual["paciente"] = e.control.value if e.control.value != "Todos" else None
        self.cargar_citas()

    def buscar(self, e):
        self.cargar_citas()

    def cargar_citas(self):
        try:
            citas_list = []
            
            # Intentar obtener citas de Firebase
            try:
                docs = self.db.collection("citas").order_by("fechaHora", direction="DESCENDING").stream()
                all_citas = []
                for doc in docs:
                    d = doc.to_dict()
                    d["id"] = doc.id
                    all_citas.append(d)
                
                # Cachear si es posible
                if self.offline_manager:
                    try:
                        def json_serial(obj):
                            from datetime import datetime, date
                            if isinstance(obj, (datetime, date)):
                                return obj.isoformat()
                            raise TypeError (f"Type {type(obj)} not serializable")

                        import json
                        self.offline_manager.page.client_storage.set(
                            self.offline_manager.CITAS_KEY, 
                            json.dumps(all_citas, default=json_serial)
                        )
                    except Exception as e:
                        print(f"Error cacheando historial: {e}")
            except Exception as e:
                print(f"Error obteniendo citas de Firebase: {e}")
                all_citas = []
                if self.offline_manager:
                    all_citas = self.offline_manager.get_citas_cache()
                    all_citas.sort(key=lambda x: x.get("fechaHora", ""), reverse=True)

            # Filtrar en memoria
            for data in all_citas:
                cita_id = data.get("id")
                fecha_hora = data.get("fechaHora", "")
                
                # Determinar color del estado (MOVIDO ARRIBA)
                estado = data.get("estado", "pendiente")

                # Filtro de tiempo
                incluir = True
                
                # NUEVO: Excluir citas pendientes futuras del historial
                # El historial es para lo que YA PASÓ o YA SE COMPLETÓ
                if estado == "pendiente":
                    try:
                        # Si es pendiente y es futura, NO mostrar en historial (debe estar en Home)
                        cita_dt = datetime.strptime(fecha_hora, "%Y-%m-%d %H:%M")
                        if cita_dt > datetime.now():
                            incluir = False
                    except:
                        pass
                
                if not incluir:
                    continue

                if self.filtro_actual["tipo"] == "dia":
                    hoy = datetime.now().strftime("%Y-%m-%d")
                    if not fecha_hora.startswith(hoy):
                        incluir = False
                elif self.filtro_actual["tipo"] == "semana":
                    hoy = datetime.now()
                    inicio_semana = hoy - timedelta(days=hoy.weekday())
                    fin_semana = inicio_semana + timedelta(days=6)
                    fecha_obj = datetime.strptime(fecha_hora.split()[0], "%Y-%m-%d") if " " in fecha_hora else None
                    if not fecha_obj or not (inicio_semana.date() <= fecha_obj.date() <= fin_semana.date()):
                        incluir = False
                elif self.filtro_actual["tipo"] == "mes":
                    hoy = datetime.now()
                    if not fecha_hora.startswith(hoy.strftime("%Y-%m")):
                        incluir = False
                
                if not incluir:
                    continue

                # Filtro de paciente
                if self.filtro_actual["paciente"] and data.get("paciente") != self.filtro_actual["paciente"]:
                    continue
                
                # Filtro de búsqueda
                search_text = self.search_field.current.value.lower() if self.search_field.current and self.search_field.current.value else ""
                if search_text:
                    paciente_nombre = data.get("paciente", "").lower()
                    fh_lower = fecha_hora.lower()
                    if search_text not in paciente_nombre and search_text not in fh_lower:
                        continue
                
                # Determinar color del estado
                # estado = data.get("estado", "pendiente") # Ya definido arriba
                if estado == "completada":
                    estado_color = ft.Colors.GREEN_600
                    estado_bg = ft.Colors.GREEN_50
                    estado_icon = ft.Icons.CHECK_CIRCLE
                elif estado == "cancelada":
                    estado_color = ft.Colors.RED_600
                    estado_bg = ft.Colors.RED_50
                    estado_icon = ft.Icons.CANCEL
                else:
                    estado_color = ft.Colors.ORANGE_600
                    estado_bg = ft.Colors.ORANGE_50
                    estado_icon = ft.Icons.SCHEDULE
                
                # Crear tarjeta de cita
                citas_list.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Container(
                                content=ft.Icon(estado_icon, color="white", size=24),
                                bgcolor=estado_color,
                                padding=10,
                                border_radius=10,
                            ),
                            ft.Column([
                                ft.Text(data.get("paciente", "Desconocido"), weight=ft.FontWeight.BOLD, color=NAVY, size=16),
                                ft.Text(data.get("fechaHora", ""), color="#6F7A89", size=14),
                            ], spacing=2, expand=True),
                            ft.Container(
                                content=ft.Text(
                                    estado.upper(),
                                    size=12,
                                    weight=ft.FontWeight.BOLD,
                                    color=estado_color
                                ),
                                padding=ft.padding.symmetric(horizontal=10, vertical=5),
                                bgcolor=estado_bg,
                                border_radius=8,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.ARROW_FORWARD_IOS,
                                icon_size=16,
                                icon_color="#C3CCDB",
                                on_click=lambda e, cid=cita_id, cdata=data: self.mostrar_detalles_cita(cid, cdata)
                            )
                        ], alignment=ft.MainAxisAlignment.START),
                        padding=15,
                        border_radius=15,
                        bgcolor="white",
                        shadow=ft.BoxShadow(
                            blur_radius=10,
                            color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
                            offset=ft.Offset(0, 4)
                        ),
                        on_click=lambda e, cid=cita_id, cdata=data: self.mostrar_detalles_cita(cid, cdata),
                        ink=True,
                    )
                )
            
            if not citas_list:
                citas_list.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Icon(ft.Icons.CALENDAR_MONTH, size=64, color="#C3CCDB"),
                            ft.Text("No hay citas para mostrar", size=16, color="#6F7A89"),
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10),
                        padding=40,
                        alignment=ft.alignment.center,
                    )
                )
            
            if self.citas_container.current:
                self.citas_container.current.controls = citas_list
                self.citas_container.current.update()
        
        except Exception as e:
            print(f"Error al cargar citas: {e}")
            if self.citas_container.current:
                self.citas_container.current.controls = [ft.Text(f"Error: {e}", color="red")]
                self.citas_container.current.update()

    def mostrar_detalles_cita(self, cita_id, cita_data):
        try:
            if "estado" not in cita_data: cita_data["estado"] = "pendiente"
            if "observaciones" not in cita_data: cita_data["observaciones"] = ""
            
            observaciones_field = ft.TextField(value=cita_data.get("observaciones", ""), label="Observaciones", multiline=True, min_lines=3, max_lines=5, border_color="#031D47", focused_border_color=ft.Colors.BLUE_400, border_radius=10)
            confirmacion_text = ft.Text("", color=ft.Colors.GREEN_600, size=14, weight=ft.FontWeight.BOLD)
            
            def guardar_observaciones(e):
                try:
                    self.db.collection("citas").document(cita_id).update({"observaciones": observaciones_field.value})
                    cita_data["observaciones"] = observaciones_field.value
                    confirmacion_text.value = "✓ Observaciones guardadas correctamente"
                    confirmacion_text.color = ft.Colors.GREEN_600
                    confirmacion_text.update()
                except Exception as ex:
                    print(f"Error al guardar observaciones: {ex}")
                    if self.offline_manager:
                        self.offline_manager.queue_operation("citas", "update", {"observaciones": observaciones_field.value}, doc_id=cita_id)
                        cita_data["observaciones"] = observaciones_field.value
                        
                        # Actualización optimista del caché
                        try:
                            cached = self.offline_manager.get_citas_cache()
                            for c in cached:
                                if c.get("id") == cita_id:
                                    c["observaciones"] = observaciones_field.value
                                    break
                            self.offline_manager.save_citas_cache_from_dicts(cached)
                        except Exception as ex_cache:
                            print(f"Error actualizando caché historial optimista: {ex_cache}")

                        confirmacion_text.value = "✓ Guardado offline (pendiente sync)"
                        confirmacion_text.color = ft.Colors.ORANGE_600
                        confirmacion_text.update()
                    else:
                        confirmacion_text.value = f"✗ Error: {ex}"
                        confirmacion_text.color = ft.Colors.RED_600
                        confirmacion_text.update()
            
            def cerrar_modal(e):
                self.page_ref.overlay.clear()
                self.page_ref.update()
            
            estado = cita_data.get("estado", "pendiente")
            if estado == "completada": estado_color, estado_bg = ft.Colors.GREEN_600, ft.Colors.GREEN_50
            elif estado == "cancelada": estado_color, estado_bg = ft.Colors.RED_600, ft.Colors.RED_50
            else: estado_color, estado_bg = ft.Colors.ORANGE_600, ft.Colors.ORANGE_50
            
            modal = ft.Stack([
                ft.Container(bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK), expand=True, on_click=cerrar_modal),
                ft.Container(
                    content=ft.Container(
                        content=ft.Column([
                            ft.Row([ft.Text("Detalles de la Cita", size=20, weight=ft.FontWeight.BOLD, color=NAVY, expand=True), ft.IconButton(icon=ft.Icons.CLOSE, on_click=cerrar_modal, icon_color=NAVY)]),
                            ft.Divider(),
                            ft.Container(content=ft.Text(f"Estado: {estado.upper()}", size=14, weight=ft.FontWeight.BOLD, color=estado_color), padding=10, bgcolor=estado_bg, border_radius=8),
                            ft.Container(height=10),
                            ft.Row([ft.Icon(ft.Icons.PERSON, color=NAVY, size=20), ft.Text("Paciente:", weight=ft.FontWeight.BOLD, color="#6F7A89")], spacing=5),
                            ft.Text(cita_data.get('paciente', 'Desconocido'), size=16, color=NAVY),
                            ft.Container(height=10),
                            ft.Row([ft.Icon(ft.Icons.CALENDAR_MONTH, color=NAVY, size=20), ft.Text("Fecha y Hora:", weight=ft.FontWeight.BOLD, color="#6F7A89")], spacing=5),
                            ft.Text(cita_data.get('fechaHora', ''), size=16, color=NAVY),
                            ft.Container(height=10),
                            ft.Row([ft.Icon(ft.Icons.NOTES, color=NAVY, size=20), ft.Text("Observaciones:", weight=ft.FontWeight.BOLD, color="#6F7A89")], spacing=5),
                            observaciones_field,
                            ft.ElevatedButton("Guardar Observaciones", icon=ft.Icons.SAVE, on_click=guardar_observaciones, bgcolor="#031D47", color="white"),
                            confirmacion_text,
                        ], tight=True, spacing=5, scroll=ft.ScrollMode.AUTO),
                        padding=20, width=600, bgcolor="white", border_radius=15, shadow=ft.BoxShadow(blur_radius=20, color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK)),
                    ),
                    alignment=ft.alignment.center, expand=True,
                ),
            ])
            self.page_ref.overlay.append(modal)
            self.page_ref.update()
        except Exception as ex:
            print(f"Error al abrir modal: {ex}")
