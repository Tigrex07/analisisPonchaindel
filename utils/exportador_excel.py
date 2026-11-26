# utils/exportador_excel.py
import pandas as pd
from database.conexion import obtener_conexion
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

MESES_ES = {
    "01": "ENERO",
    "02": "FEBRERO",
    "03": "MARZO",
    "04": "ABRIL",
    "05": "MAYO",
    "06": "JUNIO",
    "07": "JULIO",
    "08": "AGOSTO",
    "09": "SEPTIEMBRE",
    "10": "OCTUBRE",
    "11": "NOVIEMBRE",
    "12": "DICIEMBRE",
}

def _calcular_tiempo_retardo(retardos_total):
    retardos_total = int(retardos_total or 0)
    minutos_totales = retardos_total * 15
    dias = retardos_total // 8
    horas = (minutos_totales % 480) // 60
    minutos = minutos_totales % 60
    return dias, horas, minutos

def exportar_sindicalizados(filepath):
    """Exporta el concentrado de asistencia del personal sindicalizado generando una hoja por año
    y mostrando dinámicamente todos los meses disponibles en la base de datos."""
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM maestros WHERE sindicalizado = 1 AND activo = 1 ORDER BY id ASC")
        docentes_ids = [row[0] for row in cursor.fetchall()]

        query_retardos = """
            SELECT p.idMaestro as id,
                   strftime('%Y', p.fecha) as anio,
                   strftime('%m', p.fecha) as mes_num,
                   COUNT(*) as retardos
            FROM ponchadas p
            JOIN maestros m ON p.idMaestro = m.id
            JOIN horarios h ON p.idMaestro = h.idMaestro
                AND h.dia_semana = (
                    CASE strftime('%w', p.fecha)
                        WHEN '0' THEN 'Domingo' WHEN '1' THEN 'Lunes' WHEN '2' THEN 'Martes'
                        WHEN '3' THEN 'Miércoles' WHEN '4' THEN 'Jueves' WHEN '5' THEN 'Viernes' WHEN '6' THEN 'Sábado'
                    END
                )
            WHERE m.sindicalizado = 1 AND m.activo = 1
              AND p.tipo = 'ENTRADA' AND p.hora > h.hora_entrada
              AND p.fecha IS NOT NULL AND p.fecha != ''
            GROUP BY p.idMaestro, anio, mes_num
            ORDER BY anio ASC, mes_num ASC, p.idMaestro ASC
        """
        df_ret = pd.read_sql_query(query_retardos, conn)

        cursor.execute("""
            SELECT DISTINCT strftime('%Y', fecha) as anio, strftime('%m', fecha) as mes_num
            FROM ponchadas
            WHERE fecha IS NOT NULL AND fecha != ''
            ORDER BY anio ASC, mes_num ASC
        """)
        periodos = cursor.fetchall()
        conn.close()

        periodos_por_anio = {}
        for anio, mes_num in periodos:
            if anio and mes_num:
                periodos_por_anio.setdefault(str(anio), [])
                if str(mes_num) not in periodos_por_anio[str(anio)]:
                    periodos_por_anio[str(anio)].append(str(mes_num))

        if not periodos_por_anio:
            periodos_por_anio = {"2026": ["01"]}

        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            wb = writer.book
            if 'Sheet' in wb.sheetnames:
                wb.remove(wb['Sheet'])

            header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
            sub_header_fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
            header_font = Font(name='Calibri', size=10, bold=True, color="FFFFFF")
            thin_border = Border(
                left=Side(style='thin', color='D9D9D9'),
                right=Side(style='thin', color='D9D9D9'),
                top=Side(style='thin', color='D9D9D9'),
                bottom=Side(style='thin', color='D9D9D9')
            )

            mapa_retardos = {}
            if not df_ret.empty:
                for _, r_row in df_ret.iterrows():
                    key = (int(r_row['id']), str(r_row['anio']), str(r_row['mes_num']))
                    mapa_retardos[key] = int(r_row['retardos'])

            for anio, meses_del_anio in sorted(periodos_por_anio.items()):
                sheet_title = str(anio)[:31]
                ws = wb.create_sheet(title=sheet_title)

                total_cols = 2 + (len(meses_del_anio) * 3)

                ws.merge_cells(start_row=2, start_column=2, end_row=2, end_column=max(total_cols, 5))
                ws.cell(row=2, column=2, value=f"Concentrado de Asistencia del Personal Sindicalizado - Año {anio}").font = Font(name='Calibri', size=14, bold=True)
                ws.cell(row=2, column=2).alignment = Alignment(horizontal='center')

                ws.merge_cells(start_row=3, start_column=2, end_row=3, end_column=max(total_cols, 5))
                ws.cell(row=3, column=2, value=f"Meses registrados en BD ({anio}) | Universidad Tecnológica de Nogales").font = Font(name='Calibri', size=11, italic=True)
                ws.cell(row=3, column=2).alignment = Alignment(horizontal='center')

                ws.cell(row=5, column=1, value="No.")
                ws.cell(row=5, column=2, value="ID EMPLEADO")

                curr_col = 3
                for mes_num in meses_del_anio:
                    nombre_mes = MESES_ES.get(mes_num, f"MES {mes_num}")
                    ws.merge_cells(start_row=5, start_column=curr_col, end_row=5, end_column=curr_col + 2)
                    ws.cell(row=5, column=curr_col, value=nombre_mes)

                    ws.cell(row=6, column=curr_col, value="DIAS")
                    ws.cell(row=6, column=curr_col + 1, value="HORAS")
                    ws.cell(row=6, column=curr_col + 2, value="MINUTOS")
                    curr_col += 3

                for c in range(1, total_cols + 1):
                    c5 = ws.cell(row=5, column=c)
                    c5.fill = header_fill
                    c5.font = header_font
                    c5.alignment = Alignment(horizontal='center', vertical='center')
                    c5.border = thin_border

                    c6 = ws.cell(row=6, column=c)
                    c6.fill = sub_header_fill if c > 2 else header_fill
                    c6.font = header_font
                    c6.alignment = Alignment(horizontal='center', vertical='center')
                    c6.border = thin_border

                start_row = 7
                for idx, id_emp in enumerate(docentes_ids):
                    r_num = start_row + idx
                    ws.cell(row=r_num, column=1, value=idx + 1).alignment = Alignment(horizontal='center')
                    ws.cell(row=r_num, column=2, value=f"Docente ID #{id_emp}").alignment = Alignment(horizontal='center')

                    col_ptr = 3
                    for mes_num in meses_del_anio:
                        ret_mes = mapa_retardos.get((int(id_emp), str(anio), str(mes_num)), 0)
                        dias, horas, minutos = _calcular_tiempo_retardo(ret_mes)

                        ws.cell(row=r_num, column=col_ptr, value=dias).alignment = Alignment(horizontal='center')
                        ws.cell(row=r_num, column=col_ptr + 1, value=horas).alignment = Alignment(horizontal='center')
                        ws.cell(row=r_num, column=col_ptr + 2, value=minutos).alignment = Alignment(horizontal='center')
                        col_ptr += 3

                    for c in range(1, total_cols + 1):
                        cell = ws.cell(row=r_num, column=c)
                        cell.font = Font(name='Calibri', size=10)
                        cell.border = thin_border

                for col in ws.columns:
                    max_len = max(len(str(cell.value or '')) for cell in col)
                    col_letter = col[0].column_letter
                    ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

        return True
    except Exception as e:
        print("Error exportando sindicalizados:", e)
        return False

