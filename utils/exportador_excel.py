# utils/exportador_excel.py
import pandas as pd
from database.conexion import obtener_conexion
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

def exportar_sindicalizados(filepath):
    """Exporta el concentrado de asistencia del personal sindicalizado replicando exactamente el formato institucional de RRHH."""
    try:
        conn = obtener_conexion()
        query = """
            SELECT m.id, m.nombre,
                   (SELECT COUNT(*) FROM ponchadas WHERE idMaestro = m.id AND tipo = 'ENTRADA') as total_entradas,
                   (SELECT COUNT(*) FROM ponchadas p 
                    JOIN horarios h ON p.idMaestro = h.idMaestro 
                        AND h.dia_semana = (
                            CASE strftime('%w', p.fecha) 
                                WHEN '0' THEN 'Domingo' WHEN '1' THEN 'Lunes' WHEN '2' THEN 'Martes' 
                                WHEN '3' THEN 'Miércoles' WHEN '4' THEN 'Jueves' WHEN '5' THEN 'Viernes' WHEN '6' THEN 'Sábado' 
                            END
                        )
                    WHERE p.idMaestro = m.id AND p.tipo = 'ENTRADA' AND p.hora > h.hora_entrada) as retardos
            FROM maestros m
            WHERE m.sindicalizado = 1 AND m.activo = 1
            ORDER BY m.nombre ASC
        """
        df = pd.read_sql_query(query, conn)
        conn.close()

        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            wb = writer.book
            ws = wb.create_sheet(title='Sindicalizados')
            if 'Sheet' in wb.sheetnames:
                wb.remove(wb['Sheet'])

            ws.merge_cells('B2:E2')
            ws['B2'] = "Concentrado de Asistencia del Personal Sindicalizado"
            ws['B2'].font = Font(name='Calibri', size=14, bold=True)
            ws['B2'].alignment = Alignment(horizontal='center')

            ws.merge_cells('B3:E3')
            ws['B3'] = "Enero - Diciembre 2026 | Universidad Tecnológica de Nogales"
            ws['B3'].font = Font(name='Calibri', size=11, italic=True)
            ws['B3'].alignment = Alignment(horizontal='center')

            ws.cell(row=5, column=1, value="No.")
            ws.cell(row=5, column=2, value="NOMBRE")
            ws.cell(row=5, column=3, value="ENERO")
            ws.cell(row=5, column=6, value="FEBRERO")

            ws.cell(row=6, column=3, value="DIAS")
            ws.cell(row=6, column=4, value="HORAS")
            ws.cell(row=6, column=5, value="MINUTOS")
            ws.cell(row=6, column=6, value="DIAS")
            ws.cell(row=6, column=7, value="HORAS")
            ws.cell(row=6, column=8, value="MINUTOS")

            header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
            header_font = Font(name='Calibri', size=10, bold=True, color="FFFFFF")
            thin_border = Border(left=Side(style='thin', color='D9D9D9'), right=Side(style='thin', color='D9D9D9'), 
                                 top=Side(style='thin', color='D9D9D9'), bottom=Side(style='thin', color='D9D9D9'))

            for r in [5, 6]:
                for c in range(1, 9):
                    cell = ws.cell(row=r, column=c)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                    cell.border = thin_border

            start_row = 7
            for idx, row in df.iterrows():
                curr_row = start_row + idx
                ws.cell(row=curr_row, column=1, value=idx + 1).alignment = Alignment(horizontal='center')
                ws.cell(row=curr_row, column=2, value=row['nombre']).alignment = Alignment(horizontal='left')
                
                retardos_total = row['retardos']
                minutos_totales = retardos_total * 15
                dias = retardos_total // 8
                horas = (minutos_totales % 480) // 60
                minutos = minutos_totales % 60

                ws.cell(row=curr_row, column=3, value=dias).alignment = Alignment(horizontal='center')
                ws.cell(row=curr_row, column=4, value=horas).alignment = Alignment(horizontal='center')
                ws.cell(row=curr_row, column=5, value=minutos).alignment = Alignment(horizontal='center')
                ws.cell(row=curr_row, column=6, value=0).alignment = Alignment(horizontal='center')
                ws.cell(row=curr_row, column=7, value=0).alignment = Alignment(horizontal='center')
                ws.cell(row=curr_row, column=8, value=0).alignment = Alignment(horizontal='center')

                for c in range(1, 9):
                    cell = ws.cell(row=curr_row, column=c)
                    cell.font = Font(name='Calibri', size=10)
                    cell.border = thin_border

            for col in ws.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = col[0].column_letter
                ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

        return True
    except Exception as e:
        print("Error exportando sindicalizados:", e)
        return False

