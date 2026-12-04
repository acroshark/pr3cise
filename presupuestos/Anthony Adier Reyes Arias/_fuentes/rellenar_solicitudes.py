"""Rellena las solicitudes de oferta de la constructora con nuestros precios.

Uso:  python _fuentes/rellenar_solicitudes.py

Toma los Excel originales de Constructora San José (L5 y X5), escribe en las
casillas que la constructora deja rellenar (precio unitario, comentarios,
referencia y fecha de la oferta) y guarda una copia marcada como PROVISIONAL.
No toca cantidades ni fórmulas: la hoja sigue protegida como la enviaron.

Precio unitario = coste directo de nuestra partida x (1 + GG + BI), más el
reparto del transporte y las furgonetas de obra (capítulo 10 de nuestro
presupuesto, que en la hoja de la constructora no tiene fila): un mismo
porcentaje sobre todas las partidas, escrito en el comentario de cada fila
(precio sin reparto + porcentaje = precio ofertado) y explicado en la primera.
Comentarios = medición revisada, cambio de modelo, partida suprimida o
partidas que faltan en su hoja (se anotan en la fila más cercana).

Además escribe «Comparación con el presupuesto (provisional).xlsx»: total de
la hoja con sus cantidades y nuestros precios frente al total de nuestro
presupuesto, y de dónde sale la diferencia.
"""
import datetime
import json
import os
import re

import openpyxl
import xlsxwriter

FUENTES = os.path.dirname(os.path.abspath(__file__))
CLIENTE = os.path.dirname(FUENTES)
ORIGINALES = {
    'l5': 'L5 ESPECIALES 27.11.2026 - Solicitud de oferta.xlsx',
    'x5': 'X5 INSTALACIONES ESPECIALES - Solicitud de oferta.xlsx',
}
HOY = datetime.date(2026, 12, 4)
PREFIJO = 'PROVISIONAL · '


def corto(texto, maximo=420):
    """Recorta un motivo largo por la última frase completa que quepa."""
    texto = re.sub(r'<[^>]+>', '', texto or '').strip()
    if len(texto) <= maximo:
        return texto
    trozo = texto[:maximo]
    corte = trozo.rfind('. ')
    return (trozo[:corte + 1] if corte > 120 else trozo.rstrip() + '…')


def euros(x):
    return f"{x:,.2f} €".replace(',', 'X').replace('.', ',').replace('X', '.')


def num(x):
    return (f"{x:,.2f}".rstrip('0').rstrip(',') if x != int(x) else f"{int(x):,}").replace(',', '.') if isinstance(x, (int, float)) else str(x)


