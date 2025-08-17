# gui/analisis.py

import ttkbootstrap as ttk
from ttkbootstrap.constants import *
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from database.queries import OperacionesCRUD
from utils.yfinance_helper import obtener_precio_actual
import pandas as pd
import numpy as np

class PestanaAnalisis:
    def __init__(self, parent):
        self.parent = parent
        self.frame = ttk.Frame(parent)
        self.filtro_ano_var = ttk.StringVar(value="Todos los años")
        self.setup_ui()
        self.frame.bind("<Visibility>", lambda event: self.actualizar_analisis())

    def setup_ui(self):
        frame_principal = ttk.Frame(self.frame, padding=10); frame_principal.pack(fill='both', expand=True)
        frame_resumen = ttk.LabelFrame(frame_principal, text="Resumen General de Cartera")
        frame_resumen.pack(fill='x', padx=5, pady=5)
        self.label_resumen = ttk.Label(frame_resumen, text="Cargando datos...", justify='left', font=('Consolas', 11))
        self.label_resumen.pack(fill='x', padx=10, pady=10)
        
        notebook_graficos = ttk.Notebook(frame_principal); notebook_graficos.pack(fill='both', expand=True, pady=10)
        
        tab_beneficios = ttk.Frame(notebook_graficos); notebook_graficos.add(tab_beneficios, text="Beneficios por Activo")
        self.fig_beneficios, self.ax_beneficios = plt.subplots(dpi=100)
        self.canvas_beneficios = FigureCanvasTkAgg(self.fig_beneficios, tab_beneficios); self.canvas_beneficios.get_tk_widget().pack(fill='both', expand=True)
        
        tab_portfolio = ttk.Frame(notebook_graficos); notebook_graficos.add(tab_portfolio, text="Composición por Activo")
        self.fig_portfolio, self.ax_portfolio = plt.subplots(dpi=100)
        self.canvas_portfolio = FigureCanvasTkAgg(self.fig_portfolio, tab_portfolio); self.canvas_portfolio.get_tk_widget().pack(fill='both', expand=True)

        ## --- NUEVO GRÁFICO DE DISTRIBUCIÓN POR TIPO ---
        tab_distribucion_tipo = ttk.Frame(notebook_graficos); notebook_graficos.add(tab_distribucion_tipo, text="Distribución por Tipo")
        self.fig_dist_tipo, self.ax_dist_tipo = plt.subplots(dpi=100)
        self.canvas_dist_tipo = FigureCanvasTkAgg(self.fig_dist_tipo, tab_distribucion_tipo); self.canvas_dist_tipo.get_tk_widget().pack(fill='both', expand=True)

        tab_historico = ttk.Frame(notebook_graficos); notebook_graficos.add(tab_historico, text="Beneficio Histórico Semanal")
        frame_filtro_historico = ttk.Frame(tab_historico)
        frame_filtro_historico.pack(fill=X, padx=10, pady=5)
        ttk.Label(frame_filtro_historico, text="Seleccionar Año:").pack(side=LEFT, padx=(0,5))
        self.combo_filtro_ano = ttk.Combobox(frame_filtro_historico, textvariable=self.filtro_ano_var, state="readonly", width=15)
        self.combo_filtro_ano.pack(side=LEFT)
        self.combo_filtro_ano.bind("<<ComboboxSelected>>", self.actualizar_analisis)
        self.fig_historico, self.ax_historico = plt.subplots(dpi=100)
        self.canvas_historico = FigureCanvasTkAgg(self.fig_historico, tab_historico); self.canvas_historico.get_tk_widget().pack(fill='both', expand=True)

    def actualizar_analisis(self, event=None):
        df_compras, df_ventas = OperacionesCRUD.obtener_datos_completos_analisis()
        if df_compras.empty:
            self.label_resumen.config(text="No hay datos de inversiones para analizar.")
            self.ax_beneficios.clear(); self.canvas_beneficios.draw()
            self.ax_portfolio.clear(); self.canvas_portfolio.draw()
            self.ax_dist_tipo.clear(); self.canvas_dist_tipo.draw()
            self.ax_historico.clear(); self.canvas_historico.draw()
            return

        if not df_ventas.empty:
            df_ventas['fecha_venta'] = pd.to_datetime(df_ventas['fecha_venta'])
            anos_disponibles = sorted(df_ventas['fecha_venta'].dt.year.unique(), reverse=True)
            self.combo_filtro_ano['values'] = ["Todos los años"] + anos_disponibles
        else:
             self.combo_filtro_ano['values'] = ["Todos los años"]

        df_ventas_agrupadas = df_ventas.groupby('compra_id')['cantidad'].sum().reset_index().rename(columns={'cantidad': 'cantidad_vendida'})
        df_cartera = pd.merge(df_compras, df_ventas_agrupadas, left_on='id', right_on='compra_id', how='left')
        df_cartera['cantidad_vendida'] = df_cartera['cantidad_vendida'].fillna(0)
        df_cartera['cantidad_activa'] = df_cartera['cantidad'] - df_cartera['cantidad_vendida']
        df_cartera_activa = df_cartera[df_cartera['cantidad_activa'] > 1e-8].copy()

        self.mostrar_resumen(df_compras, df_ventas, df_cartera_activa)
        self.grafico_beneficios_por_activo(df_ventas)
        self.grafico_composicion_por_activo(df_cartera_activa)
        self.grafico_distribucion_por_tipo(df_cartera_activa) # Llamada al nuevo gráfico
        self.grafico_beneficio_historico(df_ventas)

    def mostrar_resumen(self, df_compras, df_ventas, df_cartera_activa):
        total_invertido_usd = (df_compras['precio_compra'] * df_compras['cantidad'] + df_compras['comisiones_compra']).sum()
        if not df_ventas.empty:
            df_ventas['beneficio_realizado'] = (df_ventas['precio_venta'] - df_ventas['precio_compra']) * df_ventas['cantidad'] - df_ventas['comisiones_venta']
            beneficios_usd = df_ventas['beneficio_realizado'].sum()
        else:
            beneficios_usd = 0.0; df_ventas['beneficio_realizado'] = pd.Series(dtype='float64')
        
        valor_cartera_usd = 0.0
        if not df_cartera_activa.empty:
            precios_actuales = {s: obtener_precio_actual(s) for s in df_cartera_activa['simbolo'].unique()}
            df_cartera_activa['precio_actual'] = df_cartera_activa['simbolo'].map(precios_actuales).fillna(0)
            df_cartera_activa['valor_actual'] = df_cartera_activa['cantidad_activa'] * df_cartera_activa['precio_actual']
            valor_cartera_usd = df_cartera_activa['valor_actual'].sum()
        
        texto = (f"{'Total Invertido (Histórico):':<30} {total_invertido_usd:>15,.2f} $\n"
                 f"{'Valor Actual de Cartera:':<30} {valor_cartera_usd:>15,.2f} $\n"
                 f"{'Beneficio/Pérdida Realizado:':<30} {beneficios_usd:>15,.2f} $")
        self.label_resumen.config(text=texto)

    def _configurar_estilo_grafico(self, fig, ax):
        fg_color, bg_ax_color, bg_fig_color = 'white', '#2b2b2b', '#222222'
        ax.set_facecolor(bg_ax_color); fig.set_facecolor(bg_fig_color)
        ax.tick_params(axis='x', colors=fg_color); ax.tick_params(axis='y', colors=fg_color)
        ax.yaxis.label.set_color(fg_color); ax.xaxis.label.set_color(fg_color)
        ax.title.set_color(fg_color)
        for spine in ax.spines.values(): spine.set_edgecolor(fg_color)

    def grafico_beneficios_por_activo(self, df_ventas):
        self.ax_beneficios.clear()
        if not df_ventas.empty and 'beneficio_realizado' in df_ventas.columns:
            beneficios = df_ventas.groupby('nombre')['beneficio_realizado'].sum().sort_values()
            beneficios = beneficios[beneficios != 0]
            if not beneficios.empty:
                colores = ['#28a745' if x >= 0 else '#dc3545' for x in beneficios]
                beneficios.plot.barh(ax=self.ax_beneficios, color=colores)
                self.ax_beneficios.set_title("Beneficios/Pérdidas Realizadas por Activo")
                self.ax_beneficios.set_xlabel("Beneficio Neto (USD)")
            else: self.ax_beneficios.text(0.5, 0.5, "Sin beneficios o pérdidas registradas", ha='center', va='center', color='white')
        else: self.ax_beneficios.text(0.5, 0.5, "Sin ventas registradas", ha='center', va='center', color='white')
        self._configurar_estilo_grafico(self.fig_beneficios, self.ax_beneficios); self.fig_beneficios.tight_layout(); self.canvas_beneficios.draw()

    def grafico_composicion_por_activo(self, df_cartera_activa):
        self.ax_portfolio.clear()
        if not df_cartera_activa.empty:
            composicion = df_cartera_activa.groupby('nombre')['valor_actual'].sum()
            self.ax_portfolio.pie(composicion, labels=composicion.index, autopct='%1.1f%%', startangle=90, textprops={'color':"w"})
            self.ax_portfolio.set_title("Composición del Portfolio por Activo")
        else:
            self.ax_portfolio.text(0.5, 0.5, "Sin posiciones activas en cartera", ha='center', va='center', color='white')
        self._configurar_estilo_grafico(self.fig_portfolio, self.ax_portfolio); self.fig_portfolio.tight_layout(); self.canvas_portfolio.draw()

    def grafico_distribucion_por_tipo(self, df_cartera_activa):
        self.ax_dist_tipo.clear()
        if not df_cartera_activa.empty:
            distribucion = df_cartera_activa.groupby('tipo')['valor_actual'].sum()
            colores = plt.cm.viridis(np.linspace(0, 1, len(distribucion)))
            self.ax_dist_tipo.pie(distribucion, labels=distribucion.index, autopct='%1.1f%%', startangle=90, textprops={'color':"w"}, colors=colores)
            self.ax_dist_tipo.set_title("Distribución del Portfolio por Tipo de Activo")
        else:
            self.ax_dist_tipo.text(0.5, 0.5, "Sin posiciones activas en cartera", ha='center', va='center', color='white')
        self._configurar_estilo_grafico(self.fig_dist_tipo, self.ax_dist_tipo); self.fig_dist_tipo.tight_layout(); self.canvas_dist_tipo.draw()

    def grafico_beneficio_historico(self, df_ventas):
        self.ax_historico.clear()
        ano_seleccionado = self.filtro_ano_var.get()
        df_filtrado = df_ventas.copy()
        if ano_seleccionado != "Todos los años":
            df_filtrado = df_filtrado[df_filtrado['fecha_venta'].dt.year == int(ano_seleccionado)]
        if not df_filtrado.empty and 'beneficio_realizado' in df_filtrado.columns:
            if not isinstance(df_filtrado.index, pd.DatetimeIndex):
                df_filtrado.set_index('fecha_venta', inplace=True)
            beneficio_semanal = df_filtrado['beneficio_realizado'].resample('W-MON').sum()
            beneficio_semanal = beneficio_semanal[beneficio_semanal != 0]
            if not beneficio_semanal.empty:
                colores = np.where(beneficio_semanal > 0, '#28a745', '#dc3545')
                beneficio_semanal.plot(ax=self.ax_historico, kind='bar', color=colores, width=0.8)
                self.ax_historico.set_title(f"Beneficio/Pérdida Semanal Realizado ({ano_seleccionado})")
                self.ax_historico.set_xlabel("Semana (Fin de Lunes)"); self.ax_historico.set_ylabel("Beneficio Neto (USD)")
                self.ax_historico.axhline(0, color='gray', linestyle='--', linewidth=1)
                self.ax_historico.set_xticklabels([d.strftime('%Y-%m-%d') for d in beneficio_semanal.index], rotation=45, ha="right")
            else: self.ax_historico.text(0.5, 0.5, f"No hay actividad para mostrar en {ano_seleccionado}", ha='center', va='center', color='white')
        else: self.ax_historico.text(0.5, 0.5, f"No hay ventas para mostrar en {ano_seleccionado}", ha='center', va='center', color='white')
        self._configurar_estilo_grafico(self.fig_historico, self.ax_historico); self.fig_historico.tight_layout(); self.canvas_historico.draw()