"""Generador del Excel del presupuesto de esta carpeta (l5 o x5).

Uso:  python generar_excel.py [salida.xlsx]

Lee partidas/<carpeta>.json y genera un libro con cuatro hojas, todo enlazado
con fórmulas (si cambias un precio o una cantidad en el Excel, se recalcula
todo):

  - Materiales: precio neto de cada suministro y tarifa de mano de obra
    (celdas amarillas, editables). La cantidad de cada material se calcula
    desde el Desglose (rendimiento x medición de cada partida que lo usa).
    El nombre enlaza con el proveedor; si el modelo se cambió respecto a la
    medición original lleva un asterisco y un comentario con el nombre antiguo.
  - Desglose Técnico: cada recurso toma su precio de la hoja Materiales.
    Coste directo = (material por metro x (1 + mermas) + resto de material) x (1 + volatilidad) + mano de obra.
  - Cliente: importes = coste directo x (1 + GG + BI), enlazados al Desglose.
  - Revisión de mediciones: medición original frente a la revisada y motivo.

Replica los cálculos del presupuesto online (js/script.js):
  coste unitario = (mat_lineal x (1 + mermas) + resto) x (1 + volatilidad) x (1 + IPC) + mo
  venta          = coste x (1 + GG + BI)
"""
import json
import math
import os
import struct
import sys

import xlsxwriter

CARPETA     = os.path.dirname(os.path.abspath(__file__))
BUDGET_ID   = os.path.basename(CARPETA)
JSON_PATH   = os.path.join(CARPETA, 'partidas', BUDGET_ID + '.json')
LOGO_PATH   = os.path.join(CARPETA, 'logo', 'logo.png')
# Sin argumento: genera el Excel de respaldo en partidas/ (cerrada al acceso directo)
OUTPUT_FILE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(CARPETA, 'partidas', 'Presupuesto.xlsx')

with open(JSON_PATH, 'r', encoding='utf-8') as f:
    proyecto = json.load(f)

config    = proyecto.get('config', {})
GG        = config.get('GG', 0.15)
BI        = config.get('BI', 0.08)
IVA       = config.get('IVA', 0.0)
MERMA     = config.get('mermas', 0) / 100.0
IPC       = (1 + config.get('volatilidad', 0) / 100.0) * (1 + config.get('ajuste2023', 0) / 100.0) - 1   # volatilidad e IPC, como la web
info      = proyecto.get('info', {})
capitulos = proyecto.get('capitulos', {})
CAPS      = sorted(capitulos.keys())
materiales = proyecto.get('dataMaterial', [])
partidas   = [p for p in proyecto.get('dataCoste', []) if p.get('tipo') != 'titulo' and not p.get('subtitulo')]
activas    = [p for p in partidas if not p.get('oculto') and not p.get('eliminado')]
apartadas  = [p for p in partidas if p.get('oculto') and not p.get('eliminado')]

wb = xlsxwriter.Workbook(OUTPUT_FILE)
wb.set_properties({'title': info.get('titulo', 'Presupuesto'), 'author': 'RACON Ingeniería y Servicios Tecnológicos', 'company': 'RACON Ingeniería y Servicios Tecnológicos'})

# ==========================================
# ESTILOS
# ==========================================
BG = '#F8F9F9'
def F(**k):
    return wb.add_format(k)

st_h1        = F(bold=True, font_size=14, font_color='#2C3E50', bg_color=BG)
st_sub       = F(font_size=9, font_color='#7F8C8D', bg_color=BG, text_wrap=True, valign='top')
st_nav       = F(bold=True, font_color='white', bg_color='#1abc9c', align='center', valign='vcenter')
st_cap_bar   = F(bold=True, bg_color='#EBEDEF', font_color='#17202A', valign='vcenter', top=1, bottom=1, border_color='#D6DBDF')
st_cap_tot   = F(bold=True, bg_color='#EBEDEF', font_color='#17202A', num_format='#,##0.00 €', align='right', valign='vcenter', top=1, bottom=1, border_color='#D6DBDF')
st_main      = F(bold=True, bg_color='white', valign='vcenter', top=1, border_color='#EAEDED', text_wrap=True)
st_main_roja = F(bold=True, bg_color='#FDECEA', valign='vcenter', top=1, border_color='#EAEDED', text_wrap=True, font_color='#B91C1C')
st_main_num  = F(bold=True, bg_color='white', align='center', valign='vcenter', top=1, border_color='#EAEDED', num_format='#,##0.00')
st_main_eur  = F(bold=True, bg_color='white', num_format='#,##0.00 €', align='right', valign='vcenter', top=1, border_color='#EAEDED')
st_sub_hdr   = F(bold=True, font_size=7, color='#ABB2B9', bg_color='#FDEDEC')
st_desc_hdr  = F(italic=True, font_size=7, color='#ABB2B9')
st_tag_mat   = F(color='#3498DB', border=1, border_color='#D6EAF8', align='center', font_size=7)
st_tag_mo    = F(color='#E67E22', border=1, border_color='#FAE5D3', align='center', font_size=7)
st_tag_maq   = F(color='#8E44AD', border=1, border_color='#E8DAEF', align='center', font_size=7)
st_tag_pct   = F(color='#16A085', border=1, border_color='#D1F2EB', align='center', font_size=7)
st_txt       = F(font_size=8, color='#566573', text_wrap=True, valign='vcenter')
st_num       = F(font_size=8, color='#1F618D', align='center', num_format='0.000')
st_eur       = F(font_size=8, color='#566573', num_format='#,##0.00 €', align='right')
st_eur_link  = F(font_size=8, color='#1F618D', num_format='#,##0.00 €', align='right', italic=True)
st_tot_lbl   = F(font_size=7, color='#AAA', align='right', top=1, border_color='#EEE')
st_motivo    = F(font_size=8, italic=True, color='#9A7D0A', bg_color='#FEF9E7', text_wrap=True, valign='top', border=1, border_color='#F9E79F')
st_nota      = F(bg_color='#FFF9F9', font_size=9, font_color='#616A6B', text_wrap=True, valign='top', border=1, border_color='#FADBD8')
st_nota_cli  = F(bg_color='#F4F6F7', font_size=9, font_color='#2C3E50', text_wrap=True, valign='top', border=1, border_color='#D5DBDB')