def rellenar(bid):
    d = json.load(open(os.path.join(CLIENTE, bid, 'partidas', bid + '.json'), encoding='utf-8'))
    cfg = d['config']
    f = 1 + cfg['GG'] + cfg['BI']
    fm = 1 + cfg.get('mermas', 0) / 100          # mermas: solo material que se vende por longitud
    fv = (1 + cfg.get('volatilidad', 0) / 100) * (1 + cfg.get('ajuste2023', 0) / 100)
    partidas = d['dataCoste']
    for it in partidas:
        lin = it.get('mat_lineal', 0)
        coste = (lin * fm + (it['mat'] - lin)) * fv + it['mo']   # igual que la web (costeMaterialPartida)
        it['_pv'] = round(coste * f, 2)
        it['_orden'] = it['old_id'].split(' · ')[0] if it.get('old_id') else None

    # Reparto del capítulo 10 (transporte, furgonetas y portes) en todas las partidas
    cap10_items = [it for it in partidas if it['cap'] == '10']
    cap10 = sum(it['_pv'] * it['cant'] for it in cap10_items)
    base_reparto = sum(it['_pv'] * it['cant'] for it in partidas if not it.get('oculto') and it['cap'] != '10')
    reparto = cap10 / base_reparto if base_reparto else 0.0
    pct = f"{reparto * 100:.2f}".replace('.', ',') + ' %'
    for it in partidas:
        it['_pvr'] = round(it['_pv'] * (1 + reparto), 2)
    detalle10 = '; '.join(f"{it['titulo'][0].lower() + it['titulo'][1:]}, {num(it['cant'])} {'meses' if it['ud'] == 'mes' else it['ud']} = {euros(it['_pv'] * it['cant'])}" for it in cap10_items)

    # Partidas sin fila en la hoja: se anotan en la fila de la partida anterior con código
    anotaciones = {}
    ultima = None
    extra_total = 0.0
    sin_fila = []
    for it in partidas:
        if it['_orden']:
            ultima = it['_orden']
            continue
        if it['cap'] == '10':
            continue
        if it.get('oculto'):
            texto = f"Opcional no incluido: {it['titulo'].replace('OPCIONAL — ', '')}, {num(it['cant'])} {it['ud']} a {euros(it['_pvr'])}/{it['ud']} (con el {pct} de transporte)."
        else:
            importe = it['_pvr'] * it['cant']
            extra_total += importe
            sin_fila.append((it, importe))
            texto = (f"Falta en la medición: {it['titulo']}, {num(it['cant'])} {it['ud']} a {euros(it['_pvr'])}/{it['ud']} "
                     f"({euros(it['_pv'])} + {pct} de transporte) = {euros(importe)}.")
        anotaciones.setdefault(ultima, []).append(texto)

    wb = openpyxl.load_workbook(os.path.join(CLIENTE, ORIGINALES[bid]))
    ws = wb.active
    por_orden = {it['_orden']: it for it in partidas if it['_orden']}
    filas = {}
    for row in ws.iter_rows(min_row=13):
        a = row[0].value
        if isinstance(a, str) and a.strip() in por_orden and row[4].value is not None:
            filas[a.strip()] = row[0].row

    total_hoja = 0.0
    primera = None
    for orden, r in sorted(filas.items(), key=lambda x: x[1]):
        it = por_orden[orden]
        cant_hoja = float(ws.cell(r, 5).value)
        if primera is None:
            primera = r
        notas = []
        if it.get('oculto'):
            precio = 0.0
            notas.append(f"No se oferta ({it.get('etiqueta_oculto', '').split('·')[-1].strip()}): {corto(it.get('motivo'), 300)}")
        else:
            precio = it['_pvr']
            notas.append(f"Precio: {euros(it['_pv'])} + {pct} de transporte y furgonetas de obra = {euros(it['_pvr'])}.")
            if it.get('cambio_modelo'):
                notas.append(f"Se oferta: {it['titulo']}.")
            if it.get('cant_original') is not None and it['cant_original'] != it['cant']:
                notas.append(f"Medición revisada: {num(it['cant_original'])} → {num(it['cant'])} {it['ud']}.")
            if it.get('motivo'):
                notas.append(corto(it['motivo']))
        notas += anotaciones.get(orden, [])
        ws.cell(r, 6).value = precio
        total_hoja += precio * cant_hoja
        if notas:
            ws.cell(r, 8).value = PREFIJO + ' '.join(notas)

    # Nota general en la primera partida
    general = (f"{PREFIJO}Borrador de Pr3cise sin revisar. Precios unitarios sin IVA (inversión del sujeto pasivo, art. 84.Uno.2.º f LIVA). "
               f"REPARTO DEL TRANSPORTE: el transporte y las furgonetas de obra no tienen partida en esta hoja; su coste ({euros(cap10)}: {detalle10}) "
               f"se reparte en todas las partidas con un {pct} sobre el precio de cada una ({euros(cap10)} / {euros(base_reparto)} de obra). "
               "Cada comentario indica el precio sin reparto y el ofertado. Justificación de cada cambio en documento aparte.")
    actual = ws.cell(primera, 8).value
    ws.cell(primera, 8).value = general + ((' ' + actual[len(PREFIJO):]) if actual else '')
    ws['D9'].value = f"PR3-281590-{bid.upper()}-2026 (PROVISIONAL)"
    ws['D10'].value = HOY
    ws['D10'].number_format = 'dd/mm/yyyy'
    if wb.calculation is not None:
        wb.calculation.fullCalcOnLoad = True
    salida = os.path.join(CLIENTE, f"{bid.upper()} - Solicitud de oferta RELLENA (provisional).xlsx")
    wb.save(salida)

    # Comparación con nuestro presupuesto
    activas = [it for it in partidas if not it.get('oculto') and it['cap'] != '10']
    total_pres = sum(it['_pv'] * it['cant'] for it in partidas if not it.get('oculto'))
    dif_cant = []
    for orden, r in filas.items():
        it = por_orden[orden]
        if it.get('oculto'):
            continue
        cant_hoja = float(ws.cell(r, 5).value)
        delta = (it['cant'] - cant_hoja) * it['_pvr']
        if abs(delta) > 0.005:
            dif_cant.append((orden, it['titulo'], cant_hoja, it['cant'], it['_pvr'], delta))
    no_en_hoja = [it for it in activas if it['_orden'] and it['_orden'] not in filas]
    return {
        'bid': bid, 'salida': salida, 'total_hoja': total_hoja, 'total_pres': total_pres,
        'dif_cant': sorted(dif_cant, key=lambda x: -abs(x[5])), 'sin_fila': sin_fila, 'extra_total': extra_total,
        'cap10': cap10, 'filas': len(filas), 'no_en_hoja': no_en_hoja, 'reparto': reparto, 'pct': pct,
    }