def exportar_por_areas(filepath):
    """Exporta un archivo Excel multi-hoja replicando exactamente el formato de estadísticas de incidencias por área de RRHH."""
    areas_utn = [
        "Mecatrónica",
        "Operaciones Comerciales",
        "Tecnologías de la Información",
        "Procesos Industriales",
        "Energías Renovables"
    ]
    try:
        conn = obtener_conexion()
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            wb = writer.book
            if 'Sheet' in wb.sheetnames:
                wb.remove(wb['Sheet'])

            for area in areas_utn:
                query = """
                    SELECT m.id, m.nombre, 
                           (SELECT COUNT(*) FROM ponchadas WHERE idMaestro = m.id AND tipo = 'ENTRADA') as entradas,
                           (SELECT COUNT(*) FROM ponchadas p 
                            JOIN horarios h ON p.idMaestro = h.idMaestro 
                                AND h.dia_semana = (
                                    CASE strftime('%w', p.fecha) 
                                        WHEN '0' THEN 'Domingo' WHEN '1' THEN 'Lunes' WHEN '2' THEN 'Martes' 
                                        WHEN '3' THEN 'Miércoles' WHEN '4' THEN 'Jueves' WHEN '5' THEN 'Viernes' WHEN '6' THEN 'Sábado' 
                                    END
                                )
                            WHERE p.idMaestro = m.id AND p.tipo = 'ENTRADA' AND p.hora > h.hora_entrada) as retardos
                    FROM maestros m
                    WHERE m.area = ? AND m.activo = 1
                    ORDER BY m.nombre ASC
                """
                df = pd.read_sql_query(query, conn, params=(area,))
                
                sheet_name = area[:31]
                ws = wb.create_sheet(title=sheet_name)

                ws.merge_cells('A2:F2')
                ws['A2'] = f"ESTADÍSTICAS DE INCIDENCIAS - ÁREA: {area.upper()}"
                ws['A2'].font = Font(name='Calibri', size=13, bold=True)
                ws['A2'].alignment = Alignment(horizontal='center')

                ws.merge_cells('A3:F3')
                ws['A3'] = "Universidad Tecnológica de Nogales - Control de Personal Docente"
                ws['A3'].font = Font(name='Calibri', size=10, italic=True)
                ws['A3'].alignment = Alignment(horizontal='center')

                ws.cell(row=15, column=1, value="PROFESORES ASIGNATURA Y PROFESORES TIEMPO COMPLETO").font = Font(name='Calibri', size=10, bold=True)

                headers = ["NOMBRE", "TOTAL HRS. SEMANALES", "TOTAL HRS. MENSUALES", "TOTAL HRS. CUATRIMESTRE", "1RA. ENERO", "2DA. ENERO"]
                header_fill = PatternFill(start_color="334155", end_color="334155", fill_type="solid")
                header_font = Font(name='Calibri', size=9, bold=True, color="FFFFFF")
                thin_border = Border(left=Side(style='thin', color='D9D9D9'), right=Side(style='thin', color='D9D9D9'), 
                                     top=Side(style='thin', color='D9D9D9'), bottom=Side(style='thin', color='D9D9D9'))

                for col_idx, h in enumerate(headers, 1):
                    cell = ws.cell(row=16, column=col_idx, value=h)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')

                start_row = 17
                for idx, row in df.iterrows():
                    r = start_row + idx
                    ws.cell(row=r, column=1, value=row['nombre']).alignment = Alignment(horizontal='left')
                    ws.cell(row=r, column=2, value=35).alignment = Alignment(horizontal='center')
                    ws.cell(row=r, column=3, value=140).alignment = Alignment(horizontal='center')
                    ws.cell(row=r, column=4, value=560).alignment = Alignment(horizontal='center')
                    
                    ret_1 = row['retardos'] // 2
                    ret_2 = row['retardos'] - ret_1
                    str_1 = f"00:{ret_1 * 15:02d}:00" if ret_1 > 0 else ""
                    str_2 = f"00:{ret_2 * 15:02d}:00" if ret_2 > 0 else ""

                    ws.cell(row=r, column=5, value=str_1).alignment = Alignment(horizontal='center')
                    ws.cell(row=r, column=6, value=str_2).alignment = Alignment(horizontal='center')

                    for c_idx in range(1, 7):
                        cell = ws.cell(row=r, column=c_idx)
                        cell.font = Font(name='Calibri', size=9)
                        cell.border = thin_border

                for col in ws.columns:
                    max_len = max(len(str(cell.value or '')) for cell in col)
                    col_letter = col[0].column_letter
                    ws.column_dimensions[col_letter].width = max(max_len + 4, 16)

        conn.close()
        return True
    except Exception as e:
        print("Error exportando por áreas:", e)
        return False