st_m_hdr     = F(bold=True, font_size=8, bg_color=BG, color='#777', align='right', valign='bottom', text_wrap=True)
st_m_hdr_l   = F(bold=True, font_size=8, bg_color=BG, color='#777', align='left', valign='bottom')
st_m_txt     = F(font_size=9, color='#333')
st_m_link    = F(font_size=9, color='#1F4E9A', underline=1, text_wrap=True, valign='vcenter')
st_m_r       = F(font_size=9, color='#333', align='right', num_format='#,##0.00')
st_m_rb      = F(font_size=9, bold=True, color='#333', align='right', num_format='#,##0.00')
st_m_eur     = F(font_size=9, color='#777', num_format='#,##0.00 €', align='right')
st_m_eur_b   = F(font_size=9, bold=True, color='#333', num_format='#,##0.00 €', align='right')
st_m_input   = F(font_size=9, color='#1A5276', bg_color='#FFFACD', num_format='#,##0.00 €', align='right', bold=True)
st_m_pct_in  = F(bold=True, align='center', valign='vcenter', num_format='0%', bg_color='#FFFACD', border=1, border_color='#BDC3C7', font_color='#2C3E50')
st_m_tot_l   = F(bg_color='#EBF5FB', color='#1A5276', bold=True, font_size=9, align='right', valign='vcenter', top=1, bottom=1, border_color='#AED6F1')
st_m_tot_v   = F(bg_color='#EBF5FB', color='#1A5276', bold=True, font_size=14, align='right', num_format='#,##0.00 €', valign='vcenter', top=1, bottom=1, border_color='#AED6F1')
st_m_small   = F(font_size=8, color='#7F8C8D', text_wrap=True, valign='vcenter')

ws_cli = wb.add_worksheet('Cliente')
ws_tec = wb.add_worksheet('Desglose Técnico')
ws_mat = wb.add_worksheet('Materiales')
ws_rev = wb.add_worksheet('Revisión de mediciones')

DT = "'Desglose Técnico'"
MT = "'Materiales'"


def alto(texto, chars, linea=12, minimo=15):
    return max(minimo, math.ceil(max(1, len(texto or '')) / chars) * linea + 4)


# ==========================================
# 1. MATERIALES: posiciones (se escriben al final, cuando ya se conocen las
#    celdas del Desglose que alimentan las cantidades)
# ==========================================
FILA_MERMA = 3   # H3 (índice 0 -> fila 4 de Excel)
FILA_IPC   = 4   # H4
mat_row = {}     # código -> índice de fila (0-based) de la línea del material
mo_row = {}
r = 7
for m in materiales:
    if m.get('tipo') == 'mo' or m.get('id') == 'TIT-MO':
        continue
    if m.get('tipo') == 'titulo':
        r += 1
        continue
    mat_row[m['id']] = r
    r += 1
fila_total_mat = r + 1
r = fila_total_mat + 3
for m in materiales:
    if m.get('tipo') == 'mo':
        mo_row[m['id']] = r
        r += 1

# usos de cada material: lista de (celda rend, celda cantidad de la partida)
usos = {k: [] for k in mat_row}


def celda_precio(codigo):
    if codigo in mat_row:
        return f"{MT}!$G${mat_row[codigo] + 1}"
    if codigo in mo_row:
        return f"{MT}!$G${mo_row[codigo] + 1}"
    return None


# ==========================================
# 2. DESGLOSE TÉCNICO
# ==========================================
ws_tec.hide_gridlines(2)
ws_tec.set_landscape()
ws_tec.fit_to_pages(1, 0)
for col, w in zip('ABCDEFGH', [3, 13, 52, 8, 11, 12, 15, 4]):
    ws_tec.set_column(f'{col}:{col}', w)

