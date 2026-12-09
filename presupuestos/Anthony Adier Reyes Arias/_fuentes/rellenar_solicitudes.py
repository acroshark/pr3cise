"""Rellena las solicitudes de oferta de la constructora con nuestros precios.

Uso:  python _fuentes/rellenar_solicitudes.py

Toma los Excel originales de Constructora San José (L5 y X5), escribe en las
casillas que la constructora deja rellenar (precio unitario, comentarios,
referencia y fecha de la oferta) y guarda «L5/X5 - Solicitud de oferta
rellena.xlsx», lista para enviar. No toca cantidades ni fórmulas: la hoja sigue
protegida como la enviaron.

Precio unitario = coste directo de nuestra partida x (1 + GG + BI), más el
reparto del transporte y las furgonetas de obra (capítulo 10 de nuestro
presupuesto, que en la hoja de la constructora no tiene fila): un mismo
porcentaje sobre todas las partidas, explicado en el comentario de la primera.
Comentarios, cortos y solo donde hacen falta: modelo que se oferta, medición
real (las cantidades de la hoja están bloqueadas: se certifica lo ejecutado),
partida que no se cobra y omisiones sin fila (en la fila más cercana).

Además escribe «Comparación con el presupuesto.xlsx» (uso interno): total de
la hoja con sus cantidades y nuestros precios frente al total de nuestro
presupuesto, y de dónde sale la diferencia.
"""
import datetime
import glob
import json
import os
import re

from decimal import Decimal, ROUND_HALF_UP

import openpyxl
import xlsxwriter

FUENTES = os.path.dirname(os.path.abspath(__file__))
CLIENTE = os.path.dirname(FUENTES)
ORIGINALES = {
    'l5': 'L5 ESPECIALES 27.11.2026 - Solicitud de oferta.xlsx',
    'x5': 'X5 INSTALACIONES ESPECIALES - Solicitud de oferta.xlsx',
}
HOY = datetime.date(2026, 12, 9)


def r2(x):
    """Redondeo a céntimos como la web y el ROUND de Excel (mitades hacia arriba)."""
    return float(Decimal(str(round(x, 9))).quantize(Decimal('0.01'), ROUND_HALF_UP))