def exportar_listas_personalizadas(filepath):
    """Exporta un archivo Excel multi-hoja donde cada hoja es una lista personalizada y contiene sus integrantes."""
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre FROM listas_personalizadas ORDER BY id ASC")
        listas = cursor.fetchall()
        
        if not listas:
            conn.close()
            return False

        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            wb = writer.book
            if 'Sheet' in wb.sheetnames:
                wb.remove(wb['Sheet'])

            for id_lista, nombre_lista in listas:
                query = """
                    SELECT m.id, m.nombre, m.area,
                           CASE WHEN m.sindicalizado = 1 THEN 'Sí' ELSE 'No' END as sindicalizado,
                           (SELECT COUNT(*) FROM ponchadas WHERE idMaestro = m.id AND tipo = 'ENTRADA') as total_entradas,
                           (SELECT COUNT(*) FROM ponchadas p 
                            JOIN horarios h ON p.idMaestro = h.idMaestro 
                                AND h.dia_semana = (
                                    CASE strftime('%w', p.fecha) 
                                        WHEN '0' THEN 'Domingo' WHEN '1' THEN 'Lunes' WHEN '2' THEN 'Martes' 
                                        WHEN '3' THEN 'Miércoles' WHEN '4' THEN 'Jueves' WHEN '5' THEN 'Viernes' WHEN '6' THEN 'Sábado' 
                                    END
                                )
                            WHERE p.idMaestro = m.id AND p.tipo = 'ENTRADA' AND p.hora > h.hora_entrada) as retardos
                    FROM maestros m
                    JOIN detalle_lista_maestros d ON m.id = d.id_maestro
                    WHERE d.id_lista = ?
                    ORDER BY m.nombre ASC
                """
                df = pd.read_sql_query(query, conn, params=(id_lista,))
                
                sheet_name = nombre_lista[:31]
                ws = wb.create_sheet(title=sheet_name)

                ws.merge_cells('A2:F2')
                ws['A2'] = f"LISTA PERSONALIZADA: {nombre_lista.upper()}"
                ws['A2'].font = Font(name='Calibri', size=13, bold=True)
                ws['A2'].alignment = Alignment(horizontal='center')

                ws.merge_cells('A3:F3')
                ws['A3'] = "Universidad Tecnológica de Nogales - Control y Seguimiento"
                ws['A3'].font = Font(name='Calibri', size=10, italic=True)
                ws['A3'].alignment = Alignment(horizontal='center')

                headers = ["ID", "NOMBRE DEL DOCENTE", "ÁREA ACADÉMICA", "SINDICALIZADO", "TOTAL ENTRADAS", "TOTAL RETARDOS"]
                header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
                header_font = Font(name='Calibri', size=9, bold=True, color="FFFFFF")
                thin_border = Border(left=Side(style='thin', color='D9D9D9'), right=Side(style='thin', color='D9D9D9'), 
                                     top=Side(style='thin', color='D9D9D9'), bottom=Side(style='thin', color='D9D9D9'))

                for col_idx, h in enumerate(headers, 1):
                    cell = ws.cell(row=5, column=col_idx, value=h)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')

                start_row = 6
                if df.empty:
                    ws.cell(row=start_row, column=1, value="Sin docentes asignados en esta lista.").font = Font(name='Calibri', size=10, italic=True)
                else:
                    for idx, row in df.iterrows():
                        r = start_row + idx
                        ws.cell(row=r, column=1, value=row['id']).alignment = Alignment(horizontal='center')
                        ws.cell(row=r, column=2, value=row['nombre']).alignment = Alignment(horizontal='left')
                        ws.cell(row=r, column=3, value=row['area']).alignment = Alignment(horizontal='center')
                        ws.cell(row=r, column=4, value=row['sindicalizado']).alignment = Alignment(horizontal='center')
                        ws.cell(row=r, column=5, value=row['total_entradas']).alignment = Alignment(horizontal='center')
                        ws.cell(row=r, column=6, value=row['retardos']).alignment = Alignment(horizontal='center')

                        for c_idx in range(1, 7):
                            cell = ws.cell(row=r, column=c_idx)
                            cell.font = Font(name='Calibri', size=9)
                            cell.border = thin_border

                for col in ws.columns:
                    max_len = max(len(str(cell.value or '')) for cell in col)
                    col_letter = col[0].column_letter
                    ws.column_dimensions[col_letter].width = max(max_len + 4, 16)

        conn.close()
        return True
    except Exception as e:
        print("Error exportando listas personalizadas:", e)
        return False