ws_tec.write(0, 1, f"DESGLOSE TÉCNICO — {info.get('titulo', '')}", st_h1)
ws_tec.write(1, 1, "Precios de recursos enlazados a la hoja Materiales (celdas amarillas). Rendimientos editables en azul.", st_sub)

row = 3
celdas = {}   # id partida -> {'total','unit','cant'}


def escribir_partida(item, sumar=True):
    global row
    ws_tec.write(row, 1, item['id'], st_main)
    titulo = item.get('titulo') or item.get('desc', '')
    if item.get('cambio_modelo'):
        titulo += ' *'
    obligatoria = item.get('nueva') and not item.get('oculto')
    if obligatoria:
        titulo += '  [AÑADIDA · OBLIGATORIA]'
    elif item.get('nueva'):
        titulo += '  [AÑADIDA · OPCIONAL]'
    ws_tec.write(row, 2, titulo, st_main_roja if obligatoria else st_main)
    ws_tec.set_row(row, alto(titulo, 55))
    ws_tec.write(row, 3, item.get('ud', ''), st_main)
    ws_tec.write_number(row, 4, item.get('cant', 0), st_main_num)
    main = row
    row += 1
    if item.get('old_id'):
        ws_tec.write(row, 2, f"Ref. constructora: {item['old_id']}", st_desc_hdr)
        row += 1
    if item.get('cant_original') is not None and item.get('cant_original') != item.get('cant'):
        ws_tec.write(row, 2, f"Medición original: {item['cant_original']} {item.get('ud', '')}  →  revisada: {item['cant']} {item.get('ud', '')}", st_desc_hdr)
        row += 1
    if item.get('motivo'):
        ws_tec.merge_range(row, 2, row, 6, f"Revisión: {item['motivo']}", st_motivo)
        ws_tec.set_row(row, alto(item['motivo'], 95, 11, 24))
        row += 1
    row += 1
    ws_tec.write(row, 2, "DESCOMPUESTO DEL PRECIO UNITARIO", st_desc_hdr)
    row += 1
    ws_tec.write_row(row, 1, ['Tipo', 'Recurso / Concepto', 'Ud', 'Rendim.', 'Precio', 'Importe'], st_sub_hdr)
    row += 1
    cel_mat, cel_mat_lin, cel_mo = [], [], []
    for sub in item.get('descompuesto', []):
        tipo = sub.get('tipo', 'mat')
        tag = {'mat': st_tag_mat, 'mo': st_tag_mo, 'maq': st_tag_maq}.get(tipo, st_tag_mat)
        ws_tec.write(row, 1, tipo.upper(), tag)
        ws_tec.write(row, 2, sub.get('desc', ''), st_txt)
        ws_tec.write(row, 3, sub.get('ud', ''), F(font_size=8, color='#566573', align='center'))
        ws_tec.write_number(row, 4, sub.get('rend', 0), st_num)
        ref = celda_precio(sub.get('codigo'))
        if ref:
            ws_tec.write_formula(row, 5, f"={ref}", st_eur_link, sub.get('precio', 0))
        else:
            ws_tec.write_number(row, 5, sub.get('precio', 0), st_eur)
        ws_tec.write_formula(row, 6, f"=E{row + 1}*F{row + 1}", st_eur)
        if tipo == 'mat':
            (cel_mat_lin if (sub.get('ud') or 'ud') != 'ud' else cel_mat).append(f"G{row + 1}")
        else:
            cel_mo.append(f"G{row + 1}")
        if sumar and sub.get('codigo') in usos and tipo in ('mat', 'maq'):
            usos[sub['codigo']].append((f"{DT}!$E${row + 1}", f"{DT}!$E${main + 1}"))
        ws_tec.set_row(row, alto(sub.get('desc', ''), 60, 11, 15))
        row += 1
    # Mermas solo en los materiales que se venden por longitud (como la hoja Materiales y la web);
    # volatilidad e IPC en todo el material.
    lin_sum = f"ROUND(SUM({','.join(cel_mat_lin)}),2)" if cel_mat_lin else "0"
    otr_sum = f"ROUND(SUM({','.join(cel_mat)}),2)" if cel_mat else "0"
    mo_sum = f"ROUND(SUM({','.join(cel_mo)}),2)" if cel_mo else "0"
    mat_ajustado = f"({lin_sum}*(1+{MT}!$H${FILA_MERMA + 1})+{otr_sum})*(1+{MT}!$H${FILA_IPC + 1})"
    if cel_mat or cel_mat_lin:
        ws_tec.write(row, 1, '%', st_tag_pct)
        ws_tec.write(row, 2, "Mermas (material por metro) y volatilidad de materiales (hoja Materiales, H4 y H5)", st_txt)
        ws_tec.write_formula(row, 6, f"={mat_ajustado}-({lin_sum}+{otr_sum})", st_eur)
        row += 1
    ws_tec.write(row, 5, "COSTE DIRECTO UNITARIO:", st_tot_lbl)
    ws_tec.write_formula(row, 6, f"={mat_ajustado}+{mo_sum}", st_eur)
    unit = f"G{row + 1}"
    ws_tec.write_formula(main, 5, f"={unit}", st_main_eur)
    ws_tec.write_formula(main, 6, f"=E{main + 1}*F{main + 1}", st_main_eur)
    celdas[item['id']] = {'total': f"G{main + 1}", 'unit': f"F{main + 1}", 'cant': f"E{main + 1}"}
    row += 2


