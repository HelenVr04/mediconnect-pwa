import threading
import time
import datetime
import json
import flet as ft
from firebase_service import get_citas

class NotificationManager:
    def __init__(self, page: ft.Page, offline_manager=None, current_user=None):
        self.page = page
        self.offline_manager = offline_manager
        self.current_user = current_user
        self.running = False
        self.thread = None
        self.notified_appointments = set()
        
        # Cargar notificaciones ya enviadas del storage local si existe
        try:
            saved = page.client_storage.get("notified_appointments")
            if saved:
                self.notified_appointments = set(saved)
        except:
            pass
    
    def request_permission(self):
        """Solicita permiso para notificaciones"""
        pass  # Las notificaciones se activan automáticamente

    def send_notification(self, title, body, patient_name=None, appointment_time=None):
        """Envía notificación usando localStorage y SnackBar"""
        # 1. Guardar notificación en localStorage para que JavaScript la detecte
        notification_data = {
            "title": title,
            "body": body,
            "timestamp": str(datetime.datetime.now())
        }
        
        try:
            self.page.client_storage.set("pending_notification", json.dumps(notification_data))
            print(f"📬 Notification queued: {title}")
        except Exception as e:
            print(f"Error guardando notificación: {e}")
        
        # 2. SnackBar como respaldo visual dentro de la app
        try:
            self.page.snack_bar = ft.SnackBar(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE, color="white", size=28),
                        ft.Text(title, size=18, weight=ft.FontWeight.BOLD, color="white"),
                    ], spacing=10),
                    ft.Text(body, size=15, color="white"),
                ], spacing=8, tight=True),
                action="CERRAR",
                bgcolor=ft.Colors.BLUE_900,
                duration=20000,  # 20 segundos
                action_color="white"
            )
            self.page.snack_bar.open = True
            self.page.update()
        except Exception as e:
            print(f"Error mostrando SnackBar: {e}")

    def start_monitoring(self):
        """Inicia el hilo de monitoreo en segundo plano"""
        if self.running:
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()

    def stop_monitoring(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)

    def _monitor_loop(self):
        """Bucle infinito que revisa citas cada minuto"""
        while self.running:
            try:
                self.check_appointments()
            except Exception as e:
                print(f"Error en monitor de notificaciones: {e}")
            
            # Esperar 60 segundos antes de la siguiente revisión
            for _ in range(60):
                if not self.running:
                    break
                time.sleep(1)

    def check_appointments(self):
        """Revisa y notifica citas que están dentro de la próxima hora"""
        # Verificar si el usuario está logueado
        if not self.current_user or not self.current_user.get("logged_in", False):
            return

        citas = get_citas(self.offline_manager)
        ahora = datetime.datetime.now()
        
        # Buscar citas dentro de la próxima hora (3600 segundos)
        VENTANA_NOTIFICACION = 60 * 60  # 60 minutos

        for cita in citas:
            cita_id = cita.get("id")
            if not cita_id: continue
            
            # Si ya notificamos esta cita, saltar
            if cita_id in self.notified_appointments:
                continue
                
            fecha_hora_str = cita.get("fechaHora")
            if not fecha_hora_str: continue
                
            try:
                cita_dt = datetime.datetime.strptime(fecha_hora_str, "%Y-%m-%d %H:%M")
                diff_seconds = (cita_dt - ahora).total_seconds()
                
                # Solo notificar si la cita está dentro de la próxima hora
                if 0 < diff_seconds <= VENTANA_NOTIFICACION:
                    paciente = cita.get("paciente", "Paciente")
                    
                    # Formatear mensaje amigable
                    minutos = int(diff_seconds / 60)
                    if minutos < 60:
                        tiempo_texto = f"en {minutos} min"
                    else:
                        horas = int(minutos / 60)
                        rest_min = minutos % 60
                        tiempo_texto = f"en {horas}h {rest_min}m"

                    # Cita próxima detectada
                    
                    self.send_notification(
                        "Próxima Cita Detectada", 
                        f"Tienes cita con {paciente} {tiempo_texto} ({fecha_hora_str})",
                        patient_name=paciente,
                        appointment_time=fecha_hora_str
                    )
                    
                    # Marcar como notificada
                    self.notified_appointments.add(cita_id)
                    self._save_notified_state()
                    
            except ValueError:
                pass

    def _save_notified_state(self):
        """Guarda el estado de notificaciones para persistencia"""
        try:
            self.page.client_storage.set("notified_appointments", list(self.notified_appointments))
        except:
            pass

    def check_new_appointment(self, cita_data):
        """
        Revisa inmediatamente si una cita recién creada necesita notificación.
        Útil para notificar sin esperar el ciclo de 60 segundos.
        
        Args:
            cita_data: Diccionario con los datos de la cita (debe tener 'id' y 'fechaHora')
        """
        cita_id = cita_data.get("id")
        if not cita_id or cita_id in self.notified_appointments:
            return
        
        fecha_hora_str = cita_data.get("fechaHora")
        if not fecha_hora_str:
            return
        
        try:
            ahora = datetime.datetime.now()
            cita_dt = datetime.datetime.strptime(fecha_hora_str, "%Y-%m-%d %H:%M")
            diff_seconds = (cita_dt - ahora).total_seconds()
            
            # Notificar si la cita está dentro de la próxima hora
            VENTANA_NOTIFICACION = 60 * 60  # 60 minutos
            if 0 < diff_seconds <= VENTANA_NOTIFICACION:
                paciente = cita_data.get("paciente", "Paciente")
                
                # Formatear mensaje amigable
                minutos = int(diff_seconds / 60)
                if minutos < 60:
                    tiempo_texto = f"en {minutos} min"
                else:
                    horas = int(minutos / 60)
                    rest_min = minutos % 60
                    tiempo_texto = f"en {horas}h {rest_min}m"

                # Cita próxima detectada (inmediata)
                
                self.send_notification(
                    "Próxima Cita Detectada", 
                    f"Tienes cita con {paciente} {tiempo_texto} ({fecha_hora_str})",
                    patient_name=paciente,
                    appointment_time=fecha_hora_str
                )
                
                # Marcar como notificada
                self.notified_appointments.add(cita_id)
                self._save_notified_state()
                
        except ValueError as e:
            print(f"Error parseando fecha de cita: {e}")

    def show_next_appointment_notification(self):
        """
        Muestra una notificación con la próxima cita programada.
        Se llama al iniciar la app.
        """
        # Verificar si el usuario está logueado
        if not self.current_user or not self.current_user.get("logged_in", False):
            return

        citas = get_citas(self.offline_manager)
        
        if not citas:
            return
        
        ahora = datetime.datetime.now()
        proxima_cita = None
        menor_diferencia = None
        
        # Buscar la cita más próxima en el futuro
        for cita in citas:
            # Solo considerar citas pendientes
            if cita.get("estado") != "pendiente":
                continue
                
            fecha_hora_str = cita.get("fechaHora")
            if not fecha_hora_str:
                continue
            
            try:
                cita_dt = datetime.datetime.strptime(fecha_hora_str, "%Y-%m-%d %H:%M")
                diff_seconds = (cita_dt - ahora).total_seconds()
                
                # Solo considerar citas futuras
                if diff_seconds > 0:
                    if menor_diferencia is None or diff_seconds < menor_diferencia:
                        menor_diferencia = diff_seconds
                        proxima_cita = cita
            except ValueError:
                continue
        
        # Si encontramos una próxima cita, mostrar notificación
        if proxima_cita:
            paciente = proxima_cita.get("paciente", "Paciente")
            fecha_hora_str = proxima_cita.get("fechaHora", "")
            
            # Formatear tiempo restante
            minutos = int(menor_diferencia / 60)
            horas = int(minutos / 60)
            dias = int(horas / 24)
            
            if dias > 0:
                tiempo_texto = f"en {dias} día{'s' if dias > 1 else ''}"
            elif horas > 0:
                rest_min = minutos % 60
                tiempo_texto = f"en {horas}h {rest_min}m"
            else:
                tiempo_texto = f"en {minutos} min"
            
            # Próxima cita encontrada
            
            mensaje_completo = f"Tu próxima cita es con {paciente} {tiempo_texto} ({fecha_hora_str})"
            
            # Mostrar notificación tradicional
            self.send_notification(
                "Próxima Cita Programada",
                mensaje_completo,
                patient_name=paciente,
                appointment_time=fecha_hora_str
            )
            
            # NUEVO: Mostrar diálogo de alerta MUY VISIBLE
            try:
                def cerrar_dialogo(e):
                    self.page.close(dlg)
                
                dlg = ft.AlertDialog(
                    modal=True,
                    title=ft.Row([
                        ft.Icon(ft.Icons.CALENDAR_TODAY, color=ft.Colors.BLUE_700, size=32),
                        ft.Text("📅 Próxima Cita", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_700),
                    ], spacing=10),
                    content=ft.Container(
                        content=ft.Column([
                            ft.Text(
                                f"Tienes una cita programada con:",
                                size=16,
                                color=ft.Colors.GREY_700
                            ),
                            ft.Container(
                                content=ft.Column([
                                    ft.Row([
                                        ft.Icon(ft.Icons.PERSON, color=ft.Colors.BLUE_600),
                                        ft.Text(paciente, size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                                    ], spacing=8),
                                    ft.Row([
                                        ft.Icon(ft.Icons.ACCESS_TIME, color=ft.Colors.ORANGE_600),
                                        ft.Text(tiempo_texto.upper(), size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_700),
                                    ], spacing=8),
                                    ft.Row([
                                        ft.Icon(ft.Icons.CALENDAR_MONTH, color=ft.Colors.GREEN_600),
                                        ft.Text(fecha_hora_str, size=16, color=ft.Colors.GREEN_700),
                                    ], spacing=8),
                                ], spacing=12),
                                padding=20,
                                bgcolor=ft.Colors.BLUE_50,
                                border_radius=10,
                                margin=ft.margin.symmetric(vertical=10)
                            ),
                        ], spacing=10, tight=True),
                        width=400
                    ),
                    actions=[
                        ft.TextButton(
                            "ENTENDIDO",
                            on_click=cerrar_dialogo,
                            style=ft.ButtonStyle(
                                color=ft.Colors.WHITE,
                                bgcolor=ft.Colors.BLUE_700,
                                padding=15
                            )
                        ),
                    ],
                    actions_alignment=ft.MainAxisAlignment.END,
                )
                
                self.page.open(dlg)
            except Exception as e:
                print(f"Error mostrando diálogo: {e}")

