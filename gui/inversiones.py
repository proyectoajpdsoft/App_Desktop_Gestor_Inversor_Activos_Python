# gui/inversiones.py

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
from datetime import datetime
from database.queries import ActivoCRUD, OperacionesCRUD
from gui.busqueda_dialog import BusquedaAvanzadaDialog
from utils.settings_manager import save_settings, load_settings

class PestanaInversiones:
    def __init__(self, parent):
        self.parent = parent; self.frame = ttk.Frame(parent); self.operacion_seleccionada_info = {}
        self.todos_los_activos = []
        self.lista_nombres_activos_filtrada = []
        self.filtro_status_var = ttk.StringVar(value="Activas")
        self.filtro_tipo_var = ttk.StringVar(value="Todos")
        self.filtro_activo_var = ttk.StringVar(value="Todos los activos")
        self.form_tipo_var = ttk.StringVar()
        self.setup_ui()
        self.cargar_activos()
        self.load_settings()

    def setup_ui(self):
        self.main_paned = ttk.PanedWindow(self.frame, orient=VERTICAL); self.main_paned.pack(fill=BOTH, expand=True)
        frame_superior = ttk.Frame(self.main_paned); self.main_paned.add(frame_superior, weight=3)
        frame_inferior = ttk.LabelFrame(self.main_paned, text="Detalle de Operación", padding=10); self.main_paned.add(frame_inferior, weight=1)
        frame_filtros = ttk.LabelFrame(frame_superior, text="Filtros", padding=10); frame_filtros.pack(fill=X, padx=10, pady=5)
        ttk.Label(frame_filtros, text="Estado:").pack(side=LEFT, padx=(0, 5)); ttk.Combobox(frame_filtros, textvariable=self.filtro_status_var, values=["Todas", "Activas", "Inactivas"], state="readonly", width=10).pack(side=LEFT, padx=5)
        ttk.Label(frame_filtros, text="Tipo Activo:").pack(side=LEFT, padx=(10, 5)); self.combo_filtro_tipo = ttk.Combobox(frame_filtros, textvariable=self.filtro_tipo_var, state="readonly", width=15); self.combo_filtro_tipo.pack(side=LEFT, padx=5)
        self.combo_filtro_tipo.bind("<<ComboboxSelected>>", self._actualizar_combo_filtro_activos)
        ttk.Label(frame_filtros, text="Activo:").pack(side=LEFT, padx=(10, 5)); self.combo_filtro_activo = ttk.Combobox(frame_filtros, textvariable=self.filtro_activo_var, state="readonly", width=30); self.combo_filtro_activo.pack(side=LEFT, padx=5, expand=True, fill=X)
        ttk.Button(frame_filtros, text="Aplicar", command=self.cargar_operaciones, bootstyle="info").pack(side=LEFT, padx=10)
        ttk.Button(frame_filtros, text="Limpiar", command=self.limpiar_filtros, bootstyle="secondary").pack(side=LEFT, padx=5)
        frame_lista = ttk.Frame(frame_superior); frame_lista.pack(fill=BOTH, expand=True, padx=10, pady=5)
        self.tree = ttk.Treeview(frame_lista, columns=('fecha', 'precio', 'cantidad', 'restante', 'beneficio'), bootstyle="info")
        self.tree.heading('#0', text='Activo / Tipo', anchor=W); self.tree.column('#0', width=300, stretch=True, anchor=W); self.tree.heading('fecha', text='Fecha', anchor=W); self.tree.column('fecha', width=90, anchor=W); self.tree.heading('precio', text='Precio', anchor=E); self.tree.column('precio', width=90, anchor=E); self.tree.heading('cantidad', text='Cantidad', anchor=E); self.tree.column('cantidad', width=120, anchor=E); self.tree.heading('restante', text='Quedan', anchor=E); self.tree.column('restante', width=120, anchor=E); self.tree.heading('beneficio', text='Beneficio ($)', anchor=E); self.tree.column('beneficio', width=120, anchor=E)
        self.tree.pack(side=LEFT, fill=BOTH, expand=True); scrollbar = ttk.Scrollbar(frame_lista, orient=VERTICAL, command=self.tree.yview); scrollbar.pack(side=RIGHT, fill=Y); self.tree.configure(yscrollcommand=scrollbar.set)
        self.form_notebook = ttk.Notebook(frame_inferior); self.form_notebook.pack(fill=BOTH, expand=True, pady=(5,0))
        self.frame_compra_container = ttk.Frame(self.form_notebook, padding=10); self.frame_venta_container = ttk.Frame(self.form_notebook, padding=10)
        self.form_notebook.add(self.frame_compra_container, text="Datos de Compra"); self.form_notebook.add(self.frame_venta_container, text="Datos de Venta")
        self.form_compra_fields = self._poblar_form_compra(self.frame_compra_container); self.form_venta_fields = self._poblar_form_venta(self.frame_venta_container)
        frame_botones_principales = ttk.Frame(frame_inferior); frame_botones_principales.pack(fill=X, pady=(15, 5))
        self.btn_nueva_compra = ttk.Button(frame_botones_principales, text="Nueva Compra", command=self.modo_nueva_compra, bootstyle="primary"); self.btn_nueva_compra.pack(side=LEFT, padx=5)
        self.btn_anadir_venta = ttk.Button(frame_botones_principales, text="Añadir Venta", command=self.modo_nueva_venta, bootstyle="success"); self.btn_anadir_venta.pack(side=LEFT, padx=5)
        self.btn_eliminar = ttk.Button(frame_botones_principales, text="Eliminar Op.", command=self.eliminar_operacion, bootstyle="danger"); self.btn_eliminar.pack(side=LEFT, padx=5)
        self.tree.bind('<<TreeviewSelect>>', self.seleccionar_operacion); self.modo_nueva_compra()

    def _poblar_form_compra(self, frame):
        frame.columnconfigure(1, weight=1); fields = {}
        ttk.Label(frame, text="Tipo Activo:").grid(row=0, column=0, sticky='e', padx=5, pady=2); fields['combo_tipo'] = ttk.Combobox(frame, state='readonly', textvariable=self.form_tipo_var); fields['combo_tipo'].grid(row=0, column=1, columnspan=2, sticky='ew'); fields['combo_tipo'].bind("<<ComboboxSelected>>", self._actualizar_combo_form_activos)
        ttk.Label(frame, text="Activo:").grid(row=1, column=0, sticky='e', padx=5, pady=2); fields['combo_activo'] = ttk.Combobox(frame, state='readonly'); fields['combo_activo'].grid(row=1, column=1, sticky='ew'); fields['btn_buscar'] = ttk.Button(frame, text="🔍", command=self._abrir_busqueda, bootstyle="info-outline", width=2); fields['btn_buscar'].grid(row=1, column=2, padx=2)
        ttk.Label(frame, text="Fecha Compra:").grid(row=2, column=0, sticky='e', padx=5, pady=2); fields['fecha'] = ttk.Entry(frame); fields['fecha'].grid(row=2, column=1, sticky='ew'); ttk.Label(frame, text="(AAAA-MM-DD)", bootstyle="secondary").grid(row=2, column=2, sticky='w', padx=5)
        ttk.Label(frame, text="Precio Compra:").grid(row=3, column=0, sticky='e', padx=5, pady=2); fields['precio'] = ttk.Entry(frame); fields['precio'].grid(row=3, column=1, columnspan=2, sticky='ew')
        ttk.Label(frame, text="Cantidad:").grid(row=4, column=0, sticky='e', padx=5, pady=2); fields['cantidad'] = ttk.Entry(frame); fields['cantidad'].grid(row=4, column=1, columnspan=2, sticky='ew')
        ttk.Label(frame, text="Comisiones:").grid(row=5, column=0, sticky='e', padx=5, pady=2); fields['comisiones'] = ttk.Entry(frame); fields['comisiones'].grid(row=5, column=1, columnspan=2, sticky='ew')
        ttk.Label(frame, text="Notas:").grid(row=6, column=0, sticky='ne', padx=5, pady=2); fields['notas'] = ttk.Text(frame, height=3); fields['notas'].grid(row=6, column=1, columnspan=2, sticky='ew')
        fields['btn_guardar'] = ttk.Button(frame, text="Guardar Compra", command=self.guardar_cambios); fields['btn_guardar'].grid(row=7, column=1, columnspan=2, pady=10, sticky='e')
        return fields

    def _poblar_form_venta(self, frame):
        frame.columnconfigure(1, weight=1); fields = {}
        ttk.Label(frame, text="Fecha Venta:").grid(row=0, column=0, sticky='e', padx=5, pady=2); fields['fecha'] = ttk.Entry(frame); fields['fecha'].grid(row=0, column=1, sticky='ew'); ttk.Label(frame, text="(AAAA-MM-DD)", bootstyle="secondary").grid(row=0, column=2, sticky='w', padx=5)
        ttk.Label(frame, text="Precio Venta:").grid(row=1, column=0, sticky='e', padx=5, pady=2); fields['precio'] = ttk.Entry(frame); fields['precio'].grid(row=1, column=1, columnspan=2, sticky='ew')
        ttk.Label(frame, text="Cantidad Vendida:").grid(row=2, column=0, sticky='e', padx=5, pady=2)
        cantidad_wrapper = ttk.Frame(frame); cantidad_wrapper.grid(row=2, column=1, columnspan=2, sticky='ew'); fields['cantidad'] = ttk.Entry(cantidad_wrapper); fields['cantidad'].pack(side=LEFT, fill=X, expand=True)
        ttk.Button(cantidad_wrapper, text="10%", bootstyle="outline-secondary", width=5, command=lambda: self._set_cantidad_venta(0.10)).pack(side=LEFT, padx=(5,1)); ttk.Button(cantidad_wrapper, text="25%", bootstyle="outline-secondary", width=5, command=lambda: self._set_cantidad_venta(0.25)).pack(side=LEFT, padx=1); ttk.Button(cantidad_wrapper, text="50%", bootstyle="outline-secondary", width=5, command=lambda: self._set_cantidad_venta(0.50)).pack(side=LEFT, padx=1); ttk.Button(cantidad_wrapper, text="100%", bootstyle="outline-secondary", width=5, command=lambda: self._set_cantidad_venta(1.00)).pack(side=LEFT, padx=1)
        ttk.Label(frame, text="Comisiones:").grid(row=3, column=0, sticky='e', padx=5, pady=2); fields['comisiones'] = ttk.Entry(frame); fields['comisiones'].grid(row=3, column=1, columnspan=2, sticky='ew')
        fields['btn_guardar'] = ttk.Button(frame, text="Confirmar Venta", command=self.guardar_cambios); fields['btn_guardar'].grid(row=4, column=1, columnspan=2, pady=10, sticky='e')
        return fields

    def _set_cantidad_venta(self, porcentaje):
        try:
            cantidad_restante = float(self.operacion_seleccionada_info.get('restante', 0))
            if cantidad_restante > 0:
                cantidad_a_vender = cantidad_restante * porcentaje
                self.form_venta_fields['cantidad'].delete(0, END); self.form_venta_fields['cantidad'].insert(0, f"{cantidad_a_vender:.8f}")
        except (ValueError, TypeError): messagebox.showerror("Error", "No se pudo calcular la cantidad.")

    def _actualizar_estado_ui(self, modo):
        self.operacion_seleccionada_info['modo'] = modo
        self.form_notebook.tab(self.frame_venta_container, state='disabled'); self.form_notebook.select(self.frame_compra_container)
        self.btn_anadir_venta.config(state='disabled'); self.btn_eliminar.config(state='disabled')
        if modo == 'nueva_compra':
            self.form_compra_fields['btn_guardar'].config(text="Guardar Compra", bootstyle="success")
            self._configurar_form(self.form_compra_fields, state='normal', es_compra=True)
        elif modo == 'editar_compra':
            self.form_compra_fields['btn_guardar'].config(text="Guardar Cambios", bootstyle="info")
            self._configurar_form(self.form_compra_fields, state='normal', es_compra=True)
            self.btn_eliminar.config(state='normal')
            try:
                if float(self.operacion_seleccionada_info.get('restante', 0)) > 1e-8: self.btn_anadir_venta.config(state='normal')
            except (ValueError, TypeError): pass
        elif modo == 'nueva_venta':
            self.form_notebook.tab(self.frame_venta_container, state='normal'); self.form_notebook.select(self.frame_venta_container)
            self.form_venta_fields['btn_guardar'].config(text="Confirmar Venta", bootstyle="success")
            self._configurar_form(self.form_compra_fields, state='readonly', es_compra=True); self._configurar_form(self.form_venta_fields, state='normal')
        elif modo == 'editar_venta':
            self.form_notebook.tab(self.frame_venta_container, state='normal'); self.form_notebook.select(self.frame_venta_container)
            self.form_venta_fields['btn_guardar'].config(text="Guardar Cambios", bootstyle="info")
            self._configurar_form(self.form_compra_fields, state='readonly', es_compra=True); self._configurar_form(self.form_venta_fields, state='normal')
            self.btn_eliminar.config(state='normal')

    ## ================== INICIO DE LA CORRECCIÓN DEFINITIVA ==================
    def _configurar_form(self, form_fields, state, es_compra=False):
        """Configura el estado de los campos, distinguiendo tipos de widget."""
        for name, widget in form_fields.items():
            if name == 'btn_guardar': continue
            
            # Entry y Combobox soportan 'readonly'
            if isinstance(widget, (ttk.Entry, ttk.Combobox)):
                widget.config(state=state)
            # Button y Text usan 'disabled' en lugar de 'readonly'
            elif isinstance(widget, (ttk.Button, ttk.Text)):
                final_state = 'disabled' if state == 'readonly' else 'normal'
                widget.config(state=final_state)
        
        if es_compra:
            form_fields['combo_activo'].config(state='readonly')
            form_fields['combo_tipo'].config(state='readonly' if state == 'readonly' else 'normal')
            final_state_btn = 'disabled' if state == 'readonly' else 'normal'
            form_fields['btn_buscar'].config(state=final_state_btn)
    ## =================== FIN DE LA CORRECCIÓN DEFINITIVA ===================

    def modo_nueva_compra(self):
        self._limpiar_campos(self.form_compra_fields)
        self.form_tipo_var.set("Acción"); self._actualizar_combo_form_activos()
        self.form_compra_fields['fecha'].insert(0, datetime.now().strftime('%Y-%m-%d')); self.form_compra_fields['comisiones'].insert(0, "0.0")
        self._actualizar_estado_ui('nueva_compra')

    def modo_nueva_venta(self):
        if self.operacion_seleccionada_info.get('tipo') != 'c':
            messagebox.showwarning("Selección Inválida", "Primero debe seleccionar una operación de COMPRA de la lista."); return
        self._limpiar_campos(self.form_venta_fields)
        self.form_venta_fields['fecha'].insert(0, datetime.now().strftime('%Y-%m-%d')); self.form_venta_fields['comisiones'].insert(0, "0.0")
        self._actualizar_estado_ui('nueva_venta')

    def seleccionar_operacion(self, event):
        if not (seleccion := self.tree.selection()): return
        op_id = seleccion[0]; tipo, db_id = op_id.split('_')
        valores_tree = self.tree.item(op_id, 'values'); cantidad_restante = valores_tree[3] if tipo == 'c' else 0
        self.operacion_seleccionada_info = {'id': op_id, 'tipo': tipo, 'db_id': int(db_id), 'restante': cantidad_restante}
        
        compra_id_a_buscar = db_id if tipo == 'c' else OperacionesCRUD.obtener_venta_por_id(db_id)['compra_id']
        compra_data = OperacionesCRUD.obtener_compra_por_id(compra_id_a_buscar)
        if not compra_data: return
        
        self._limpiar_campos(self.form_compra_fields); self._limpiar_campos(self.form_venta_fields)
        self.form_tipo_var.set(compra_data['tipo']); self._actualizar_combo_form_activos()
        activo_nombre = f"{compra_data['simbolo']} - {compra_data['nombre']}"; self.form_compra_fields['combo_activo'].set(activo_nombre)
        self.form_compra_fields['fecha'].insert(0, compra_data['fecha_compra']); self.form_compra_fields['precio'].insert(0, compra_data['precio_compra'])
        self.form_compra_fields['cantidad'].insert(0, compra_data['cantidad']); self.form_compra_fields['comisiones'].insert(0, compra_data['comisiones_compra'])
        self.form_compra_fields['notas'].insert('1.0', compra_data['notas'] or "")
        
        if tipo == 'c':
            self._actualizar_estado_ui('editar_compra')
        else:
            venta_data = OperacionesCRUD.obtener_venta_por_id(db_id)
            self.form_venta_fields['fecha'].insert(0, venta_data['fecha_venta']); self.form_venta_fields['precio'].insert(0, venta_data['precio_venta'])
            self.form_venta_fields['cantidad'].insert(0, venta_data['cantidad']); self.form_venta_fields['comisiones'].insert(0, venta_data['comisiones_venta'])
            self._actualizar_estado_ui('editar_venta')

    def _limpiar_campos(self, form_fields):
        for name, widget in form_fields.items():
            if name in ['btn_guardar', 'btn_buscar']: continue
            state_original = widget.cget('state'); widget.config(state='normal')
            if isinstance(widget, ttk.Combobox): widget.set('')
            elif isinstance(widget, ttk.Text): widget.delete('1.0', END)
            else: widget.delete(0, END)
            widget.config(state=state_original)

    def guardar_cambios(self):
        modo = self.operacion_seleccionada_info.get('modo')
        try:
            if modo in ['nueva_compra', 'editar_compra']:
                form = self.form_compra_fields; activo_sel = form['combo_activo'].get()
                if not activo_sel: messagebox.showerror("Error", "Debe seleccionar un activo."); return
                simbolo = activo_sel.split(' - ')[0]; activo_db = ActivoCRUD.obtener_por_simbolo(simbolo)
                fecha = form['fecha'].get(); datetime.strptime(fecha, '%Y-%m-%d'); precio = float(form['precio'].get().replace(',', '.'))
                cantidad = float(form['cantidad'].get().replace(',', '.')); comisiones = float(form['comisiones'].get().replace(',', '.') or 0)
                notas = form['notas'].get('1.0', 'end-1c').strip()
                if modo == 'nueva_compra': OperacionesCRUD.crear_compra(activo_db['id'], fecha, precio, cantidad, comisiones, notas)
                else: OperacionesCRUD.actualizar_compra(self.operacion_seleccionada_info['db_id'], fecha, precio, cantidad, comisiones, notas)
            elif modo in ['nueva_venta', 'editar_venta']:
                form = self.form_venta_fields; fecha = form['fecha'].get(); datetime.strptime(fecha, '%Y-%m-%d')
                precio = float(form['precio'].get().replace(',', '.')); cantidad = float(form['cantidad'].get().replace(',', '.'))
                comisiones = float(form['comisiones'].get().replace(',', '.') or 0)
                if modo == 'nueva_venta': OperacionesCRUD.crear_venta(self.operacion_seleccionada_info['db_id'], fecha, precio, cantidad, comisiones)
                else: OperacionesCRUD.actualizar_venta(self.operacion_seleccionada_info['db_id'], fecha, precio, cantidad, comisiones)
            self.cargar_operaciones(); self.modo_nueva_compra()
        except ValueError: messagebox.showerror("Error de Formato", "Asegúrese de que todos los campos son correctos.")
        except Exception as e: messagebox.showerror("Error Inesperado", f"Ocurrió un error: {e}")

    def eliminar_operacion(self):
        if not self.operacion_seleccionada_info or 'id' not in self.operacion_seleccionada_info: return
        op_id = self.operacion_seleccionada_info['id']; tipo = self.operacion_seleccionada_info['tipo'].upper()
        msg = f"¿Está seguro de que desea eliminar esta {tipo.lower()}?"
        if tipo == 'C': msg += "\n¡Atención! Se eliminarán también todas sus ventas asociadas."
        if messagebox.askyesno("Confirmar Eliminación", msg):
            OperacionesCRUD.eliminar_operacion(op_id); self.cargar_operaciones(); self.modo_nueva_compra()

    def cargar_operaciones(self, event=None):
        self.tree.delete(*self.tree.get_children())
        operaciones = OperacionesCRUD.obtener_operaciones_treeview()
        status = self.filtro_status_var.get(); tipo_activo = self.filtro_tipo_var.get(); activo_sel = self.filtro_activo_var.get()
        compras_visibles = set()
        for op in operaciones:
            if op['tipo'] == 'COMPRA':
                activo_data = ActivoCRUD.obtener_por_simbolo(op['simbolo'])
                if tipo_activo != "Todos" and (not activo_data or activo_data['tipo'] != tipo_activo): continue
                if status == "Activas" and op['restante'] < 1e-8: continue
                if status == "Inactivas" and op['restante'] > 1e-8: continue
                if activo_sel != "Todos los activos" and not op['nombre'] == activo_sel.split(' - ')[1].strip(): continue
                compras_visibles.add(op['id'])
        for op in operaciones:
            if op['id'] in compras_visibles:
                self.tree.insert(op['parent'], 'end', iid=op['id'], text=f" {op['simbolo']} - {op['nombre']}", values=(op['fecha'].split(" ")[0], f"{op['precio']:.2f}", f"{op['cantidad']:.8f}", f"{op['restante']:.8f}", op['beneficio_final']), tags=('compra',))
            elif op['tipo'] == 'VENTA' and op['parent'] in compras_visibles:
                self.tree.insert(op['parent'], 'end', iid=op['id'], text=f"  └ Venta", values=(op['fecha'].split(" ")[0], f"{op['precio']:.2f}", f"{op['cantidad']:.8f}", "", ""), tags=('venta',))
        self.tree.tag_configure('compra', font=('Segoe UI', 9, 'bold')); self.tree.tag_configure('venta', foreground='gray')

    def _abrir_busqueda(self):
        dialog = BusquedaAvanzadaDialog(self.frame, self.lista_nombres_activos_filtrada)
        self.frame.wait_window(dialog)
        if dialog.resultado: self.form_compra_fields['combo_activo'].set(dialog.resultado)

    def cargar_activos(self):
        self.todos_los_activos = ActivoCRUD.obtener_todos()
        tipos = ["Todos"] + ActivoCRUD.obtener_tipos_unicos()
        self.combo_filtro_tipo['values'] = tipos
        self.form_compra_fields['combo_tipo']['values'] = ActivoCRUD.obtener_tipos_unicos()
        self._actualizar_combo_filtro_activos()
        
    def _actualizar_combo_filtro_activos(self, event=None):
        tipo_sel = self.filtro_tipo_var.get()
        if tipo_sel == "Todos": activos = self.todos_los_activos
        else: activos = [a for a in self.todos_los_activos if a['tipo'] == tipo_sel]
        nombres_activos = ["Todos los activos"] + sorted([f"{a['simbolo']} - {a['nombre']}" for a in activos])
        self.combo_filtro_activo['values'] = nombres_activos
        self.filtro_activo_var.set("Todos los activos")
        
    def _actualizar_combo_form_activos(self, event=None):
        tipo_sel = self.form_tipo_var.get()
        activos_filtrados = [a for a in self.todos_los_activos if a['tipo'] == tipo_sel]
        self.lista_nombres_activos_filtrada = sorted([f"{a['simbolo']} - {a['nombre']}" for a in activos_filtrados])
        self.form_compra_fields['combo_activo']['values'] = self.lista_nombres_activos_filtrada
        self.form_compra_fields['combo_activo'].set('')

    def limpiar_filtros(self):
        self.filtro_status_var.set("Activas"); self.filtro_tipo_var.set("Todos"); self.filtro_activo_var.set("Todos los activos")
        self.cargar_operaciones()

    def save_settings(self):
        settings = load_settings()
        settings['inversiones_filtros'] = {
            "status": self.filtro_status_var.get(), "tipo": self.filtro_tipo_var.get(), "activo": self.filtro_activo_var.get()
        }
        save_settings(settings)

    def load_settings(self):
        settings = load_settings()
        filtros = settings.get('inversiones_filtros', {})
        self.filtro_status_var.set(filtros.get('status', 'Activas'))
        self.filtro_tipo_var.set(filtros.get('tipo', 'Todos'))
        self._actualizar_combo_filtro_activos()
        self.filtro_activo_var.set(filtros.get('activo', 'Todos los activos'))
        self.cargar_operaciones()