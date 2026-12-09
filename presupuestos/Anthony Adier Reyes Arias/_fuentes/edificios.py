"""Mediciones de la constructora y correcciones propias de L5 y X5.

Lo usa construir_presupuestos.py. Las cantidades «orig» son las de las
solicitudes de oferta de Constructora San José (L5 del 27/11/2026 y X5 del
17/11/2026); las revisadas, las que se presupuestan, con su motivo.
"""
import math

from construir_presupuestos import P, PRECIOS, cctv, legal, material, tv_l5, tv_x5

OBRA = '281590 Residencia Xaudaró 5 · Hotel Labastida 5 · Domo'

# Licencias DSS Pro: canales de vídeo incluidos en la licencia base.
# (16 canales, confirmado con Orbita Digital, Bydemes y ADI; ver catalogo_precios.json)
DSS_CANALES_BASE = 16


def lic_video(cams):
    extra = max(0, cams - DSS_CANALES_BASE)
    if extra == 0:
        motivo = (f"La licencia base DSS Pro V8 ya incluye {DSS_CANALES_BASE} canales de vídeo y hay {cams} cámaras: "
                  f"no hace falta ninguna licencia de canal adicional (la constructora mide 1). Se deja en 0.")
    else:
        motivo = (f"Hay {cams} cámaras y la licencia base DSS Pro V8 incluye {DSS_CANALES_BASE} canales: "
                  f"faltan {extra} licencias de canal (la constructora mide 1).")
    return {'cant': extra, 'motivo': motivo}


VDP = {'cant': 4, 'motivo': 'Se licencia cada dispositivo de videoportero dado de alta en DSS: 3 placas exteriores (la del kit + 2 VTO2202F-P-S3) y el monitor interior del kit = 4 licencias (la constructora mide 1).'}

ORD_L5 = dict(cat6a='2.3.2.3', toma_meca='2.3.2.4', toma_ind='2.3.2.5', toma_ip66='2.3.2.6', toma_hab='2.3.2.7', lat2='2.3.2.8',
              sw48='2.3.3.1', sw12='2.3.3.2', sfp10='2.3.3.3', router='2.3.3.4', sai3='2.3.3.6', sai10='2.3.3.7', snmp='2.3.3.8', rck='2.3.3.10',
              rack1000='2.3.4.16', rack800='2.3.4.17', panel24='2.3.4.2', pasahilos='2.3.4.3', panel_lc='2.3.4.4', panel_sc='2.3.4.5',
              con_cat6='2.3.4.6', con_lc='2.3.4.7', con_sc='2.3.4.8', pdu='2.3.4.9', fijacion='2.3.4.10', autocierre='2.3.4.11',
              pasamuros='2.3.4.12', bandeja800='2.3.4.13', bandeja1000='2.3.4.14', bateria='2.3.4.15')
ORD_X5 = dict(cat6a='2.3.2.3', toma_meca='2.3.2.4', toma_ind='2.3.2.5', toma_ip66='2.3.2.6', toma_hab='2.3.2.7', lat2='2.3.2.8',
              sw48='2.3.3.1', sw12='2.3.3.2', sfp10='2.3.3.3', router='2.3.3.4', sai3='2.3.3.6', sai10='2.3.3.7', snmp='2.3.3.8', rck='2.3.3.10',
              rack1000='2.3.4.17', rack800='2.3.4.18', panel24='2.3.4.3', pasahilos='2.3.4.4', panel_lc='2.3.4.5', panel_sc='2.3.4.6',
              con_cat6='2.3.4.7', con_lc='2.3.4.8', con_sc='2.3.4.9', pdu='2.3.4.10', fijacion='2.3.4.11', autocierre='2.3.4.12',
              pasamuros='2.3.4.13', bandeja800='2.3.4.14', bandeja1000='2.3.4.15', bateria='2.3.4.16')

FIBRA_OS2_DESC = ('Manguera de fibra monomodo OS2 9/125 para interior y exterior, libre de halógenos (clase Dca), con armadura dieléctrica de hilos de vidrio antirroedores '
                  '(no hay cable con armadura metálica libre de halógenos en distribución) y fibra G.657A1/G.652D; totalmente instalada y comprobada. '
                  'Incluye perforación de forjados y sellado de los pasos (masilla intumescente), replanteo y medios auxiliares. Las mermas se aplican aparte.')
FIBRA_OM4_DESC = ('Cable de 8 fibras multimodo OM4 para interior y exterior, con armadura dieléctrica de hilos de vidrio antirroedores, libre de halógenos (clase Dca; '
                  'la medición pide B2ca, que se suministra bajo pedido si la DF lo exige); instalado. '
                  'La conexión en paneles se mide aparte. Las mermas se aplican aparte.')

