# gui/activos.py

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
from database.queries import ActivoCRUD
from utils.sp500_loader import verificar_simbolos_con_sector, obtener_empresas_sp500
from utils.asset_loaders import obtener_criptos_populares, obtener_materias_primas_populares

class PestanaActivos:
    def __init__(self, parent, on_update_callback=None):
        self.parent = parent
        self.frame = ttk.Frame(parent)
        self.activo_seleccionado_id = None
        self.on_update_callback = on_update_callback
        
        self.filtro_tipo_var = ttk.StringVar(value="Todos")
        self.filtro_sector_var = ttk.StringVar(value="Todos los sectores")
        self.filtro_texto_var = ttk.StringVar()
        
        self.setup_ui()
        self.cargar_filtros()
        self.cargar_activos()
    
    def setup_ui(self):
        main_paned = ttk.PanedWindow(self.frame, orient=VERTICAL)
        main_paned.pack(fill=BOTH, expand=True)
        
        frame_superior = ttk.Frame(main_paned)
        main_paned.add(frame_superior, weight=1)
        
        frame_inferior = ttk.LabelFrame(main_paned, text="Gestionar Activo", padding=10)
        main_paned.add(frame_inferior, weight=0)

        frame_filtros = ttk.LabelFrame(frame_superior, text="Filtros", padding=10)
        frame_filtros.pack(fill=X, padx=10, pady=5)
        
        ttk.Label(frame_filtros, text="Tipo:").pack(side=LEFT, padx=(0, 5))
        self.combo_filtro_tipo = ttk.Combobox(frame_filtros, textvariable=self.filtro_tipo_var, state="readonly", width=15)
        self.combo_filtro_tipo.pack(side=LEFT, padx=5)
        
        ttk.Label(frame_filtros, text="Sector:").pack(side=LEFT, padx=(10, 5))
        self.combo_filtro_sector = ttk.Combobox(frame_filtros, textvariable=self.filtro_sector_var, state="readonly", width=30)
        self.combo_filtro_sector.pack(side=LEFT, padx=5)
        
        ttk.Label(frame_filtros, text="Buscar:").pack(side=LEFT, padx=(10, 5))
        ttk.Entry(frame_filtros, textvariable=self.filtro_texto_var, width=30).pack(side=LEFT, padx=5, fill=X, expand=True)
        
        ttk.Button(frame_filtros, text="Aplicar", command=self.cargar_activos, bootstyle="info").pack(side=LEFT, padx=10)
        ttk.Button(frame_filtros, text="Limpiar", command=self.limpiar_filtros, bootstyle="secondary").pack(side=LEFT, padx=5)

        frame_lista = ttk.Frame(frame_superior)
        frame_lista.pack(fill=BOTH, expand=True, padx=10, pady=5)
        
        self.tree = ttk.Treeview(frame_lista, columns=('simbolo', 'nombre', 'tipo', 'sector', 'origen'), selectmode='browse', bootstyle="primary")
        self.tree.heading('#0', text='ID', anchor=W); self.tree.column('#0', width=40, anchor=W)
        self.tree.heading('simbolo', text='Símbolo', anchor=W); self.tree.column('simbolo', width=100, anchor=W)
        self.tree.heading('nombre', text='Nombre', anchor=W); self.tree.column('nombre', width=250, stretch=True, anchor=W)
        self.tree.heading('tipo', text='Tipo', anchor=W); self.tree.column('tipo', width=120, anchor=W)
        self.tree.heading('sector', text='Sector', anchor=W); self.tree.column('sector', width=180, stretch=True, anchor=W)
        self.tree.heading('origen', text='Origen', anchor=W); self.tree.column('origen', width=100, anchor=W)
        
        self.tree.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar = ttk.Scrollbar(frame_lista, orient=VERTICAL, command=self.tree.yview); scrollbar.pack(side=RIGHT, fill=Y)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        form_grid = ttk.Frame(frame_inferior, padding=10); form_grid.pack(fill=X); form_grid.columnconfigure(1, weight=1)
        
        ttk.Label(form_grid, text="Tipo de Activo:").grid(row=0, column=0, sticky='e', padx=5, pady=2)
        self.combo_tipo = ttk.Combobox(form_grid, values=["Acción", "Criptomoneda", "Materia Prima"], state="readonly")
        self.combo_tipo.grid(row=0, column=1, sticky='ew', padx=5, pady=2)
        
        ttk.Label(form_grid, text="Símbolo:").grid(row=1, column=0, sticky='e', padx=5, pady=2); self.entry_simbolo = ttk.Entry(form_grid); self.entry_simbolo.grid(row=1, column=1, sticky='ew', padx=5, pady=2)
        ttk.Label(form_grid, text="Nombre:").grid(row=2, column=0, sticky='e', padx=5, pady=2); self.entry_nombre = ttk.Entry(form_grid); self.entry_nombre.grid(row=2, column=1, sticky='ew', padx=5, pady=2)
        ttk.Label(form_grid, text="Sector (solo acciones):").grid(row=3, column=0, sticky='e', padx=5, pady=2); self.entry_sector = ttk.Entry(form_grid); self.entry_sector.grid(row=3, column=1, sticky='ew', padx=5, pady=2)
        
        frame_botones_form = ttk.Frame(form_grid); frame_botones_form.grid(row=4, column=0, columnspan=2, pady=10)
        self.btn_nuevo = ttk.Button(frame_botones_form, text="Nuevo Activo", command=self.modo_nuevo, bootstyle="primary"); self.btn_nuevo.pack(side=LEFT, padx=5)
        self.btn_guardar = ttk.Button(frame_botones_form, text="Guardar", command=self.guardar_activo, bootstyle="success"); self.btn_guardar.pack(side=LEFT, padx=5)
        
        frame_botones_carga = ttk.LabelFrame(frame_inferior, text="Carga Masiva", padding=10); frame_botones_carga.pack(fill=X, pady=10)
        self.btn_actualizar_sp500 = ttk.Button(frame_botones_carga, text="🔄 Cargar S&P500", command=lambda: self.cargar_masiva('Acción'), bootstyle="outline")
        self.btn_actualizar_sp500.pack(side=LEFT, padx=5, expand=True, fill=X)
        self.btn_cargar_criptos = ttk.Button(frame_botones_carga, text="🪙 Cargar Criptos", command=lambda: self.cargar_masiva('Criptomoneda'), bootstyle="outline")
        self.btn_cargar_criptos.pack(side=LEFT, padx=5, expand=True, fill=X)
        self.btn_cargar_materias = ttk.Button(frame_botones_carga, text="🛢️ Cargar Materias Primas", command=lambda: self.cargar_masiva('Materia Prima'), bootstyle="outline")
        self.btn_cargar_materias.pack(side=LEFT, padx=5, expand=True, fill=X)
        
        self.tree.bind('<<TreeviewSelect>>', self.seleccionar_activo)
        self.modo_nuevo()
        
    def cargar_masiva(self, tipo):
        origen = 'Auto'
        if tipo == 'Acción':
            if not messagebox.askyesno("Confirmar", "¿Actualizar lista de acciones desde S&P500?"): return
            nuevos_activos_raw = obtener_empresas_sp500()
            # La verificación puede tardar, así que se podría añadir una barra de progreso aquí
            nuevos_activos = verificar_simbolos_con_sector(nuevos_activos_raw)
            origen = 'S&P 500'
        elif tipo == 'Criptomoneda':
            nuevos_activos = {k: {'nombre': v} for k, v in obtener_criptos_populares().items()}
        elif tipo == 'Materia Prima':
            nuevos_activos = {k: {'nombre': v} for k, v in obtener_materias_primas_populares().items()}
        else: return

        if not nuevos_activos: messagebox.showerror("Error", f"No se pudieron obtener los datos para {tipo}."); return
        
        if ActivoCRUD.actualizar_lista_activos(nuevos_activos, tipo, origen):
            messagebox.showinfo("Éxito", f"Se cargaron/actualizaron {len(nuevos_activos)} activos de tipo '{tipo}'.")
            self.cargar_activos(); self.cargar_filtros()
            if self.on_update_callback: self.on_update_callback()
        else: messagebox.showerror("Error", "No se pudo actualizar la base de datos.")

    def cargar_filtros(self):
        tipos = ActivoCRUD.obtener_tipos_unicos()
        sectores = ActivoCRUD.obtener_sectores_unicos()
        self.combo_filtro_tipo['values'] = ["Todos"] + tipos
        self.combo_filtro_sector['values'] = ["Todos los sectores"] + sectores

    def limpiar_filtros(self):
        self.filtro_tipo_var.set("Todos"); self.filtro_sector_var.set("Todos los sectores"); self.filtro_texto_var.set("")
        self.cargar_activos()

    def cargar_activos(self):
        self.tree.delete(*self.tree.get_children())
        activos_todos = ActivoCRUD.obtener_todos()
        tipo = self.filtro_tipo_var.get(); sector = self.filtro_sector_var.get(); texto = self.filtro_texto_var.get().lower()
        for activo in activos_todos:
            if tipo != "Todos" and activo['tipo'] != tipo: continue
            if sector != "Todos los sectores" and (activo['sector'] or '') != sector: continue
            if texto and not (texto in activo['nombre'].lower() or texto in activo['simbolo'].lower()): continue
            self.tree.insert('', 'end', text=activo['id'], values=(activo['simbolo'], activo['nombre'], activo['tipo'], activo['sector'] or 'N/A', activo['origen']))

    def modo_nuevo(self):
        self.activo_seleccionado_id = None
        if self.tree.selection(): self.tree.selection_remove(self.tree.selection()[0])
        self.combo_tipo.set("Acción"); self.entry_simbolo.delete(0, END)
        self.entry_nombre.delete(0, END); self.entry_sector.delete(0, END)
        self.btn_guardar.config(text="Guardar Activo", bootstyle="success")

    def seleccionar_activo(self, event):
        if not (seleccion := self.tree.selection()): return
        item = self.tree.item(seleccion[0])
        self.activo_seleccionado_id = item['text']
        self.combo_tipo.set(item['values'][2])
        self.entry_simbolo.delete(0, END); self.entry_simbolo.insert(0, item['values'][0])
        self.entry_nombre.delete(0, END); self.entry_nombre.insert(0, item['values'][1])
        self.entry_sector.delete(0, END); self.entry_sector.insert(0, item['values'][3] if item['values'][3] != 'N/A' else '')
        self.btn_guardar.config(text="Actualizar Activo", bootstyle="info")

    def guardar_activo(self):
        simbolo = self.entry_simbolo.get().strip().upper(); nombre = self.entry_nombre.get().strip()
        tipo = self.combo_tipo.get(); sector = self.entry_sector.get().strip()
        if not all([simbolo, nombre, tipo]):
            messagebox.showwarning("Error", "Tipo, Símbolo y Nombre son obligatorios"); return
        
        if self.activo_seleccionado_id:
            ActivoCRUD.actualizar(self.activo_seleccionado_id, simbolo, nombre, tipo, sector or None)
        else:
            ActivoCRUD.crear(simbolo, nombre, tipo, sector or None)
        
        self.cargar_activos(); self.cargar_filtros(); self.modo_nuevo()
        if self.on_update_callback: self.on_update_callback()