def exportar_por_areas(filepath):
    """Exporta un archivo Excel multi-hoja por área usando ID/identificador anónimo."""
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
                    SELECT m.id,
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
                    ORDER BY m.id ASC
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

                headers = ["ID EMPLEADO", "TOTAL HRS. SEMANALES", "TOTAL HRS. MENSUALES", "TOTAL HRS. CUATRIMESTRE", "1RA. ENERO", "2DA. ENERO"]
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
                    id_emp = row['id']
                    ws.cell(row=r, column=1, value=f"Docente ID #{id_emp}").alignment = Alignment(horizontal='center')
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
    """Exporta un archivo Excel multi-hoja de listas personalizadas usando ID/identificador anónimo."""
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
                    SELECT m.id, m.area,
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
                    ORDER BY m.id ASC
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

                headers = ["ID", "IDENTIFICADOR", "ÁREA ACADÉMICA", "SINDICALIZADO", "TOTAL ENTRADAS", "TOTAL RETARDOS"]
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
                    ws.cell(row=start_row, column=1, value="Sin empleados asignados en esta lista.").font = Font(name='Calibri', size=10, italic=True)
                else:
                    for idx, row in df.iterrows():
                        r = start_row + idx
                        id_emp = row['id']
                        ws.cell(row=r, column=1, value=id_emp).alignment = Alignment(horizontal='center')
                        ws.cell(row=r, column=2, value=f"Docente ID #{id_emp}").alignment = Alignment(horizontal='center')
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