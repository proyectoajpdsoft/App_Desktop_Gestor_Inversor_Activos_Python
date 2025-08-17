# gui/alertas.py

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
from database.queries import ActivoCRUD, AlertasCRUD
from gui.busqueda_dialog import BusquedaAvanzadaDialog

class PestanaAlertas:
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent, padding=10)
        self.alerta_seleccionada_id = None
        self.todos_los_activos = []
        self.lista_nombres_activos_filtrada = []
        self.filtro_status_var = ttk.StringVar(value="Activas")
        self.form_tipo_var = ttk.StringVar()
        self.alertas_cargadas = []
        self.setup_ui()
        self.cargar_activos()
        self.cargar_alertas()
        self.frame.bind("<Visibility>", lambda e: self.cargar_alertas())

    def setup_ui(self):
        paned = ttk.PanedWindow(self.frame, orient='horizontal')
        paned.pack(fill=BOTH, expand=True)

        frame_lista = ttk.LabelFrame(paned, text="Mis Alertas", padding=10)
        paned.add(frame_lista, weight=2)
        
        frame_filtros = ttk.Frame(frame_lista)
        frame_filtros.pack(fill=X, pady=(0, 10))
        ttk.Label(frame_filtros, text="Mostrar:").pack(side=LEFT, padx=(0,5))
        ttk.Combobox(frame_filtros, textvariable=self.filtro_status_var, values=["Todas", "Activas", "Lanzadas"], state="readonly", width=10).pack(side=LEFT)
        ttk.Button(frame_filtros, text="Aplicar", command=self.cargar_alertas, bootstyle="info-outline").pack(side=LEFT, padx=10)
        
        self.tree = ttk.Treeview(frame_lista, columns=('activo', 'condicion', 'valor', 'estado', 'notificacion'), selectmode='browse', bootstyle="info")
        self.tree.heading('#0', text='ID', anchor=W); self.tree.column('#0', width=40, anchor=W)
        self.tree.heading('activo', text='Activo', anchor=W); self.tree.column('activo', width=200, stretch=True, anchor=W)
        self.tree.heading('condicion', text='Condición', anchor=CENTER); self.tree.column('condicion', width=120, anchor=CENTER)
        self.tree.heading('valor', text='Valor (USD)', anchor=E); self.tree.column('valor', width=100, anchor=E)
        self.tree.heading('estado', text='Estado', anchor=W); self.tree.column('estado', width=80, anchor=W)
        self.tree.heading('notificacion', text='Notificación', anchor=W); self.tree.column('notificacion', width=140, anchor=W)
        
        self.tree.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar = ttk.Scrollbar(frame_lista, orient=VERTICAL, command=self.tree.yview); scrollbar.pack(side=RIGHT, fill=Y)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.bind('<<TreeviewSelect>>', self.seleccionar_alerta)
        
        frame_form = ttk.LabelFrame(paned, text="Gestionar Alerta", padding=10)
        paned.add(frame_form, weight=1)
        frame_form.columnconfigure(1, weight=1)
        
        ttk.Label(frame_form, text="Tipo de Activo:").grid(row=0, column=0, sticky=E, padx=5, pady=10)
        self.combo_tipo_activo = ttk.Combobox(frame_form, textvariable=self.form_tipo_var, state='readonly')
        self.combo_tipo_activo.grid(row=0, column=1, columnspan=2, sticky=EW, padx=5)
        self.combo_tipo_activo.bind("<<ComboboxSelected>>", self._actualizar_combo_activos)

        ttk.Label(frame_form, text="Activo:").grid(row=1, column=0, sticky=E, padx=5, pady=10)
        self.combo_activo = ttk.Combobox(frame_form, state='readonly'); self.combo_activo.grid(row=1, column=1, sticky=EW, padx=5)
        self.btn_buscar = ttk.Button(frame_form, text="🔍", command=self._abrir_busqueda, bootstyle="info-outline", width=2)
        self.btn_buscar.grid(row=1, column=2, padx=5)
        
        ttk.Label(frame_form, text="Condición:").grid(row=2, column=0, sticky=E, padx=5, pady=10)
        self.combo_condicion = ttk.Combobox(frame_form, values=['>= (Precio Sube a)', '<= (Precio Baja a)'], state='readonly')
        self.combo_condicion.grid(row=2, column=1, columnspan=2, sticky=EW, padx=5)
        
        ttk.Label(frame_form, text="Valor Objetivo (USD):").grid(row=3, column=0, sticky=E, padx=5, pady=10)
        self.entry_valor = ttk.Entry(frame_form)
        self.entry_valor.grid(row=3, column=1, columnspan=2, sticky=EW, padx=5)

        frame_botones = ttk.Frame(frame_form)
        frame_botones.grid(row=4, column=0, columnspan=3, pady=20)
        
        self.btn_guardar = ttk.Button(frame_botones, text="Crear Alerta", command=self.guardar_alerta, bootstyle="success")
        self.btn_guardar.pack(side=LEFT, padx=5)
        self.btn_reactivar = ttk.Button(frame_botones, text="Reactivar", command=self.reactivar_alerta, bootstyle="info-outline")
        self.btn_reactivar.pack(side=LEFT, padx=5)
        self.btn_eliminar = ttk.Button(frame_botones, text="Eliminar", command=self.eliminar_alerta, bootstyle="danger")
        self.btn_eliminar.pack(side=LEFT, padx=5)
        self.btn_nueva = ttk.Button(frame_botones, text="Nueva", command=self.modo_nueva_alerta, bootstyle="secondary")
        self.btn_nueva.pack(side=LEFT, padx=5)
        
        self.modo_nueva_alerta()

    def preparar_nueva_alerta(self, simbolo, precio):
        self.modo_nueva_alerta()
        activo_encontrado = next((a for a in self.todos_los_activos if a['simbolo'] == simbolo), None)
        if activo_encontrado:
            self.form_tipo_var.set(activo_encontrado['tipo'])
            self._actualizar_combo_activos()
            nombre_completo = f"{activo_encontrado['simbolo']} - {activo_encontrado['nombre']}"
            self.combo_activo.set(nombre_completo)
            self.entry_valor.insert(0, f"{precio:.2f}")
            self.combo_condicion.current(0)
            return True
        else:
            messagebox.showwarning("Activo no encontrado", f"El símbolo '{simbolo}' no se encontró en la lista de activos.", parent=self.frame)
            return False

    def modo_nueva_alerta(self):
        self.alerta_seleccionada_id = None
        if self.tree.selection(): self.tree.selection_remove(self.tree.selection()[0])
        self.form_tipo_var.set("Acción")
        self._actualizar_combo_activos()
        self.combo_condicion.current(0)
        self.entry_valor.delete(0, END)
        self.btn_guardar.config(text="Crear Alerta", bootstyle="success")
        self.btn_eliminar.config(state=DISABLED)
        self.btn_reactivar.config(state=DISABLED)
        for w in [self.combo_tipo_activo, self.combo_activo, self.btn_buscar, self.combo_condicion, self.entry_valor]:
            w.config(state=NORMAL)
        self.combo_activo.config(state='readonly')
        self.combo_tipo_activo.config(state='readonly')

    def seleccionar_alerta(self, event):
        if not (seleccion := self.tree.selection()): return
        item = self.tree.item(seleccion[0])
        self.alerta_seleccionada_id = int(item['text'])
        
        alerta_data = next((a for a in self.alertas_cargadas if a['id'] == self.alerta_seleccionada_id), None)
        if not alerta_data: return
        
        activo_data = next((a for a in self.todos_los_activos if a['simbolo'] == alerta_data['simbolo']), None)
        if activo_data:
            self.form_tipo_var.set(activo_data['tipo'])
            self._actualizar_combo_activos()

        nombre_completo = f"{alerta_data['simbolo']} - {alerta_data['nombre']}"
        self.combo_activo.set(nombre_completo)
        self.combo_condicion.current(0 if alerta_data['condicion'] == '>=' else 1)
        self.entry_valor.delete(0, END); self.entry_valor.insert(0, alerta_data['valor'])
        
        self.btn_guardar.config(text="Actualizar Alerta", bootstyle="info")
        self.btn_eliminar.config(state=NORMAL)
        
        if not alerta_data['activa']:
            self.btn_reactivar.config(state=NORMAL)
            for w in [self.combo_tipo_activo, self.combo_activo, self.btn_buscar, self.combo_condicion, self.entry_valor]:
                w.config(state=DISABLED)
        else:
            self.btn_reactivar.config(state=DISABLED)
            for w in [self.combo_tipo_activo, self.combo_activo, self.btn_buscar, self.combo_condicion, self.entry_valor]:
                w.config(state=NORMAL)
        self.combo_activo.config(state='readonly')
        self.combo_tipo_activo.config(state='readonly')

    def cargar_alertas(self):
        self.tree.delete(*self.tree.get_children())
        self.alertas_cargadas = AlertasCRUD.obtener_todas()
        filtro = self.filtro_status_var.get()
        for alerta in self.alertas_cargadas:
            if filtro == "Activas" and not alerta['activa']: continue
            if filtro == "Lanzadas" and alerta['activa']: continue
            nombre_activo = f"{alerta['simbolo']} - {alerta['nombre']}"
            condicion_texto = 'Sube a >=' if alerta['condicion'] == '>=' else 'Baja a <='
            estado = "Activa" if alerta['activa'] else "Lanzada"
            notificacion = alerta['fecha_notificacion'].split('.')[0] if alerta['fecha_notificacion'] else "---"
            tags = ('activa',) if alerta['activa'] else ('lanzada',)
            self.tree.insert('', 'end', text=alerta['id'], values=(nombre_activo, condicion_texto, f"{alerta['valor']:.2f}", estado, notificacion), tags=tags)
        self.tree.tag_configure('lanzada', foreground='gray')
        
    def guardar_alerta(self):
        try:
            activo_sel = self.combo_activo.get(); condicion_sel = self.combo_condicion.get()
            valor = float(self.entry_valor.get().replace(',', '.'))
            if not activo_sel or not condicion_sel: raise ValueError("Campos incompletos")
            simbolo = activo_sel.split(' - ')[0]; activo_db = ActivoCRUD.obtener_por_simbolo(simbolo)
            condicion = '>=' if '>=' in condicion_sel else '<='
            
            if self.alerta_seleccionada_id:
                AlertasCRUD.actualizar(self.alerta_seleccionada_id, condicion, valor)
            else:
                AlertasCRUD.crear(activo_db['id'], condicion, valor)
            self.cargar_alertas()
            self.modo_nueva_alerta()
        except ValueError:
            messagebox.showerror("Error de Formato", "Asegúrese de seleccionar un activo y un valor numérico válido.")

    def reactivar_alerta(self):
        if not self.alerta_seleccionada_id: return
        AlertasCRUD.reactivar(self.alerta_seleccionada_id); self.cargar_alertas()
        
    def eliminar_alerta(self):
        if not self.alerta_seleccionada_id: return
        if messagebox.askyesno("Confirmar", f"¿Eliminar la alerta ID {self.alerta_seleccionada_id}?"):
            AlertasCRUD.eliminar(self.alerta_seleccionada_id); self.cargar_alertas()

    def cargar_activos(self):
        self.todos_los_activos = ActivoCRUD.obtener_todos()
        tipos_disponibles = sorted(list(set(a['tipo'] for a in self.todos_los_activos)))
        self.combo_tipo_activo['values'] = tipos_disponibles
        if tipos_disponibles:
            self.form_tipo_var.set(tipos_disponibles[0])
        self._actualizar_combo_activos()

    def _actualizar_combo_activos(self, event=None):
        tipo_sel = self.form_tipo_var.get()
        activos_filtrados = [a for a in self.todos_los_activos if a['tipo'] == tipo_sel]
        self.lista_nombres_activos_filtrada = sorted([f"{a['simbolo']} - {a['nombre']}" for a in activos_filtrados])
        self.combo_activo['values'] = self.lista_nombres_activos_filtrada
        self.combo_activo.set('')

    def _abrir_busqueda(self):
        dialog = BusquedaAvanzadaDialog(self.frame, self.lista_nombres_activos_filtrada)
        self.frame.wait_window(dialog)
        if dialog.resultado: self.combo_activo.set(dialog.resultado)