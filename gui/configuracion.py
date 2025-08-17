# gui/configuracion.py

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
from utils.settings_manager import save_settings, load_settings
from utils.encryption import encrypt_password, decrypt_password

class PestanaConfiguracion:
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent, padding=20)
        
        # Diccionario para almacenar las variables de control de Tkinter
        self.settings_vars = {
            'alertar_pantalla': ttk.BooleanVar(),
            'alertar_email': ttk.BooleanVar(),
            'intervalo_alertas': ttk.IntVar(),
            'smtp_servidor': ttk.StringVar(),
            'smtp_puerto': ttk.IntVar(),
            'smtp_usuario': ttk.StringVar(),
            'smtp_password': ttk.StringVar(),
            'email_emisor': ttk.StringVar(),
            'email_destinatario': ttk.StringVar(),
        }
        
        self.setup_ui()
        self.load_settings_to_ui()

    def setup_ui(self):
        # Frame de Configuración General
        frame_general = ttk.LabelFrame(self.frame, text="Configuración General y Alertas", padding=15)
        frame_general.pack(fill=X, pady=(0, 20))
        
        ttk.Checkbutton(frame_general, text="Mostrar alerta en pantalla al alcanzar el objetivo", variable=self.settings_vars['alertar_pantalla']).pack(anchor=W, pady=5)
        ttk.Checkbutton(frame_general, text="Enviar alerta por email al alcanzar el objetivo", variable=self.settings_vars['alertar_email']).pack(anchor=W, pady=5)
        
        frame_intervalo = ttk.Frame(frame_general)
        frame_intervalo.pack(fill=X, pady=10)
        ttk.Label(frame_intervalo, text="Intervalo de comprobación de alertas (minutos):").pack(side=LEFT, padx=(0, 10))
        ttk.Spinbox(frame_intervalo, from_=1, to=1440, textvariable=self.settings_vars['intervalo_alertas'], width=8).pack(side=LEFT)

        # Frame de Configuración de Email
        frame_email = ttk.LabelFrame(self.frame, text="Configuración del Servidor de Email (SMTP)", padding=15)
        frame_email.pack(fill=X)
        frame_email.columnconfigure(1, weight=1)

        ttk.Label(frame_email, text="Servidor SMTP:").grid(row=0, column=0, sticky=W, padx=5, pady=5)
        ttk.Entry(frame_email, textvariable=self.settings_vars['smtp_servidor']).grid(row=0, column=1, sticky=EW, padx=5, pady=5)
        
        ttk.Label(frame_email, text="Puerto SMTP:").grid(row=1, column=0, sticky=W, padx=5, pady=5)
        ttk.Entry(frame_email, textvariable=self.settings_vars['smtp_puerto']).grid(row=1, column=1, sticky=EW, padx=5, pady=5)

        ttk.Label(frame_email, text="Usuario SMTP:").grid(row=2, column=0, sticky=W, padx=5, pady=5)
        ttk.Entry(frame_email, textvariable=self.settings_vars['smtp_usuario']).grid(row=2, column=1, sticky=EW, padx=5, pady=5)

        ttk.Label(frame_email, text="Contraseña SMTP:").grid(row=3, column=0, sticky=W, padx=5, pady=5)
        ttk.Entry(frame_email, textvariable=self.settings_vars['smtp_password'], show="*").grid(row=3, column=1, sticky=EW, padx=5, pady=5)

        ttk.Label(frame_email, text="Email Emisor:").grid(row=4, column=0, sticky=W, padx=5, pady=5)
        ttk.Entry(frame_email, textvariable=self.settings_vars['email_emisor']).grid(row=4, column=1, sticky=EW, padx=5, pady=5)

        ttk.Label(frame_email, text="Email Destinatario:").grid(row=5, column=0, sticky=W, padx=5, pady=5)
        ttk.Entry(frame_email, textvariable=self.settings_vars['email_destinatario']).grid(row=5, column=1, sticky=EW, padx=5, pady=5)

        # Botón de Guardar
        ttk.Button(self.frame, text="Guardar Configuración", command=self.save_settings_from_ui, bootstyle="success").pack(pady=20, anchor=E)

    def get_current_settings(self):
        """Devuelve un diccionario con la configuración actual, ideal para el motor de alertas."""
        settings = {}
        for key, var in self.settings_vars.items():
            settings[key] = var.get()
        # La contraseña se necesita desencriptada para el motor
        settings['smtp_password'] = self.settings_vars['smtp_password'].get()
        return settings

    def save_settings_from_ui(self):
        """Recoge los valores de la UI, encripta la contraseña y guarda en el fichero JSON."""
        current_config = self.get_current_settings()
        
        # Encriptar la contraseña antes de guardarla
        password = current_config.get('smtp_password', '')
        current_config['smtp_password_encrypted'] = encrypt_password(password)
        # Eliminar la contraseña en texto plano del diccionario a guardar
        del current_config['smtp_password']
        
        # Cargar configuración existente para no perder otros datos
        all_settings = load_settings()
        all_settings['app_config'] = current_config
        save_settings(all_settings)
        
        messagebox.showinfo("Éxito", "La configuración ha sido guardada correctamente.", parent=self.frame)

    def load_settings_to_ui(self):
        """Carga los valores del fichero JSON a los widgets de la UI."""
        settings = load_settings().get('app_config', {})
        
        for key, var in self.settings_vars.items():
            if key == 'smtp_password':
                # Desencriptar la contraseña para mostrarla (o no, pero la cargamos)
                encrypted_pass = settings.get('smtp_password_encrypted', '')
                decrypted_pass = decrypt_password(encrypted_pass)
                var.set(decrypted_pass)
            else:
                # Cargar el valor guardado, o un valor por defecto si no existe
                default_value = False if isinstance(var, ttk.BooleanVar) else 0 if isinstance(var, ttk.IntVar) else ""
                var.set(settings.get(key, default_value))
        
        # Valores por defecto más razonables si no hay nada guardado
        if not settings:
            self.settings_vars['alertar_pantalla'].set(True)
            self.settings_vars['intervalo_alertas'].set(15)
            self.settings_vars['smtp_puerto'].set(465)