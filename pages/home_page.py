import flet as ft
from datetime import datetime
from firebase_service import get_total_pacientes_count, get_citas_hoy_count, get_citas

NAVY = "#031D47"
NAVY_LIGHT = "#0A2C66"

class HomePage(ft.Container):
    def __init__(self, page: ft.Page, db, user_name="Usuario", open_dialog_callback=None, offline_manager=None, notification_manager=None):
        super().__init__()
        self.page_ref = page
        self.db = db
        self.user_name = user_name
        self.open_dialog_callback = open_dialog_callback
        self.offline_manager = offline_manager
        self.notification_manager = notification_manager
        self.expand = True
        self.padding = 0
        
        # Estado inicial
        self.total_pacientes = 0
        self.citas_hoy = 0
        self.pending_citas = 0
        self.citas_cards = []
        
        self.setup_ui()

    # ... (rest of methods)

    def setup_ui(self):
        # ... (existing card setup)
        self.card_pacientes = self.create_card_item("Pacientes Totales", "...", ft.Icons.PEOPLE, ["#031D47", "#055099"])
        self.card_citas_hoy = self.create_card_item("Citas de Hoy", "...", ft.Icons.TODAY, ["#031D47", "#007A4D"])
        self.card_pendientes = self.create_card_item("Pendientes", "...", ft.Icons.PENDING_ACTIONS, ["#031D47", "#C97A00"])
        
        cards_row = ft.ResponsiveRow(
            controls=[
                self.card_pacientes,
                self.card_citas_hoy,
                self.card_pendientes
            ],
            spacing=20,
        )

        # Crear el contenedor de citas ANTES de cargar datos
        self.citas_container = ft.Column(spacing=15)
        
        # Contenido principal
        contenido = ft.Column(
            [
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Column([
                                ft.Text(f"¡Hola, {self.user_name}!", size=28, weight=ft.FontWeight.BOLD, color=NAVY),
                                ft.Text("Aquí tienes el resumen de tu día.", size=16, color="#6F7A89"),
                            ], spacing=5, expand=True),
                            # Botones de notificaciones
                            ft.Row([
                                ft.ElevatedButton(
                                    "🔔 Activar",
                                    on_click=self.request_notification_permission,
                                    bgcolor=NAVY,
                                    color="white",
                                    style=ft.ButtonStyle(
                                        shape=ft.RoundedRectangleBorder(radius=12),
                                        padding=ft.padding.symmetric(horizontal=15, vertical=10),
                                    ),
                                    tooltip="Activar permisos de notificaciones",
                                ),
                                ft.ElevatedButton(
                                    "🧪 Probar",
                                    on_click=self.test_notification,
                                    bgcolor="#007A4D",
                                    color="white",
                                    style=ft.ButtonStyle(
                                        shape=ft.RoundedRectangleBorder(radius=12),
                                        padding=ft.padding.symmetric(horizontal=15, vertical=10),
                                    ),
                                    tooltip="Enviar notificación de prueba al navegador",
                                ),
                                ft.ElevatedButton(
                                    "🔍 Diagnóstico",
                                    on_click=self.show_diagnostic,
                                    bgcolor="#C97A00",
                                    color="white",
                                    style=ft.ButtonStyle(
                                        shape=ft.RoundedRectangleBorder(radius=12),
                                        padding=ft.padding.symmetric(horizontal=15, vertical=10),
                                    ),
                                    tooltip="Ver estado del sistema de notificaciones",
                                ),
                            ], spacing=10),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ], spacing=5),
                    padding=ft.padding.only(bottom=10)
                ),
                
                ft.Container(content=cards_row, padding=ft.padding.symmetric(vertical=10), bgcolor=None),
                
                ft.Text("Próximas Citas", size=20, weight=ft.FontWeight.BOLD, color=NAVY),
                
                self.citas_container,
            ],
            spacing=20,
            alignment=ft.MainAxisAlignment.START,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

        # Usar ListView para scroll
        self.content = ft.ListView(
            controls=[ft.Container(content=contenido, padding=ft.padding.all(20), bgcolor=None)],
            expand=True,
            padding=0,
        )
        
        # Cargar datos DESPUÉS de crear todos los contenedores
        self.cargar_datos()

    def create_card_item(self, titulo, valor, icon, gradient_colors):
        def animate_hover(e):
            if e.data == "true":
                e.control.shadow = ft.BoxShadow(blur_radius=20, color=ft.Colors.with_opacity(0.4, gradient_colors[0]), offset=ft.Offset(0, 10))
                e.control.scale = 1.05
            else:
                e.control.shadow = ft.BoxShadow(blur_radius=15, color=ft.Colors.with_opacity(0.2, gradient_colors[0]), offset=ft.Offset(0, 8))
                e.control.scale = 1.0
            e.control.update()

        return ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=ft.Icon(icon, color="white", size=24),
                        padding=10,
                        bgcolor=ft.Colors.with_opacity(0.2, "white"),
                        border_radius=10,
                    ),
                    ft.Column([
                        ft.Text(valor, size=28, weight=ft.FontWeight.BOLD, color="white"),
                        ft.Text(titulo, size=14, color="white", weight=ft.FontWeight.W_500, opacity=0.9),
                    ], spacing=0)
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            ),
            padding=20,
            gradient=ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=gradient_colors),
            border_radius=20,
            shadow=ft.BoxShadow(blur_radius=15, color=ft.Colors.with_opacity(0.2, gradient_colors[0]), offset=ft.Offset(0, 8)),
            height=140,
            animate=ft.Animation(duration=300, curve=ft.AnimationCurve.EASE_OUT),
            on_hover=animate_hover,
            scale=1.0,
            col={"xs": 12, "md": 4}, # Responsive column span
        )

    def request_notification_permission(self, e):
        """Request notification permission by triggering the JS script"""
        try:
            # Trigger a test notification via localStorage
            import json
            import datetime
            notification_data = {
                "title": "🔔 Activar Notificaciones",
                "body": "Haz clic en 'Permitir' cuando el navegador te lo pida",
                "timestamp": str(datetime.datetime.now())
            }
            self.page_ref.client_storage.set("pending_notification", json.dumps(notification_data))
            
            # Show a snackbar to guide the user
            self.page_ref.snack_bar = ft.SnackBar(
                content=ft.Text("Revisa la barra de direcciones del navegador para permitir notificaciones 🔔"),
                bgcolor=NAVY,
                duration=5000
            )
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
        except Exception as ex:
            print(f"Error requesting notification permission: {ex}")

    def test_notification(self, e):
        """Send a test notification to the browser immediately"""
        try:
            import json
            import datetime
            notification_data = {
                "title": "🎉 ¡Notificación de Prueba!",
                "body": f"Esta es una notificación del navegador enviada a las {datetime.datetime.now().strftime('%H:%M:%S')}",
                "timestamp": str(datetime.datetime.now())
            }
            self.page_ref.client_storage.set("pending_notification", json.dumps(notification_data))
            
            # Show confirmation
            self.page_ref.snack_bar = ft.SnackBar(
                content=ft.Text("✅ Notificación enviada! Revisa la esquina de tu pantalla 🔔"),
                bgcolor="#007A4D",
                duration=3000
            )
            self.page_ref.snack_bar.open = True
            self.page_ref.update()
        except Exception as ex:
            print(f"Error sending test notification: {ex}")

    def show_diagnostic(self, e):
        """Show diagnostic information about the notification system"""
        try:
            diagnostic_text = """
📊 DIAGNÓSTICO DEL SISTEMA DE NOTIFICACIONES

Por favor, abre la consola del navegador (F12) y verifica:

✅ Deberías ver estos mensajes:
   - "🚀 NOTIFICATION LOGIC LOADING..."
   - "✅ NOTIFICATION LOGIC LOADED SUCCESSFULLY"
   - "✅ SW Registered: /"
   
❌ Si NO ves esos mensajes:
   1. El script notification_logic.js NO se está cargando
   2. Revisa la pestaña "Network" en DevTools
   3. Busca "notification_logic.js" - ¿aparece?
   
🔔 Estado de Permisos:
   - Revisa la consola: "📊 Current permission: ???"
   - Debe decir "granted" para que funcione
   
🛠️ Pasos para arreglar:
   1. Presiona F12 (DevTools)
   2. Ve a Console
   3. Copia TODO lo que veas
   4. Compártelo conmigo
            """
            
            dlg = ft.AlertDialog(
                title=ft.Text("🔍 Diagnóstico de Notificaciones", weight=ft.FontWeight.BOLD),
                content=ft.Container(
                    content=ft.Text(diagnostic_text, size=13),
                    width=600,
                ),
                actions=[
                    ft.TextButton("Cerrar", on_click=lambda e: self.page_ref.close(dlg))
                ],
            )
            
            self.page_ref.open(dlg)
            self.page_ref.update()
        except Exception as ex:
            print(f"Error showing diagnostic: {ex}")

    def cargar_datos(self):
        """Carga los datos del dashboard: total de pacientes, citas de hoy y pendientes"""
        try:
            # Cargar total de pacientes
            try:
                self.total_pacientes = get_total_pacientes_count(self.db)
            except Exception as e:
                print(f"Error obteniendo total de pacientes: {e}")
                # Intentar desde cache offline
                if self.offline_manager:
                    cached_pacientes = self.offline_manager.get_pacientes_cache()
                    self.total_pacientes = len(cached_pacientes)
                else:
                    self.total_pacientes = 0
            
            # Cargar citas de hoy
            try:
                self.citas_hoy = get_citas_hoy_count(self.db)
            except Exception as e:
                print(f"Error obteniendo citas de hoy: {e}")
                self.citas_hoy = 0
            
            # Cargar citas pendientes
            try:
                citas_pendientes = self.db.collection("citas").where("estado", "==", "pendiente").stream()
                self.pending_citas = len(list(citas_pendientes))
            except Exception as e:
                print(f"Error obteniendo citas pendientes: {e}")
                # Intentar desde cache offline
                if self.offline_manager:
                    cached_citas = self.offline_manager.get_citas_cache()
                    self.pending_citas = len([c for c in cached_citas if c.get("estado", "pendiente") == "pendiente"])
                else:
                    self.pending_citas = 0
            
            # Actualizar las tarjetas
            self.actualizar_cards()
            
            # Cargar las citas próximas
            self.citas_cards = self.cargar_citas_cards()
            if self.citas_container:
                self.citas_container.controls = self.citas_cards
            
            # Actualizar la UI
            try:
                if self.page_ref:
                    self.page_ref.update()
            except Exception as e:
                print(f"Error actualizando UI: {e}")
                
        except Exception as e:
            print(f"Error general en cargar_datos: {e}")
            import traceback
            traceback.print_exc()
    
    def actualizar_cards(self):
        """Actualiza los valores de las tarjetas del dashboard"""
        try:
            # Actualizar tarjeta de pacientes
            if self.card_pacientes and self.card_pacientes.content:
                valor_text = self.card_pacientes.content.controls[1].controls[0]
                valor_text.value = str(self.total_pacientes)
            
            # Actualizar tarjeta de citas de hoy
            if self.card_citas_hoy and self.card_citas_hoy.content:
                valor_text = self.card_citas_hoy.content.controls[1].controls[0]
                valor_text.value = str(self.citas_hoy)
            
            # Actualizar tarjeta de pendientes
            if self.card_pendientes and self.card_pendientes.content:
                valor_text = self.card_pendientes.content.controls[1].controls[0]
                valor_text.value = str(self.pending_citas)
        except Exception as e:
            print(f"Error actualizando cards: {e}")

    def cargar_citas_cards(self):
        citas_list = []
        try:
            now = datetime.now()
            fecha_actual = now.strftime("%Y-%m-%d %H:%M")

            try:
                # CAMBIO IMPORTANTE: Filtrar por estado "pendiente" en lugar de fecha
                # Esto evita problemas de timezone en el servidor
                citas = (
                    self.db.collection("citas")
                    .where("estado", "==", "pendiente")
                    .stream()
                )
                
                # Convertir a lista y ordenar en memoria
                citas_docs = []
                for doc in citas:
                    citas_docs.append(doc)
                
                # Ordenar por fecha (las más próximas primero)
                citas_docs.sort(key=lambda x: x.to_dict().get("fechaHora", ""))
                
                # Usar esta lista ordenada
                citas = citas_docs
                
            except Exception as e:
                print(f"Error cargando citas (offline?): {e}")
                citas = []
                if self.offline_manager:
                    cached_citas = self.offline_manager.get_citas_cache()
                    for c_data in cached_citas:
                        # En offline también priorizamos el estado pendiente
                        if c_data.get("estado", "pendiente") == "pendiente":
                            class MockDoc:
                                def __init__(self, data):
                                    self._data = data
                                    self.id = data.get("id")
                                def to_dict(self):
                                    return self._data
                            citas.append(MockDoc(c_data))
                    citas.sort(key=lambda x: x.to_dict().get("fechaHora", ""))

            count = 0
            for c in citas:
                data = c.to_dict()
                if data.get("estado", "pendiente") != "pendiente":
                    continue
                    
                if count >= 5:
                    break
                    
                cita_id = c.id
                fecha_val = data.get("fechaHora", "")
                if isinstance(fecha_val, datetime):
                    fecha = fecha_val.strftime("%Y-%m-%d %H:%M")
                else:
                    fecha = str(fecha_val)

                citas_list.append(
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Container(
                                    content=ft.Icon(ft.Icons.CALENDAR_MONTH, color="white", size=24),
                                    bgcolor=NAVY,
                                    padding=10,
                                    border_radius=10,
                                ),
                                ft.Column(
                                    [
                                        ft.Text(data.get("paciente", "Desconocido"), weight=ft.FontWeight.BOLD, color=NAVY, size=16),
                                        ft.Text(fecha, color="#6F7A89", size=14),
                                    ],
                                    spacing=2,
                                ),
                                ft.Container(expand=True),
                                ft.IconButton(
                                    icon=ft.Icons.ARROW_FORWARD_IOS,
                                    icon_size=16,
                                    icon_color="#C3CCDB",
                                    on_click=lambda e, cid=cita_id, cdata=data: self.mostrar_detalles_cita(e, cid, cdata)
                                )
                            ],
                            alignment=ft.MainAxisAlignment.START,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=ft.padding.all(15),
                        border_radius=15,
                        bgcolor="white",
                        shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK), offset=ft.Offset(0, 4)),
                        on_click=lambda e, cid=cita_id, cdata=data: self.mostrar_detalles_cita(e, cid, cdata),
                        ink=True,
                    )
                )
                count += 1

            if not citas_list:
                citas_list.append(
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Container(
                                    content=ft.Icon(ft.Icons.EVENT_AVAILABLE, size=40, color=NAVY),
                                    padding=20,
                                    bgcolor="#E6EBF5",
                                    border_radius=50,
                                ),
                                ft.Text("¡Todo al día!", size=18, weight=ft.FontWeight.BOLD, color=NAVY),
                                ft.Text("No tienes citas próximas programadas.", size=14, color="#6F7A89"),
                            ],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=10,
                        ),
                        padding=40,
                        alignment=ft.alignment.center,
                        bgcolor="white",
                        border_radius=20,
                        shadow=ft.BoxShadow(blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
                    )
                )

        except Exception as e:
            citas_list.append(ft.Text(f"Error cargando citas: {e}", color="red"))

        return citas_list

    def mostrar_detalles_cita(self, e, cita_id, cita_data):
        # ... (Lógica del modal, igual que antes pero usando self.db, self.page_ref, etc.)
        # Por brevedad, copiaré la lógica del modal aquí, adaptándola a la clase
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
                    # Fallback offline
                    if self.offline_manager:
                         self.offline_manager.queue_operation("citas", "update", {"observaciones": observaciones_field.value}, doc_id=cita_id)
                         cita_data["observaciones"] = observaciones_field.value
                         confirmacion_text.value = "✓ Guardado offline (pendiente sync)"
                         confirmacion_text.update()
                    else:
                        confirmacion_text.value = f"✗ Error: {ex}"
                        confirmacion_text.color = ft.Colors.RED_600
                        confirmacion_text.update()

            def actualizar_estado(nuevo_estado):
                try:
                    self.db.collection("citas").document(cita_id).update({"estado": nuevo_estado})
                    self.page_ref.overlay.clear()
                    self.page_ref.update()
                    self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Cita marcada como {nuevo_estado}"))
                    self.page_ref.snack_bar.open = True
                    self.page_ref.update()
                    # Recargar datos
                    self.cargar_datos()
                except Exception as ex:
                    if self.offline_manager:
                        self.offline_manager.queue_operation("citas", "update", {"estado": nuevo_estado}, doc_id=cita_id)
                        self.page_ref.overlay.clear()
                        self.page_ref.update()
                        self.page_ref.snack_bar = ft.SnackBar(ft.Text(f"Estado actualizado offline"))
                        self.page_ref.snack_bar.open = True
                        self.page_ref.update()
                        self.cargar_datos()
                    else:
                        print(f"Error al actualizar estado: {ex}")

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
                            ft.Container(height=15),
                            ft.Row([
                                ft.ElevatedButton("Marcar Completada", icon=ft.Icons.CHECK_CIRCLE, on_click=lambda e: confirmar_completado(e), bgcolor=ft.Colors.GREEN_600, color="white", expand=True, disabled=(estado != "pendiente")),
                                ft.ElevatedButton("Cancelar Cita", icon=ft.Icons.CANCEL, on_click=lambda e: confirmar_cancelacion(e), bgcolor=ft.Colors.RED_600, color="white", expand=True, disabled=(estado != "pendiente")),
                            ], spacing=10),
                        ], tight=True, spacing=5, scroll=ft.ScrollMode.AUTO),
                        padding=20, width=600, bgcolor="white", border_radius=15, shadow=ft.BoxShadow(blur_radius=20, color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK)),
                    ),
                    alignment=ft.alignment.center, expand=True,
                ),
            ])
            
            def confirmar_cancelacion(e):
                def cerrar_confirmacion(e):
                    self.page_ref.close(dlg_confirm)

                def realizar_cancelacion(e):
                    self.page_ref.close(dlg_confirm)
                    actualizar_estado("cancelada")

                dlg_confirm = ft.AlertDialog(
                    title=ft.Text("Confirmar Cancelación", weight=ft.FontWeight.BOLD, color="#031D47"),
                    content=ft.Text("¿Estás seguro de que deseas cancelar esta cita?"),
                    actions=[
                        ft.TextButton("No, mantener", on_click=cerrar_confirmacion),
                        ft.ElevatedButton("Sí, cancelar", on_click=realizar_cancelacion, bgcolor="red", color="white"),
                    ],
                    actions_alignment=ft.MainAxisAlignment.END,
                )
                self.page_ref.open(dlg_confirm)
                self.page_ref.update()

            def confirmar_completado(e):
                def cerrar_confirmacion(e):
                    self.page_ref.close(dlg_confirm)

                def realizar_completado(e):
                    self.page_ref.close(dlg_confirm)
                    actualizar_estado("completada")

                dlg_confirm = ft.AlertDialog(
                    title=ft.Text("Confirmar Completado", weight=ft.FontWeight.BOLD, color="#031D47"),
                    content=ft.Text("¿Confirmas que la cita ha sido completada?"),
                    actions=[
                        ft.TextButton("Cancelar", on_click=cerrar_confirmacion),
                        ft.ElevatedButton("Sí, completar", on_click=realizar_completado, bgcolor="green", color="white"),
                    ],
                    actions_alignment=ft.MainAxisAlignment.END,
                )
                self.page_ref.open(dlg_confirm)
                self.page_ref.update()

            self.page_ref.overlay.append(modal)
            self.page_ref.update()
        except Exception as ex:
            print(f"Error al abrir modal: {ex}")
