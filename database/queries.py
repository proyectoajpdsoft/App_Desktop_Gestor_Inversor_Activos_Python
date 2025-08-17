# database/queries.py

import sqlite3
import pandas as pd
from .connection import crear_conexion

class ActivoCRUD:
    @staticmethod
    def crear(simbolo, nombre, tipo, sector=None, origen='Manual'):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("INSERT INTO activos (simbolo, nombre, tipo, sector, origen) VALUES (?, ?, ?, ?, ?)", (simbolo, nombre, tipo, sector, origen))
        conn.commit(); return cursor.lastrowid
    @staticmethod
    def obtener_todos():
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("SELECT * FROM activos ORDER BY tipo, nombre")
        return cursor.fetchall()
    @staticmethod
    def obtener_por_simbolo(simbolo):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("SELECT * FROM activos WHERE simbolo = ?", (simbolo,))
        return cursor.fetchone()
    @staticmethod
    def obtener_tipos_unicos():
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT tipo FROM activos ORDER BY tipo")
        return [row['tipo'] for row in cursor.fetchall()]
    @staticmethod
    def obtener_sectores_unicos():
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT sector FROM activos WHERE sector IS NOT NULL AND sector != '' ORDER BY sector")
        return [row['sector'] for row in cursor.fetchall()]
    @staticmethod
    def actualizar(activo_id, simbolo, nombre, tipo, sector=None):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("UPDATE activos SET simbolo=?, nombre=?, tipo=?, sector=? WHERE id=?", (simbolo, nombre, tipo, sector, activo_id))
        conn.commit(); return cursor.rowcount
    @staticmethod
    def eliminar(activo_id):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON"); cursor.execute("DELETE FROM activos WHERE id=?", (activo_id,))
        conn.commit(); return cursor.rowcount
    @staticmethod
    def actualizar_lista_activos(nuevos_activos, tipo, origen):
        conn = crear_conexion(); cursor = conn.cursor()
        try:
            for simbolo, data in nuevos_activos.items():
                nombre = data.get('nombre', 'N/A'); sector = data.get('sector', None) if tipo == 'Acción' else None
                cursor.execute("INSERT INTO activos (simbolo, nombre, tipo, sector, origen) VALUES (?, ?, ?, ?, ?) ON CONFLICT(simbolo) DO UPDATE SET nombre=excluded.nombre, tipo=excluded.tipo, sector=excluded.sector, origen=excluded.origen", (simbolo, nombre, tipo, sector, origen))
            conn.commit(); return True
        except Exception as e:
            print(f"Error al actualizar activos: {e}"); return False
        finally: conn.close()