# ---------------------------------------------------------------------
# L5 · HOTEL LABASTIDA 5
# ---------------------------------------------------------------------
L5_CAMS = 4 + 45 + 4
L5_TOMAS = 16 + 109 + 23 + 146
L5 = dict(
    info={
        'titulo': 'L5 · Hotel Labastida 5 — Instalaciones especiales',
        'titulo_corto': 'L5 Hotel Labastida 5',
        'descripcion': 'Telecomunicaciones (canalización, cableado estructurado, fibra y electrónica de red), CCTV, videoportero, intrusión, TV/IPTV y llamada de aseos accesibles de un hotel de 73 habitaciones. Oferta a Constructora San José, obra ' + OBRA + '.',
        'ubicacion': 'Calle Labastida 5, Fuencarral-El Pardo (Madrid)',
        'referencia': 'Obra 281590 · L5',
        'destinatario': 'Constructora San José — solicitud de oferta L5 del 27/11/2026',
        'archivo_excel': 'Presupuesto_L5_Hotel_Labastida_5.xlsx',
        'logo': 'assets/img/logo.png',
        'cliente': {'nombre': 'Anthony Adier Reyes Arias', 'nif': '—', 'direccion': 'Madrid',
                    'telefono': '—', 'email': '—'},
    },
    o=ORD_L5,
    bandejas=[('2.3.1.5', '3d3tt16.01.05', '100', 'E04', 0.13), ('2.3.1.6', '3d3tt16.01.06', '200', 'E05', 0.16),
              ('2.3.1.7', '3d3tt16.01.07', '300', 'E06', 0.20)],
    bandeja_100=82, bandeja_200=125, bandeja_300=206,
    punto_orden='2.3.1.8', puntos=288,
    fibras=[
        P('02', '2.3.2.1', '3d3tt16.02.01', 'm', 'Cable de fibra OS2 24 fibras monomodo armado', 20,
          [('B01', 1), ('E22', 0.05), ('E21', 0.05), ('MO01', 0.08), ('MO02', 0.08)], long_desc=FIBRA_OS2_DESC),
        P('02', '2.3.2.2', '3d3tt16.02.02', 'm', 'Cable de fibra OM4 8 fibras de interior', 34,
          [('B03', 1), ('E21', 0.05), ('MO01', 0.045), ('MO02', 0.045)], long_desc=FIBRA_OM4_DESC),
    ],
    cat6a=9802.4, toma_meca=16, toma_ind=109, toma_ip66=23, toma_hab=146, tomas_total=L5_TOMAS,
    lat1=P('02', None, None, 'ud', 'Latiguillo de parcheo Cat.6A LSZH 1 m (lado rack)', None, [('B10', 1), ('MO02', 0.03)],
           cant=48, nueva=True,
           motivo="L5 no mide latiguillos de parcheo y sin ellos las tomas no se conectan al switch. Se ponen los que se pueden usar: 48, uno por puerto del único switch de datos ofertado. Los de las demás tomas van con los switches adicionales (partida opcional). Las cámaras van directas al switch PoE, como en la medición."),
    pigtails=[
        P('02', '2.3.2.9', '3d3tt16.02.10', 'ud', 'Pigtail OS2 9/125 LC 1 m', 16, [('B11', 1), ('MO01', 0.02)], cant=48,
          motivo='El cable OS2 de 24 fibras, terminado en sus dos extremos, lleva 48 pigtails, no 16.'),
        P('02', '2.3.2.10', '3d3tt16.02.11', 'ud', 'Pigtail OM4 50/125 LC/UPC 1 m', 32, [('B12', 1), ('MO01', 0.02)],
          long_desc='Pigtail OM4 50/125 LC/UPC de 1,5 m con recubrimiento de 0,9 mm (la medición pide 1 m: es la longitud con precio público y el sobrante se recoge en la bandeja de empalmes).'),
    ],
    sw_extra=math.ceil(L5_TOMAS / 48) - 1,
    sfp_mk=P('03', '2.3.3.5', '3d3tt16.03.06', 'ud', 'Módulo MikroTik S+85DLC03D (10G SR)', 2, [('D06', 1), ('MO01', 0.1)]),
    sai3=2, snmp_orig=2, snmp=2, lat_por_switch=41,   # 246 latiguillos para las 246 tomas restantes, repartidos en 6 switches
    nombres_originales={
        'E20': 'Cable 4 p LSZH Cat.6A U/UTP (OPENET o equivalente)',
        'B01': 'Manguera 24 fibras monomodo armado metálico OS2 G657A2 (OPENET)',
        'B03': 'Cable 8 f.o. OM4 interior, armado dieléctrico, clase B2ca (OPENET o equivalente)',
        'B04': 'Base RJ45 UTP Cat.6A 45x45 (OPENET o equivalente)',
        'B15': 'Panel de 12 puertos LC/SC dúplex 19" 1U con bandeja extraíble (OPENET o equivalente)',
        'T18': 'Cargas terminales (TELEVÉS o equivalente)',
    },
    motivo_snmp='Se presupuesta la medición: 2 tarjetas para 3 SAI (2 de 3 kVA y 1 de 10 kVA). El PRO3 de 10 kVA ya trae Ethernet de serie; una tercera tarjeta solo haría falta si la propiedad quiere los 3 SAI en el mismo sistema SNMP.',
    rck=2, rack1000=2, rack800=2, panel24=19, pasahilos=11,
    panel_lc_orig=2, panel_lc=3,
    motivo_panel_lc='Los 2 cables OM4 de 8 fibras (16 fibras, 32 extremos) llegan a 3 racks: hace falta una bandeja en el rack principal y una en cada rack de planta = 3, no 2.',
    panel_sc_orig=4, panel_sc=2,
    motivo_panel_sc='El cable OS2 de 24 fibras necesita un panel de 12 LC dúplex en cada extremo: 2, no 4.',
    con_cat6_orig=592, con_cat6=L5_TOMAS,
    motivo_con_cat6=f"Cada toma ya incluye su conector; en el panel hace falta uno por toma: {L5_TOMAS}. La medición (592, casi dos por toma) pagaría dos veces el conector del lado de la toma. Las cámaras van directas al switch PoE, como en la medición.",
    con_lc_orig=16, con_lc=32, motivo_con_lc='Hay 32 pigtails OM4 (uno por fibra y extremo): hacen falta 32 empalmes, no 16.',
    con_sc_orig=16, con_sc=48, motivo_con_sc='Con 48 pigtails monomodo hacen falta 48 empalmes, no 16.',
    pdu=8, fijacion=200, autocierre=12,
    pasamuros_orig=70, pasamuros=16,
    motivo_pasamuros='Se miden 70 adaptadores dúplex para 16 fibras OM4 (32 extremos): bastan 16, uno por cada par de extremos.',
    adapt_sm=24, bandeja800=4, bandeja1000=2,
    legal=legal(True, L5_TOMAS + L5_CAMS, 32 + 48),
    cctv=None,  # se rellena abajo
    tv=tv_l5(),
    aseos=3,
    zettler=dict(fuentes=3, propuesta=1, m_4x2=120, m_2x2=60, m_tubo=150, cajas=10, h_tec=8, h_aux=12),
    equipo=dict(tecnicos=3, auxiliares=2, furgonetas=2),   # 04/12/2026: con el reparto revisado, 3+2 equilibra las horas (antes 2+2)
    portes=5,
)
L5['cctv'] = cctv(L5, 4, 45, 4, nvr=1, hdd_orig=4, hdd=4, agr_orig=3, agr=3, poe_orig=3, poe=3, sfp_orig=8, sfp=8,
                  lic_extra=lic_video(L5_CAMS), vdp=VDP, soporte=4, soporte_orig=4,
                  ajax=dict(door=22, pir=21, rex=2))

