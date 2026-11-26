# views/metricas_reportes.py
import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from database.conexion import obtener_conexion
from utils.exportador_excel import exportar_sindicalizados, exportar_por_areas, exportar_listas_personalizadas

class VistaMetricasReportes(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.df_omisiones_cache = pd.DataFrame()
        self.figura_actual = None
        self.crear_interfaz()
        self.cargar_datos_metricas()

    def crear_interfaz(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=15)
        
        ctk.CTkLabel(header, text="📈 Métricas Avanzadas y Reportes Institucionales", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")

        # Botones de acción superior vinculados correctamente a sus respectivas funciones
        btn_frame = ctk.CTkFrame(header, fg_color="transparent")
        btn_frame.pack(side="right")

        ctk.CTkButton(
            btn_frame, text="📊 Sindicalizados", fg_color="#0D9488", hover_color="#0F766E", width=140,
            command=self.accion_exportar_sindicalizados
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_frame, text="📁 Por Áreas UTN", fg_color="#2563EB", hover_color="#1D4ED8", width=140,
            command=self.accion_exportar_areas
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_frame, text="📋 Listas Personalizadas", fg_color="#7C3AED", hover_color="#6D28D9", width=160,
            command=self.accion_exportar_listas
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_frame, text="🔄 Recargar", width=85, command=self.cargar_datos_metricas
        ).pack(side="left", padx=5)

        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # --- COLUMNA IZQUIERDA: KPIs y Gráfica ---
        left_col = ctk.CTkFrame(main_container, fg_color="transparent")
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 10))

        cards_frame = ctk.CTkFrame(left_col, fg_color="transparent")
        cards_frame.pack(fill="x", pady=(0, 10))
        cards_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.lbl_card_retardos = self._crear_tarjeta(cards_frame, "⚠️ Retardos Totales", "0", 0, 0, "#F59E0B")
        self.lbl_card_omisiones = self._crear_tarjeta(cards_frame, "❌ Ponchadas Únicas", "0", 0, 1, "#EF4444")
        self.lbl_card_sind = self._crear_tarjeta(cards_frame, "🏛️ Sindicalizados", "0", 0, 2, "#10B981")

        self.grafica_frame = ctk.CTkFrame(left_col)
        self.grafica_frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(self.grafica_frame, text="📊 Tendencia Mensual de Retardos", font=ctk.CTkFont(weight="bold", size=13)).pack(anchor="w", padx=12, pady=(10, 5))
        
        self.canvas_container = ctk.CTkFrame(self.grafica_frame, fg_color="transparent")
        self.canvas_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # --- COLUMNA DERECHA: Visor de Omisiones en Carpetas con Buscador ---
        right_col = ctk.CTkFrame(main_container)
        right_col.pack(side="right", fill="both", expand=True, padx=(10, 0))

        top_om_frame = ctk.CTkFrame(right_col, fg_color="transparent")
        top_om_frame.pack(fill="x", padx=15, pady=(15, 5))

        ctk.CTkLabel(top_om_frame, text="⚠️ Registro de Omisiones (Ponchadas Incompletas)", font=ctk.CTkFont(weight="bold", size=13)).pack(side="left")

        self.seg_vista_omisiones = ctk.CTkSegmentedButton(
            top_om_frame, values=["📁 Agrupado por Día", "🆔 Agrupado por ID"],
            command=self.cambiar_vista_omisiones
        )
        self.seg_vista_omisiones.pack(side="right")
        self.seg_vista_omisiones.set("📁 Agrupado por Día")

        search_om_frame = ctk.CTkFrame(right_col, fg_color="transparent")
        search_om_frame.pack(fill="x", padx=15, pady=(0, 8))

        self.entry_buscar_omisiones = ctk.CTkEntry(search_om_frame, placeholder_text="🔍 Filtrar por fecha, ID o tipo de omisión...")
        self.entry_buscar_omisiones.pack(fill="x", expand=True)
        self.entry_buscar_omisiones.bind("<KeyRelease>", lambda e: self.poblar_arbol_omisiones())

        tabla_omisiones_cont = ctk.CTkFrame(right_col, fg_color="transparent")
        tabla_omisiones_cont.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#1E293B", foreground="white", fieldbackground="#1E293B", borderwidth=0, rowheight=24)
        style.configure("Treeview.Heading", background="#334155", foreground="white", font=('Arial', 10, 'bold'))
        style.map('Treeview', background=[('selected', '#2563EB')])

        self.tabla_omisiones = ttk.Treeview(tabla_omisiones_cont, columns=("col1", "col2"), show="tree headings", height=12)
        self.tabla_omisiones.heading("#0", text="📂 Carpeta / Identificador")
        self.tabla_omisiones.heading("col1", text="Fecha")
        self.tabla_omisiones.heading("col2", text="Tipo de Omisión")
        
        self.tabla_omisiones.column("#0", width=220, anchor="w")
        self.tabla_omisiones.column("col1", width=120, anchor="center")
        self.tabla_omisiones.column("col2", width=130, anchor="center")

        scroll_om = ttk.Scrollbar(tabla_omisiones_cont, orient="vertical", command=self.tabla_omisiones.yview)
        self.tabla_omisiones.configure(yscrollcommand=scroll_om.set)
        scroll_om.pack(side="right", fill="y")
        self.tabla_omisiones.pack(side="left", fill="both", expand=True)

    def _crear_tarjeta(self, parent, titulo, valor_inicial, fila, columna, color):
        card = ctk.CTkFrame(parent, fg_color="#1E293B", corner_radius=8)
        card.grid(row=fila, column=columna, padx=4, pady=2, sticky="nsew")
        ctk.CTkLabel(card, text=titulo, font=ctk.CTkFont(size=10, weight="bold"), text_color="#9CA3AF").pack(anchor="center", pady=(6, 0))
        lbl_valor = ctk.CTkLabel(card, text=valor_inicial, font=ctk.CTkFont(size=20, weight="bold"), text_color=color)
        lbl_valor.pack(anchor="center", pady=(0, 6))
        return lbl_valor

    def cargar_datos_metricas(self):
        try:
            conn = obtener_conexion()
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM maestros WHERE sindicalizado = 1 AND activo = 1")
            total_sind = cursor.fetchone()[0]
            self.lbl_card_sind.configure(text=str(total_sind))

            cursor.execute("""
                SELECT COUNT(*) 
                FROM ponchadas p 
                JOIN horarios h ON p.idMaestro = h.idMaestro 
                    AND h.dia_semana = (
                        CASE strftime('%w', p.fecha) 
                            WHEN '0' THEN 'Domingo' WHEN '1' THEN 'Lunes' WHEN '2' THEN 'Martes' 
                            WHEN '3' THEN 'Miércoles' WHEN '4' THEN 'Jueves' WHEN '5' THEN 'Viernes' WHEN '6' THEN 'Sábado' 
                        END
                    )
                WHERE p.tipo = 'ENTRADA' AND p.hora > h.hora_entrada
            """)
            total_retardos = cursor.fetchone()[0]
            self.lbl_card_retardos.configure(text=str(total_retardos))

            query_omisiones = """
                SELECT p.fecha, m.id as id_docente,
                       CASE WHEN p.tipo = 'ENTRADA' THEN 'Solo Entró' ELSE 'Solo Salió' END as incidencia
                FROM ponchadas p
                JOIN maestros m ON p.idMaestro = m.id
                WHERE (
                    (p.tipo = 'ENTRADA' AND NOT EXISTS (
                        SELECT 1 FROM ponchadas p2 WHERE p2.idMaestro = p.idMaestro AND p2.fecha = p.fecha AND p2.tipo = 'SALIDA'
                    ))
                    OR
                    (p.tipo = 'SALIDA' AND NOT EXISTS (
                        SELECT 1 FROM ponchadas p2 WHERE p2.idMaestro = p.idMaestro AND p2.fecha = p.fecha AND p2.tipo = 'ENTRADA'
                    ))
                )
                ORDER BY p.fecha DESC, m.id ASC
            """
            df_raw = pd.read_sql_query(query_omisiones, conn)
            if not df_raw.empty:
                df_raw["identificador"] = df_raw["id_docente"].apply(lambda x: f"Docente ID #{x}")
            else:
                df_raw["identificador"] = pd.Series(dtype="str")

            self.df_omisiones_cache = df_raw
            self.lbl_card_omisiones.configure(text=str(len(self.df_omisiones_cache)))

            self.poblar_arbol_omisiones()

            query_chart = """
                SELECT strftime('%Y-%m', p.fecha) as mes, COUNT(*) as retardos
                FROM ponchadas p 
                JOIN horarios h ON p.idMaestro = h.idMaestro 
                    AND h.dia_semana = (
                        CASE strftime('%w', p.fecha) 
                            WHEN '0' THEN 'Domingo' WHEN '1' THEN 'Lunes' WHEN '2' THEN 'Martes' 
                            WHEN '3' THEN 'Miércoles' WHEN '4' THEN 'Jueves' WHEN '5' THEN 'Viernes' WHEN '6' THEN 'Sábado' 
                        END
                    )
                WHERE p.tipo = 'ENTRADA' AND p.hora > h.hora_entrada
                GROUP BY mes
                ORDER BY mes ASC
            """
            df_chart = pd.read_sql_query(query_chart, conn)
            conn.close()

            for widget in self.canvas_container.winfo_children():
                widget.destroy()
            if self.figura_actual:
                plt.close(self.figura_actual)

            fig, ax = plt.subplots(figsize=(5, 3.2), dpi=100)
            self.figura_actual = fig
            fig.patch.set_facecolor('#1E293B')
            ax.set_facecolor('#0F172A')

            if not df_chart.empty:
                x_pos = range(len(df_chart['mes']))
                ax.plot(x_pos, df_chart['retardos'], marker='o', color='#38BDF8', linewidth=2.5, markersize=6)
                ax.fill_between(x_pos, df_chart['retardos'], color='#38BDF8', alpha=0.15)
                ax.set_xticks(x_pos)
                ax.set_xticklabels(df_chart['mes'], rotation=25, color='white', fontsize=9)
            else:
                ax.text(0.5, 0.5, 'Sin registros suficientes de retardos', color='#9CA3AF', ha='center', va='center', transform=ax.transAxes)

            ax.tick_params(colors='white', labelsize=9)
            ax.spines['bottom'].set_color('#475569')
            ax.spines['left'].set_color('#475569')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.grid(True, linestyle='--', alpha=0.2, color='white')
            fig.tight_layout()

            canvas = FigureCanvasTkAgg(fig, master=self.canvas_container)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)

        except Exception as e:
            print("Error cargando métricas y reportes:", e)

    def cambiar_vista_omisiones(self, valor):
        self.poblar_arbol_omisiones()

    def poblar_arbol_omisiones(self):
        for item in self.tabla_omisiones.get_children():
            self.tabla_omisiones.delete(item)

        if self.df_omisiones_cache.empty:
            return

        filtro = self.entry_buscar_omisiones.get().strip().lower() if hasattr(self, 'entry_buscar_omisiones') else ""
        df_filtrado = self.df_omisiones_cache.copy()

        if filtro:
            mask = (
                df_filtrado['fecha'].astype(str).str.lower().str.contains(filtro) |
                df_filtrado['identificador'].astype(str).str.lower().str.contains(filtro) |
                df_filtrado['id_docente'].astype(str).str.lower().str.contains(filtro) |
                df_filtrado['incidencia'].astype(str).str.lower().str.contains(filtro)
            )
            df_filtrado = df_filtrado[mask]

        modo = self.seg_vista_omisiones.get()

        if "Día" in modo:
            grupos = df_filtrado.groupby('fecha')
            for fecha, grupo in grupos:
                parent = self.tabla_omisiones.insert("", "end", text=f"📅 Fecha: {fecha} ({len(grupo)} incidencias)", values=("", ""))
                for _, row in grupo.iterrows():
                    self.tabla_omisiones.insert(parent, "end", text=f"   🆔 {row['identificador']}", values=(str(row['fecha']), row['incidencia']))
        else:
            grupos = df_filtrado.groupby('identificador')
            for identificador, grupo in grupos:
                parent = self.tabla_omisiones.insert("", "end", text=f"🆔 {identificador} ({len(grupo)} incidencias)", values=("", ""))
                for _, row in grupo.iterrows():
                    self.tabla_omisiones.insert(parent, "end", text=f"   📅 {row['fecha']}", values=(str(row['fecha']), row['incidencia']))

    def accion_exportar_sindicalizados(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Archivo Excel", "*.xlsx")],
            initialfile="Concentrado_Sindicalizados.xlsx"
        )
        if file_path:
            exito = exportar_sindicalizados(file_path)
            if exito:
                messagebox.showinfo("Éxito", f"Reporte de Sindicalizados exportado correctamente en:\n{file_path}")
            else:
                messagebox.showerror("Error", "No se pudo generar el archivo Excel.")

    def accion_exportar_areas(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Archivo Excel", "*.xlsx")],
            initialfile="Estadisticas_Incidencias_Areas_UTN.xlsx"
        )
        if file_path:
            exito = exportar_por_areas(file_path)
            if exito:
                messagebox.showinfo("Éxito", f"Reporte por Áreas UTN exportado correctamente en:\n{file_path}")
            else:
                messagebox.showerror("Error", "No se pudo generar el archivo Excel.")

    def accion_exportar_listas(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Archivo Excel", "*.xlsx")],
            initialfile="Listas_Personalizadas_UTN.xlsx"
        )
        if file_path:
            exito = exportar_listas_personalizadas(file_path)
            if exito:
                messagebox.showinfo("Éxito", f"Reporte de Listas Personalizadas exportado correctamente en:\n{file_path}")
            else:
                messagebox.showerror("Error", "No se pudo generar el archivo Excel (compruebe que existan listas con integrantes).")