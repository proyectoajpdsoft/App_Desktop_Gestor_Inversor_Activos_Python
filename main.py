# main.py

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.dialogs import Messagebox
from gui.interfaz_principal import InterfazPrincipal
from database.connection import inicializar_bd
import queue
import threading
import sqlite3
from utils.alert_checker import AlertChecker
from PIL import Image
import pystray
## ================== INICIO DE LA CORRECCIÓN DEFINITIVA ==================
from windows_toasts import Toast, WindowsToaster # <-- 1. Importar la nueva librería
## =================== FIN DE LA CORRECCIÓN DEFINITIVA ===================

tray_icon = None

def main():
    inicializar_bd()
    
    root = ttk.Window(themename="darkly") 
    root.title("ProyectoA - Gestor de Inversiones en Bolsa")
    root.geometry("1500x950")
    root.minsize(1200, 700)
    
    app = None
    alert_checker = None
    queue_check_id = None
    
    ## --- 2. Preparar el notificador de la nueva librería ---
    toaster = WindowsToaster('ProyectoA - Gestor de Inversiones')

    def on_exit_handler(icon_instance=None):
        """Función centralizada y robusta para manejar la salida de la aplicación."""
        global tray_icon
        if icon_instance: icon_instance.stop()
        if queue_check_id: root.after_cancel(queue_check_id)
        if alert_checker and alert_checker.is_alive():
            alert_checker.stop()
            alert_checker.join()
        if app: app.save_all_settings()
        root.destroy()

    def create_tray_icon():
        global tray_icon
        image = Image.open("icon.png")
        menu = (pystray.MenuItem('Mostrar', show_window, default=True), pystray.MenuItem('Salir', lambda: on_exit_handler(tray_icon)))
        tray_icon = pystray.Icon("gestor_bolsa", image, "Gestor de Inversiones", menu)
        tray_icon.run()

    def show_window():
        global tray_icon
        if tray_icon: tray_icon.stop(); tray_icon = None
        root.after(0, root.deiconify)

    def hide_window():
        root.withdraw()
        threading.Thread(target=create_tray_icon, daemon=True).start()

    try:
        alert_queue = queue.Queue()
        app = InterfazPrincipal(root)
        settings_provider = app.pestana_configuracion.get_current_settings
        alert_checker = AlertChecker(alert_queue, settings_provider)
        alert_checker.start()
        
        def check_alert_queue():
            nonlocal queue_check_id
            try:
                message = alert_queue.get(block=False)
                if message['tipo'] == 'notificacion_escritorio':
                    ## --- 3. Usar la nueva librería para mostrar la notificación ---
                    new_toast = Toast()
                    new_toast.text_fields = [message['titulo'], message['cuerpo']]
                    # El evento on_activated se dispara si el usuario hace clic
                    new_toast.on_activated = lambda _: show_window()
                    toaster.show_toast(new_toast)
                elif message['tipo'] == 'error_email':
                    Messagebox.show_error(message['mensaje'], title="Error de Email", parent=root)
            except queue.Empty:
                pass
            finally:
                queue_check_id = root.after(1000, check_alert_queue)

        queue_check_id = root.after(1000, check_alert_queue)

    except sqlite3.OperationalError as e:
        root.withdraw(); Messagebox.show_error(title="Error Crítico de Base de Datos", message=f"No se pudo acceder a la base de datos: {e}\n\nRecomendación: Elimine 'gestor_bolsa.db' y reinicie."); return
    except Exception as e:
        root.withdraw(); Messagebox.show_error(title="Error Inesperado al Iniciar", message=f"Ha ocurrido un error crítico:\n\n{e}"); return

    def on_closing_main():
        dialog = ttk.Toplevel(root); dialog.title("Confirmar Salida"); dialog.transient(root); dialog.grab_set()
        ttk.Label(dialog, text="¿Salir o minimizar a la bandeja de sistema?", padding=20).pack()
        btn_frame = ttk.Frame(dialog, padding=(0, 10, 0, 20)); btn_frame.pack(fill=X); btn_frame.columnconfigure((0, 1), weight=1)
        def action(choice):
            dialog.destroy()
            if choice == "minimizar": hide_window()
            elif choice == "salir": on_exit_handler()
        ttk.Button(btn_frame, text="Minimizar", command=lambda: action("minimizar"), bootstyle="secondary").grid(row=0, column=0, padx=10)
        ttk.Button(btn_frame, text="Salir", command=lambda: action("salir"), bootstyle="primary").grid(row=0, column=1, padx=10)
        dialog.update_idletasks(); dialog.place_window_center()

    root.protocol("WM_DELETE_WINDOW", on_closing_main)
    root.place_window_center()
    root.mainloop()
    
    # Llamada final de seguridad si el mainloop termina por otra razón
    on_exit_handler()

if __name__ == "__main__":
    main()