class OperacionesCRUD:
    @staticmethod
    def crear_compra(activo_id, fecha, precio, cantidad, comisiones=0, notas=""):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("INSERT INTO compras (activo_id, fecha_compra, precio_compra, cantidad, comisiones_compra, notas) VALUES (?, ?, ?, ?, ?, ?)", (activo_id, fecha, precio, cantidad, comisiones, notas))
        conn.commit(); return cursor.lastrowid
    @staticmethod
    def crear_venta(compra_id, fecha, precio, cantidad, comisiones=0):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("INSERT INTO ventas (compra_id, fecha_venta, precio_venta, cantidad, comisiones_venta) VALUES (?, ?, ?, ?, ?)", (compra_id, fecha, precio, cantidad, comisiones))
        conn.commit(); return cursor.lastrowid
    @staticmethod
    def obtener_operaciones_treeview():
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("SELECT c.id, ac.simbolo, ac.nombre, c.fecha_compra, c.precio_compra, c.cantidad, c.comisiones_compra FROM compras c JOIN activos ac ON c.activo_id = ac.id ORDER BY c.fecha_compra DESC")
        compras = cursor.fetchall(); operaciones = []
        for compra in compras:
            cursor.execute("SELECT SUM(cantidad) FROM ventas WHERE compra_id = ?", (compra['id'],)); vendido_total = cursor.fetchone()[0] or 0
            restante = compra['cantidad'] - vendido_total; beneficio_final_str = ""
            if restante < 1e-8 and vendido_total > 0:
                cursor.execute("SELECT SUM(precio_venta * cantidad), SUM(comisiones_venta) FROM ventas WHERE compra_id = ?", (compra['id'],)); venta_resultado = cursor.fetchone()
                ingreso_bruto_venta = venta_resultado[0] or 0; comisiones_totales_venta = venta_resultado[1] or 0
                coste_total_compra = (compra['precio_compra'] * compra['cantidad']) + (compra['comisiones_compra'] or 0)
                ingreso_neto_venta = ingreso_bruto_venta - comisiones_totales_venta
                beneficio = ingreso_neto_venta - coste_total_compra; beneficio_final_str = f"{beneficio:,.2f}"
            operaciones.append({'id': f"c_{compra['id']}", 'parent': '', 'tipo': 'COMPRA', 'simbolo': compra['simbolo'], 'nombre': compra['nombre'], 'fecha': compra['fecha_compra'], 'precio': compra['precio_compra'], 'cantidad': compra['cantidad'], 'restante': restante, 'beneficio_final': beneficio_final_str})
            cursor.execute("SELECT * FROM ventas WHERE compra_id = ? ORDER BY fecha_venta ASC", (compra['id'],)); ventas = cursor.fetchall()
            for venta in ventas:
                operaciones.append({'id': f"v_{venta['id']}", 'parent': f"c_{compra['id']}", 'tipo': 'VENTA', 'fecha': venta['fecha_venta'], 'precio': venta['precio_venta'], 'cantidad': venta['cantidad']})
        return operaciones
    @staticmethod
    def obtener_compra_por_id(compra_id):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("SELECT c.*, ac.simbolo, ac.nombre, ac.tipo FROM compras c JOIN activos ac ON c.activo_id = ac.id WHERE c.id = ?", (compra_id,))
        return cursor.fetchone()
    @staticmethod
    def obtener_venta_por_id(venta_id):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("SELECT * FROM ventas WHERE id = ?", (venta_id,))
        return cursor.fetchone()
    @staticmethod
    def actualizar_compra(compra_id, fecha, precio, cantidad, comisiones, notas):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("UPDATE compras SET fecha_compra=?, precio_compra=?, cantidad=?, comisiones_compra=?, notas=? WHERE id=?", (fecha, precio, cantidad, comisiones, notas, compra_id))
        conn.commit(); return cursor.rowcount
    @staticmethod
    def actualizar_venta(venta_id, fecha, precio, cantidad, comisiones):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("UPDATE ventas SET fecha_venta=?, precio_venta=?, cantidad=?, comisiones_venta=? WHERE id=?", (fecha, precio, cantidad, comisiones, venta_id))
        conn.commit(); return cursor.rowcount
    @staticmethod
    def eliminar_operacion(op_id):
        conn = crear_conexion(); cursor = conn.cursor(); cursor.execute("PRAGMA foreign_keys = ON")
        tipo, db_id = op_id.split('_')
        if tipo == 'c': cursor.execute("DELETE FROM compras WHERE id=?", (db_id,))
        elif tipo == 'v': cursor.execute("DELETE FROM ventas WHERE id=?", (db_id,))
        conn.commit(); return cursor.rowcount
    @staticmethod
    def obtener_datos_completos_analisis():
        conn = crear_conexion()
        query_compras = "SELECT c.*, ac.simbolo, ac.nombre, ac.tipo FROM compras c JOIN activos ac ON c.activo_id = ac.id"
        df_compras = pd.read_sql_query(query_compras, conn)
        query_ventas = "SELECT v.*, c.precio_compra, ac.simbolo, ac.nombre, ac.tipo FROM ventas v JOIN compras c ON v.compra_id = c.id JOIN activos ac ON c.activo_id = ac.id"
        df_ventas = pd.read_sql_query(query_ventas, conn)
        conn.close(); return df_compras, df_ventas

class AlertasCRUD:
    @staticmethod
    def crear(activo_id, condicion, valor):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("INSERT INTO alertas (activo_id, condicion, valor) VALUES (?, ?, ?)", (activo_id, condicion, valor))
        conn.commit(); return cursor.lastrowid
    @staticmethod
    def obtener_todas():
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("SELECT a.*, ac.simbolo, ac.nombre FROM alertas a JOIN activos ac ON a.activo_id = ac.id ORDER BY a.activa DESC, a.id DESC")
        return cursor.fetchall()

    ## ================== INICIO DE LA CORRECCIÓN DEFINITIVA ==================
    @staticmethod
    def obtener_activas_para_checker():
        """Obtiene todos los datos necesarios para construir las notificaciones."""
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("""
            SELECT a.id, ac.simbolo, ac.nombre, ac.tipo, ac.sector, a.condicion, a.valor
            FROM alertas a JOIN activos ac ON a.activo_id = ac.id
            WHERE a.activa = 1
        """)
        return cursor.fetchall()
    ## =================== FIN DE LA CORRECCIÓN DEFINITIVA ===================

    @staticmethod
    def actualizar(alerta_id, condicion, valor):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("UPDATE alertas SET condicion = ?, valor = ?, activa = 1, fecha_notificacion = NULL WHERE id = ?", (condicion, valor, alerta_id))
        conn.commit(); return cursor.rowcount
    @staticmethod
    def desactivar_y_registrar(alerta_id, fecha):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("UPDATE alertas SET activa = 0, fecha_notificacion = ? WHERE id = ?", (fecha, alerta_id))
        conn.commit(); return cursor.rowcount
    @staticmethod
    def reactivar(alerta_id):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("UPDATE alertas SET activa = 1, fecha_notificacion = NULL WHERE id = ?", (alerta_id,))
        conn.commit(); return cursor.rowcount
    @staticmethod
    def eliminar(alerta_id):
        conn = crear_conexion(); cursor = conn.cursor()
        cursor.execute("DELETE FROM alertas WHERE id = ?", (alerta_id,))
        conn.commit(); return cursor.rowcount