def comparar(res):
    ruta = os.path.join(CLIENTE, 'Comparación con el presupuesto (provisional).xlsx')
    wb = xlsxwriter.Workbook(ruta)
    b = wb.add_format({'bold': True})
    eur = wb.add_format({'num_format': '#,##0.00 €'})
    eurb = wb.add_format({'num_format': '#,##0.00 €', 'bold': True})
    n2 = wb.add_format({'num_format': '#,##0.##'})
    wrap = wb.add_format({'text_wrap': True, 'valign': 'top'})
    for r in res:
        ws = wb.add_worksheet(r['bid'].upper())
        ws.set_column('A:A', 12); ws.set_column('B:B', 60); ws.set_column('C:F', 15)
        ws.write(0, 0, f"{r['bid'].upper()} · Solicitud rellena frente a nuestro presupuesto (PROVISIONAL)", b)
        filas = [
            ('Total de la hoja de la constructora (sus cantidades x nuestros precios)', r['total_hoja']),
            ('+ Diferencias de medición en partidas que sí están en la hoja', sum(x[5] for x in r['dif_cant'])),
            ('+ Partidas añadidas que no tienen fila en la hoja', r['extra_total']),
            ('+ Redondeo de los precios unitarios a céntimos', r['total_pres'] - r['total_hoja'] - sum(x[5] for x in r['dif_cant']) - r['extra_total']),
            (f"(Transporte y furgonetas, {euros(r['cap10'])}, ya repartido en los precios con un {r['pct']})", None),
            ('= Total de nuestro presupuesto', r['total_pres']),
        ]
        for i, (t, v) in enumerate(filas):
            ws.write(2 + i, 1, t, b if t.startswith(('Total', '=')) else None)
            if v is not None:
                ws.write_number(2 + i, 2, v, eurb if t.startswith(('Total', '=')) else eur)
        fila = 9
        ws.write(fila, 0, 'Diferencias de medición', b); fila += 1
        for j, h in enumerate(['Partida', 'Descripción', 'Cant. hoja', 'Cant. revisada', 'Precio unit.', 'Diferencia']):
            ws.write(fila, j, h, b)
        fila += 1
        for orden, tit, ch, cr, pv, delta in r['dif_cant']:
            ws.write(fila, 0, orden); ws.write(fila, 1, tit, wrap); ws.write_number(fila, 2, ch, n2); ws.write_number(fila, 3, cr, n2)
            ws.write_number(fila, 4, pv, eur); ws.write_number(fila, 5, delta, eur); fila += 1
        fila += 1
        ws.write(fila, 0, 'Partidas añadidas (sin fila en la hoja)', b); fila += 1
        for it, imp in r['sin_fila']:
            ws.write(fila, 1, it['titulo'], wrap); ws.write_number(fila, 3, it['cant'], n2)
            ws.write_number(fila, 4, it['_pv'], eur); ws.write_number(fila, 5, imp, eur); fila += 1
    wb.close()
    return ruta


if __name__ == '__main__':
    resultados = [rellenar(b) for b in ('l5', 'x5')]
    ruta = comparar(resultados)
    for r in resultados:
        cuadre = r['total_hoja'] + sum(x[5] for x in r['dif_cant']) + r['extra_total']
        print(f"{r['bid'].upper()}: {r['filas']} filas con precio | hoja {euros(r['total_hoja'])} | presupuesto {euros(r['total_pres'])} | "
              f"medición {euros(sum(x[5] for x in r['dif_cant']))} · añadidas {euros(r['extra_total'])} · reparto cap.10 {r['pct']} ({euros(r['cap10'])}) | "
              f"cuadre {euros(cuadre - r['total_pres'])} | partidas sin fila localizada: {[it['_orden'] for it in r['no_en_hoja']]}")
    print('Comparación:', ruta)
