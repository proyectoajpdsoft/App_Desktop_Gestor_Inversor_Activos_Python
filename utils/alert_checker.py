# utils/alert_checker.py

import threading
import time
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
from database.queries import AlertasCRUD
from utils.yfinance_helper import obtener_precio_actual

class AlertChecker(threading.Thread):
    def __init__(self, queue, settings_provider):
        super().__init__(daemon=True)
        self.queue = queue
        self.settings_provider = settings_provider
        self.stopped = threading.Event()

    def run(self):
        while not self.stopped.is_set():
            config = self.settings_provider()
            intervalo_segundos = config.get('intervalo_alertas', 15) * 60
            if config.get('alertar_pantalla', False) or config.get('alertar_email', False):
                self.check_alerts(config)
            else:
                print(f"[{time.ctime()}] Motor de alertas en pausa (desactivado en configuración).")
            self.stopped.wait(intervalo_segundos)

    def check_alerts(self, config):
        alertas = AlertasCRUD.obtener_activas_para_checker()
        if not alertas: return

        print(f"[{time.ctime()}] Comprobando {len(alertas)} alertas activas...")
        triggered_alerts = []
        for alerta in alertas:
            time.sleep(1)
            precio_actual = obtener_precio_actual(alerta['simbolo'])
            if precio_actual is None: continue
            
            hit = False
            if alerta['condicion'] == '>=' and precio_actual >= alerta['valor']: hit = True
            elif alerta['condicion'] == '<=' and precio_actual <= alerta['valor']: hit = True
            
            if hit:
                alerta_info = dict(alerta)
                alerta_info['precio_actual'] = precio_actual
                triggered_alerts.append(alerta_info)
                
                fecha_notificacion = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                AlertasCRUD.desactivar_y_registrar(alerta['id'], fecha_notificacion)

        if not triggered_alerts: return

        # Notificaciones en pantalla (siguen siendo individuales)
        if config.get('alertar_pantalla', False):
            for alerta in triggered_alerts:
                titulo = f"¡Alerta de Precio: {alerta['simbolo']}!"
                cuerpo = (f"Condición: {alerta['condicion']} {alerta['valor']:.2f} USD\n"
                          f"Precio Actual: {alerta['precio_actual']:.2f} USD")
                self.queue.put({'tipo': 'notificacion_escritorio', 'titulo': titulo, 'cuerpo': cuerpo})
        
        # Notificación por email (agrupada)
        if config.get('alertar_email', False):
            self.send_grouped_email(triggered_alerts, config)

    def send_grouped_email(self, alerts, config):
        try:
            required_keys = ['smtp_servidor', 'smtp_puerto', 'smtp_usuario', 'smtp_password', 'email_emisor', 'email_destinatario']
            if not all(config.get(key) for key in required_keys):
                raise ValueError("Configuración de email incompleta.")

            simbolos = ", ".join([a['simbolo'] for a in alerts])
            subject = f"Alerta de precio en activos: {simbolos}"

            body_parts = []
            for alerta in alerts:
                sector_str = f"Sector: {alerta['sector']}\n" if alerta['tipo'] == 'Acción' and alerta['sector'] else ""
                part = (
                    "======\n"
                    f"Tipo de activo: {alerta['tipo']}\n"
                    f"Activo: {alerta['simbolo']} - {alerta['nombre']}\n"
                    f"{sector_str}"
                    f"Condición: {alerta['condicion']} {alerta['valor']:.2f} USD\n"
                    f"Precio Actual: {alerta['precio_actual']:.2f} USD\n"
                    "======"
                )
                body_parts.append(part)
            
            body = "\n\n".join(body_parts)
            footer = "\n\nAlerta lanzada por ProyectoA Gestor de activos (http://proyectoa.com)"
            full_body = f"{subject}\n\n{body}{footer}"

            msg = MIMEText(full_body); msg['Subject'] = subject
            msg['From'] = config['email_emisor']; msg['To'] = config['email_destinatario']

            with smtplib.SMTP_SSL(config['smtp_servidor'], config['smtp_puerto']) as server:
                server.login(config['smtp_usuario'], config['smtp_password'])
                server.send_message(msg)
            print("Email de alerta agrupado enviado con éxito.")
        except Exception as e:
            error_msg = f"Error al enviar email de alerta: {e}"
            self.queue.put({'tipo': 'error_email', 'mensaje': error_msg})
            print(error_msg)

    def stop(self):
        self.stopped.set()