for cap in CAPS:
    items = [p for p in activas if p.get('cap') == cap]
    if not items:
        continue
    ws_tec.write(row, 1, f"{cap}. {capitulos[cap]}", F(bold=True, font_size=11, color='#2C3E50'))
    row += 2
    for it in items:
        escribir_partida(it)

row += 1
ws_tec.write(row, 5, "TOTAL COSTE DE EJECUCIÓN MATERIAL", F(bold=True, color='#566573', align='right', font_size=10))
cem = f"G{row + 1}"
ws_tec.write_formula(row, 6, "=" + "+".join(v['total'] for v in celdas.values()) if celdas else "=0",
                     F(bold=True, font_size=14, num_format='#,##0.00 €'))

row += 3
ws_tec.write(row, 1, "Desglose económico del presupuesto", F(bold=True, font_size=10))
row += 2
st_t_c = F(font_size=8, color='#000080', bg_color=BG, bold=True, left=1, top=1, border_color='#EAEDED', align='center', valign='vcenter')
st_t_r = F(font_size=8, color='#000080', bg_color=BG, bold=True, left=1, top=1, right=1, border_color='#EAEDED')
st_pct = F(font_size=9, bold=True, color='#2C3E50', bg_color='#FFFACD', num_format='0%', align='center', valign='vcenter', border=1, border_color='#BDC3C7')
st_val = F(font_size=10, bold=True, color='#333', bg_color=BG, num_format='#,##0.00 €', align='right', left=1, bottom=1, right=1, border_color='#EAEDED')
st_bas = F(font_size=14, bold=True, color='#000080', bg_color=BG, num_format='#,##0.00 €', align='right', bottom=1, left=1, right=1, border_color='#EAEDED')
ws_tec.write(row, 1, "CEM", st_t_r)
ws_tec.write(row, 2, "GASTOS GENERALES", st_t_c)
ws_tec.write(row, 3, GG, st_pct)
ws_tec.write(row, 4, "BI", st_t_c)
ws_tec.write(row, 5, BI, st_pct)
ws_tec.write(row, 6, "Base imponible", st_t_r)
GGc = f"{DT}!$D${row + 1}"
BIc = f"{DT}!$F${row + 1}"


def fmar(it):
    """Factor de venta de una partida: 1 + GG + BI, con el ajuste de BI de su capítulo si lo tiene (como la web)."""
    m = it.get('bi_modifier', 0)
    return f"(1+{GGc}+{BIc}{m / 100:+g})" if m else f"(1+{GGc}+{BIc})"


# Ajuste de BI por capítulo (bi_modifier): se suma a la base imponible y al importe del BI
grupos_bi = {}
for it in activas:
    if it.get('bi_modifier') and it['id'] in celdas:
        grupos_bi.setdefault(it['bi_modifier'], []).append(celdas[it['id']]['total'])
corr_bi = ''.join(f"+({m / 100:g})*({'+'.join(refs)})" for m, refs in grupos_bi.items())
ws_tec.write_formula(row + 1, 1, f"={cem}", st_val)
ws_tec.merge_range(row + 1, 2, row + 1, 3, f"={cem}*D{row + 1}", st_val)
ws_tec.merge_range(row + 1, 4, row + 1, 5, f"={cem}*F{row + 1}{corr_bi}", st_val)
ws_tec.write_formula(row + 1, 6, f"={cem}*(1+D{row + 1}+F{row + 1}){corr_bi}", st_bas)
base_tec = f"{DT}!$G${row + 2}"
if grupos_bi:
    caps_bi = sorted({it['cap'] for it in activas if it.get('bi_modifier')})
    m0 = next(iter(grupos_bi))
    ws_tec.write(row + 2, 1, f"BI del {(BI * 100 + m0):g} % (margen total del {(GG + BI) * 100 + m0:g} %) en los capítulos {', '.join(caps_bi[:-1])} y {caps_bi[-1]}; el resto, con el BI de arriba.", F(font_size=8, italic=True, color='#566573'))
# Medios auxiliares (capítulo 10): solo en este desglose. En la ficha del cliente se reparten en el
# precio de las demás partidas con este porcentaje (el total no cambia).
CAP_SOLO_DESGLOSE = '10'
aux = [it for it in activas if it.get('cap') == CAP_SOLO_DESGLOSE and it['id'] in celdas]
num_aux = '+'.join(f"{celdas[it['id']]['total']}*{fmar(it)}" for it in aux) or '0'
ws_tec.merge_range(row + 3, 1, row + 3, 5, "Reparto de los medios auxiliares (capítulo 10) en los precios de la ficha del cliente", F(font_size=8, italic=True, color='#566573'))
ws_tec.write_formula(row + 3, 6, f"=({num_aux})/(G{row + 2}-({num_aux}))", F(font_size=9, bold=True, num_format='0.00%', align='right'))
REP = f"{DT}!$G${row + 4}"