# Comentarios que no salen solos de los datos (filas donde la descripción pide algo
# que se resuelve de otra forma). Sustituyen al «Se oferta» automático de la fila.
COMENTARIOS = {
    ('l5', '2.3.2.8'): 'Se oferta: latiguillo de interior Cat.6A U/UTP LSZH 2 m Openetics 67202 para las tomas interiores; las tomas de exterior llevan su conexión IP67 aparte.',
    ('x5', '2.3.2.8'): 'Se oferta: latiguillo de interior Cat.6A U/UTP LSZH 2 m Openetics 67202 para las tomas interiores; las tomas de exterior llevan su conexión IP67 aparte.',
    ('x5', '2.3.2.9'): 'Se oferta: latiguillo de parcheo de interior Cat.6A U/UTP LSZH 1 m Openetics 67201 (lado rack): dentro del rack no hace falta IP67.',
    ('l5', '2.3.1.8'): 'No incluye caja de empotrar: la caja va en la partida de cada toma.',
    ('x5', '2.3.1.10'): 'No incluye caja de empotrar: la caja va en la partida de cada toma.',
    ('l5', '2.9.2.2.1'): 'Se oferta: chasis Ekselans CHR TR, fuente FA 524 KEY y transmoduladores CM 8SH-IP y CM 8TC-IP. La salida IP va integrada en cada transmodulador y el CM 8SH-IP tiene entrada HDMI y USB para un canal propio.',
    ('x5', '2.9.2.1.2'): 'Se oferta: transmodulador Ekselans CM 8SH-TC con chasis CHR TR y fuente FA 524 KEY (un solo chasis para los 5 transmoduladores del edificio). El multiswitch es el MS QCF 916 de 2.9.2.2.2, con su fuente: no se suministran el MS QC 98 ni la FA 1210.',
    ('l5', '2.9.2.1.2'): 'Se oferta: cabecera programable Televés T12 con amplificador FM/DAB 509012 (sustituye al FM 508212 y al DAB 509912, que ya no se fabrican), 10 monocanales UHF 509812, fuente conmutada 549812 y cofre mural 5069 para 14 módulos.',
    ('l5', '2.9.2.1.3'): 'Se oferta: cable coaxial Televés T100plus 214122 libre de halógenos (el T-100 215101 de la medición ya no se fabrica).',
    ('x5', '2.9.2.1.3'): 'Se oferta: cable coaxial Televés T100plus 214122 libre de halógenos (el T-100 215101 de la medición ya no se fabrica).',
    ('l5', '2.9.2.1.5'): '',
    ('x5', '2.9.2.1.5'): '',
}
ETL = 'El keystone WP no acredita la certificación ETL que pide la medición: si la DF la exige, se suministra el Openetics 5854 bajo pedido.'
EXTRA = {('x5', '2.3.2.4'): ETL, ('x5', '2.3.2.5'): ETL, ('x5', '2.3.2.7'): ETL}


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
    cambiados = {m['id']: m['desc'] for m in d['dataMaterial'] if m.get('cambio')}
    for it in partidas:
        lin = it.get('mat_lineal', 0)
        coste = (lin * fm + (it['mat'] - lin)) * fv + it['mo']   # igual que la web (costeMaterialPartida)
        it['_pv'] = r2(coste * f)
        it['_pv_exacto'] = coste * f   # la web suma sin redondear el precio unitario
        it['_orden'] = it['old_id'].split(' · ')[0] if it.get('old_id') else None

    # Reparto del capítulo 10 (transporte, furgonetas y portes) en todas las partidas
    cap10_items = [it for it in partidas if it['cap'] == '10']
    cap10 = sum(it['_pv_exacto'] * it['cant'] for it in cap10_items)
    base_reparto = sum(it['_pv_exacto'] * it['cant'] for it in partidas if not it.get('oculto') and it['cap'] != '10')
    reparto = cap10 / base_reparto if base_reparto else 0.0
    pct = f"{reparto * 100:.2f}".replace('.', ',') + ' %'
    for it in partidas:
        it['_pvr'] = r2(it['_pv'] * (1 + reparto))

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
            continue   # las opcionales van en el correo de la oferta, no en la hoja
        importe = r2(it['_pvr'] * it['cant'])
        extra_total += importe
        sin_fila.append((it, importe))
        texto = (f"Omisión detectada (sin fila en esta hoja, se oferta aparte): {it['titulo']}, "
                 f"{num(it['cant'])} {it['ud']} x {euros(it['_pvr'])} = {euros(importe)}.")
        anotaciones.setdefault(ultima, []).append(texto)

    wb = openpyxl.load_workbook(os.path.join(CLIENTE, ORIGINALES[bid]))
    medicion_real = []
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
            razon = it.get('etiqueta_oculto', '').split('·')[-1].strip()
            motivo = re.sub(r'^(Duplicada|No hace falta)\s*:\s*', '', corto(it.get('motivo'), 300))
            notas.append(f"No se cobra ({razon}). {motivo[0].upper() + motivo[1:]}")
        else:
            precio = it['_pvr']
            mats = [cambiados[r['codigo']] for r in it['descompuesto'] if r['tipo'] == 'mat' and r['codigo'] in cambiados and r['codigo'] != 'E21']
            if (bid, orden) in COMENTARIOS:
                if COMENTARIOS[(bid, orden)]:
                    notas.append(COMENTARIOS[(bid, orden)])
            elif mats:
                notas.append('Se oferta: ' + '; '.join(dict.fromkeys(mats)) + '.')
            elif it.get('cambio_modelo'):
                notas.append(f"Se oferta: {it['titulo']}.")
            if (bid, orden) in EXTRA:
                notas.append(EXTRA[(bid, orden)])
            if abs(it['cant'] - cant_hoja) > 1e-9:
                notas.append(f"Medición real: {num(it['cant'])} {it['ud']} (esta hoja indica {num(cant_hoja)}); se certifica lo ejecutado.")
                medicion_real.append((orden, it, cant_hoja))
        notas += anotaciones.get(orden, [])
        ws.cell(r, 6).value = precio
        total_hoja += r2(precio * cant_hoja)
        ws.cell(r, 8).value = ' '.join(notas) if notas else None

    # Nota general en la primera partida
    general = ("Precios unitarios sin IVA (inversión del sujeto pasivo, art. 84.Uno.2.º f LIVA). "
               f"Incluyen el transporte, las furgonetas de obra y los portes, que no tienen fila en esta hoja ({euros(cap10)}), "
               f"repartidos con un {pct} en todas las partidas. "
               "Donde la medición real no coincide con la de esta hoja se indica en «Comentarios»: se certificará la obra realmente ejecutada a estos precios unitarios. "
               "Donde se oferta otra marca o modelo, se indica en «Comentarios»; el motivo de cada cambio está en el documento de justificación adjunto.")
    actual = ws.cell(primera, 8).value
    ws.cell(primera, 8).value = general + ((' ' + actual) if actual else '')
    ws['D9'].value = None   # referencia de la oferta: la pone RACON
    ws['D10'].value = HOY
    ws['D10'].number_format = 'dd/mm/yyyy'
    wb.properties.creator = wb.properties.lastModifiedBy = 'RACON Ingeniería y Servicios Tecnológicos'
    if wb.calculation is not None:
        wb.calculation.fullCalcOnLoad = True
    salida = os.path.join(CLIENTE, f"{bid.upper()} - Solicitud de oferta rellena.xlsx")
    wb.save(salida)

    # Comparación con nuestro presupuesto
    activas = [it for it in partidas if not it.get('oculto') and it['cap'] != '10']
    total_pres = sum(it['_pv_exacto'] * it['cant'] for it in partidas if not it.get('oculto'))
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
        'medicion_real': medicion_real,
    }


