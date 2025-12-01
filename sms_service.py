import os
from twilio.rest import Client

class SMSService:
    """Servicio para enviar mensajes de WhatsApp usando Twilio"""
    
    def __init__(self):
        # Credenciales de Twilio desde variables de entorno
        self.account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
        self.auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
        
        # Para WhatsApp, el formato es: whatsapp:+1234567890
        self.from_number = 'whatsapp:+14155238886'  # Twilio Sandbox WhatsApp (gratis)
        
        # Número del doctor en formato WhatsApp
        self.doctor_phone = 'whatsapp:+524411096931'
        
        # Inicializar cliente solo si hay credenciales
        self.client = None
        self.enabled = False
        
        if self.account_sid and self.auth_token:
            try:
                self.client = Client(self.account_sid, self.auth_token)
                self.enabled = True
                print("✓ WhatsApp Service habilitado con Twilio")
            except Exception as e:
                print(f"✗ Error inicializando Twilio: {e}")
                self.enabled = False
        else:
            print("⚠ WhatsApp Service deshabilitado (faltan credenciales de Twilio)")
            print("  Configura: TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN")
    
    def send_appointment_reminder(self, patient_name, time_text, appointment_datetime):
        """
        Envía un recordatorio de cita por WhatsApp
        
        Args:
            patient_name: Nombre del paciente
            time_text: Texto descriptivo del tiempo (ej: "en 30 min")
            appointment_datetime: Fecha/hora de la cita
        
        Returns:
            bool: True si se envió exitosamente, False si no
        """
        if not self.enabled:
            print("⚠ WhatsApp no enviado: servicio deshabilitado")
            return False
        
        # Formatear mensaje para WhatsApp
        message = f"""🔔 *MediConnect - Recordatorio de Cita*

Tienes cita con *{patient_name}* {time_text}

📅 Fecha/Hora: {appointment_datetime}

_Este es un recordatorio automático_"""
        
        try:
            # Enviar WhatsApp
            whatsapp_msg = self.client.messages.create(
                body=message,
                from_=self.from_number,
                to=self.doctor_phone
            )
            
            print(f"✓ WhatsApp enviado exitosamente (SID: {whatsapp_msg.sid})")
            print(f"  A: {self.doctor_phone}")
            print(f"  Mensaje: {message[:50]}...")
            return True
            
        except Exception as e:
            print(f"✗ Error enviando WhatsApp: {e}")
            return False
    
    def send_test_message(self):
        """Envía un WhatsApp de prueba"""
        if not self.enabled:
            print("⚠ WhatsApp de prueba no enviado: servicio deshabilitado")
            return False
        
        message = """🔔 *MediConnect - Prueba*

El sistema de notificaciones por WhatsApp está funcionando correctamente. ✅

_Este es un mensaje de prueba_"""
        
        try:
            whatsapp_msg = self.client.messages.create(
                body=message,
                from_=self.from_number,
                to=self.doctor_phone
            )
            print(f"✓ WhatsApp de prueba enviado (SID: {whatsapp_msg.sid})")
            return True
        except Exception as e:
            print(f"✗ Error enviando WhatsApp de prueba: {e}")
            return False