def fcli(it):
    """Factor de venta en la ficha del cliente: el de la partida más el reparto de los medios auxiliares."""
    return f"{fmar(it)}*(1+{REP})"


row += 5

if apartadas:
    ws_tec.write(row, 1, "PARTIDAS OPCIONALES O SUPRIMIDAS (NO SUMAN EN EL TOTAL)", F(bold=True, font_size=11, color='#C0392B'))
    row += 2
    for it in apartadas:
        if it.get('etiqueta_oculto'):
            ws_tec.write(row, 2, it['etiqueta_oculto'], F(bold=True, font_size=8, color='#C0392B'))
            row += 1
        escribir_partida(it, sumar=False)

notas_tec = proyecto.get('notasDesglose', [])
if notas_tec:
    row += 1
    ws_tec.write(row, 1, "Notas: gastos que no se ven a simple vista", F(bold=True, font_size=11, font_color='#E74C3C', bg_color=BG))
    row += 1
    for n in notas_tec:
        t = n if isinstance(n, str) else f"{n['titulo']}. {n['texto']}"
        t = "• " + t.replace('<strong>', '').replace('</strong>', '')
        ws_tec.merge_range(row, 1, row, 6, t, st_nota)
        ws_tec.set_row(row, alto(t, 110, 12, 20))
        row += 1

# ==========================================
# 3. MATERIALES (ahora que se conocen las celdas del Desglose)
# ==========================================
ws_mat.hide_gridlines(2)
ws_mat.set_landscape()
ws_mat.fit_to_pages(1, 0)
for col, w in zip('ABCDEFGHIJKL', [2, 11, 58, 6, 11, 11, 12, 14, 11, 16, 12, 26]):
    ws_mat.set_column(f'{col}:{col}', w)
ws_mat.merge_range('B2:L2', f"PREVISIÓN DE MATERIALES — {info.get('titulo', '').upper()}", st_h1)
ws_mat.write('G4', "Mermas / desperdicio:", F(bold=True, color='#555', align='right', font_size=9))
ws_mat.write_number(FILA_MERMA, 7, MERMA, st_m_pct_in)
ws_mat.write('G5', "Volatilidad / IPC materiales:", F(bold=True, color='#555', align='right', font_size=9))
ws_mat.write_number(FILA_IPC, 7, IPC, st_m_pct_in)
ws_mat.write('B4', "Precio neto en amarillo: editable; todo el libro se recalcula.", F(font_size=8, italic=True, color='#7F8C8D'))
ws_mat.write('B5', "* Modelo cambiado respecto a la medición original (ver comentario en el nombre).", F(font_size=8, italic=True, color='#9A7D0A'))

for i, h in enumerate(['CÓDIGO', 'MATERIAL (enlace al proveedor)', 'UD', 'CANT. BASE', 'CANT. + MERMAS', 'PRECIO NETO', 'IMPORTE', 'PVP REF.', 'PROVEEDOR', 'PRECIO WEB 09/12', 'OFERTA 09/12 (enlace)']):
    ws_mat.write(6, i + 1, h, st_m_hdr_l if i < 2 else st_m_hdr)