# ---------------------------------------------------------------------
# X5 · RESIDENCIA XAUDARÓ 5
# ---------------------------------------------------------------------
X5_CAMS = 58 + 118 + 20
X5_TOMAS = 23 + 396 + 113 + 312
X5 = dict(
    info={
        'titulo': 'X5 · Residencia Xaudaró 5 — Instalaciones especiales',
        'titulo_corto': 'X5 Residencia Xaudaró 5',
        'descripcion': 'Telecomunicaciones (canalización, cableado estructurado, fibra y electrónica de red), CCTV, videoportero, intrusión, TV/IPTV, llamada de aseos accesibles y semaforización del garaje de una residencia de estudiantes. Oferta a Constructora San José, obra ' + OBRA + '.',
        'ubicacion': 'Calle Xaudaró 5, Fuencarral-El Pardo (Madrid)',
        'referencia': 'Obra 281590 · X5',
        'destinatario': 'Constructora San José — solicitud de oferta X5 del 17/11/2026',
        'archivo_excel': 'Presupuesto_X5_Residencia_Xaudaro_5.xlsx',
        'logo': 'assets/img/logo.png',
        'cliente': {'nombre': 'Anthony Adier Reyes Arias', 'nif': '—', 'direccion': 'Madrid',
                    'telefono': '—', 'email': '—'},
    },
    o=ORD_X5,
    bandejas=[('2.3.1.5', '3d3tt16.01.05', '100', 'E04', 0.13), ('2.3.1.6', '3d3tt16.01.06', '200', 'E05', 0.16),
              ('2.3.1.7', '3d3tt16.01.07', '300', 'E06', 0.20), ('2.3.1.8', '3d3tt16.01.07S', '400', 'E07', 0.22),
              ('2.3.1.9', '3d3tt16.01.08', '500', 'E08', 0.25)],
    bandeja_100=204, bandeja_200=680, bandeja_300=340, bandeja_400=136, bandeja_500=68,
    punto_orden='2.3.1.10', puntos=843,
    fibras=[
        P('02', '2.3.2.1', '3d3tt16.02.01', 'm', 'Cable de fibra OS2 8 fibras monomodo armado', 27,
          [('B02', 1), ('E22', 0.05), ('E21', 0.05), ('MO01', 0.08), ('MO02', 0.08)], long_desc=FIBRA_OS2_DESC),
        P('02', '2.3.2.2', '3d3tt16.02.02', 'm', 'Cable de fibra OM4 8 fibras de interior', 332,
          [('B03', 1), ('E21', 0.05), ('MO01', 0.045), ('MO02', 0.045)], long_desc=FIBRA_OM4_DESC),
    ],
    cat6a=32453.2, toma_meca=23, toma_ind=396, toma_ip66=113, toma_hab=312, tomas_total=X5_TOMAS,
    motivo_ip66_extra=' Además, la propia descripción de X5 se contradice: pide base FTP y al final incluye un conector «Cat. 6A UTP ref. 5854».',
    lat1=P('02', '2.3.2.9', '3d3tt16.02.09', 'ud', 'Latiguillo de parcheo Cat.6A LSZH 1 m (lado rack)', 844, [('B10', 1), ('MO02', 0.03)],
           cant=X5_TOMAS,
           motivo="La descripción original es la de un latiguillo de exterior IP67 (copiada de la partida anterior); para el parcheo del rack basta uno de interior LSZH. Se mantiene la medición: uno por toma."),
    pigtails=[
        P('02', '2.3.2.10', '3d3tt16.02.10', 'ud', 'Pigtail OS2 9/125 LC 1 m', 32, [('B11', 1), ('MO01', 0.02)], cant=16,
          motivo='El cable OS2 de 8 fibras, terminado en sus dos extremos, lleva 16 pigtails (se medían 32).'),
        P('02', '2.3.2.11', '3d3tt16.02.11', 'ud', 'Pigtail OM4 50/125 LC/UPC 1 m', 336, [('B12', 1), ('MO01', 0.02)],
          long_desc='Pigtail OM4 50/125 LC/UPC de 1,5 m con recubrimiento de 0,9 mm (la medición pide 1 m: es la longitud con precio público y el sobrante se recoge en la bandeja de empalmes).'),
    ],
    sw_extra=math.ceil(X5_TOMAS / 48) - 1,
    nombres_originales={
        'B02': 'Manguera 8 fibras monomodo armado metálico OS2 G657A2 (Openetics 05212)',
        'B03': 'Cable 8 f.o. OM4 interior, armado dieléctrico, clase B2ca (Openetics 05152)',
    },
    motivo_12xs=' Además, el título pide un C1300-12XS y la descripción un C1300-24XS: se presupuesta el C1300-24XS de la descripción (24 puertos SFP+ 10G, 1U de 19" con las orejas de rack de serie).',
    sw_agr=dict(cod='D02X', modelo='C1300-24XS', titulo_original='Switch Cisco C1300-12XS (la descripción pide el C1300-24XS)',
                long_desc='Switch de agregación Cisco Catalyst C1300-24XS (24 puertos SFP+ 10G, 1U de 19" con orejas de rack de serie); instalado, configurado y funcionando.'),
    motivo_rck='No hace falta: el switch de agregación que se oferta, el C1300-24XS, es de 19" y 1U y trae de serie las orejas de rack (Cisco las incluye en los modelos de 24 y 48 puertos). El RCKMNT-CMPCT-1K= es para los modelos de 8, 12 y 16 puertos.',
    sfp_mk=P('03', '2.3.3.5', '3d3tt16.03.06', 'ud', 'Módulo MikroTik S+85DLC03D (10G SR)', 4, [('D06', 1), ('MO01', 0.1)],
             titulo_original='Mikrotik S+85DLC03 (10G SR)',
             motivo='La referencia «S+85DLC03» está incompleta: el módulo de MikroTik es el S+85DLC03D (así figura en L5).'),
    sai3=7, snmp_orig=8, motivo_snmp=None,
    rck=1, rack1000=2, rack800=7, panel24=56, pasahilos=33,
    panel_lc_orig=16, panel_lc=12,
    motivo_panel_lc='La descripción habla de paneles de 12 puertos, pero la referencia de la medición (Openetics 50402) admite 24 LC dúplex (48 fibras). Para los 336 extremos de fibra OM4 (168 fibras) repartidos en 9 racks bastan 12 bandejas: 4 en el rack principal (168 extremos) y 1 en cada uno de los 8 racks de planta.',
    panel_sc_orig=1, panel_sc=2,
    motivo_panel_sc='El cable OS2 de 8 fibras llega a dos racks: hace falta un panel en cada extremo (2, no 1).',
    con_cat6_orig=868, con_cat6=X5_TOMAS,
    motivo_con_cat6=f"En el panel hace falta un conector por toma: {X5_TOMAS} (se miden 868). Las cámaras van directas al switch PoE, como en la medición.",
    con_lc_orig=184, con_lc=336, motivo_con_lc='Hay 336 pigtails OM4: hacen falta 336 empalmes (uno por pigtail), no 184.',
    con_sc_orig=12, con_sc=16, motivo_con_sc='8 fibras x 2 extremos = 16 empalmes (se medían 12).',
    pdu=18, fijacion=500, autocierre=18,
    pasamuros_orig=168, pasamuros=168, motivo_pasamuros=None,
    adapt_sm=8, bandeja800=7, bandeja1000=2,
    legal=legal(False, X5_TOMAS + X5_CAMS, 336 + 16, orden_leg='2.3.5.2', orden_cert='2.3.5.3', cert_orig_txt=True),
    cctv=None,
    tv=tv_x5(),
    aseos=9,
    zettler=dict(fuentes=9, propuesta=2, m_4x2=300, m_2x2=180, m_tubo=400, cajas=25, h_tec=20, h_aux=30),
    semaforos=[P('09', '2.9.6.1', '3d3tt22.07.01', 'ud', 'Semaforización de la rampa del aparcamiento', 1,
                 [('T24', 4), ('T25', 2), ('T25B', 2), ('T26', 2), ('T26B', 2), ('SUB01', 2), ('E19', 120), ('E21', 20), ('MO01', 16), ('MO02', 16)],
                 motivo='Unidad en blanco en el original: se fija en «ud». La partida no incluye el tubo (se da por existente): si no lo hay, es un coste aparte. La medición pide el cuadro de maniobra en armario estanco y la placa de control Aprimatic se vende sin caja: se añade una caja estanca IP66 por placa. A confirmar con el distribuidor antes del pedido: grado IP65 de los semáforos, lógica de paso alternativo y entradas de detector de la placa, y existencias (figuraban agotados el 04/12/2026).',
                 long_desc='4 semáforos LED rojo/verde de 230 V con soportes, 2 cuadros de control (cada uno gobierna 2 semáforos) en caja estanca IP66, 2 detectores de lazo magnético con su espira, corte de pavimento y sellado, y 120 m de manguera RZ1-K 0,6/1 kV bajo tubo existente; programación, pruebas y limpieza.')],
    equipo=dict(tecnicos=4, auxiliares=3, furgonetas=3),
    portes=10,
)
X5['cctv'] = cctv(X5, 58, 118, 20, nvr=4, hdd_orig=4, hdd=4, agr_orig=7, agr=7, poe_orig=7, poe=9, sfp_orig=12, sfp=12,
                  lic_extra=lic_video(X5_CAMS), vdp=VDP, soporte=2, soporte_orig=2,
                  ajax=dict(door=46, pir=23, rex=3))