def comparar(res):
    ruta = os.path.join(CLIENTE, 'Comparación con el presupuesto.xlsx')
    wb = xlsxwriter.Workbook(ruta)
    b = wb.add_format({'bold': True})
    eur = wb.add_format({'num_format': '#,##0.00 €'})
    eurb = wb.add_format({'num_format': '#,##0.00 €', 'bold': True})
    n2 = wb.add_format({'num_format': '#,##0.##'})
    wrap = wb.add_format({'text_wrap': True, 'valign': 'top'})
    for r in res:
        ws = wb.add_worksheet(r['bid'].upper())
        ws.set_column('A:A', 12); ws.set_column('B:B', 60); ws.set_column('C:F', 15)
        ws.write(0, 0, f"{r['bid'].upper()} · Solicitud rellena frente a nuestro presupuesto (uso interno)", b)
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
            ws.write_number(fila, 4, it['_pvr'], eur); ws.write_number(fila, 5, imp, eur); fila += 1
    wb.close()
    return ruta


if __name__ == '__main__':
    for viejo in glob.glob(os.path.join(CLIENTE, '*(provisional).xlsx')):
        os.remove(viejo)   # borradores anteriores: los sustituyen los definitivos
    resultados = [rellenar(b) for b in ('l5', 'x5')]
    ruta = comparar(resultados)
    for r in resultados:
        cuadre = r['total_hoja'] + sum(x[5] for x in r['dif_cant']) + r['extra_total']
        print(f"{r['bid'].upper()}: {r['filas']} filas con precio | hoja {euros(r['total_hoja'])} | presupuesto {euros(r['total_pres'])} | "
              f"medición {euros(sum(x[5] for x in r['dif_cant']))} · añadidas {euros(r['extra_total'])} · reparto cap.10 {r['pct']} ({euros(r['cap10'])}) | "
              f"cuadre {euros(cuadre - r['total_pres'])} | partidas sin fila localizada: {[it['_orden'] for it in r['no_en_hoja']]}")
    print('Comparación:', ruta)