r = 7
total_cells = []
for m in materiales:
    if m.get('tipo') == 'mo' or m.get('id') == 'TIT-MO':
        continue
    if m.get('tipo') == 'titulo':
        ws_mat.merge_range(r, 1, r, 11, m.get('desc', ''), F(bold=True, bg_color='#EBF5FB', font_color='#1A5276'))
        r += 1
        continue
    assert r == mat_row[m['id']], (m['id'], r, mat_row[m['id']])
    ws_mat.write(r, 1, m['id'], st_m_txt)
    nombre = m.get('desc', '') + (' *' if m.get('cambio') else '')
    if m.get('url'):
        ws_mat.write_url(r, 2, m['url'], st_m_link, string=nombre,
                         tip=(f"Antes: {m.get('nombre_original', '')}"[:250] if m.get('cambio')
                              else f"Ficha y precio en {m.get('proveedor') or 'proveedor'}"))
    else:
        ws_mat.write(r, 2, nombre, st_m_txt)
    if m.get('cambio'):
        ws_mat.write_comment(r, 2, f"Modelo cambiado.\nEn la medición original: {m.get('nombre_original', '—')}"
                             + (f"\nMotivo: {m['motivo_cambio']}" if m.get('motivo_cambio') else ''),
                             {'x_scale': 2.2, 'y_scale': 1.6})
    ud = m.get('ud', '') or ''
    ws_mat.write(r, 3, ud, F(font_size=9, color='#333', align='center'))
    refs = usos.get(m['id'], [])
    if refs:
        ws_mat.write_formula(r, 4, "=" + "+".join(f"{a}*{b}" for a, b in refs), st_m_r, m.get('cant', 0))
    else:
        ws_mat.write_number(r, 4, 0, st_m_r)
    es_material = m.get('tipo') != 'maq'   # medios y servicios: sin mermas ni volatilidad, como en el desglose
    if ud != 'ud' and es_material:
        ws_mat.write_formula(r, 5, f"=E{r + 1}*(1+$H${FILA_MERMA + 1})", st_m_rb)
    else:
        ws_mat.write_formula(r, 5, f"=E{r + 1}", st_m_rb)
    ws_mat.write_number(r, 6, m.get('precio', 0), st_m_input)
    ws_mat.write_formula(r, 7, f"=F{r + 1}*G{r + 1}*(1+$H${FILA_IPC + 1})" if es_material else f"=F{r + 1}*G{r + 1}", st_m_eur_b)
    if m.get('pvp'):
        ws_mat.write_number(r, 8, m['pvp'], st_m_eur)
    ws_mat.write(r, 9, (m.get('proveedor') or '') + (' · precio estimado' if m.get('estimado') else '') + (f" · {m['sin_ficha']}" if m.get('sin_ficha') else ''), st_m_small)
    if m.get('web'):
        ws_mat.write_number(r, 10, m['web']['precio'], st_m_eur)
        if m['web'].get('nota'):
            ws_mat.write_comment(r, 10, f"Precio en el enlace el {m['web']['fecha']}: {m['web']['nota']}", {'x_scale': 2})
    if m.get('oferta'):
        o = m['oferta']
        ws_mat.write_url(r, 11, o['url'], st_m_link, string=f"{o['proveedor']} · {o['precio']:,.2f} €".replace(',', 'X').replace('.', ',').replace('X', '.'),
                         tip=f"Oferta comprobada el {o['fecha']}, sin IVA")
    total_cells.append(f"H{r + 1}")
    ws_mat.set_row(r, alto(nombre, 62, 12, 16))
    r += 1

ws_mat.set_row(fila_total_mat, 28)
ws_mat.merge_range(fila_total_mat, 1, fila_total_mat, 6, "TOTAL MATERIALES Y MEDIOS (precio neto)", st_m_tot_l)
ws_mat.write_formula(fila_total_mat, 7, "=" + ("+".join(total_cells) if total_cells else "0"), st_m_tot_v)

r = fila_total_mat + 2
ws_mat.write(r, 1, "MANO DE OBRA — TARIFA (coste/hora, editable)", F(bold=True, font_size=10, color='#B9770E'))
for m in materiales:
    if m.get('tipo') != 'mo':
        continue
    rr = mo_row[m['id']]
    ws_mat.write(rr, 1, m['id'], st_m_txt)
    ws_mat.write(rr, 2, m.get('desc', ''), st_m_txt)
    ws_mat.write(rr, 3, m.get('ud', 'h'), F(font_size=9, align='center'))
    ws_mat.write_number(rr, 6, m.get('precio', 0), st_m_input)
    r = rr

notas_mat = proyecto.get('notasMateriales', [])
if notas_mat:
    r += 3
    ws_mat.write(r, 1, "Notas: gastos que no se ven en los materiales", F(bold=True, font_size=11, font_color='#E74C3C'))
    r += 1
    for n in notas_mat:
        t = n if isinstance(n, str) else f"{n['titulo']}. {n['texto']}"
        t = "• " + t.replace('<strong>', '').replace('</strong>', '')
        ws_mat.merge_range(r, 1, r, 11, t, st_nota)
        ws_mat.set_row(r, alto(t, 130, 12, 20))
        r += 1

# ==========================================
# 4. CLIENTE (ficha técnica)
# ==========================================
ws_cli.hide_gridlines(2)
ws_cli.set_portrait()
ws_cli.fit_to_pages(1, 0)
for col, w in zip('ABCDE', [3, 30, 30, 22, 2]):
    ws_cli.set_column(f'{col}:{col}', w)
if os.path.exists(LOGO_PATH):
    # Logo de la empresa: 220 px de ancho, centrado sobre las columnas B:D (unos 590 px),
    # sea cual sea su tamaño original (ancho leído de la cabecera del PNG).
    with open(LOGO_PATH, 'rb') as fl:
        ancho_png = struct.unpack('>I', fl.read(24)[16:20])[0]
    escala = 220 / ancho_png
    ws_cli.insert_image('B2', LOGO_PATH, {'x_offset': 185, 'y_offset': 2, 'x_scale': escala, 'y_scale': escala, 'object_position': 3})

rc = 7
ws_cli.merge_range(rc, 1, rc, 3, info.get('titulo', ''), st_h1); ws_cli.set_row(rc, 34); rc += 1
ws_cli.merge_range(rc, 1, rc, 3, info.get('descripcion', ''), st_sub); ws_cli.set_row(rc, alto(info.get('descripcion', ''), 85, 12, 16)); rc += 1
ws_cli.merge_range(rc, 1, rc, 3, f"Ubicación: {info.get('ubicacion', '')}  |  Ref.: {info.get('referencia', '')}", st_sub); rc += 2

