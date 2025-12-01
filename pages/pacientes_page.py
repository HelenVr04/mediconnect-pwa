import flet as ft
from firebase_service import get_pacientes, add_paciente, update_paciente, delete_paciente
import re

class PacientesContent(ft.Container):
    def __init__(self, page: ft.Page, db=None, offline_manager=None):
        super().__init__()
        self.page_ref = page
        self.db = db
        self.offline_manager = offline_manager
        
        # Detectar si es móvil
        self.is_mobile = self.page_ref.width < 768 if self.page_ref.width else False
        
        self.expand = True
        self.padding = 20 if self.is_mobile else 30
        self.bgcolor = "#F5F6FA"
        self.alignment = ft.alignment.top_center

        # ---- Estilos ----
        self.input_style = {
            "border_color": "#031D47",
            "focused_border_color": ft.Colors.BLUE_400,
            "border_radius": 10,
            "text_size": 14,
            "content_padding": 10,
            "height": 45
        }

        self.setup_ui()

    def did_mount(self):
        self.cargar_pacientes(update=False)
        self.render_pacientes()

    def setup_ui(self):
        field_width = self.page_ref.width - 70 if self.is_mobile and self.page_ref.width else 300
        
        self.nombre = ft.TextField(label="Nombre Completo", width=350, prefix_icon=ft.Icons.PERSON, **self.input_style)
        self.edad = ft.TextField(label="Edad", width=120, prefix_icon=ft.Icons.NUMBERS, **self.input_style)
        self.telefono = ft.TextField(label="Teléfono", width=220, prefix_icon=ft.Icons.PHONE, **self.input_style)
        self.telefono.on_change = self.telefono_on_change
        
        self.output = ft.Text(color="red", size=12)
        
        self.paciente_actual = {"id": None}

        # ---- Diálogo del Formulario ----
        form_width = 300 if self.is_mobile else 350
        
        self.nombre.width = form_width
        self.edad.width = form_width
        self.telefono.width = form_width

        self.btn_guardar = ft.ElevatedButton(
            "Guardar", 
            on_click=self.guardar_paciente_click,
            bgcolor="#031D47",
            color="white",
            width=form_width,
            height=45
        )

        self.dialog_form = ft.AlertDialog(
            title=ft.Text("Datos del Paciente", weight=ft.FontWeight.BOLD, color="#031D47", text_align=ft.TextAlign.CENTER),
            content=ft.Container(
                content=ft.Column([
                    self.nombre,
                    self.edad, 
                    self.telefono,
                    self.output,
                    ft.Container(height=20) # Spacer for keyboard
                ], spacing=15, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO),
                padding=25,
                width=form_width + 40, # Add padding to width
                bgcolor="white",
                border_radius=20,
                alignment=ft.alignment.center
            ),
            actions=[
                ft.Column([
                    self.btn_guardar,
                    ft.TextButton(
                        "Cancelar",
                        on_click=self.cerrar_dialogo,
                        style=ft.ButtonStyle(color=ft.Colors.GREY_600),
                        width=form_width
                    ),
                ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER,
            shape=ft.RoundedRectangleBorder(radius=20),
            modal=True,
        )

        # ---- Lista de Pacientes (ListView) ----
        self.lista_pacientes = ft.ListView(
            expand=True,
            spacing=10,
            padding=10,
        )

        self.btn_nuevo_paciente = ft.ElevatedButton(
            "Agregar Paciente",
            icon=ft.Icons.ADD,
            on_click=self.abrir_formulario_agregar,
            style=ft.ButtonStyle(
                bgcolor="#031D47",
                color="white",
                padding=15,
                shape=ft.RoundedRectangleBorder(radius=10)
            )
        )

        self.content = ft.Column(
            [
                ft.Row([
                    ft.Text("Pacientes", size=24, weight=ft.FontWeight.BOLD, color="#031D47"),
                    self.btn_nuevo_paciente
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Divider(),
                self.lista_pacientes
            ],
            expand=True
        )

    def telefono_on_change(self, e):
        e.control.value = ''.join(filter(str.isdigit, e.control.value))
        self.page_ref.update()

    def cerrar_dialogo(self, e):
        self.page_ref.close(self.dialog_form)
        self.page_ref.update()

    def abrir_formulario_agregar(self, e):
        self.paciente_actual = {"id": None}
        self.nombre.value = ""
        self.edad.value = ""
        self.telefono.value = ""
        self.output.value = ""
        # Restaurar botón si estaba en estado de carga
        self.btn_guardar.disabled = False
        self.btn_guardar.content = ft.Text("Guardar")
        self.page_ref.open(self.dialog_form)
        self.page_ref.update()

    def guardar_paciente_click(self, e):
        if not self.nombre.value or not self.edad.value or not self.telefono.value:
            self.output.value = "Por favor completa todos los campos"
            self.page_ref.update()
            return

        if len(self.telefono.value) != 10 or not self.telefono.value.isdigit():
            self.output.value = "El teléfono debe tener 10 dígitos numéricos"
            self.page_ref.update()
            return

        # Deshabilitar botón y mostrar progreso
        self.btn_guardar.disabled = True
        self.btn_guardar.content = ft.ProgressRing(width=20, height=20, stroke_width=2, color="white")
        self.dialog_form.update()

        # Guardar o Actualizar
        try:
            if self.paciente_actual["id"]:
                # Actualizar
                result = update_paciente(self.paciente_actual["id"], self.nombre.value, self.edad.value, self.telefono.value, "", self.offline_manager)
                if result:
                    msg = "Paciente actualizado correctamente"
                    color = "green"
                    if result == "queued":
                        msg = "Actualización guardada offline (pendiente de sincronización)"
                        color = "orange"

                    self.page_ref.snack_bar = ft.SnackBar(ft.Text(msg, color="white"), bgcolor=color)
                    self.page_ref.snack_bar.open = True
                    self.cerrar_dialogo(None)
                    self.cargar_pacientes()
                else:
                    self.output.value = "Error al actualizar paciente"
                    # Restaurar botón
                    self.btn_guardar.disabled = False
                    self.btn_guardar.content = ft.Text("Guardar")
                    self.page_ref.update()
            else:
                # Crear
                result = add_paciente(self.nombre.value, self.edad.value, self.telefono.value, "", self.offline_manager)
                if result:
                    msg = "Paciente agregado correctamente"
                    color = "green"
                    if result == "queued":
                        msg = "Guardado en modo offline (pendiente de sincronización)"
                        color = "orange"
                    
                    self.page_ref.snack_bar = ft.SnackBar(ft.Text(msg, color="white"), bgcolor=color)
                    self.page_ref.snack_bar.open = True
                    self.cerrar_dialogo(None)
                    self.cargar_pacientes()
                else:
                    self.output.value = "Error al agregar paciente"
                    # Restaurar botón
                    self.btn_guardar.disabled = False
                    self.btn_guardar.content = ft.Text("Guardar")
                    self.page_ref.update()
        except Exception as ex:
            print(f"Error en guardar_paciente_click: {ex}")
            self.output.value = f"Error: {ex}"
            # Restaurar botón
            self.btn_guardar.disabled = False
            self.btn_guardar.content = ft.Text("Guardar")
            self.page_ref.update()

    def cargar_pacientes(self, update=True):
        self.pacientes = get_pacientes(self.offline_manager)
        if update:
            self.render_pacientes()
            self.page_ref.update()

    def get_initials(self, nombre):
        if not nombre:
            return "?"
        parts = nombre.split()
        if len(parts) >= 2:
            return f"{parts[0][0]}{parts[1][0]}".upper()
        return nombre[0].upper()

    def render_pacientes(self):
        print("Rendering pacientes...")
        self.lista_pacientes.controls = []
        
        if not self.pacientes:
            print("No patients found.")
            self.lista_pacientes.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.PERSON_OFF_OUTLINED, size=64, color=ft.Colors.GREY_400),
                        ft.Text("No hay pacientes registrados", color=ft.Colors.GREY_500, size=16)
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    alignment=ft.alignment.center,
                    padding=50
                )
            )
            self.page_ref.update()
            return

        print(f"Found {len(self.pacientes)} patients.")
        for p in self.pacientes:
            p_id = p.get("id")
            nombre = p.get("nombre", "Sin Nombre")
            print(f"Rendering patient: {nombre}")
            edad = p.get("edad", "N/A")
            telefono = p.get("telefono", "N/A")
            initials = self.get_initials(nombre)

            # --- Acciones (Responsive) ---
            if self.is_mobile:
                # Menú Popup para móviles
                actions_control = ft.PopupMenuButton(
                    icon=ft.Icons.MORE_VERT,
                    icon_color=ft.Colors.GREY_700,
                    items=[
                        ft.PopupMenuItem(
                            text="Editar", 
                            icon=ft.Icons.EDIT, 
                            on_click=lambda e, p=p: self.editar_paciente(p)
                        ),
                        ft.PopupMenuItem(
                            content=ft.Text("Eliminar", color="red"),
                            icon=ft.Icons.DELETE,
                            on_click=lambda e, pid=p_id: self.abrir_confirmacion(pid)
                        ),
                    ]
                )
            else:
                # Botones visibles para desktop
                actions_control = ft.Row([
                    ft.IconButton(
                        icon=ft.Icons.EDIT,
                        icon_color=ft.Colors.BLUE_600,
                        tooltip="Editar",
                        on_click=lambda e, p=p: self.editar_paciente(p)
                    ),
                    ft.IconButton(
                        icon=ft.Icons.DELETE,
                        icon_color=ft.Colors.RED_600,
                        tooltip="Eliminar",
                        on_click=lambda e, pid=p_id: self.abrir_confirmacion(pid)
                    ),
                ], spacing=0)

            # --- Card Content ---
            card_content = ft.Row([
                # Avatar
                ft.Container(
                    content=ft.CircleAvatar(
                        content=ft.Text(initials, color="white", weight=ft.FontWeight.BOLD),
                        bgcolor=ft.Colors.BLUE_700,
                        radius=24
                    ),
                    padding=ft.padding.only(right=10)
                ),
                # Info
                ft.Container(
                    content=ft.Column([
                        ft.Text(nombre, weight=ft.FontWeight.BOLD, size=16, color="#031D47", overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Row([
                            ft.Icon(ft.Icons.PHONE, size=14, color=ft.Colors.GREY_500),
                            ft.Text(telefono, size=13, color=ft.Colors.GREY_600),
                            ft.Container(width=5),
                            ft.Icon(ft.Icons.CAKE, size=14, color=ft.Colors.GREY_500),
                            ft.Text(f"{edad} años", size=13, color=ft.Colors.GREY_600),
                        ], spacing=2, wrap=True)
                    ], spacing=3, alignment=ft.MainAxisAlignment.CENTER),
                    expand=True,
                    on_click=lambda e, p=p: self.editar_paciente(p)
                ),
                # Actions
                actions_control
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

            # --- Card Container ---
            card = ft.Container(
                content=card_content,
                padding=15,
                bgcolor="white",
                border_radius=12,
                border=ft.border.all(1, "#E0E0E0"),
                shadow=ft.BoxShadow(
                    spread_radius=0,
                    blur_radius=5,
                    color=ft.Colors.with_opacity(0.1, "black"),
                    offset=ft.Offset(0, 2),
                ),
                animate_scale=ft.Animation(200, "easeOut"),
                on_hover=lambda e: self.hover_card(e)
            )
            
            self.lista_pacientes.controls.append(card)
        
        self.page_ref.update()

    def hover_card(self, e):
        e.control.scale = 1.01 if e.data == "true" else 1.0
        e.control.update()

    def editar_paciente(self, paciente):
        self.paciente_actual = paciente
        self.nombre.value = paciente.get("nombre", "")
        self.edad.value = str(paciente.get("edad", ""))
        self.telefono.value = paciente.get("telefono", "")
        self.output.value = ""
        self.page_ref.open(self.dialog_form)
        self.page_ref.update()

    def abrir_confirmacion(self, p_id):
        def confirmar_eliminar(e):
            result = delete_paciente(p_id, self.offline_manager)
            if result:
                msg = "Paciente eliminado"
                color = "green"
                if result == "queued":
                    msg = "Eliminación pendiente (offline)"
                    color = "orange"
                
                self.page_ref.snack_bar = ft.SnackBar(ft.Text(msg, color="white"), bgcolor=color)
                self.page_ref.snack_bar.open = True
                self.cargar_pacientes()
            else:
                self.page_ref.snack_bar = ft.SnackBar(ft.Text("Error al eliminar paciente", color="white"), bgcolor="red")
                self.page_ref.snack_bar.open = True
            
            self.page_ref.close(confirm_dialog)
            self.page_ref.update()

        confirm_dialog = ft.AlertDialog(
            title=ft.Text("Confirmar eliminación", weight=ft.FontWeight.BOLD, color="#031D47"),
            content=ft.Text("¿Seguro que deseas eliminar este paciente?"),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.page_ref.close(confirm_dialog)),
                ft.ElevatedButton(
                    "Eliminar",
                    on_click=confirmar_eliminar,
                    bgcolor="red",
                    color="white"
                )
            ],
            actions_alignment=ft.MainAxisAlignment.END
        )

        self.page_ref.open(confirm_dialog)
        self.page_ref.update()
