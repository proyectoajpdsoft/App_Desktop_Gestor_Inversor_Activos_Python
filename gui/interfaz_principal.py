# gui/interfaz_principal.py

import ttkbootstrap as ttk
from gui.consulta import PestanaConsulta
from gui.activos import PestanaActivos  # <-- Actualizado de 'empresas' a 'activos'
from gui.inversiones import PestanaInversiones
from gui.analisis import PestanaAnalisis
from gui.alertas import PestanaAlertas
from gui.configuracion import PestanaConfiguracion

class InterfazPrincipal:
    def __init__(self, root):
        self.root = root
        # Variables para almacenar referencias a las tareas en segundo plano
        self.alert_checker_thread = None
        self.queue_check_id = None
        self.root_ref = None
        self.setup_ui()
    
    def register_background_tasks(self, alert_checker_thread, queue_check_id, root):
        """Recibe las referencias a las tareas de fondo desde main.py para poder gestionarlas."""
        self.alert_checker_thread = alert_checker_thread
        self.queue_check_id = queue_check_id
        self.root_ref = root
    
    def stop_background_tasks(self):
        """Detiene de forma segura todas las tareas en segundo plano antes de cerrar la aplicación."""
        print("Deteniendo tareas en segundo plano...")
        if self.queue_check_id and self.root_ref:
            try:
                self.root_ref.after_cancel(self.queue_check_id)
                print("Bucle de chequeo de cola cancelado.")
            except Exception as e:
                print(f"No se pudo cancelar el bucle de la cola (puede que ya estuviera detenido): {e}")

        if self.alert_checker_thread and self.alert_checker_thread.is_alive():
            self.alert_checker_thread.stop()
            self.alert_checker_thread.join() # Espera a que el hilo termine
            print("Hilo de alertas detenido.")
    
    def _refrescar_listas_de_activos(self):
        """
        Notifica a todas las pestañas relevantes que la lista de activos ha cambiado
        para que puedan recargar sus respectivos ComboBoxes.
        """
        print("Refrescando listas de activos en todas las pestañas...")
        self.pestana_consulta.cargar_activos()
        self.pestana_inversiones.cargar_activos()
        self.pestana_alertas.cargar_activos()
        print("Listas de activos refrescadas.")
    
    def save_all_settings(self):
        """Pide a cada pestaña que guarde su configuración persistente."""
        self.pestana_inversiones.save_settings()
        self.pestana_configuracion.save_settings_from_ui()
        print("Configuracion guardada.")

    def solicitar_creacion_alerta(self, simbolo, precio):
        """Orquesta la creación de una alerta desde otra pestaña (como la de Consulta)."""
        if self.pestana_alertas.preparar_nueva_alerta(simbolo, precio):
            self.notebook.select(self.pestana_alertas.frame)

    def setup_ui(self):
        self.notebook = ttk.Notebook(self.root, bootstyle="dark")
        self.notebook.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Crear instancias de cada pestaña
        self.pestana_consulta = PestanaConsulta(self.notebook, app_controller=self)
        self.pestana_inversiones = PestanaInversiones(self.notebook)
        self.pestana_analisis = PestanaAnalisis(self.notebook)
        self.pestana_activos = PestanaActivos(self.notebook, on_update_callback=self._refrescar_listas_de_activos)
        self.pestana_alertas = PestanaAlertas(self.notebook)
        self.pestana_configuracion = PestanaConfiguracion(self.notebook)
        
        # Añadir las pestañas al Notebook
        self.notebook.add(self.pestana_consulta.frame, text="Consulta y Gráficos")
        self.notebook.add(self.pestana_inversiones.frame, text="Inversiones")
        self.notebook.add(self.pestana_analisis.frame, text="Análisis de Cartera")
        self.notebook.add(self.pestana_activos.frame, text="Gestión de Activos") # <-- Título de pestaña actualizado
        self.notebook.add(self.pestana_alertas.frame, text="Alertas")
        self.notebook.add(self.pestana_configuracion.frame, text="Configuración")