cli = info.get('cliente', {})
if cli:
    lbl = F(font_size=7, bold=True, color='#ABB2B9', bg_color=BG)
    val = F(font_size=9, bold=True, color='#2C3E50', bg_color=BG, text_wrap=True, valign='top')
    ws_cli.write(rc, 1, "CLIENTE", lbl); ws_cli.write(rc, 2, "DESTINATARIO DE LA OFERTA", lbl); ws_cli.write(rc, 3, "REFERENCIA", lbl); rc += 1
    ws_cli.write(rc, 1, cli.get('nombre', '—'), val)
    ws_cli.write(rc, 2, info.get('destinatario', '—'), val)
    ws_cli.write(rc, 3, info.get('referencia', '—'), val)
    ws_cli.set_row(rc, 30); rc += 2

ws_cli.merge_range(rc, 1, rc, 3, "  FICHA TÉCNICA DEL PRESUPUESTO  ", st_nav); rc += 2

for cap in CAPS:
    items = [p for p in activas if p.get('cap') == cap and p['id'] in celdas]
    if not items or cap == CAP_SOLO_DESGLOSE:
        continue
    ws_cli.merge_range(rc, 1, rc, 2, f"{cap}. {capitulos[cap]}", st_cap_bar)
    refs = ",".join(f"{DT}!{celdas[p['id']]['total']}" for p in items)
    por_factor = {}
    for p in items:
        por_factor.setdefault(fcli(p), []).append(f"{DT}!{celdas[p['id']]['total']}")
    ws_cli.write_formula(rc, 3, "=" + "+".join(f"SUM({','.join(r)})*{fac}" for fac, r in por_factor.items()), st_cap_tot)
    rc += 2
    for it in items:
        c = celdas[it['id']]
        roja = it.get('nueva') and not it.get('oculto')
        t = f"{it['id']} — {it.get('titulo') or it.get('desc', '')}" + (' *' if it.get('cambio_modelo') else '') + ('  [añadida · obligatoria]' if roja else '')
        ws_cli.merge_range(rc, 1, rc, 2, t, F(bold=True, font_size=10, bg_color='white', top=1, left=1, border_color='#E5E8E8', font_color='#B91C1C' if roja else '#2C3E50', text_wrap=True, valign='top'))
        ws_cli.write_formula(rc, 3, f"={DT}!{c['total']}*{fcli(it)}", F(bold=True, font_size=10, bg_color='white', top=1, right=1, border_color='#E5E8E8', num_format='#,##0.00 €', align='right', font_color='#2C3E50'))
        ws_cli.set_row(rc, alto(t, 55, 13, 16)); rc += 1
        fmt_mid = F(bg_color='white', left=1, border_color='#E5E8E8', font_size=9, font_color='#7F8C8D', italic=True)
        ws_cli.merge_range(rc, 1, rc, 2, "", fmt_mid)
        # FIXED usa los separadores del idioma de Excel (TEXT con «#,##0.00» sale mal en un Excel en español)
        cant_ref = f"{DT}!{c['cant']}"
        ws_cli.write_formula(rc, 1, f"=FIXED({cant_ref},IF({cant_ref}=INT({cant_ref}),0,2))&\" {it.get('ud', '')} x \"&FIXED({DT}!{c['unit']}*{fcli(it)},2)&\" €\"", fmt_mid)
        ws_cli.write(rc, 3, "", F(bg_color='white', right=1, border_color='#E5E8E8')); rc += 1
        texto = it.get('longDesc') or it.get('desc', '')
        if it.get('cant_original') is not None and it.get('cant_original') != it.get('cant'):
            texto += f"\nMedición revisada: {it['cant_original']} → {it['cant']} {it.get('ud', '')}."
        if it.get('nota_cliente'):
            texto += f"\nNota: {it['nota_cliente']}"
        ws_cli.merge_range(rc, 1, rc, 3, texto, F(bg_color='white', left=1, bottom=1, right=1, border_color='#E5E8E8', font_size=8, font_color='#566573', text_wrap=True, valign='top'))
        ws_cli.set_row(rc, alto(texto, 95, 10, 28)); rc += 2

rc += 1
ws_cli.write(rc, 1, "Resumen económico", F(bold=True, font_size=12, bg_color=BG)); rc += 1
st_s_t = F(font_size=9, color='#AAA', bg_color='white', valign='top', left=1, top=1, right=1, border_color='#EEE')
st_s_v = F(bold=True, font_size=14, color='#333', bg_color='white', valign='bottom', left=1, bottom=1, right=1, num_format='#,##0.00 €', border_color='#EEE')
ws_cli.write(rc, 1, "BASE IMPONIBLE", st_s_t)
IVA_ISP = config.get('iva_isp', 0)
if IVA_ISP:
    ws_cli.write(rc, 2, f"IVA {int(round(IVA_ISP * 100))} % · inversión del sujeto pasivo", st_s_t)
    ws_cli.write(rc, 3, "TOTAL A FACTURAR", st_s_t)
