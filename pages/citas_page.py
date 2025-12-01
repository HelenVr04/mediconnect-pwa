import flet as ft
from firebase_admin import firestore
import datetime
from firebase_service import get_pacientes, get_citas

class CitasPage(ft.Container):
    def __init__(self, page: ft.Page, db, offline_manager=None, notification_manager=None):
        super().__init__()
        self.page_ref = page
        self.db = db
        self.offline_manager = offline_manager
        self.notification_manager = notification_manager
        self.expand = True
        self.bgcolor = "#F5F6FA"
        self.padding = 20

        # Detectar si es móvil
        self.is_mobile = page.width < 768 if page.width else False

        # --- Estilos ---
        self.input_style = {
            "border_color": "#031D47",
            "focused_border_color": ft.Colors.BLUE_400,
            "border_radius": 10,
            "text_size": 14,
            "content_padding": 15
        }

        # Referencias
        self.selected_paciente = ft.Ref[ft.Dropdown]()
        self.selected_fecha = ft.Ref[ft.TextField]()
        self.selected_hora = ft.Ref[ft.Dropdown]()
        self.observaciones_field = ft.Ref[ft.TextField]()
        self.status_text = ft.Ref[ft.Text]()
        self.calendar_column = ft.Ref[ft.Column]()

        # Estado del calendario
        hoy = datetime.date.today()
        self.hoy = hoy
        self.mes_mostrado = {"mes": hoy.month, "ano": hoy.year}
        self.dias_semana = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
        
        # Datos
        self.pacientes_list = []
        self.citas_del_mes = {}

        self.setup_ui()

    def did_mount(self):
        self.cargar_datos()

    def cargar_datos(self):
        # Cargar pacientes
        try:
            self.pacientes_list = get_pacientes(self.offline_manager)
            pacientes_opciones = [ft.dropdown.Option("Seleccione un paciente", disabled=True)] + [
                ft.dropdown.Option(p.get("nombre", "Sin nombre"))
                for p in self.pacientes_list
            ]
            if self.selected_paciente.current:
                self.selected_paciente.current.options = pacientes_opciones
                self.selected_paciente.current.update()
        except Exception as e:
            print(f"Error cargando pacientes: {e}")

        # Cargar calendario
        self.actualizar_calendario()

    def mes_anterior(self, e):
        if self.mes_mostrado["mes"] == 1:
            self.mes_mostrado["mes"] = 12
            self.mes_mostrado["ano"] -= 1
        else:
            self.mes_mostrado["mes"] -= 1
        self.actualizar_calendario()
    
    def mes_siguiente(self, e):
        if self.mes_mostrado["mes"] == 12:
            self.mes_mostrado["mes"] = 1
            self.mes_mostrado["ano"] += 1
        else:
            self.mes_mostrado["mes"] += 1
        self.actualizar_calendario()
    
    def actualizar_calendario(self):
        if self.calendar_column.current:
            self.calendar_column.current.controls = self.generar_calendario()
            self.calendar_column.current.update()

    def generar_calendario(self):
        calendario = []
        
        mes_actual = self.mes_mostrado["mes"]
        ano_actual = self.mes_mostrado["ano"]
        
        fecha_mostrada = datetime.date(ano_actual, mes_actual, 1)
        nombre_mes = fecha_mostrada.strftime("%B %Y")
        
        # Header con flechas de navegación
        calendario.append(
            ft.Container(
                content=ft.Row([
                    ft.IconButton(
                        icon=ft.Icons.ARROW_BACK_IOS,
                        icon_color="#031D47",
                        on_click=self.mes_anterior,
                        tooltip="Mes anterior",
                    ),
                    ft.Text(
                        nombre_mes,
                        size=20 if self.is_mobile else 24,
                        weight=ft.FontWeight.BOLD,
                        color="#031D47",
                        text_align=ft.TextAlign.CENTER,
                        expand=True,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.ARROW_FORWARD_IOS,
                        icon_color="#031D47",
                        on_click=self.mes_siguiente,
                        tooltip="Mes siguiente",
                    ),
                ], alignment=ft.MainAxisAlignment.CENTER),
                padding=ft.Padding(0, 10, 0, 20),
            )
        )

        day_width = 40 if self.is_mobile else 45
        encabezado = [
            ft.Container(
                content=ft.Text(
                    d,
                    color=ft.Colors.GREY_600,
                    weight=ft.FontWeight.BOLD,
                    size=12 if self.is_mobile else 14,
                ),
                width=day_width,
                alignment=ft.alignment.center,
            )
            for d in self.dias_semana
        ]
        calendario.append(
            ft.Row(encabezado, alignment=ft.MainAxisAlignment.CENTER, spacing=5)
        )

        primer_dia = datetime.date(ano_actual, mes_actual, 1).weekday()
        dias_en_mes = (
            datetime.date(ano_actual, mes_actual % 12 + 1, 1)
            - datetime.timedelta(days=1)
        ).day

        fecha_inicio_mes = f"{ano_actual}-{mes_actual:02d}-01 00:00"
        fecha_fin_mes = f"{ano_actual}-{mes_actual:02d}-{dias_en_mes} 23:59"

        self.citas_del_mes = {}

        # Consultar citas (usando get_citas para aprovechar caché)
        try:
            # get_citas maneja la lógica online/offline y caché
            todas_citas = get_citas(self.offline_manager)
            
            for data in todas_citas:
                fh = data.get("fechaHora", "")
                # Filtrar solo las del mes actual
                if " " in fh and fh >= fecha_inicio_mes and fh <= fecha_fin_mes:
                    fecha_part, hora_part = fh.split(" ")
                    if fecha_part not in self.citas_del_mes:
                        self.citas_del_mes[fecha_part] = []
                    self.citas_del_mes[fecha_part].append(hora_part)
                    
        except Exception as e:
            print(f"Error cargando calendario: {e}")
            # Si falla get_citas, intentamos leer caché directo por si acaso
            if self.offline_manager:
                cached_citas = self.offline_manager.get_citas_cache()
                for data in cached_citas:
                    fh = data.get("fechaHora", "")
                    if " " in fh and fh >= fecha_inicio_mes and fh <= fecha_fin_mes:
                        fecha_part, hora_part = fh.split(" ")
                        if fecha_part not in self.citas_del_mes:
                            self.citas_del_mes[fecha_part] = []
                        self.citas_del_mes[fecha_part].append(hora_part)

        fila_actual = [ft.Container(width=day_width) for _ in range(primer_dia)]

        for dia in range(1, dias_en_mes + 1):
            fecha_str = f"{ano_actual}-{mes_actual:02d}-{dia:02d}"
            citas_ocupadas = self.citas_del_mes.get(fecha_str, [])

            es_hoy = (
                dia == self.hoy.day
                and mes_actual == self.hoy.month
                and ano_actual == self.hoy.year
            )
            tiene_citas = len(citas_ocupadas) > 0
            
            fecha_dia = datetime.date(ano_actual, mes_actual, dia)
            es_pasado = fecha_dia < self.hoy

            bg = ft.Colors.WHITE
            border = ft.Colors.TRANSPARENT
            txt = ft.Colors.BLACK

            if es_hoy:
                bg = ft.Colors.BLUE_50
                txt = ft.Colors.BLUE_900
                border = ft.Colors.BLUE_400
            elif tiene_citas:
                bg = ft.Colors.ORANGE_50
            
            if es_pasado:
                txt = ft.Colors.GREY_400
                bg = ft.Colors.GREY_100

            def on_click_dia(e, fecha=fecha_str, ocupadas=citas_ocupadas):
                self.selected_fecha.current.value = fecha
                self.selected_fecha.current.update()

                if self.status_text.current:
                    self.status_text.current.value = ""
                    self.status_text.current.update()

                horas_disp = [ft.dropdown.Option("Seleccione una hora", disabled=True)]
                for h in range(9, 18):
                    hora_fmt = f"{h:02d}:00"
                    if hora_fmt not in ocupadas:
                        horas_disp.append(ft.dropdown.Option(hora_fmt))

                if len(horas_disp) == 1:
                    self.page_ref.snack_bar = ft.SnackBar(ft.Text("No hay horas disponibles en este día"))
                    self.page_ref.snack_bar.open = True
                    self.page_ref.update()
                    self.selected_hora.current.options.clear()
                    self.selected_hora.current.value = None
                else:
                    self.selected_hora.current.options.clear()
                    self.selected_hora.current.options.extend(horas_disp)
                    self.selected_hora.current.value = "Seleccione una hora"

                self.selected_hora.current.update()

            fila_actual.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(str(dia), weight=ft.FontWeight.BOLD, color=txt, size=12 if self.is_mobile else 14),
                            ft.Container(width=6, height=6, border_radius=3, bgcolor=(ft.Colors.ORANGE if tiene_citas else ft.Colors.TRANSPARENT)),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=2,
                    ),
                    width=day_width,
                    height=day_width,
                    bgcolor=bg,
                    border_radius=10,
                    border=ft.border.all(1, border),
                    on_click=on_click_dia if not es_pasado else None,
                    ink=True if not es_pasado else False,
                    alignment=ft.alignment.center,
                )
            )

            if len(fila_actual) == 7:
                calendario.append(ft.Row(fila_actual, alignment=ft.MainAxisAlignment.CENTER, spacing=5))
                fila_actual = []

        if fila_actual:
            while len(fila_actual) < 7:
                fila_actual.append(ft.Container(width=day_width))
            calendario.append(ft.Row(fila_actual, alignment=ft.MainAxisAlignment.CENTER, spacing=5))

        return calendario

    def guardar_cita(self, e):
        paciente = self.selected_paciente.current.value
        fecha = self.selected_fecha.current.value
        hora = self.selected_hora.current.value
        observaciones = self.observaciones_field.current.value or ""

        if not paciente or not fecha or not hora:
            self.page_ref.snack_bar = ft.SnackBar(ft.Text("Por favor completa todos los campos"))
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
            return

        fecha_hora_str = f"{fecha} {hora}"

        try:
            doc_ref = self.db.collection("citas").document()
            data = {
                "paciente": paciente,
                "fechaHora": fecha_hora_str,
                "observaciones": observaciones,
                "estado": "pendiente",
                "fecha_creacion": firestore.SERVER_TIMESTAMP
            }
            doc_ref.set(data)
            
            # Agregar ID a los datos para notificación
            data["id"] = doc_ref.id
            
            # Revisar inmediatamente si necesita notificación
            if self.notification_manager:
                self.notification_manager.check_new_appointment(data)
            
            # Notificación Central
            def cerrar_notificacion(e):
                self.page_ref.close(dlg_success)
                self.page_ref.update()

            dlg_success = ft.AlertDialog(
                title=ft.Text("¡Cita Agendada!", weight=ft.FontWeight.BOLD, color="#031D47", text_align=ft.TextAlign.CENTER),
                content=ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.CHECK_CIRCLE, color="green", size=60),
                        ft.Text("La cita se ha registrado correctamente.", text_align=ft.TextAlign.CENTER, size=16),
                        ft.Text(f"Paciente: {paciente}", text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.BOLD),
                        ft.Text(f"Fecha: {fecha_hora_str}", text_align=ft.TextAlign.CENTER),
                    ], spacing=10, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=10
                ),
                actions=[
                    ft.ElevatedButton("Aceptar", on_click=cerrar_notificacion, bgcolor="#031D47", color="white")
                ],
                actions_alignment=ft.MainAxisAlignment.CENTER,
            )
            self.page_ref.open(dlg_success)
            self.page_ref.update()

            self.limpiar_campos()
            self.actualizar_calendario()
            
        except Exception as e:
            print(f"Error al agendar cita: {e}")
            if self.offline_manager:
                data = {
                    "paciente": paciente,
                    "fechaHora": fecha_hora_str,
                    "observaciones": observaciones,
                    "estado": "pendiente",
                    "fecha_creacion": str(datetime.datetime.now())
                }
                self.offline_manager.queue_operation("citas", "create", data)
                
                # Actualización optimista del caché
                try:
                    cached = self.offline_manager.get_citas_cache()
                    data_cache = data.copy()
                    data_cache["id"] = "temp_" + str(datetime.datetime.now().timestamp())
                    cached.append(data_cache)
                    self.offline_manager.save_citas_cache_from_dicts(cached)
                except Exception as ex:
                    print(f"Error actualizando caché citas optimista: {ex}")

                # Notificación Central Offline
                def cerrar_notificacion_off(e):
                    self.page_ref.close(dlg_offline)
                    self.page_ref.update()

                dlg_offline = ft.AlertDialog(
                    title=ft.Text("Guardado Offline", weight=ft.FontWeight.BOLD, color="orange", text_align=ft.TextAlign.CENTER),
                    content=ft.Container(
                        content=ft.Column([
                            ft.Icon(ft.Icons.WIFI_OFF, color="orange", size=60),
                            ft.Text("Cita guardada localmente.", text_align=ft.TextAlign.CENTER, size=16),
                            ft.Text("Se sincronizará cuando recuperes la conexión.", text_align=ft.TextAlign.CENTER, size=12, color="grey"),
                        ], spacing=10, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=10
                    ),
                    actions=[
                        ft.ElevatedButton("Entendido", on_click=cerrar_notificacion_off, bgcolor="orange", color="white")
                    ],
                    actions_alignment=ft.MainAxisAlignment.CENTER,
                )
                self.page_ref.open(dlg_offline)
                self.page_ref.update()
                
                self.limpiar_campos()
                self.actualizar_calendario()
            else:
                self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Error al agendar: {e}"))
                self.page_ref.snack_bar.open = True
                self.page_ref.update()

    def limpiar_campos(self):
        self.selected_paciente.current.value = "Seleccione un paciente"
        self.selected_fecha.current.value = ""
        self.selected_hora.current.value = None
        self.observaciones_field.current.value = ""
        self.selected_hora.current.options.clear()
        
        self.selected_paciente.current.update()
        self.selected_fecha.current.update()
        self.selected_hora.current.update()
        self.observaciones_field.current.update()
        
        if self.status_text.current:
            self.status_text.current.value = ""
            self.status_text.current.update()

    def setup_ui(self):
        field_width = 280 if self.is_mobile else 320

        form_section = ft.Container(
            content=ft.Column(
                [
                    ft.Text("Nueva Cita", size=20, weight=ft.FontWeight.BOLD, color="#031D47"),
                    ft.Divider(),
                    ft.Dropdown(
                        ref=self.selected_paciente,
                        label="Seleccionar Paciente",
                        hint_text="Seleccione un paciente",
                        value="Seleccione un paciente",
                        options=[ft.dropdown.Option("Cargando...", disabled=True)],
                        width=field_width,
                        prefix=ft.Icon(ft.Icons.PERSON),
                        **self.input_style,
                    ),
                    ft.TextField(
                        ref=self.selected_fecha,
                        label="Fecha Seleccionada",
                        read_only=True,
                        width=field_width,
                        prefix=ft.Icon(ft.Icons.CALENDAR_MONTH),
                        **self.input_style,
                    ),
                    ft.Dropdown(
                        ref=self.selected_hora,
                        label="Hora Disponible",
                        hint_text="Seleccione una hora",
                        width=field_width,
                        prefix=ft.Icon(ft.Icons.ACCESS_TIME),
                        **self.input_style,
                    ),
                    ft.TextField(
                        ref=self.observaciones_field,
                        label="Observaciones (Opcional)",
                        hint_text="Notas o síntomas del paciente",
                        width=field_width,
                        multiline=True,
                        min_lines=2,
                        max_lines=4,
                        prefix=ft.Icon(ft.Icons.NOTES),
                        **self.input_style,
                    ),
                    ft.Text(ref=self.status_text, size=14, text_align=ft.TextAlign.CENTER),
                    ft.ElevatedButton(
                        "Confirmar Cita",
                        on_click=self.guardar_cita,
                        style=ft.ButtonStyle(
                            bgcolor="#031D47",
                            color="white",
                            padding=20,
                            shape=ft.RoundedRectangleBorder(radius=10),
                        ),
                        width=field_width,
                    ),
                ],
                spacing=15,
            ),
            padding=20,
            bgcolor="white",
            border_radius=15,
            shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.GREY_300),
        )

        calendar_section = ft.Container(
            content=ft.Column(
                ref=self.calendar_column,
                controls=[ft.ProgressRing()], # Placeholder
                spacing=10,
            ),
            padding=20,
            bgcolor="white",
            border_radius=15,
            shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.GREY_300),
        )

        self.content = ft.Column(
            [form_section, calendar_section],
            spacing=20,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ) if self.is_mobile else ft.Row(
            [form_section, calendar_section],
            spacing=30,
            vertical_alignment=ft.CrossAxisAlignment.START,
            alignment=ft.MainAxisAlignment.CENTER,
        )
