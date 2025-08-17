# gui/consulta.py

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
import tkinter as tk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates
import mplcursors
from database.queries import ActivoCRUD
from utils.yfinance_helper import obtener_datos_accion, obtener_info_empresa
from config import INTERVALOS_TIEMPO
from gui.busqueda_dialog import BusquedaAvanzadaDialog 

class PestanaConsulta:
    def __init__(self, parent, app_controller):
        self.parent = parent
        self.app_controller = app_controller
        self.frame = ttk.Frame(parent)
        self.todos_los_activos = []
        self.lista_nombres_activos_filtrada = []
        self.filtro_tipo_var = ttk.StringVar(value="Acción")
        self.line = None
        self.datos_grafico = None
        self.simbolo_actual = None
        self.precio_contextual = None
        self.setup_ui()
        self.cargar_activos()

    def setup_ui(self):
        self.paned = ttk.PanedWindow(self.frame, orient=VERTICAL)
        self.paned.pack(fill=BOTH, expand=True)

        frame_controles = ttk.Frame(self.paned, padding=(10, 10))
        self.paned.add(frame_controles, weight=0)
        frame_controles.columnconfigure(3, weight=1)

        ttk.Label(frame_controles, text="Tipo Activo:").grid(row=0, column=0, padx=5, pady=10, sticky='e')
        self.combo_tipo_activo = ttk.Combobox(frame_controles, textvariable=self.filtro_tipo_var, state='readonly', width=15)
        self.combo_tipo_activo.grid(row=0, column=1, padx=5, pady=10)
        self.combo_tipo_activo.bind("<<ComboboxSelected>>", self._actualizar_combo_activos)

        ttk.Label(frame_controles, text="Activo:").grid(row=0, column=2, padx=5, pady=10, sticky='e')
        self.combo_activos = ttk.Combobox(frame_controles, state='readonly', width=40, height=15)
        self.combo_activos.grid(row=0, column=3, padx=5, pady=10, sticky='ew')
        
        self.btn_busqueda = ttk.Button(frame_controles, text="🔍 Buscar", command=self._abrir_busqueda, bootstyle="info-outline")
        self.btn_busqueda.grid(row=0, column=4, padx=5, pady=10)
        
        ttk.Label(frame_controles, text="Intervalo:").grid(row=0, column=5, padx=5, pady=10, sticky='e')
        self.combo_intervalo = ttk.Combobox(frame_controles, values=list(INTERVALOS_TIEMPO.keys()), state='readonly', width=15)
        self.combo_intervalo.current(4)
        self.combo_intervalo.grid(row=0, column=6, padx=5, pady=10, sticky='ew')
        
        ttk.Button(frame_controles, text="Mostrar Gráfico", command=self.actualizar_grafico, bootstyle="primary").grid(row=0, column=7, padx=10, pady=10, sticky='ew')

        frame_grafico = ttk.Frame(self.paned)
        self.paned.add(frame_grafico, weight=3)
        self.fig, self.ax = plt.subplots(dpi=100)
        self.canvas = FigureCanvasTkAgg(self.fig, master=frame_grafico)
        self.canvas.get_tk_widget().pack(fill=BOTH, expand=True)
        self.canvas.get_tk_widget().bind("<Button-3>", self._mostrar_menu_contextual)

        self.frame_info = ttk.LabelFrame(self.paned, text="Información Detallada")
        self.paned.add(self.frame_info, weight=1)
        self.text_info = ttk.Text(self.frame_info, height=8, wrap=WORD, state=DISABLED)
        scroll = ttk.Scrollbar(self.frame_info, orient=VERTICAL, command=self.text_info.yview)
        self.text_info.configure(yscrollcommand=scroll.set)
        scroll.pack(side=RIGHT, fill=Y)
        self.text_info.pack(fill=BOTH, expand=True)

    def _mostrar_menu_contextual(self, event):
        if self.simbolo_actual and self.precio_contextual is not None:
            menu = tk.Menu(self.frame, tearoff=0, background='#333', foreground='white',
                           activebackground='#0078d7', activeforeground='white')
            precio_str = f"${self.precio_contextual:.2f}"
            menu.add_command(
                label=f"Añadir Alerta para {self.simbolo_actual} a {precio_str}",
                command=self._crear_alerta_desde_grafico
            )
            menu.tk_popup(event.x_root, event.y_root)

    def _crear_alerta_desde_grafico(self):
        if self.simbolo_actual and self.precio_contextual is not None:
            self.app_controller.solicitar_creacion_alerta(self.simbolo_actual, self.precio_contextual)

    def _abrir_busqueda(self):
        dialog = BusquedaAvanzadaDialog(self.frame, self.lista_nombres_activos_filtrada)
        self.frame.wait_window(dialog)
        if dialog.resultado:
            self.combo_activos.set(dialog.resultado)

    def cargar_activos(self):
        self.todos_los_activos = ActivoCRUD.obtener_todos()
        tipos_disponibles = sorted(list(set(a['tipo'] for a in self.todos_los_activos)))
        self.combo_tipo_activo['values'] = tipos_disponibles
        if "Acción" in tipos_disponibles:
            self.filtro_tipo_var.set("Acción")
        elif tipos_disponibles:
            self.filtro_tipo_var.set(tipos_disponibles[0])
        self._actualizar_combo_activos()

    def _actualizar_combo_activos(self, event=None):
        tipo_sel = self.filtro_tipo_var.get()
        activos_filtrados = [a for a in self.todos_los_activos if a['tipo'] == tipo_sel]
        self.lista_nombres_activos_filtrada = sorted([f"{a['simbolo']} - {a['nombre']}" for a in activos_filtrados])
        self.combo_activos['values'] = self.lista_nombres_activos_filtrada
        if self.lista_nombres_activos_filtrada:
            self.combo_activos.current(0)
        else:
            self.combo_activos.set('')

    def actualizar_grafico(self):
        if not (seleccion := self.combo_activos.get()): return
        
        simbolo = seleccion.split(' - ')[0]
        self.simbolo_actual = simbolo
        
        intervalo = INTERVALOS_TIEMPO[self.combo_intervalo.get()]
        info = obtener_info_empresa(simbolo)
        
        is_valid = info and (info.get('longName') or info.get('shortName')) and info.get('symbol', '').upper() == simbolo.upper()
        if not is_valid:
            messagebox.showerror("Símbolo no Válido", f"No se pudo encontrar o validar el símbolo '{simbolo}'.")
            self.ax.clear(); self.canvas.draw(); self.text_info.config(state=NORMAL); self.text_info.delete(1.0, END); self.text_info.config(state=DISABLED)
            self.simbolo_actual = None; return
        
        self.datos_grafico = obtener_datos_accion(simbolo, intervalo)
        self.ax.clear()
        self.precio_contextual = None

        if self.datos_grafico.empty:
            self.simbolo_actual = None
            self.ax.text(0.5, 0.5, f"No se encontraron datos de gráfico para {simbolo}", ha='center', va='center', color='red')
        else:
            self.line, = self.ax.plot(self.datos_grafico.index, self.datos_grafico['Close'], color='#00aaff')
            cursor = mplcursors.cursor(self.line, hover=True)
            @cursor.connect("add")
            def on_add(sel):
                fecha = mdates.num2date(sel.target[0]).strftime('%Y-%m-%d %H:%M')
                precio = sel.target[1]
                sel.annotation.set_text(f'Fecha: {fecha}\nPrecio: ${precio:.2f}')
                sel.annotation.get_bbox_patch().set(facecolor='#2c3e50', alpha=0.9, edgecolor='white')
                sel.annotation.arrow_patch.set(arrowstyle="->", facecolor="white", edgecolor="white", alpha=0.7)
                self.precio_contextual = sel.target[1]
            
            self.canvas.mpl_connect('axes_leave_event', lambda event: setattr(self, 'precio_contextual', None))
            
            self.ax.set_title(f"{seleccion} - {self.combo_intervalo.get()}", pad=20)
            self.ax.set_ylabel("Precio (USD)")
        
        self._actualizar_info_y_estilos_grafico(info)
        
    def _actualizar_info_y_estilos_grafico(self, info):
        self.text_info.config(state=NORMAL); self.text_info.delete(1.0, END)
        self.text_info.insert(END, self._formatear_info_activo(info))
        fg_color, bg_ax_color, bg_fig_color = 'white', '#2b2b2b', '#222222'
        self.text_info.config(bg=bg_ax_color, fg=fg_color, insertbackground=fg_color, state=DISABLED)
        self.ax.grid(True, linestyle='--', alpha=0.2, color=fg_color)
        self.ax.set_facecolor(bg_ax_color)
        for spine in self.ax.spines.values(): spine.set_edgecolor(fg_color)
        self.ax.tick_params(axis='x', colors=fg_color, labelrotation=30); self.ax.tick_params(axis='y', colors=fg_color)
        self.ax.yaxis.label.set_color(fg_color); self.ax.title.set_color(fg_color)
        self.fig.set_facecolor(bg_fig_color); self.fig.tight_layout(); self.canvas.draw()
        
    def _formatear_info_activo(self, info):
        def format_money(value):
            if isinstance(value, (int, float)):
                if abs(value) >= 1e12: return f"${value/1e12:.2f} T"
                if abs(value) >= 1e9: return f"${value/1e9:.2f} B"
                if abs(value) >= 1e6: return f"${value/1e6:.2f} M"
                return f"${value:,.2f}"
            return "N/A"
        
        nombre = info.get('longName') or info.get('shortName', 'N/A')
        per_ratio = info.get('trailingPE')
        per_str = f"{per_ratio:.2f}" if isinstance(per_ratio, (int, float)) else "N/A"
        
        tipo_activo = self.filtro_tipo_var.get()
        if tipo_activo == 'Acción':
            return (f"Nombre: {nombre}\n"
                    f"Símbolo: {info.get('symbol', 'N/A')}\nSector: {info.get('sector', 'N/A')}\n"
                    f"País: {info.get('country', 'N/A')}\n\n"
                    f"Capitalización: {format_money(info.get('marketCap', 'N/A'))}\n"
                    f"PER: {per_str}")
        elif tipo_activo == 'Criptomoneda':
            return (f"Nombre: {nombre}\n"
                    f"Símbolo: {info.get('symbol', 'N/A')}\n"
                    f"Algoritmo: {info.get('algorithm', 'N/A')}\n\n"
                    f"Capitalización: {format_money(info.get('marketCap', 'N/A'))}\n"
                    f"Volumen (24h): {format_money(info.get('volume24Hr', 'N/A'))}")
        else:
            return (f"Nombre: {nombre}\n"
                    f"Símbolo: {info.get('symbol', 'N/A')}\n"
                    f"Mercado: {info.get('exchange', 'N/A')}\n\n"
                    f"Precio Anterior: {format_money(info.get('previousClose', 'N/A'))}\n"
                    f"Precio Apertura: {format_money(info.get('open', 'N/A'))}")