else:
    ws_cli.write(rc, 2, "SIN IVA" if IVA == 0 else f"IVA ({int(round(IVA * 100))}%)", st_s_t)
    ws_cli.write(rc, 3, "TOTAL PRESUPUESTO", st_s_t)
ws_cli.write_formula(rc + 1, 1, f"={base_tec}", st_s_v)
ws_cli.write_formula(rc + 1, 2, f"=B{rc + 2}*{IVA}", st_s_v)
ws_cli.write_formula(rc + 1, 3, f"=B{rc + 2}+C{rc + 2}", st_s_v)
rc += 2
if IVA_ISP:
    st_isp = F(font_size=8, color='#566573', text_wrap=True, valign='top')
    ws_cli.write(rc, 1, f"IVA que declara la constructora ({int(round(IVA_ISP * 100))} %):", F(font_size=8, bold=True, color='#566573'))
    ws_cli.write_formula(rc, 2, f"=B{rc}*{IVA_ISP}", F(font_size=8, color='#566573', num_format='#,##0.00 €'))
    rc += 1
    txt = ("Subcontrata de ejecución de obra para el contratista principal en la construcción de un edificio: "
           "inversión del sujeto pasivo (art. 84.Uno.2.º f de la Ley del IVA). La factura va sin IVA, con la mención "
           f"«inversión del sujeto pasivo», y la constructora declara el IVA al {int(round(IVA_ISP * 100))} % "
           "(el 10 % no se aplica a las subcontratas).")
    ws_cli.merge_range(rc, 1, rc, 3, txt, st_isp)
    ws_cli.set_row(rc, 36)
    rc += 1
rc += 2

notas_cli = proyecto.get('notasCliente', [])
if notas_cli:
    ws_cli.write(rc, 1, "Notas importantes", F(bold=True, font_size=11, font_color='#1A5276')); rc += 1
    for n in notas_cli:
        t = n if isinstance(n, str) else f"{n['titulo']}. {n['texto']}"
        t = "• " + t.replace('<strong>', '').replace('</strong>', '')
        ws_cli.merge_range(rc, 1, rc, 3, t, st_nota_cli)
        ws_cli.set_row(rc, alto(t, 95, 12, 20)); rc += 1

# ==========================================
# 5. REVISIÓN DE MEDICIONES
# ==========================================
ws_rev.hide_gridlines(2)
ws_rev.set_landscape()
ws_rev.fit_to_pages(1, 0)
for col, w in zip('ABCDEFGH', [2, 12, 22, 44, 7, 11, 11, 70]):
    ws_rev.set_column(f'{col}:{col}', w)
ws_rev.write(1, 1, "REVISIÓN DE LA HOJA DE MEDICIONES DE LA CONSTRUCTORA", st_h1)
ws_rev.write(2, 1, "Para trasladar a la columna «Comentarios» de la solicitud de oferta (allí solo se pueden rellenar precio y comentarios).", st_sub)
hdr = F(bold=True, font_size=8, bg_color='#EBEDEF', border=1, border_color='#D6DBDF', text_wrap=True, valign='vcenter')
for i, h in enumerate(['Partida', 'Ref. constructora', 'Descripción', 'Ud', 'Medición original', 'Medición revisada', 'Motivo / comentario']):
    ws_rev.write(4, i + 1, h, hdr)
cel = F(font_size=8, text_wrap=True, valign='top', border=1, border_color='#EAEDED')
num = F(font_size=8, valign='top', border=1, border_color='#EAEDED', num_format='#,##0.##')
rr = 5
for it in partidas:
    cambia = (it.get('cant_original') is not None and it.get('cant_original') != it.get('cant'))
    if not (it.get('motivo') or cambia or it.get('nueva') or it.get('oculto')) or it.get('cap') == CAP_SOLO_DESGLOSE:
        continue
    ws_rev.write(rr, 1, it['id'], cel)
    ws_rev.write(rr, 2, it.get('old_id', '— (nueva)'), cel)
    ws_rev.write(rr, 3, (it.get('titulo') or it.get('desc', '')) + (' *' if it.get('cambio_modelo') else ''), cel)
    ws_rev.write(rr, 4, it.get('ud', ''), cel)
    if it.get('cant_original') is not None:
        ws_rev.write_number(rr, 5, it['cant_original'], num)
    else:
        ws_rev.write(rr, 5, '—', cel)
    if it.get('oculto'):
        ws_rev.write(rr, 6, it.get('etiqueta_oculto', 'no suma'), cel)
    elif it['id'] in celdas:
        ws_rev.write_formula(rr, 6, f"={DT}!{celdas[it['id']]['cant']}", num, it.get('cant', 0))
    else:
        ws_rev.write_number(rr, 6, it.get('cant', 0), num)
    motivo = it.get('motivo') or ('Partida añadida: no figura en la solicitud.' if it.get('nueva') else '')
    ws_rev.write(rr, 7, motivo, cel)
    ws_rev.set_row(rr, alto(motivo, 85, 11, 15))
    rr += 1

ws_cli.activate()
wb.close()
print(f"Archivo generado con éxito: {OUTPUT_FILE}")