EDIFICIOS = {'l5': L5, 'x5': X5}


# ---------------------------------------------------------------------
# NOTAS
# ---------------------------------------------------------------------
def notas_para(bid, E, plazo, dataCoste):
    revisadas = [it for it in dataCoste if it.get('cant_original') is not None and it['cant_original'] != it['cant'] and not it.get('oculto')]
    nuevas = [it for it in dataCoste if it.get('nueva') and not it.get('oculto') and it['cap'] != '10']
    opcionales = [it for it in dataCoste if it.get('oculto') and 'OPCIONAL' in it.get('etiqueta_oculto', '')]
    suprimidas = [it for it in dataCoste if it.get('oculto') and 'SUPRIMIDA' in it.get('etiqueta_oculto', '')]
    cambios = [it for it in dataCoste if it.get('cambio_modelo')]
    otro = 'X5' if bid == 'l5' else 'L5'
    corto = lambda t: (t.split(' (')[0])[0].lower() + (t.split(' (')[0])[1:]
    subidas = ', '.join(corto(it['titulo']) for it in revisadas if it['cant'] > it['cant_original'])
    usados = {}
    for it in dataCoste:
        if it.get('oculto'):
            continue
        for r in it['descompuesto']:
            usados[r['codigo']] = usados.get(r['codigo'], 0) + r['rend'] * it['cant']
    confirmar = []
    if 'E09B' in usados:
        confirmar.append('Varilla roscada M10 de 1 m: Obramat la vende a unos 0,59 € sin IVA según su buscador (su ficha no se deja leer automáticamente); se presupuesta a 1,00 € para cubrir calidad DIN 975 y roturas.')
    if 'C19C' in usados:
        confirmar.append('Kit de raíles del servidor (HPE P47394-B21): 300 € estimados; el 09/12/2026 Senetic lo tenía a 335,01 € sin IVA.')
    if any(c.startswith('T22') for c in usados):
        confirmar.append('Llamada de aseos Zettler Medicall 800: no tiene precio público; sus precios son estimados. Pídelos a Johnson Controls o a su distribuidor.')
    otros = [n for c, n in (('LEG01', 'honorarios de legalización'), ('SUB01', 'corte de pavimento de los lazos'), ('E21', 'pequeño material'), ('S04', 'combustible y aparcamiento'), ('S05', 'portes')) if c in usados]
    if otros:
        confirmar.append('También son estimaciones propias: ' + ', '.join(otros) + '.')
    if 'B20' in usados:
        confirmar.append('Armario Aiten de 800x800: vendedor externo en PcComponentes; confirmar existencias para todas las unidades y que la DF lo aprueba.')
    # sobrecoste si el material se compra al precio de la web (sin el descuento de instalador)
    sobre = 0.0
    for c, q in usados.items():
        w = (PRECIOS.get(c) or {}).get('web')
        if w and w.get('precio') is not None:
            sobre += max(0.0, w['precio'] - material(c)['precio']) * q
    sobre_txt = f"{round(sobre, -2):,.0f}".replace(',', '.')

    notas_cliente = [
        {'titulo': 'Qué incluye', 'texto': 'Suministro, instalación, conexionado, configuración y puesta en marcha de todas las partidas de la solicitud de oferta de la constructora, con su medición revisada, más las partidas que faltaban para que la instalación funcione.'},
        {'titulo': 'Mediciones revisadas', 'texto': f"Se han corregido {len(revisadas)} mediciones y {len(cambios)} modelos de la hoja de la constructora (marcados con * y con la medición original al lado). El motivo de cada cambio está en el Desglose técnico y en la hoja «Revisión de mediciones» del Excel, lista para copiar en la columna «Comentarios» de la solicitud."},
        {'titulo': 'Cómo trasladarlo a la solicitud de la constructora', 'texto': 'En su hoja solo se pueden rellenar el precio y los comentarios; las cantidades están bloqueadas. Usa el precio unitario de cada partida de este presupuesto y, donde la medición esté mal, indícalo en «Comentarios». Las partidas añadidas no tienen fila: ofrécelas como omisiones detectadas o repártelas en los precios unitarios.'},
        {'titulo': 'Partidas añadidas', 'texto': ((f"{len(nuevas)} partidas que no figuran en la solicitud y son necesarias (marcadas «Partida añadida»): " + '; '.join(it['titulo'] for it in nuevas) + '.') if nuevas else 'Ninguna.') + ' Tampoco figuran los medios auxiliares del capítulo 10 (furgonetas, combustible y portes), que van marcados igual.'},
        {'titulo': 'No incluido en el total (opcional)', 'texto': ('; '.join(f"{it['titulo'].replace('OPCIONAL — ', '')} ({it['cant']:g} ud)" for it in opcionales) + '. Están en el desglose en rojo, con su precio, por si la constructora las pide.') if opcionales else 'Nada.'},
        {'titulo': 'Partidas suprimidas', 'texto': ('; '.join(it['titulo'] for it in suprimidas) + '. No se cobran: están duplicadas o no hacen falta con el equipo que se oferta (el motivo está en cada partida).') if suprimidas else 'Ninguna.'},
        {'titulo': 'Exclusiones', 'texto': 'Ayudas de albañilería (rozas, taladros y recibidos, salvo los pasos de forjado de la fibra), canalizaciones no medidas, obra civil y tubo del garaje, alimentación eléctrica hasta racks y SAI, suministro de televisores, cuotas mensuales (CRA de alarmas, SIM de datos, línea de internet), licencias de mantenimiento de software y mantenimiento posterior.'},
        {'titulo': 'Partidas a tanto alzado', 'texto': ('La red de distribución vertical de TV, la distribución de llamadas de aseos y la semaforización vienen' if bid == 'x5' else 'La red de distribución vertical de TV y la distribución de llamadas de aseos vienen') + ' en la solicitud como «1 ud» sin medición. Se han presupuestado con una estimación propia (descrita en cada partida); si los planos piden más recorrido, se revisarán.'},
        {'titulo': 'Plazo estimado', 'texto': f"Unos {str(plazo['meses']).replace('.0', '').replace('.', ',')} meses de trabajo en obra con el equipo previsto, siempre que la obra permita trabajar de forma continuada."},
        {'titulo': 'IVA', 'texto': 'La factura va sin IVA, con la mención «inversión del sujeto pasivo»: es una subcontrata de ejecución de obra para el contratista principal en la construcción de un edificio (art. 84.Uno.2.º f de la Ley del IVA), y en ese caso el IVA lo declara la constructora, no el instalador. El tipo que declara es el 21 %: la Agencia Tributaria excluye a las subcontratas del 10 %' + (' y, además, un hotel no es vivienda' if bid == 'l5' else '') + '. Si alguna parte no fuera ejecución de obra (por ejemplo, venta de equipos sin instalar), esa parte sí llevaría un 21 % de IVA en factura. Confírmalo con tu asesor.'},
        {'titulo': 'Validez', 'texto': '30 días. Los precios de la electrónica (Dahua, Cisco, MikroTik, Salicru) dependen de la disponibilidad y del cambio euro/dólar. Los equipos Dahua van al precio del distribuidor de diciembre de 2026, que puede ser de promoción: se mantienen durante la validez de esta oferta y, en pedidos posteriores, se aplicará el precio del distribuidor en la fecha del pedido.'},
    ]

    notas_desglose = [
        {'titulo': 'Retención de garantía y plazo de pago', 'texto': 'Las constructoras suelen retener un 5 % de cada certificación durante 12 meses y pagar a 60-90 días. Financiar la obra cuesta dinero: entre un 1 % y un 2 % del total. Pregunta sus condiciones antes de ofertar.'},
        {'titulo': 'Cargos de obra («repercusiones»)', 'texto': 'Muchas constructoras descuentan entre un 0,5 % y un 2 % de cada certificación por luz, agua, contenedores, limpieza y vigilancia. Si lo aplican, súmalo a los gastos generales.'},
        {'titulo': 'Prevención y documentación (CAE)', 'texto': 'Alta en la plataforma de coordinación de la constructora (cuota anual), formación PRL de 20 h + 6 h de telecomunicaciones de cada operario, reconocimientos médicos, EPI y, a veces, recurso preventivo. No está en ninguna partida: va en los gastos generales.'},
        {'titulo': 'Seguro de responsabilidad civil', 'texto': 'La constructora pedirá una póliza de RC con un capital mínimo (suele ser de 300.000 € a 600.000 €). Si la tuya no llega, la ampliación es un gasto más.'},
        {'titulo': 'Medios de elevación', 'texto': 'No se incluye plataforma elevadora. Las cámaras del garaje y de fachada y la torreta de antenas en cubierta pueden necesitarla (alquiler aproximado de 80 € a 150 € al día). Pregunta si la constructora la pone a disposición.'},
        {'titulo': 'Tiempos muertos', 'texto': 'El plazo calculado supone trabajo continuo. Si hay que esperar a otros gremios o volver por fases, sube el coste de furgonetas y desplazamientos (partidas del capítulo 10) y las horas improductivas.'},
        {'titulo': 'Partidas medidas de menos', 'texto': f"Al corregir la medición, algunas partidas suben ({subidas}). La constructora compara las ofertas con sus cantidades: el precio unitario manda, pero deja escrito en «Comentarios» que la cantidad real es mayor para no comerte la diferencia en obra."},
        {'titulo': 'Garantía y postventa', 'texto': 'Durante el año de garantía habrá visitas (ajuste de cámaras, discos, configuraciones de TV). Reserva entre un 1 % y un 2 % para ello; no está en el precio.'},
        {'titulo': 'Herramienta propia', 'texto': 'No se incluye alquiler de fusionadora de fibra ni de certificador de cableado: se suponen propios, como el resto de herramienta (crimpadoras, comprobadores, escaleras, taladros). Si no los tienes, pide presupuesto de alquiler (como referencia orientativa, unos 90-100 €/día la fusionadora y 150-170 €/día el certificador); el certificador debe tener la calibración en vigor para que el certificado valga.'},
        {'titulo': 'Coordinación con el otro edificio', 'texto': f"Este presupuesto ({bid.upper()}) y el de {otro} comparten obra: si te adjudican los dos, el plazo y las furgonetas se pueden compartir y bajar algo el precio. Aquí se calculan por separado."},
    ]

    notas_materiales = [
        {'titulo': 'Riesgo de precio de Dahua', 'texto': 'Todos los equipos Dahua salen con el mismo descuento de un 35 % sobre su precio habitual, que puede ser una promoción. Si vuelven a su precio, el coste sube del orden de 33.700 € entre los dos edificios, y la volatilidad del 3 % solo cubre unos 8.600 €. Por eso la oferta limita su precio a la validez (ver «Validez» en la ficha del cliente). Confirma el precio con el distribuidor antes de firmar.'},
        {'titulo': 'Precios a confirmar al comprar', 'texto': ' '.join(confirmar) if confirmar else 'Ninguno.'},
        {'titulo': 'Keystone en las tomas de X5', 'texto': 'La hoja de X5 pide conectores con certificación ETL (Openetics 5854). El keystone WP presupuestado no la acredita en su ficha de tienda: si la DF la exige, hay que pedir el Openetics 5854 a un distribuidor (no tiene precio público).'},
        {'titulo': 'Posible ahorro en el tubo', 'texto': 'El tubo libre de halógenos de 750 N se presupuesta a 1,03 €/m (Grupo Elektra). Si un distribuidor lo da a 0,75 €/m o menos, se ahorran unos 3.700 € entre los dos edificios; no se ha aplicado porque no hay precio publicado que lo respalde.'},
        {'titulo': 'Precios', 'texto': f"PVP = precio de tarifa o de tienda online sin IVA, con enlace al producto; se comprobaron todos los enlaces el 09/12/2026 (columna «Precio web»). Neto = PVP menos el descuento de instalador estimado por marca (del 5 % al 75 %), que las webs públicas no muestran: confírmalo con tus distribuidores antes de cerrar, porque si se compra todo al precio de la web el material de este edificio cuesta unos {sobre_txt} € más. Donde se ha encontrado un proveedor más barato, va en la columna «Oferta» con su enlace. A todo el material se le suma un 3 % de volatilidad (subidas de precio entre la oferta y la compra), ajustable con su control."},
        {'titulo': 'Envases y cortes mínimos', 'texto': 'El cable Cat.6A va en cajas de 305 m o bobinas de 500 m, la bandeja en tramos de 3 m, la fibra en bobinas, las fijaciones en envases de 50. Siempre sobra algo que se paga: se aplica un 3 % de mermas al material que se vende por metro (cable, tubo, bandeja y fibra), no el sobrante de envase. Se ajusta con el control de mermas.'},
        {'titulo': 'Portes y pedidos mínimos', 'texto': 'Los pedidos pequeños o urgentes llevan portes. Se incluyen unos portes en el capítulo 10; los pedidos urgentes por imprevistos no.'},
        {'titulo': 'Plazos de entrega', 'texto': 'La electrónica Cisco y algunos equipos Dahua pueden tardar de 4 a 8 semanas. Pídelos con tiempo: un retraso por material puede acarrear penalizaciones de la constructora.'},
        {'titulo': 'Cuotas mensuales que no están en el precio', 'texto': 'La central Ajax Hub 2 (4G) necesita una tarjeta SIM de datos y, si se conecta a una central receptora de alarmas (CRA), una cuota mensual. Son del cliente final: déjalo claro por escrito.'},
        {'titulo': 'Licencias de software', 'texto': 'Las licencias DSS Pro de Dahua son por canal de vídeo y por dispositivo. Si la propiedad añade cámaras o videoporteros, cada uno lleva su licencia.'},
        {'titulo': 'Discos y grabación', 'texto': 'La capacidad de disco se ha calculado para 2 Mbps por cámara. Si la propiedad pide grabar a más calidad o más días (la AEPD permite hasta 30), hacen falta discos de mayor capacidad.'},
        {'titulo': 'Repuestos', 'texto': 'No se incluye stock de repuesto (cámaras, discos, SFP). Para una obra de este tamaño conviene tener 1 o 2 unidades de cada equipo crítico, sobre todo durante la puesta en marcha.'},
        {'titulo': 'Residuos y embalajes', 'texto': 'Cajas de cámaras, bobinas vacías y palés generan mucho volumen. Si la constructora no deja usar sus contenedores, retirarlos es un coste más.'},
    ]
    return {'notasCliente': notas_cliente, 'notasDesglose': notas_desglose, 'notasMateriales': notas_materiales,
            'notas': [n['titulo'] + '. ' + n['texto'] for n in notas_cliente]}
