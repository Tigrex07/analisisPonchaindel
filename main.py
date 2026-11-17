# main.py
import customtkinter as ctk
import sys
import os

from database.conexion import inicializar_base_datos
from utils.cierre_seguro import configurar_cierre_seguro
from views.dashboard_kpis import VistaKPIs
from views.metricas_reportes import VistaMetricasReportes
from views.limpiador_csv import VistaLimpiadorCSV
from views.configuracion import VistaConfiguracion

# Configuración inicial de CustomTkinter
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class AppRRHH(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Sistema RRHH & Control de Asistencia - Universidad Tecnológica de Nogales (UTN)")
        self.geometry("1350x780")
        self.minsize(1100, 650)

        # Inicializar base de datos y tablas
        inicializar_base_datos()

        # Configurar cierre seguro para evitar errores de hilos / DPI al salir
        configurar_cierre_seguro(self)

        self.crear_interfaz_principal()

    def crear_interfaz_principal(self):
        # Contenedor principal con pestañas en orden institucional exacto:
        # Dashboard KPIs -> Métricas y Reportes -> Limpiador CSV -> Configuración
        self.tabview = ctk.CTkTabview(self, fg_color="#0F172A", segmented_button_selected_color="#2563EB")
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)

        # Crear pestañas
        self.tab_dashboard = self.tabview.add("📊 Dashboard KPIs")
        self.tab_metricas = self.tabview.add("📈 Métricas y Reportes")
        self.tab_limpiador = self.tabview.add("🧹 Limpiador CSV")
        self.tab_config = self.tabview.add("⚙️ Configuración")

        # Inicializar vistas dentro de sus respectivas pestañas usando las clases correctas
        self.vista_dash = VistaKPIs(self.tab_dashboard)
        self.vista_dash.pack(fill="both", expand=True)

        self.vista_metricas = VistaMetricasReportes(self.tab_metricas)
        self.vista_metricas.pack(fill="both", expand=True)

        self.vista_limpiador = VistaLimpiadorCSV(self.tab_limpiador, callback_actualizar_kpis=self.actualizar_metricas)
        self.vista_limpiador.pack(fill="both", expand=True)

        self.vista_config = VistaConfiguracion(self.tab_config)
        self.vista_config.pack(fill="both", expand=True)

    def actualizar_metricas(self):
        # Método callback para refrescar métricas y dashboard al importar datos nuevos.
        try:
            if hasattr(self, 'vista_metricas') and hasattr(self.vista_metricas, 'cargar_datos_metricas'):
                self.vista_metricas.cargar_datos_metricas()
            if hasattr(self, 'vista_dash') and hasattr(self.vista_dash, 'cargar_datos'):
                self.vista_dash.cargar_datos()
        except Exception as e:
            print("Error actualizando métricas:", e)

if __name__ == "__main__":
    app = AppRRHH()
    app.mainloop()