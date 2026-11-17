# utils/cierre_seguro.py
import sys

def configurar_cierre_seguro(app):
    """
    Configura el protocolo de cierre WM_DELETE_WINDOW para cancelar tareas pendientes 
    y evitar el error 'check_dpi_scaling' o 'update' en la consola al salir de la app.
    """
    def on_closing():
        try:
            app.quit()
            app.destroy()
        except Exception:
            pass
        sys.exit(0)
    
    app.protocol("WM_DELETE_WINDOW", on_closing)