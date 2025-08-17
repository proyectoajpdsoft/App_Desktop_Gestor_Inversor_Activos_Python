# gui/busqueda_dialog.py

import ttkbootstrap as ttk
import tkinter  # <-- 1. AÑADIR ESTA IMPORTACIÓN CRUCIAL

class BusquedaAvanzadaDialog(ttk.Toplevel):
    def __init__(self, parent, lista_items):
        super().__init__(parent)
        self.title("Búsqueda Avanzada")
        self.geometry("600x500")
        self.lista_items = lista_items
        self.resultado = None
        self._setup_widgets()
        self._centrar_ventana()
        self.transient(parent)
        self.grab_set()

    def _setup_widgets(self):
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=ttk.BOTH, expand=True)
        
        ttk.Label(frame, text="Buscar por símbolo o nombre:").pack(pady=(0, 10))
        self.entry_busqueda = ttk.Entry(frame, font=('Segoe UI', 12))
        self.entry_busqueda.pack(fill=ttk.X, pady=(0, 15))
        self.entry_busqueda.focus()
        
        frame_lista = ttk.Frame(frame)
        frame_lista.pack(fill=ttk.BOTH, expand=True)
        
        # ================== INICIO DE LA CORRECCIÓN DEFINITIVA ==================
        # 2. Usar 'tkinter.Listbox' en lugar de la versión incorrecta.
        self.listbox = tkinter.Listbox(
            frame_lista, 
            font=('Segoe UI', 11), 
            selectmode=ttk.SINGLE, 
            background="#333", 
            foreground="white", 
            selectbackground="#0078d7", 
            borderwidth=0, 
            highlightthickness=0
        )
        # =================== FIN DE LA CORRECCIÓN DEFINITIVA ===================

        vsb = ttk.Scrollbar(frame_lista, orient=ttk.VERTICAL, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=vsb.set)
        
        vsb.pack(side=ttk.RIGHT, fill=ttk.Y)
        self.listbox.pack(side=ttk.LEFT, fill=ttk.BOTH, expand=True)
        
        self._actualizar_resultados('')
        
        frame_botones = ttk.Frame(frame)
        frame_botones.pack(fill=ttk.X, pady=(20, 0))
        
        ttk.Button(
            frame_botones, text="Seleccionar", command=self._seleccionar, bootstyle="primary"
        ).pack(side=ttk.RIGHT, padx=(10, 0))
        ttk.Button(
            frame_botones, text="Cancelar", command=self.destroy, bootstyle="secondary"
        ).pack(side=ttk.RIGHT)
        
        # === Eventos ===
        self.entry_busqueda.bind('<KeyRelease>', lambda e: self._actualizar_resultados(self.entry_busqueda.get()))
        self.listbox.bind('<Double-1>', lambda e: self._seleccionar())
        self.entry_busqueda.bind('<Return>', self._focus_listbox)
        self.listbox.bind('<Return>', lambda e: self._seleccionar())

    def _actualizar_resultados(self, texto):
        self.listbox.delete(0, ttk.END)
        items = [item for item in self.lista_items if texto.lower() in item.lower()]
        for item in items:
            self.listbox.insert(ttk.END, item)
    
    def _seleccionar(self):
        if seleccion := self.listbox.curselection():
            self.resultado = self.listbox.get(seleccion[0])
            self.destroy()

    def _centrar_ventana(self):
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f'+{x}+{y}')

    def _focus_listbox(self, event):
        """Mueve el foco a la lista y selecciona el primer elemento."""
        if self.listbox.size() > 0:
            self.listbox.focus_set()
            self.listbox.selection_set(0)
        return "break"