"""Construye los presupuestos L5 (Hotel Labastida 5) y X5 (Residencia Xaudaró 5).

Uso:  python _fuentes/construir_presupuestos.py   (desde la carpeta del cliente o desde cualquier sitio)

Entrada:
  - Las mediciones de la constructora (solicitudes de oferta L5 y X5), ya
    transcritas aquí partida a partida con su código y medición original.
  - catalogo_precios.json: precio, enlace y proveedor de cada suministro
    (investigado en internet, diciembre 2026). Si falta un artículo, se usa
    el precio estimado de este archivo y se marca como estimado.

Salida:
  - l5/partidas/l5.json, x5/partidas/x5.json y el índice de cada carpeta.

Criterios:
  - Cada partida conserva el código y la medición de la constructora
    (old_id y cant_original). Si la medición está mal, la cantidad usada es
    la revisada (cant) y el motivo queda escrito (motivo).
  - El precio de cada partida sale de su descompuesto (materiales, mano de
    obra y medios), con los rendimientos de este archivo, sin recortes: las
    mermas (config.mermas, 3 %) se aplican aparte y solo al material que se
    vende por longitud (mat_lineal), y la volatilidad (config.volatilidad,
    3 %) a todo el material. La web, el Excel y las solicitudes aplican la
    misma regla, así la hoja de materiales y el desglose cuadran al céntimo.
  - Partidas opcionales o suprimidas: oculto = True (se ven en el desglose,
    no suman).
"""
import json
import math
import os
from decimal import Decimal, ROUND_HALF_UP


def r2(x):
    """Redondeo a céntimos como ROUND de Excel (mitades hacia arriba), para que web y Excel cuadren."""
    # round(x, 9) quita el ruido de coma flotante (6,8149999… → 6,815), como hace Excel con sus 15 cifras
    return float(Decimal(repr(round(x, 9))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))

FUENTES = os.path.dirname(os.path.abspath(__file__))
AQUI = os.path.dirname(FUENTES)   # carpeta del cliente (contiene l5/ y x5/)

# =====================================================================
# CATÁLOGO DE SUMINISTROS
# clave: (descripción, ud, pvp estimado, descuento instalador estimado, proveedor por defecto)
# Los datos reales (precio, url, proveedor) se cargan de catalogo_precios.json.
# =====================================================================
CAT = {
    # --- Mano de obra (coste empresa por hora, Madrid 2026) ---
    'MO01': ('Técnico instalador de telecomunicaciones (oficial 1ª)', 'h', 27.0, 0, ''),
    'MO02': ('Auxiliar de instalaciones de telecomunicaciones', 'h', 21.0, 0, ''),
    # --- Canalización y tierras (Saltoki) ---
    'E01': ('Cable de cobre desnudo 50 mm²', 'm', 9.0, 0.35, 'Saltoki'),
    'E02': ('Cable RV-K 0,6/1 kV 1x16 mm²', 'm', 4.2, 0.35, 'Saltoki'),
    'E03A': ('Pica de toma de tierra de cobre 2 m', 'ud', 9.0, 0.05, ''),
    'E03G': ('Grapa para pica de toma de tierra', 'ud', 1.2, 0.05, ''),
    'E03B': ('Caja de puente de prueba de tierra', 'ud', 18.0, 0.05, ''),
    'E04': ('Bandeja de rejilla PEMSA Rejiband 100x100 electrocincada (EZ)', 'm', 13.0, 0.50, 'Saltoki'),
    'E05': ('Bandeja de rejilla PEMSA Rejiband 200x100 electrocincada (EZ)', 'm', 18.0, 0.50, 'Saltoki'),
    'E06': ('Bandeja de rejilla PEMSA Rejiband 300x100 electrocincada (EZ)', 'm', 23.0, 0.50, 'Saltoki'),
    'E07': ('Bandeja de rejilla PEMSA Rejiband 400x100 electrocincada (EZ)', 'm', 29.0, 0.50, 'Saltoki'),
    'E08': ('Bandeja de rejilla PEMSA Rejiband 500x100 electrocincada (EZ)', 'm', 35.0, 0.50, 'Saltoki'),
    'E09': ('Soporte de suspensión para Rejiband', 'ud', 7.0, 0.45, ''),
    'E09B': ('Varilla roscada M10 de 1 m', 'ud', 6.0, 0.40, ''),
    'E09C': ('Suspensión Omega S-PLUS para Rejiband de 300 mm', 'ud', 20.0, 0.75, ''),
    'E09D': ('Suspensión Omega S-PLUS para Rejiband de 400 mm', 'ud', 26.0, 0.75, ''),
    'E09E': ('Suspensión Omega S-PLUS para Rejiband de 500 mm', 'ud', 30.0, 0.75, ''),
    'E10': ('Cable de cobre desnudo 6 mm² (tierra de bandeja)', 'm', 1.4, 0.35, 'Saltoki'),
    'E11': ('Tubo corrugado reforzado libre de halógenos M25', 'm', 1.1, 0.40, 'Saltoki'),
    'E12': ('Caja de empotrar universal para mecanismo', 'ud', 0.8, 0.35, 'Saltoki'),
    'E13A': ('Toma RJ45 Cat.6A NEW UNICA', 'ud', 11.0, 0.05, ''),
    'E13B': ('Bastidor NEW UNICA 1 elemento', 'ud', 2.0, 0.45, ''),
    'E13C': ('Marco NEW UNICA 1 elemento', 'ud', 6.0, 0.45, ''),
    'E14A': ('Toma TV+FM/SAT separada Televés 5226', 'ud', 9.0, 0.40, ''),
    'E14B': ('Carátula R-TV/SAT NEW UNICA', 'ud', 6.0, 0.45, ''),
    'E15': ('Cable coaxial Televés T100 libre de halógenos', 'm', 1.2, 0.35, 'Saltoki'),
    'E16': ('Conector F de compresión para cable T100', 'ud', 0.8, 0.35, 'Saltoki'),
    'E17': ('Cable apantallado J-H(St)H 4x2x0,8 libre de halógenos', 'm', 2.0, 0.40, 'Saltoki'),
    'E18': ('Cable apantallado J-H(St)H 2x2x0,6 libre de halógenos', 'm', 1.2, 0.40, 'Saltoki'),
    'E19': ('Cable RZ1-K 0,6/1 kV 3x2,5 mm²', 'm', 2.4, 0.40, 'Saltoki'),
    'E20': ('Cable Cat.6A U/UTP LSZH 4 pares (Openetics 0850C o equivalente)', 'm', 1.6, 0.35, 'Saltoki'),
    'E21': ('Pequeño material de instalación (bridas, tacos, tornillería, etiquetas)', 'ud', 1.0, 0, ''),
    'E22': ('Masilla intumescente para sellado cortafuegos de pasos de forjado (cartucho 310 ml)', 'ud', 22.0, 0.30, 'Saltoki'),
    'E23': ('Soporte de pared VESA para monitor de 32"', 'ud', 35.0, 0.15, ''),
    # --- Cableado estructurado Openetics ---
    'B01': ('Cable de fibra OS2 24 fibras monomodo armado G657A2 LSZH', 'm', 5.0, 0.35, 'Openetics'),
    'B02': ('Cable de fibra OS2 8 fibras monomodo armado (Openetics 05212)', 'm', 2.8, 0.35, 'Openetics'),
    'B03': ('Cable de fibra OM4 8 fibras interior armado dieléctrico (Openetics 05152)', 'm', 3.4, 0.35, 'Openetics'),
    'B04': ('Conector keystone RJ45 Cat.6A UTP tool-less (Openetics 5854)', 'ud', 9.5, 0.35, 'Openetics'),
    'B05A': ('Placa 45x45 para 1 keystone', 'ud', 1.0, 0.0, ''),
    'B05B': ('Marco para módulos de 45 mm', 'ud', 2.0, 0.0, ''),
    'B06': ('Caja de superficie 45x45', 'ud', 4.5, 0.35, 'Openetics'),
    'B07': ('Conector RJ45 Cat.6A IP67 con tapa', 'ud', 8.0, 0.0, ''),
    'B07B': ('Caja estanca de superficie', 'ud', 1.0, 0.0, ''),
    'B08': ('Latiguillo Cat.6A U/UTP LSZH 2 m (interior)', 'ud', 7.0, 0.35, 'Openetics'),
    'B09': ('Latiguillo Cat.6A de exterior', 'ud', 5.0, 0.0, ''),
    'B09K': ('Tapa IP67 roscada para conector RJ45', 'ud', 2.5, 0.0, ''),
    'B10': ('Latiguillo Cat.6A U/UTP LSZH 1 m (parcheo en rack)', 'ud', 5.5, 0.35, 'Openetics'),
    'B11': ('Pigtail OS2 9/125 LC 1 m (Openetics 50567)', 'ud', 4.5, 0.35, 'Openetics'),
    'B12': ('Pigtail OM4 50/125 LC/UPC LSZH 1 m (Openetics 50575)', 'ud', 5.5, 0.35, 'Openetics'),
    'B13': ('Adaptador OM4 LC/PC dúplex con aletas (Openetics 5493)', 'ud', 5.0, 0.35, 'Openetics'),
    'B14': ('Adaptador OS2 LC/UPC dúplex con aletas', 'ud', 4.5, 0.35, 'Openetics'),
    'B15': ('Panel de fibra 19" 1U para 12 LC dúplex con bandeja extraíble (Openetics 50402)', 'ud', 60.0, 0.35, 'Openetics'),
    'B16': ('Panel de parcheo 19" 1U 24 puertos Cat.6A para keystone (Openetics 05614)', 'ud', 40.0, 0.35, 'Openetics'),
    'B17': ('Pasahilos 19" 1U (Openetics 5526)', 'ud', 14.0, 0.35, 'Openetics'),
    'B18': ('Protector de empalme por fusión 60 mm', 'ud', 0.3, 0.20, ''),
    'B19': ('Armario rack de suelo 19" 42U 800x1000 (Openetics 4281DPDP)', 'ud', 1050.0, 0.35, 'Openetics'),
    'B20': ('Armario rack de suelo 19" 42U 800x800', 'ud', 900.0, 0.35, 'Openetics'),
    'B21': ('PDU regleta 19" 8 schuko con interruptor (Openetics 02397)', 'ud', 50.0, 0.35, 'Openetics'),
    'B22': ('Conjunto de fijación para rack: tuerca enjaulada, tornillo y arandela (Openetics 2352, envase 50)', 'ud', 0.40, 0.35, 'Openetics'),
    'B23': ('Sistema de autocierre 13 mm negro, rollo 25 m (Openetics 8400)', 'ud', 16.0, 0.35, 'Openetics'),
    'B24': ('Bandeja fija 1U con 4 soportes para rack de 800 mm (Openetics 2555)', 'ud', 30.0, 0.35, 'Openetics'),
    'B25': ('Bandeja regulable con 4 soportes para rack de 1000 mm (Openetics 2553)', 'ud', 42.0, 0.35, 'Openetics'),
    'B26': ('Conjunto de montaje en batería Smart Rack Pack (Openetics 2560)', 'ud', 28.0, 0.35, 'Openetics'),
    'B27': ('Conector RJ45 macho Cat.6A de campo (sin herramienta) para cámara', 'ud', 10.0, 0.25, ''),
    # --- CCTV y videoportero Dahua ---
    'C02': ('Grabador NVR Dahua DHI-NVR5864-EI2, 64 canales 4K, 8 discos', 'ud', 1150.0, 0.20, ''),
    'C03': ('Disco Seagate SkyHawk 4 TB para videovigilancia (ST4000VX016)', 'ud', 110.0, 0.10, ''),
    'C04': ('Switch de agregación Dahua S5436-24GF8GT4XF (24 SFP, 8 RJ45, 4 SFP+)', 'ud', 1250.0, 0.20, ''),
    'C05': ('Switch PoE Dahua PFS4226-24ET-360-V3', 'ud', 340.0, 0.20, ''),
    'C06': ('Módulo SFP Dahua GSFP-1310T-20-SMF (BiDi monomodo 20 km)', 'ud', 38.0, 0.20, ''),
    'C07': ('Módulo SFP Dahua GSFP-1310R-20-SMF (BiDi monomodo 20 km)', 'ud', 38.0, 0.20, ''),
    'C09': ('Cámara bullet Dahua IPC-HFW3441T-ZS-S2 4 MP', 'ud', 215.0, 0.20, ''),
    'C10': ('Cámara domo Dahua IPC-HDBW3441R-ZS-S2 4 MP', 'ud', 205.0, 0.20, ''),
    'C11': ('Cámara domo Dahua IPC-HDBW5442E-ZE 4 MP WizMind', 'ud', 330.0, 0.20, ''),
    'C12': ('Kit videoportero IP 2 hilos Dahua KTD01L(S)', 'ud', 340.0, 0.20, ''),
    'C13': ('Placa exterior Dahua VTO2202F-P-S3', 'ud', 145.0, 0.20, ''),
    'C14': ('Caja de superficie Dahua VTM115', 'ud', 16.0, 0.20, ''),
    'C15': ('Licencia base Dahua DSS Pro V8 vídeo (DSSPro8-Video-Base)', 'ud', 900.0, 0.15, ''),
    'C16': ('Licencia Dahua DSS Pro V8 1 canal de vídeo (DSSPro8-Video-License)', 'ud', 30.0, 0.15, ''),
    'C17': ('Licencia base Dahua DSS Pro V8 control de accesos (DSSPro8-Door-Base)', 'ud', 400.0, 0.15, ''),
    'C18': ('Licencia Dahua DSS Pro V8 1 videoportero (DSSPro8-VDP-License)', 'ud', 25.0, 0.15, ''),
    'C19': ('Servidor rack HPE ProLiant DL360 Gen11, Xeon Silver 4510 (12 núcleos), 64 GB', 'ud', 4500.0, 0.15, ''),
    'C19C': ('Kit de raíles para montar el servidor en rack', 'ud', 300.0, 0, ''),
    'C19B': ('Licencia Microsoft Windows Server 2022 Standard (16 núcleos)', 'ud', 1050.0, 0.10, ''),
    'C20': ('Estación cliente PC Windows 11 Pro con gráfica de 4 salidas', 'ud', 1300.0, 0.10, ''),
    'C21': ('Decodificador Dahua NVD0405DU-2I-8K (4 salidas HDMI)', 'ud', 1379.59, 0.0, 'Orbita Digital'),
    'C22': ('Monitor Dahua LM32-F200N 31,5" Full HD IPS', 'ud', 330.0, 0.20, ''),
    'C23': ('Soporte de pared Dahua PFB203W-B para cámara domo', 'ud', 9.0, 0.20, ''),
    'C23B': ('Caja de conexiones Dahua PFA137 para domo', 'ud', 6.0, 0.20, ''),
    # --- Red, SAI y seguridad ---
    'D01': ('Switch Cisco Catalyst C1300-48MGP-4X', 'ud', 3300.0, 0.15, ''),
    'D02': ('Switch Cisco Catalyst C1300-12XS', 'ud', 1700.0, 0.15, ''),
    'D02X': ('Switch Cisco Catalyst C1300-24XS', 'ud', 2096.0, 0.05, ''),
    'D03': ('Módulo Cisco SFP-10G-SR', 'ud', 130.0, 0.15, ''),
    'D04': ('Soporte de rack Cisco RCKMNT-CMPCT-1K=', 'ud', 60.0, 0.15, ''),
    'D05': ('Router MikroTik CCR2116-12G-4S+', 'ud', 1050.0, 0.10, ''),
    'D06': ('Módulo MikroTik S+85DLC03D (10G SR multimodo)', 'ud', 26.0, 0.10, ''),
    'D07': ('SAI Salicru SLC-3000-TWIN RT3 (3 kVA / 3 kW, rack 2U)', 'ud', 1400.0, 0.30, ''),
    'D08': ('SAI Salicru SLC-10000-TWIN PRO2 (10 kVA, FP 1)', 'ud', 4300.0, 0.30, ''),
    'D09': ('Tarjeta SNMP Salicru GX5 CS141MINI (663AA002207)', 'ud', 340.0, 0.30, ''),
    'D10': ('Ajax Hub 2 (4G) negro', 'ud', 255.0, 0.20, ''),
    'D11': ('Ajax KeyPad Plus negro', 'ud', 95.0, 0.20, ''),
    'D12': ('Ajax DoorProtect Plus negro', 'ud', 55.0, 0.20, ''),
    'D13': ('Ajax MotionProtect negro', 'ud', 45.0, 0.20, ''),
    'D14': ('Ajax SpaceControl negro', 'ud', 25.0, 0.20, ''),
    'D15': ('Ajax StreetSiren negra', 'ud', 110.0, 0.20, ''),
    'D16': ('Ajax Tag, 3 llaveros', 'ud', 25.0, 0.20, ''),
    'D17': ('Ajax ReX 2 repetidor de señal', 'ud', 150.0, 0.20, ''),
    # --- TV, IPTV ---
    'T01': ('Antena UHF Ekselans EK BLUE (LTE2, filtro 5G)', 'ud', 38.0, 0.30, ''),
    'T02': ('Antena FM circular Ekselans FM IN', 'ud', 14.0, 0.30, ''),
    'T03': ('Antena DAB Ekselans DAB IN', 'ud', 14.0, 0.30, ''),
    'T04A': ('Mástil Televés 3010 de 3 m', 'ud', 30.0, 0.05, ''),
    'T04B': ('Herraje Televés 3029 para torre 180', 'ud', 36.0, 0.05, ''),
    'T04C': ('Tramo intermedio torre 180 Televés 3031', 'ud', 200.0, 0.05, ''),
    'T04D': ('Tramo superior torre 180 Televés 3032', 'ud', 200.0, 0.05, ''),
    'T04E': ('Base torre 180 Televés 3038', 'ud', 43.0, 0.05, ''),
    'T05A': ('Amplificador Televés T12 FM 508212', 'ud', 115.0, 0.35, 'Saltoki'),
    'T05B': ('Amplificador Televés T12 DAB 509912', 'ud', 115.0, 0.35, 'Saltoki'),
    'T05C': ('Amplificador monocanal Televés T12 UHF 509812', 'ud', 110.0, 0.35, 'Saltoki'),
    'T05D': ('Fuente de alimentación Televés T12 60 W 549812', 'ud', 165.0, 0.35, 'Saltoki'),
    'T05E': ('Cofre mural Televés para 1 fuente y 14 módulos T12', 'ud', 165.0, 0.35, 'Saltoki'),
    'T06': ('Multiswitch Ekselans MS QCF 916 (9 entradas, 16 salidas)', 'ud', 230.0, 0.30, ''),
    'T08': ('Fuente Ekselans FA 2600P 12 V 2600 mA', 'ud', 28.0, 0.30, ''),
    'T10': ('Chasis rack Ekselans CHR TR (5 módulos + fuente)', 'ud', 160.0, 0.30, ''),
    'T11': ('Fuente modular Ekselans FA 524 KEY', 'ud', 260.0, 0.30, ''),
    'T12': ('Transmodulador Ekselans CM 8SH-TC (DVB-S/S2 a COFDM/QAM)', 'ud', 1350.0, 0.30, ''),
    'T13': ('Transmodulador Ekselans CM 8TC-IP (DVB-T/T2/C a IP)', 'ud', 1450.0, 0.30, ''),
    'T14': ('Transmodulador Ekselans 1 entrada 4 sintonizadores DVB-T/T2/C con 2 CI a IP', 'ud', 1250.0, 0.30, ''),
    'T15': ('Transmodulador Ekselans CM 8SH-IP (DVB-S/S2 a IP)', 'ud', 1450.0, 0.30, ''),
    'T16': ('Transmodulador Ekselans CM 8S 2CI-IP (DVB-S/S2/S2X con 2 CI a IP)', 'ud', 1750.0, 0.30, ''),
    'T17': ('Conector F macho roscado Ekselans CFR 6 EK', 'ud', 0.35, 0.30, ''),
    'T18': ('Carga terminal F 75 ohm Ekselans CF 2150', 'ud', 0.6, 0.30, ''),
    'T19': ('Repartidor 2 salidas Ekselans RF 12', 'ud', 3.5, 0.30, ''),
    'T20A': ('Antena parabólica offset 82 cm Ekselans ODS 82-1 (021047)', 'ud', 48.0, 0.30, ''),
    'T20B': ('Soporte de pared Ekselans SP 40F', 'ud', 16.0, 0.30, ''),
    'T20C': ('LNB quattro Ekselans DRO 44 G', 'ud', 32.0, 0.30, ''),
    'T21': ('Derivador de planta 4 salidas', 'ud', 9.0, 0.30, 'Saltoki'),
    # --- Llamada de aseos accesibles (Zettler Medicall 800) ---
    'T22A': ('Zettler Medicall 800 display de supervisión 138.3101S', 'ud', 680.0, 0.25, ''),
    'T22B': ('Zettler Medicall 800 caja de programación LON 700.021', 'ud', 125.0, 0.25, ''),
    'T22C': ('Zettler Medicall 800 cable de programación LON 700.022', 'ud', 65.0, 0.25, ''),
    'T22D': ('Zettler Medicall 800 cuadro de pasillo 4 LED 138.4050S', 'ud', 230.0, 0.25, ''),
    'T22E': ('Zettler Medicall 800 pulsador de tirón WC 127.8601S', 'ud', 115.0, 0.25, ''),
    'T22F': ('Zettler Medicall 800 presencia y anulación 127.8110S', 'ud', 100.0, 0.25, ''),
    'T22G': ('Zettler fuente de alimentación 230 Vca/27 Vcc 9 A 015.070', 'ud', 490.0, 0.25, ''),
    'T23': ('Batería Power Sonic PS-12120 12 V 12 Ah', 'ud', 40.0, 0.20, 'Saltoki'),
    # --- Semaforización ---
    'T24': ('Semáforo LED rojo/verde IP65 para aparcamiento', 'ud', 160.0, 0.15, ''),
    'T25': ('Cuadro de maniobra programable para semáforos de rampa', 'ud', 950.0, 0.15, ''),
    'T25B': ('Caja estanca IP66 para el cuadro de semáforos', 'ud', 66.0, 0.0, ''),
    'T26': ('Detector de lazo magnético', 'ud', 120.0, 0.0, ''),
    'T26B': ('Espira inductiva precableada para detector de lazo', 'ud', 30.0, 0.0, ''),
    'SUB01': ('Corte de pavimento, colocación y sellado de lazo inductivo (subcontrata)', 'ud', 190.0, 0, ''),
    # --- Medios auxiliares, alquileres y servicios ---
    'MQ01': ('Alquiler de fusionadora de fibra óptica', 'día', 95.0, 0, ''),
    'MQ02': ('Alquiler de certificador de cableado Cat.6A y fibra (tipo Fluke Versiv)', 'día', 160.0, 0, ''),
    'S03': ('Alquiler de furgoneta de carga mediana (larga duración)', 'mes', 780.0, 0, ''),
    'S04': ('Combustible y aparcamiento de furgoneta en Madrid', 'mes', 205.0, 0, ''),
    'S05': ('Portes de material desde distribuidor a obra', 'ud', 60.0, 0, ''),
    'LEG01': ('Legalización: honorarios de ingeniero, visado colegial y tasas', 'ud', 1900.0, 0, ''),
}

# Suministros cuyo modelo cambia respecto a la medición original
CAMBIOS = {
    'C02': ('NVR Dahua NVR5432-16P-I (32 canales, 16 PoE, 4 discos)',
            'Un NVR de 32 canales no puede grabar todas las cámaras medidas.'),
    'C03': ('HDD SATA 4TB Seagate SATA4000SV35 SKYHAWK',
            'La referencia SATA4000SV35 no existe en el catálogo de Seagate; el SkyHawk de 4 TB es el ST4000VX016.'),
    'B20': ('RACK DE 19", 42U 2000x800x800 OPENETICS REF: 4281DPDP',
            'La referencia 4281DPDP corresponde al rack de fondo 1000 mm, no al de 800 mm.'),
    'D02X': ('Switch Cisco C1300-12XS (título de la medición; la descripción pide el C1300-24XS)',
             'Se oferta el C1300-24XS que pide la descripción de la medición.'),
    'C20': ('Estación cliente Windows 10 PRO con 4 monitores',
            'Windows 10 está fuera de soporte desde octubre de 2025.'),
    'C04': ('Switch Dahua PFS5936-24GF8GT4XF',
            'Modelo descatalogado; el S5436-24GF8GT4XF es su sustituto con los mismos puertos.'),
    'C05': ('Switch PoE Dahua PFS4226-24ET-360',
            'Versión vigente del mismo modelo (-V3).'),
    'C13': ('Estación exterior Dahua VTO2202F-P-S2',
            'Sustituida por la versión S3, que no trae caja de superficie (va en la partida VTM115).'),
    'C19': ('Servidor 4U 12 cores marca DAHUA modelo ADVANCE-SERVER-R3',
            'El ADVANCE-SERVER-R3 ya no se fabrica. Se cambia por un servidor actual de 12 núcleos montado en rack.'),
    'C21': ('Decodificador Dahua NVD1805DH-4I-4K',
            'El NVD1805DH-4I-4K es un decodificador de 18 salidas HDMI para videowall y solo hay 4 monitores; además no tiene precio en Europa. El NVD0405DU-2I-8K da 4 salidas.'),
    'C22': ('Monitor Dahua LM32-S200 32" FHD',
            'El LM32-S200 no se encuentra a la venta en España; el LM32-F200N es el monitor Dahua de 32" disponible.'),
    'B01': ('Manguera 24 fibras monomodo armado metálico OS2 G657A2 (OPENET)',
            'Openetics no fabrica cable armado OS2 de 24 fibras G-657A2; su armado de 24 fibras es el 05245 (G-652, LSZH B2ca).'),
    'B02': ('Manguera 8 fibras monomodo armado OS2 — REF: 05212',
            'La referencia 05212 es un cable dieléctrico (sin armadura) y la descripción pide armado metálico: se toma el armado 05242.'),
    'B03': ('Cable 8 f.o. OM4 interior — REF: 05152',
            'El 05152 ya no figura en el catálogo 2026 de Openetics; su sucesor es el 05222.'),
    'B25': ('Bandeja regulable con 4 soportes para rack de 1000 mm — REF: 2553',
            'La 2553 ya no figura en el catálogo 2026 de Openetics; la sustituye la 2565.'),
    'B26': ('Conjunto montaje en batería para Smart Rack Pack — REF: 2560',
            'La referencia 2560 no existe en los catálogos 2025 y 2026 de Openetics: hay que pedir la correcta al distribuidor.'),
    'D07': ('SAI Salicru SLC 3000 TWIN RT2',
            'El RT2 está descatalogado; el SLC-3000-TWIN RT3 es su sustituto (3 kVA / 3 kW, Ethernet de serie).'),
    'T01': ('Antena Televés Ellipse UHF (CH21-CH48)', 'Equivalente Ekselans admitido («o equivalente»), mismo fabricante que la cabecera IPTV.'),
    'T02': ('Antena FM circular (Televés / Ekselans FM IN) + antena DAB (Televés / Ekselans DAB IN): 2 antenas',
            'Una sola antena combinada FM + DAB de Ekselans sustituye a las dos y tiene precio público (las FM IN y DAB IN no).'),
    'E02': ('Cable RV-K 0,6/1 kV (línea principal de tierra)',
            'Hotel y residencia son locales de pública concurrencia (ITC-BT-28): se usa RZ1-K, la versión libre de halógenos del RV-K.'),
    'T05A': ('Amplificadores Televés T12 FM 508212 y DAB 509912',
             'El 508212 está descatalogado y el 509912 ya no figura en la serie T12: el módulo vigente es el 509012, que amplifica FM y DAB a la vez.'),
}


def cargar_precios():
    ruta = os.path.join(FUENTES, 'catalogo_precios.json')
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


PRECIOS = cargar_precios()
# Plantilla de búsqueda de Saltoki (se fija al conocer su formato); vacía = búsqueda web
SALTOKI_BUSQUEDA = ''


def material(clave):
    desc, ud, pvp_est, dto_est, prov = CAT[clave]
    p = PRECIOS.get(clave, {})
    pvp = p.get('pvp', pvp_est)
    neto = p.get('neto')
    if neto is None:
        neto = round(pvp * (1 - p.get('descuento', dto_est)), 2)
    # 03/12/2026 - Solo fichas de producto comprobadas, con precio visible.
    # Nunca categorías, búsquedas ni fichas de fabricante sin precio: si no hay
    # ficha, el artículo va sin enlace y con el motivo.
    url = p.get('url', '')
    proveedor = p.get('proveedor') or prov
    proveedor = {'tdtprofesional.com': 'TDT Profesional', 'pccomponentes.com': 'PcComponentes'}.get(proveedor, proveedor)
    busqueda = False
    return {
        'desc': p.get('desc', desc),
        'ud': ud,
        'pvp': round(pvp, 2),
        'precio': round(neto, 2),
        'url': url,
        'busqueda': busqueda,
        'proveedor': proveedor,
        'ref_proveedor': p.get('ref', ''),
        'estimado': clave not in PRECIOS or p.get('estimado', False),
        'sin_ficha': '' if url else (p.get('sin_ficha') or ('Partida alzada: no es un producto concreto.' if clave == 'E21' else 'Servicio: no tiene ficha de producto.')),
        'nombre_original': p.get('nombre_original', ''),
        'motivo_cambio': p.get('motivo_cambio', ''),
        'web': p.get('web'),
        'oferta': p.get('oferta'),
    }


# =====================================================================
# PARTIDAS
# r(): recurso del descompuesto -> (clave, rendimiento)
# P(): partida
# =====================================================================

def P(cap, orden, codigo, ud, titulo, cant_orig, rec, cant=None, motivo=None, nueva=False,
      titulo_original=None, oculto=False, etiqueta=None, nota=None, desc=None, long_desc=None):
    return dict(cap=cap, orden=orden, codigo=codigo, ud=ud, titulo=titulo, cant_orig=cant_orig,
                cant=cant_orig if cant is None else cant, rec=rec, motivo=motivo, nueva=nueva,
                titulo_original=titulo_original, oculto=oculto, etiqueta=etiqueta, nota=nota,
                desc=desc, long_desc=long_desc)


# Margen del 18 % (GG 15 % + BI 3 %) en estos capítulos, a petición del cliente (10/12/2026);
# el resto sigue con el 25 %. bi_modifier = puntos que se suman al BI general (10 %).
MARGEN_CAP = {'03': -7, '06': -7, '07': -7, '08': -7}

CAPITULOS = {
    '01': 'Canalización y puesta a tierra',
    '02': 'Red de cableado estructurado',
    '03': 'Electrónica de red',
    '04': 'Armarios y conexionado',
    '05': 'Legalización y certificación',
    '06': 'CCTV, interfonía y seguridad',
    '07': 'Televisión e IPTV',
    '08': 'Llamada de aseos accesibles',
    '09': 'Semaforización de aparcamiento',
    '10': 'Medios auxiliares, transporte y vehículos',
}


def partidas_comunes(E):
    """E: diccionario con las mediciones y datos propios de cada edificio."""
    L = []
    a = L.append
    # ---------------- 01 CANALIZACIÓN ----------------
    a(P('01', '2.3.1.4', '3d3tt16.01.04', 'ud', 'Puesta a tierra de la instalación de comunicaciones', 1,
        [('E01', 25), ('E02', 20), ('E03A', 2), ('E03G', 2), ('E03B', 2), ('E21', 10), ('MO01', 8), ('MO02', 8)],
        motivo='La medición pide la línea principal de tierra en cable RV-K. El hotel y la residencia son locales de pública concurrencia (ITC-BT-28): sus cables deben ser no propagadores del incendio y de baja emisión de humos, así que se pone RZ1-K, la versión libre de halógenos del mismo cable (0,6/1 kV).',
        long_desc='Conductor de cobre desnudo de 50 mm², línea principal RZ1-K 0,6/1 kV de 16 mm² (libre de halógenos, en lugar del RV-K de la medición), electrodo de puesta a tierra según configuración UNESA, 2 puentes de comprobación y cajas de seccionamiento, accesorios de unión, fijación y montaje; instalada.'))
    # Soporte de suspensión según el ancho (fichas PEMSA): la suspensión central vale de 100 a 200 mm;
    # de 300 a 500 mm, Omega S-PLUS, con una varilla hasta 300 mm y con dos en 400 y 500.
    SOPORTE = {'100': ('E09', 1), '200': ('E09', 1), '300': ('E09C', 1), '400': ('E09D', 2), '500': ('E09E', 2)}
    for (orden, codigo, ancho, clave, mo) in E['bandejas']:
        sop, varillas = SOPORTE[ancho]
        tipo_sop = 'suspensión central con una varilla roscada M10' if sop == 'E09' else ('suspensión Omega S-PLUS con ' + ('una varilla roscada M10' if varillas == 1 else 'dos varillas roscadas M10'))
        a(P('01', orden, codigo, 'm', f'Bandeja de rejilla Rejiband {ancho}x100', E['bandeja_' + ancho],
            [(clave, 1), (sop, 0.7), ('E09B', 0.7 * varillas), ('E10', 1), ('E21', 0.6 if varillas == 1 else 0.9), ('MO01', mo), ('MO02', mo)],
            motivo=(None if sop == 'E09' else f'El soporte de suspensión central de PEMSA solo vale para bandejas de 100 a 200 mm: para {ancho} mm se pone la suspensión Omega S-PLUS de su ancho' + (', que se cuelga de dos varillas.' if varillas == 2 else ', con una varilla central.')),
            long_desc=f'Bandeja de rejilla tipo REJIBAND (PEMSA o equivalente) {ancho}x100 con parte proporcional de accesorios y soportes cada 1,5 m ({tipo_sop}, tacos y fijaciones), incluso cable desnudo de cobre de 6 mm² para puesta a tierra; instalada.'))
    a(P('01', E['punto_orden'], '3d3tt16.01.09', 'ud', 'Punto de canalización de comunicaciones', E['puntos'],
        [('E11', 8), ('E21', 0.5), ('MO01', 0.1), ('MO02', 0.35)],
        motivo='La medición incluye aquí «cajas de empotrar», pero la caja de cada toma ya está en su propia partida: la toma de habitación (NEW UNICA) la incluye, la toma en caja de mecanismos usa la caja del capítulo de electricidad y las tomas de superficie y las estancas llevan su caja. Se quita de aquí para no pagarla dos veces.',
        long_desc='Punto de canalización para una o dos tomas de voz y datos desde la bandeja de pasillo, en tubo flexible reforzado libre de halógenos (8 m de media), hasta la caja de la toma (la caja se mide con cada toma); instalado.'))
    # ---------------- 02 CABLEADO ESTRUCTURADO ----------------
    for f in E['fibras']:
        a(f)
    a(P('02', E['o']['cat6a'], '3d3tt16.02.03', 'm', 'Cable Cat.6A U/UTP LSZH 4 pares', E['cat6a'],
        [('E20', 1), ('E21', 0.02), ('MO01', 0.012), ('MO02', 0.012)],
        motivo='Sin cambio de medición. El título de la constructora dice «650 MHz» y la descripción «500 MHz»: se presupuesta Cat.6A (500 MHz), que es lo que exige la norma.',
        long_desc='Cable de 4 pares U/UTP Categoría 6A, 500 MHz, 10 Gbps, Televés 219312 (equivalente al cable Openetics de la medición), clase Cca (EN 50575), libre de halógenos; instalado, conexionado, etiquetado, verificado y certificado.'))
    a(P('02', E['o']['toma_meca'], '3d3tt16.02.04', 'ud', 'Toma RJ45 Cat.6A UTP en caja de mecanismos eléctricos', E['toma_meca'],
        [('B04', 1), ('B05A', 1), ('B05B', 1), ('E21', 0.2), ('MO01', 0.2)],
        long_desc='Toma PAR con 1 base RJ45 UTP Cat.6A 45x45 (keystone tool-less) y frontal 45x45 en la caja de mecanismos del capítulo de electricidad; instalada, conexionada, etiquetada, verificada y certificada.'))
    a(P('02', E['o']['toma_ind'], '3d3tt16.02.05', 'ud', 'Toma RJ45 Cat.6A UTP en caja independiente', E['toma_ind'],
        [('B04', 1), ('B05A', 1), ('B05B', 1), ('B06', 1), ('E21', 0.2), ('MO01', 0.25)],
        long_desc='Toma PAR con 1 base RJ45 UTP Cat.6A 45x45, soporte, marco y frontal 45x45 en caja de superficie independiente; instalada, conexionada, etiquetada, verificada y certificada.'))
    a(P('02', E['o']['toma_ip66'], '3d3tt16.02.06', 'ud', 'Toma RJ45 Cat.6A con conector IP67 en caja estanca', E['toma_ip66'],
        [('B07', 1), ('B07B', 1), ('E21', 0.3), ('MO01', 0.4)],
        titulo_original='Toma PAR RJ45 FTP Cat.6A en Caja Mural IP66',
        motivo='Todo el cable medido es U/UTP, así que la pantalla de una base FTP no se puede conectar a tierra y no aporta nada. El único conector Cat.6A IP67 con precio público es apantallado (STP): funciona igual con cable UTP. No hay caja IP66 para RJ45 con precio público; se usa una caja estanca IP65/IK08, y la estanqueidad la da el conector IP67 con su tapa.' + E.get('motivo_ip66_extra', ''),
        long_desc='Toma con conector RJ45 Cat.6A industrial IP67 con tapa, en caja estanca de superficie IP65/IK08; instalada, conexionada, etiquetada, verificada y certificada.'))
    a(P('02', E['o']['toma_hab'], '3d3tt16.02.07', 'ud', 'Toma RJ45 Cat.6A UTP en mecanismo NEW UNICA (habitaciones)', E['toma_hab'],
        [('B04', 1), ('E13A', 1), ('E13B', 1), ('E13C', 1), ('E12', 1), ('E21', 0.2), ('MO01', 0.3)],
        long_desc='Toma con keystone RJ45 Cat.6A UTP en carátula keystone NEW UNICA, con caja de empotrar, bastidor y marco libre de halógenos; instalada, conexionada, etiquetada, verificada y certificada.'))
    a(P('02', E['o']['lat2'], '3d3tt16.02.08', 'ud', 'Latiguillo Cat.6A U/UTP LSZH 2 m (lado usuario, tomas interiores)', E['tomas_total'],
        [('B08', 1), ('MO02', 0.03)], cant=E['tomas_total'] - E['toma_ip66'],
        motivo=f"El texto de la constructora pide latiguillos «para tomas en exteriores, IP20-IP67» para las {E['tomas_total']} tomas del edificio, pero Openetics no fabrica latiguillos IP67 y las tomas interiores no los necesitan. Se presupuesta el de interior para las {E['tomas_total'] - E['toma_ip66']} tomas interiores y uno IP67 para las {E['toma_ip66']} tomas IP66 de exterior (partida siguiente).",
        long_desc='Latiguillo RJ45/RJ45 U/UTP Cat.6A de 2 m, LSZH, para conectar equipos en las tomas interiores; instalado.'))
    a(P('02', None, None, 'ud', 'Conexión de equipo exterior: latiguillo de exterior con conector IP67', None,
        [('B09', 1), ('B27', 1), ('B09K', 1), ('MO01', 0.25)], cant=E['toma_ip66'], nueva=True,
        motivo=f"Las {E['toma_ip66']} tomas de exterior necesitan una conexión estanca, que la medición describe pero no mide aparte. No hay latiguillos con conectores IP67 a la venta con precio público: se usa un latiguillo de exterior y el extremo de la toma se termina con un conector RJ45 de campo dentro de una tapa IP67 roscada.",
        long_desc='Latiguillo Cat.6A de exterior (cubierta anti-UV) con el extremo de la toma terminado con conector RJ45 de campo y tapa IP67 roscada; instalado.'))
    a(E['lat1'])
    for f in E['pigtails']:
        a(f)
    # ---------------- 03 ELECTRÓNICA DE RED ----------------
    a(P('03', E['o']['sw48'], '3d3tt16.03.01', 'ud', 'Switch Cisco Catalyst C1300-48MGP-4X', 1,
        [('D01', 1), ('D03', 1), ('MO01', 3)],
        long_desc='Switch gestionable Cisco C1300-48MGP-4X (48 puertos PoE+: 32 de 1G y 16 multigigabit de 2,5G, y 4 SFP+ 10G), incluso módulo de fibra 10G SFP multimodo; instalado, configurado y funcionando.'))
    a(P('03', None, None, 'ud', 'OPCIONAL — Switches de acceso adicionales Cisco C1300-48MGP-4X', None,
        [('D01', 1), ('D03', 1), ('MO01', 3)] + ([('B10', E['lat_por_switch']), ('MO02', round(0.03 * E['lat_por_switch'], 2))] if E.get('lat_por_switch') else []), cant=E['sw_extra'], nueva=True, oculto=True,
        etiqueta='OPCIONAL · no suma en el total',
        motivo=f"Hay {E['tomas_total']} tomas RJ45 y solo 1 switch de 48 puertos: faltan unos {E['tomas_total'] - 48} puertos. Si la electrónica de las habitaciones la aporta la propiedad o el operador, no hace falta; si no, son {E['sw_extra']} switches más. Confirmar con la constructora antes de ofertar.",
        long_desc='Switches de acceso adicionales para dar servicio al resto de tomas RJ45 del edificio. Partida a confirmar con la constructora.'))
    agr = E.get('sw_agr') or dict(cod='D02', modelo='C1300-12XS', titulo_original=None,
                                  long_desc='Switch de agregación Cisco C1300-12XS (12 puertos SFP+ 10G); instalado, configurado y funcionando.')
    a(P('03', E['o']['sw12'], '3d3tt16.03.02', 'ud', f"Switch Cisco Catalyst {agr['modelo']}", 1,
        [(agr['cod'], 1), ('MO01', 2)], titulo_original=agr['titulo_original'],
        motivo='Código corregido: en el original aparece «3d3tt16.03.02¶» con un carácter extraño que rompe las búsquedas en Excel.' + E.get('motivo_12xs', ''),
        long_desc=agr['long_desc']))
    a(P('03', E['o']['sfp10'], '3d3tt16.03.03', 'ud', 'Módulo Cisco SFP-10G-SR', 4,
        [('D03', 1), ('MO01', 0.1)]))
    a(P('03', E['o']['router'], '3d3tt16.03.05', 'ud', 'Router MikroTik CCR2116-12G-4S+', 1,
        [('D05', 1), ('MO01', 4)],
        long_desc='Router MikroTik CCR2116-12G-4S+; instalado, configurado y funcionando.'))
    a(E['sfp_mk'])
    a(P('03', E['o']['sai3'], '3d3tt16.03.07', 'ud', 'SAI Salicru SLC-3000-TWIN RT3 (3 kVA / 3 kW)', E['sai3'],
        [('D07', 1), ('E21', 2), ('MO01', 1.0), ('MO02', 1.0)],
        titulo_original='SAI II / II 3 kW - 10min 50 Hz (Salicru SLC 3000 TWIN RT2)',
        motivo='La descripción pide a la vez «3 kW de potencia activa» y «factor de potencia en salida 0,9», que no casan (3 kVA × 0,9 = 2,7 kW). El RT2 está descatalogado: se presupuesta su sustituto, el SLC-3000-TWIN RT3 (3 kVA / 3 kW, FP 1), que da los 3 kW.',
        long_desc='SAI on-line doble conversión VFI Salicru SLC-3000-TWIN RT3 (3000 VA / 3000 W, FP 1), rack 2U convertible a torre, entrada y salida monofásica 230 V, baterías AGM, Ethernet de serie y slot para tarjeta SNMP; instalado y funcionando.'))
    a(P('03', E['o']['sai10'], '3d3tt16.03.08', 'ud', 'SAI Salicru SLC-10000-TWIN PRO3 (10 kVA / 10 kW)', 1,
        [('D08', 1), ('E21', 5), ('MO01', 4), ('MO02', 4)], titulo_original='SAI SCL10000-TWIN PRO2 (Salicru SLC-10000-TWIN PRO2)',
        motivo='La serie PRO2 de 4 a 10 kVA está descatalogada. Se presupuesta su sucesor, el SLC-10000-TWIN PRO3: 10 kVA / 10 kW, FP 1, con Ethernet de serie.',
        long_desc='SAI on-line doble conversión Salicru SLC-10000-TWIN PRO3, 10 kVA / 10 kW, FP 1, monofásico, by-pass automático y manual, Ethernet de serie y slot para tarjeta SNMP; instalado y funcionando.'))
    a(P('03', E['o']['snmp'], '3d3tt16.03.09', 'ud', 'Tarjeta SNMP para SAI', E['snmp_orig'],
        [('D09', 1), ('MO01', 0.5)], cant=E.get('snmp', E['sai3'] + 1),
        motivo=E['motivo_snmp'],
        long_desc='Adaptador SNMP en formato tarjeta para integrar el SAI en la red (IP), con software, cable de configuración, MIB y entradas para sondas de temperatura y humedad.'))
    a(P('03', E['o']['rck'], '3d3tt16.03.11', 'ud', 'Soporte de rack 19" Cisco RCKMNT-CMPCT-1K=' + ('' if E.get('motivo_rck') else ' (para el C1300-12XS)'), E['rck'],
        [('D04', 1), ('MO01', 0.25)], cant=1,
        oculto=bool(E.get('motivo_rck')), etiqueta=('SUPRIMIDA · no hace falta' if E.get('motivo_rck') else None),
        motivo=E.get('motivo_rck') or (('El C1300-12XS no mide 19" ni trae orejas: necesita este soporte (Cisco lo indica para los modelos de 8, 12 y 16 puertos). El C1300-48MGP-4X sí trae orejas. Hace falta 1, no ' + str(E['rck']) + '.') if E['rck'] != 1 else
               'Necesario: el C1300-12XS no mide 19" ni trae orejas y Cisco indica este soporte para él.')))
    # ---------------- 04 ARMARIOS ----------------
    a(P('04', E['o']['rack1000'], '3d3tt16.04.16', 'ud', 'Armario rack de suelo 19" 42U 2000x800x1000', E['rack1000'],
        [('B19', 1), ('E21', 5), ('MO01', 2.5), ('MO02', 2.5)],
        motivo='La constructora lo describe como «rack mural» y deja la unidad en blanco: un armario de 2 m es de suelo. Se fija la unidad (ud). Se presupuesta la serie VS de Gaestopas, la única con kit de unión en batería y bandejas a juego con precio público (ver la partida del kit).',
        long_desc='Armario rack de suelo de 19" y 42U, 2000x800x1000 mm, Gaestopas VS1801042 (equivalente al Openetics 4281DPDP de la medición; se entrega montado), con puerta delantera de cristal y trasera ciega, para paneles de parcheo y electrónica; completamente instalado y comprobado.'))
    a(P('04', E['o']['rack800'], '3d3tt16.04.17', 'ud', 'Armario rack de suelo 19" 42U 2000x800x800', E['rack800'],
        [('B20', 1), ('E21', 5), ('MO01', 2.5), ('MO02', 2.5)],
        titulo_original='RACK DE 19", 42U 2000x800x800 OPENETICS (REF: 4281DPDP)',
        motivo='Se describe como «rack mural» (es de suelo), con la unidad en blanco y con la misma referencia 4281DPDP que el de fondo 1000 mm. Se corrige la referencia al modelo de 800 mm de fondo.',
        long_desc='Armario rack de suelo de 19" y 42U, 2000x800x800 mm, Aiten Data AI8842 (equivalente al Openetics de la medición, a aprobar por la DF), con puerta de cristal, trasera perforada, ventiladores, 2 bandejas y regleta, para paneles de parcheo y electrónica; completamente instalado y comprobado.',
        nota=f"La hoja nombra Openetics sin «o equivalente»: la DF tiene que aprobar el Aiten AI8842 antes del pedido. Lo vende un vendedor externo en PcComponentes: confirmar que tiene existencias para las {E['rack800']} unidades. El precio presupuestado (760 €, frente a 701,61 € de la ficha) deja margen para otra marca equivalente si no se aprueba o no hay existencias."))
    a(P('04', E['o']['panel24'], '3d3tt16.04.02', 'ud', 'Panel de parcheo 19" 1U 24 puertos Cat.6A', E['panel24'],
        [('B16', 1), ('E21', 0.5), ('MO01', 0.35)],
        long_desc='Panel de parcheo de 24 puertos Cat.6A para keystone, 19" y 1U, Openetics o equivalente. Los conectores del panel se miden en la partida «Conexión cableado Cat.6A».'))
    a(P('04', E['o']['pasahilos'], '3d3tt16.04.03', 'ud', 'Pasahilos 19" 1U', E['pasahilos'],
        [('B17', 1), ('MO02', 0.1)],
        motivo='En el original la unidad es «m» (metros) y el texto describe otro producto («conector macho UTP CAT6 para multiplexor pasivo»). Es un pasahilos de 1U y se mide por unidades.',
        long_desc='Pasahilos de 19" y 1U para ordenar los latiguillos del rack, Openetics ref. 5526; instalado.'))
    a(P('04', E['o']['panel_lc'], '3d3tt16.04.04', 'ud', 'Bandeja de fibra 19" 1U para LC dúplex (OM4)', E['panel_lc_orig'],
        [('B15', 1), ('MO01', 0.5)], cant=E['panel_lc'], motivo=E['motivo_panel_lc'],
        long_desc='Bandeja de fibra extraíble 19" y 1U Televés 533152 (24 huecos SC simplex, en los que encajan 24 adaptadores LC dúplex; equivalente al panel Openetics de la medición), para fibra OM4, con organizador de empalmes; los adaptadores se miden aparte; instalada.'))
    a(P('04', E['o']['panel_sc'], '3d3tt16.04.05', 'ud', 'Bandeja de fibra 19" 1U para LC dúplex (monomodo OS2)', E['panel_sc_orig'],
        [('B15', 1), ('MO01', 0.5)], cant=E['panel_sc'],
        titulo_original='PANEL FIBRA ÓPTICA "SC" (12 puertos SC dúplex SM)',
        motivo='El original pide paneles con conector SC, pero los pigtails monomodo medidos son LC (ref. 50567): un pigtail LC no encaja en un panel SC. Se unifica todo en LC. ' + E['motivo_panel_sc'],
        long_desc='Bandeja de fibra extraíble 19" y 1U Televés 533152 (24 huecos SC simplex, en los que encajan 24 adaptadores LC dúplex) para fibra monomodo OS2; los adaptadores se miden aparte; instalada.'))
    a(P('04', E['o']['con_cat6'], '3d3tt16.04.06', 'ud', 'Conexión de cableado Cat.6A en panel (keystone)', E['con_cat6_orig'],
        [('B04', 1), ('MO01', 0.1)], cant=E['con_cat6'], motivo=E['motivo_con_cat6'],
        long_desc='Suministro e instalación de conector RJ45 hembra Cat.6A (keystone) en el panel de parcheo; sin incluir cable. El conector del lado de la toma ya está incluido en cada toma.'))
    a(P('04', E['o']['con_lc'], '3d3tt16.04.07', 'ud', 'Conexión de fibra OM4 en panel (empalme por fusión)', E['con_lc_orig'],
        [('B18', 1), ('MO01', 0.12)], cant=E['con_lc'], motivo=E['motivo_con_lc'],
        long_desc='Empalme por fusión de pigtail LC en fibra multimodo OM4, con protector de empalme y organización en bandeja; probado. Con fusionadora propia del instalador.'))
    a(P('04', E['o']['con_sc'], '3d3tt16.04.08', 'ud', 'Conexión de fibra monomodo OS2 en panel LC (empalme por fusión)', E['con_sc_orig'],
        [('B18', 1), ('MO01', 0.12)], cant=E['con_sc'],
        titulo_original='CONEXIÓN FO SC',
        motivo='Pasa de SC a LC, igual que los paneles. ' + E['motivo_con_sc'],
        long_desc='Empalme por fusión de pigtail LC en fibra monomodo OS2, con protector de empalme y organización en bandeja; probado. Con fusionadora propia del instalador.'))
    a(P('04', E['o']['pdu'], '3d3tt16.04.09', 'ud', 'PDU regleta 19" 8 schuko con interruptor', E['pdu'],
        [('B21', 1), ('MO02', 0.25)]))
    a(P('04', E['o']['fijacion'], '3d3tt16.04.10', 'ud', 'Conjunto de fijación para rack (tuerca, tornillo y arandela)', E['fijacion'],
        [('B22', 1), ('MO02', 0.01)],
        nota='Se compra en envases de 50: el precio por conjunto es el del envase dividido entre 50.'))
    a(P('04', E['o']['autocierre'], '3d3tt16.04.11', 'ud', 'Sistema de autocierre 13 mm negro, rollo 25 m', E['autocierre'],
        [('B23', 1.5625), ('MO02', 0.1)],
        motivo='La medición cuenta rollos de 25 m. La cinta presupuestada va en bolsas de 2 rollos de 8 m (16 m): por cada rollo medido hacen falta 25 / 16 = 1,5625 bolsas.'))
    a(P('04', E['o']['pasamuros'], '3d3tt16.04.12', 'ud', 'Adaptador OM4 LC dúplex con aletas', E['pasamuros_orig'],
        [('B13', 1), ('MO01', 0.03)], cant=E['pasamuros'], motivo=E['motivo_pasamuros']))
    a(P('04', None, None, 'ud', 'Adaptador OS2 monomodo LC dúplex con aletas', None,
        [('B14', 1), ('MO01', 0.03)], cant=E['adapt_sm'], nueva=True,
        motivo='No está medido: los paneles monomodo necesitan sus adaptadores (uno por cada par de fibras).'))
    a(P('04', E['o']['bandeja800'], '3d3tt16.04.13', 'ud', 'Bandeja fija 1U con 4 soportes para rack de 800 mm', E['bandeja800'],
        [('B24', 1), ('MO02', 0.25)],
        nota='El armario Aiten trae 2 bandejas fijas de serie, pero su ficha no dice si son de 4 soportes como pide la medición: estas se mantienen. Si la DF acepta las de serie, se pueden quitar.'))
    a(P('04', E['o']['bandeja1000'], '3d3tt16.04.14', 'ud', 'Bandeja regulable con 4 soportes para rack de 1000 mm', E['bandeja1000'],
        [('B25', 1), ('MO02', 0.25)],
        long_desc='Bandeja fija de 4 puntos Gaestopas BF10VS, hecha para el armario VS de 1000 mm de fondo (la regulable Openetics 2553 de la medición ya no se fabrica); instalada.'))
    a(P('04', E['o']['bateria'], '3d3tt16.04.15', 'ud', 'Kit de unión en batería de armarios rack', 1,
        [('B26', 1), ('MO01', 1), ('MO02', 1)], titulo_original='Conjunto montaje en batería para Smart Rack Pack (REF: 2560)',
        motivo='La referencia 2560 no existe en los catálogos de Openetics. Se presupuesta el kit de unión GCR4 de Gaestopas, de la misma serie VS que los dos armarios de 800x1000 que se unen.'))
    # ---------------- 05 LEGALIZACIÓN Y CERTIFICACIÓN ----------------
    for f in E['legal']:
        a(f)
    # ---------------- 06 CCTV ----------------
    for f in E['cctv']:
        a(f)
    # ---------------- 07 TV ----------------
    for f in E['tv']:
        a(f)
    # ---------------- 08 LLAMADA ASEOS ----------------
    n = E['aseos']
    z = E['zettler']
    a(P('08', '2.9.4.1', '3d3tt22.04.01', 'ud', 'Display de supervisión para puesto de recepción de llamadas', 1,
        [('T22A', 1), ('E12', 1), ('MO01', 2)],
        long_desc='Display de supervisión Zettler ref. 138.3101S sistema Medicall 800, homologado VDE 0834, material antimicrobiano, con display LCD, incluso caja de empotrar E2; instalado.'))
    a(P('08', '2.9.4.2', '3d3tt22.04.02', 'ud', 'Caja de conexión y programación línea LON', 1, [('T22B', 1), ('MO01', 0.5)]))
    a(P('08', '2.9.4.3', '3d3tt22.04.03', 'ud', 'Cable de programación línea LON', 1, [('T22C', 1), ('MO01', 0.1)]))
    a(P('08', '2.9.4.4', '3d3tt22.04.04', 'ud', 'Cuadro de pasillo 4 LED con electrónica', n, [('T22D', 1), ('E12', 1), ('MO01', 0.75)]))
    a(P('08', '2.9.4.5', '3d3tt22.04.05', 'ud', 'Pulsador de llamada de tirón desde WC', n, [('T22E', 1), ('E12', 1), ('MO01', 0.5)]))
    a(P('08', '2.9.4.6', '3d3tt22.04.06', 'ud', 'Dispositivo empotrable de presencia y anulación', n, [('T22F', 1), ('E12', 1), ('MO01', 0.5)]))
    a(P('08', '2.9.4.7', '3d3tt22.04.07', 'ud', 'Fuente de alimentación 230 Vca/27 Vcc 9 A VDE 0834', n,
        [('T22G', 1), ('E19', 20), ('E11', 20), ('E21', 5), ('MO01', 2), ('MO02', 2)], cant=z['fuentes'],
        motivo=(f"Se presupuesta la medición: una fuente de 9 A por aseo ({n}), con su circuito desde el cuadro de planta. Propuesta de mejora, a criterio de la DF: cada dispositivo Medicall consume unos pocos mA, así que {'una fuente bastaría' if z['propuesta'] == 1 else str(z['propuesta']) + ' fuentes (una por zona de plantas) bastarían'} para los {n} aseos."
                if z['fuentes'] == n else
                f"La constructora mide una fuente de 9 A por aseo ({n}). Cada dispositivo Medicall consume unos pocos mA: {'una fuente basta' if z['fuentes'] == 1 else str(z['fuentes']) + ' fuentes (una por zona de plantas) bastan'} para los {n} aseos. El circuito desde el cuadro de planta queda incluido."),
        long_desc='Fuente de alimentación Zettler ref. 015.070, 230 Vca/27 Vcc 9 A, SELV clase III, con filtro EN 61000-3-2 y alojamiento para baterías (VDE 0834), incluso circuito de alimentación desde el cuadro secundario de planta; instalada.'))
    a(P('08', '2.9.4.8', '3d3tt22.04.08', 'ud', 'Batería plomo-ácido 12 V 12 Ah VDE 0834', n,
        [('T23', 1), ('MO01', 0.25)], cant=z['fuentes'] * 2,
        motivo=f"La fuente trabaja a 27 Vcc: necesita dos baterías de 12 V en serie (24 V). Se miden 2 por fuente ({z['fuentes'] * 2}) en lugar de 1 por aseo ({n}).",
        long_desc='Batería recargable sin mantenimiento 12 V 12 Ah de plomo-ácido AGM Upower BATT-1212-U (equivalente a la Power Sonic PS-12120 de la medición), para cumplimiento de VDE 0834, instalada en la fuente de alimentación (2 en serie por fuente).'))
    a(P('08', '2.9.4.9', '3d3tt22.04.09', 'ud', 'Distribución para llamadas normales (red completa del edificio)', 1,
        [('E17', z['m_4x2']), ('E18', z['m_2x2']), ('E11', z['m_tubo']), ('E12', z['cajas']), ('E21', z['cajas']), ('MO01', z['h_tec']), ('MO02', z['h_aux'])],
        motivo=f"Partida a tanto alzado (1 ud) sin medición. Se presupuesta con una estimación propia: {z['m_4x2']} m de J-H(St)H 4x2x0,8, {z['m_2x2']} m de cable apantallado 2x2, {z['m_tubo']} m de tubo y {z['cajas']} cajas de registro. Si los planos dan más recorrido, hay que revisarla.",
        long_desc='Canalización y cableado de distribución para llamadas normales sin intercomunicación, en tubo flexible reforzado libre de halógenos, cajas de paso y derivación empotradas, manguera apantallada J-H(St)H 4x2x0,8 y cable de bus apantallado libre de halógenos 2x2x0,8 (en lugar del J-H(St)H 2x2x0,6 de la medición: misma función y conductor de más sección); verificado e instalado.'))
    # ---------------- 09 SEMAFORIZACIÓN ----------------
    for f in E.get('semaforos', []):
        a(f)
    return L


# =====================================================================
# DATOS DE CADA EDIFICIO
# =====================================================================

def cctv(E, n_bullet, n_d3441, n_d5442, nvr, hdd_orig, hdd, agr_orig, agr, poe_orig, poe, sfp_orig, sfp,
         lic_extra, vdp, soporte, soporte_orig, ajax):
    cams = n_bullet + n_d3441 + n_d5442
    L = []
    a = L.append
    a(P('06', '2.9.1.1', '3d3tt22.01.01', 'ud', 'Central de grabación NVR Dahua 64 canales 4K', 1,
        [('C02', 1), ('E21', 3), ('MO01', 3)], cant=nvr,
        titulo_original='CENTRAL DE GRABACIÓN NVR5432-16P-I (32 canales)',
        motivo=f"Se miden {cams} cámaras ({n_bullet} bullet + {n_d3441} domo 3441 + {n_d5442} domo 5442) y un solo NVR de 32 canales: {cams - 32} cámaras se quedarían sin grabar. Se cambia a NVR de 64 canales: {nvr} ud = {nvr * 64} canales.",
        long_desc='Grabador NVR Dahua DHI-NVR5864-EI2 de 64 canales, 4K, H.265, 8 bahías de disco, 2 HDMI, con analítica; instalado, configurado y funcionando.',
        nota='El NVR5864-EI2 admite RAID 0/1/5/6/10 (ficha de Dahua). Si la propiedad pide RAID 5 o 6, se pierde capacidad útil de grabación y habría que recalcular los discos.'))
    a(P('06', '2.9.1.2', '3d3tt22.01.02', 'ud', 'Disco Seagate SkyHawk 4 TB para videovigilancia', hdd_orig,
        [('C03', 1), ('MO01', 0.1)], cant=hdd,
        titulo_original='HDD SATA 4TB Seagate SATA4000SV35',
        motivo=("«SATA4000SV35» no es un modelo de Seagate (es un código interno de un distribuidor): el SkyHawk de 4 TB es el ST4000VX016. " +
                (f"Se presupuesta la medición: {hdd} discos ({hdd * 4} TB) dan unos {round(hdd * 4 * 1e12 / (cams * 2e6 / 8 * 86400))} días de grabación continua a 2 Mbps por cámara. Propuesta de mejora, a criterio de la propiedad: con 8 discos por NVR ({nvr * 8}) se llega a unos {round(nvr * 8 * 4 * 1e12 / (cams * 2e6 / 8 * 86400))} días (la AEPD permite hasta 30)."
                 if hdd == hdd_orig else
                 f"4 discos de 4 TB no bastan para {cams} cámaras de 4 MP. Con 8 discos por NVR hay {nvr * 8 * 4} TB: unos {round(nvr * 8 * 4 * 1e12 / (cams * 2e6 / 8 * 86400))} días de grabación continua a 2 Mbps por cámara (la AEPD permite hasta 30).")),
        long_desc='Disco duro Seagate SkyHawk 4 TB (ST4000VX016) especial videovigilancia; instalado en el NVR.'))
    a(P('06', '2.9.1.3', '3d3tt22.01.03', 'ud', 'Switch de agregación Dahua S5436-24GF8GT4XF', agr_orig,
        [('C04', 1), ('MO01', 3)], cant=agr, titulo_original='Switch 24 puertos PFS5936-24GF8GT4XF',
        motivo=(f"Se presupuesta la medición: un switch de agregación por cada switch PoE medido ({agr_orig}). Propuesta de mejora, a criterio de la DF: un solo equipo de 24 puertos SFP agruparía la fibra de todos los switches de planta ({poe} enlaces)."
                if agr == agr_orig else
                f"Se mide un switch de agregación por cada switch PoE ({agr_orig}). Un solo equipo de 24 puertos SFP agrupa la fibra de todos los switches de planta ({poe} enlaces)."),
        long_desc='Switch Dahua S5436-24GF8GT4XF (24 SFP, 8 RJ45, 4 SFP+ 10G), sustituto del PFS5936-24GF8GT4XF, capa 2+, VLAN, agregación, STP/RSTP/MSTP/ERPS; instalado y configurado.'))
    a(P('06', '2.9.1.4', '3d3tt22.01.04', 'ud', 'Switch PoE Dahua PFS4226-24ET-360', poe_orig,
        [('C05', 1), ('MO01', 1.0)], cant=poe,
        motivo=(f"Código corregido («3d3tt22.01.04¶» llevaba un carácter extraño). " +
                (f"Puertos PoE: {poe_orig} switches x 24 = {poe_orig * 24} para {cams} cámaras + 2 placas de calle = {cams + 2} equipos; faltan {cams + 2 - poe_orig * 24}. Con {poe} switches hay {poe * 24} puertos." if poe != poe_orig else
                 f"Los {poe * 24} puertos PoE cubren las {cams} cámaras y las 2 placas de calle.")),
        long_desc='Switch PoE Dahua PFS4226-24ET-360: 24 puertos PoE (2 de 90 W), 2 uplink combo RJ45/SFP, 360 W; instalado.'))
    a(P('06', '2.9.1.5', '3d3tt22.01.05', 'ud', 'Módulo SFP Dahua GSFP-1310T-20-SMF', sfp_orig,
        [('C06', 1), ('MO01', 0.1)], cant=sfp,
        motivo=(f"Se presupuesta la medición ({sfp_orig} de cada), coherente con los {agr} switches de agregación medidos. Si se agrupa todo en un solo switch de agregación (propuesta de mejora), bastan {poe}: un módulo T y uno R por switch PoE."
                if sfp == sfp_orig else
                f"Cada enlace switch PoE ↔ agregación lleva un módulo T y uno R: {poe} enlaces = {sfp} pares (se medían {sfp_orig})."),
        long_desc='Módulo SFP Dahua GSFP-1310T-20-SMF, BiDi monomodo LC 1 Gbps 20 km; instalado.',
        nota='Los módulos medidos son monomodo y la fibra que llega a los racks de planta es multimodo OM4: un SFP monomodo no debe usarse sobre fibra multimodo. Antes de pedirlos, la dirección facultativa debe confirmar por qué fibra van los enlaces del CCTV; si es la OM4, se cambian por SFP multimodo (más baratos).'))
    a(P('06', '2.9.1.6', '3d3tt22.01.06', 'ud', 'Módulo SFP Dahua GSFP-1310R-20-SMF', sfp_orig,
        [('C07', 1), ('MO01', 0.1)], cant=sfp,
        motivo='Pareja del módulo anterior (uno por enlace).',
        long_desc='Módulo SFP Dahua GSFP-1310R-20-SMF, BiDi monomodo LC 1 Gbps 20 km; instalado.'))
    a(P('06', '2.9.1.7', '3d3tt22.01.07', 'ud', 'Cámara bullet Dahua IPC-HFW3441T-ZS-S2 4 MP', n_bullet,
        [('C09', 1), ('B27', 2), ('E21', 2), ('MO01', 0.9), ('MO02', 0.6)],
        long_desc='Cámara bullet Dahua IPC-HFW3441T-ZS-S2, 4 MP, óptica motorizada 2,7-13,5 mm, WDR, micrófono, PoE, con soporte; incluso conectores RJ45 de campo en los dos extremos del cable (la cámara va directa al switch PoE, sin pasar por el panel). Instalada, orientada y configurada.'))
    a(P('06', '2.9.1.8', '3d3tt22.01.08', 'ud', 'Cámara domo Dahua IPC-HDBW3441R-ZS-S2 4 MP', n_d3441,
        [('C10', 1), ('B27', 2), ('E21', 2), ('MO01', 0.7), ('MO02', 0.4)],
        long_desc='Cámara domo Dahua IPC-HDBW3441R-ZS-S2, 4 MP, óptica motorizada 2,7-13,5 mm, Starlight, micrófono, PoE; incluso conectores RJ45 de campo en los dos extremos del cable (la cámara va directa al switch PoE, sin pasar por el panel). Instalada, orientada y configurada.'))
    a(P('06', '2.9.1.9', '3d3tt22.01.08B', 'ud', 'Cámara domo Dahua IPC-HDBW5441E-ZE 4 MP WizMind', n_d5442,
        [('C11', 1), ('B27', 2), ('E21', 2), ('MO01', 0.9), ('MO02', 0.4)], titulo_original='Domo IP DAHUA IPC-HDBW5442E-ZE',
        motivo='El IPC-HDBW5442E-ZE está descatalogado (fin de vida en Dahua) y no se encuentra a la venta. Se presupuesta el IPC-HDBW5441E-ZE, domo WizMind de 4 MP con óptica motorizada 2,7-13,5 mm.',
        long_desc='Cámara domo Dahua IPC-HDBW5441E-ZE, 4 MP WizMind, óptica motorizada 2,7-13,5 mm; incluso conectores RJ45 de campo en los dos extremos del cable (la cámara va directa al switch PoE, sin pasar por el panel). Instalada, orientada y configurada.'))
    a(P('06', '2.9.1.10', '3d3tt22.01.09', 'ud', 'Kit videoportero IP 2 hilos de superficie Dahua KTD01L(S)', 1,
        [('C12', 1), ('E21', 5), ('MO01', 3), ('MO02', 1)],
        long_desc='Kit de videoportero IP 2 hilos de superficie Dahua KTD01L(S) con placa exterior y monitor interior; instalado, conexionado y probado.'))
    a(P('06', '2.9.1.11', '3d3tt22.01.10', 'ud', 'Placa exterior de videoportero Dahua VTO2202F-P-S3', 2,
        [('C13', 1), ('E21', 2), ('MO01', 1.5), ('MO02', 0.5)], titulo_original='Estación exterior VTO2202F-P-S2',
        long_desc='Placa exterior IP 2 hilos/RJ45 PoE Dahua VTO2202F-P-S3 (sustituta de la S2), cámara 2 MP 160°, IP65 IK07; instalada con la caja de superficie VTM115.'))
    a(P('06', '2.9.1.12', '3d3tt22.01.11', 'ud', 'Caja de superficie Dahua VTM115', 2, [('C14', 1), ('MO02', 0.5)]))
    a(P('06', '2.9.1.13', '3d3tt22.01.12', 'ud', 'Licencia base DSS Pro V8 vídeo', 1,
        [('C15', 1), ('MO01', 8)],
        long_desc='Software base Dahua DSS Professional V8 vídeo (DSSPro8-Video-Base), instalado en el servidor, con alta de grabadores, cámaras y usuarios.'))
    if lic_extra['cant'] > 0:
        a(P('06', '2.9.1.14', '3d3tt22.01.13', 'ud', 'Licencia DSS Pro V8 de 1 canal de vídeo', 1,
            [('C16', 1), ('MO01', 0.05)], cant=lic_extra['cant'], motivo=lic_extra['motivo']))
    else:
        a(P('06', '2.9.1.14', '3d3tt22.01.13', 'ud', 'Licencia DSS Pro V8 de 1 canal de vídeo', 1,
            [('C16', 1), ('MO01', 0.05)], oculto=True, etiqueta='SUPRIMIDA · incluida en la licencia base',
            motivo=lic_extra['motivo']))
    a(P('06', '2.9.1.15', '3d3tt22.01.14', 'ud', 'Licencia base DSS Pro V8 control de accesos', 1,
        [('C17', 1), ('MO01', 0.5)],
        motivo='En la medición no hay ningún lector ni controlador de accesos. Esta licencia solo tiene sentido si la DF prevé control de accesos o si la exige la integración de los videoporteros: conviene preguntarlo.'))
    a(P('06', '2.9.1.16', '3d3tt22.01.15', 'ud', 'Licencia DSS Pro V8 de 1 videoportero', 1,
        [('C18', 1), ('MO01', 0.25)], cant=vdp['cant'], motivo=vdp['motivo']))
    a(P('06', '2.9.1.17', '3d3tt22.01.16', 'ud', 'Servidor rack de 12 núcleos para DSS Pro', 1,
        [('C19', 1), ('C19C', 1), ('C19B', 1), ('MO01', 6)],
        nota='El ML110 se monta en el rack con el kit de conversión torre/rack HPE P47394-B21.',
        titulo_original='Servidor 4U 12 cores Dahua ADVANCE-SERVER-R3',
        motivo='El ADVANCE-SERVER-R3 ya no se fabrica. Se presupuesta un servidor actual con el mismo número de núcleos que pide la hoja (12): HPE ProLiant ML110 Gen11 con Xeon Silver 4510, montado en el rack con su kit de raíles, y una licencia de Windows Server, porque el servidor HPE se entrega sin sistema operativo. DSS Pro solo gestiona (la grabación la hacen los NVR): 32 GB bastan.',
        long_desc='Servidor HPE ProLiant ML110 Gen11 (Xeon Silver 4510, 12 núcleos, 32 GB, 8 TB, fuente redundante), montado en rack con kit de raíles, con Windows Server 2022 Standard, para el software DSS Pro; instalado, configurado y funcionando.'))
    a(P('06', '2.9.1.18', '3d3tt22.01.17', 'ud', 'Estación cliente Windows 11 Pro para videovigilancia', 1,
        [('C20', 1), ('MO01', 3)],
        titulo_original='Estac.Cliente Win10 PRO 4Mon',
        motivo='Windows 10 está sin soporte desde octubre de 2025: se presupuesta Windows 11 Pro. La medición pide «4 monitores» en la estación y además mide 4 monitores Dahua de 32" aparte: se entiende que son los mismos (los 32" van a la estación y al decodificador) y no se duplican.',
        long_desc='Estación cliente PC con Windows 11 Pro y tarjeta gráfica de 4 salidas para el sistema de videovigilancia; instalada y configurada. Los monitores son los de la partida de monitores Dahua de 32".'))
    a(P('06', '2.9.1.19', '3d3tt22.01.18', 'ud', 'Decodificador Dahua NVD0405DU-2I-8K (4 salidas HDMI)', 1, [('C21', 1), ('MO01', 2)],
        titulo_original='Decodificador NVD1805DH-4I-4K',
        motivo='El NVD1805DH-4I-4K es un decodificador de videowall de 18 salidas HDMI (chasis de 2,5U) para mover solo 4 monitores, y no tiene precio en Europa. Se presupuesta el NVD0405DU-2I-8K, de 4 salidas.'))
    a(P('06', '2.9.1.20', '3d3tt22.01.19', 'ud', 'Monitor Dahua LM32-F200N 31,5" Full HD', 4,
        [('C22', 1), ('MO01', 0.25)], titulo_original='Monitor LM32-S200',
        nota='Se instala con su propia peana, como pide la medición. Si los monitores van a pared, hace falta un soporte VESA por monitor (no incluido).',
        motivo='El LM32-S200 no se encuentra a la venta en España. Se presupuesta el LM32-F200N, el monitor Dahua de 32" disponible. Si la propiedad exige uso 24/7 o 500 nits, hay que pedir precio del S200.',
        long_desc='Monitor Dahua LM32-F200N de 31,5" Full HD IPS; instalado, conexionado y probado.'))
    for (orden, cod, tit, clave, cant, h) in [
            ('2.9.1.21', '3d3tt22.01.21', 'Central Ajax Hub 2 (4G)', 'D10', 1, 2),
            ('2.9.1.22', '3d3tt22.01.22', 'Teclado Ajax KeyPad Plus', 'D11', 1, 0.5),
            ('2.9.1.23', '3d3tt22.01.23', 'Contacto magnético Ajax DoorProtect Plus', 'D12', ajax['door'], 0.3),
            ('2.9.1.24', '3d3tt22.01.24', 'Detector PIR Ajax MotionProtect', 'D13', ajax['pir'], 0.3),
            ('2.9.1.25', '3d3tt22.01.25', 'Mando Ajax SpaceControl', 'D14', 4, 0.15),
            ('2.9.1.27', '3d3tt22.01.27', 'Llaveros Ajax Tag (3 unidades)', 'D16', 10, 0.1)]:
        a(P('06', orden, cod, 'ud', tit, cant, [(clave, 1), ('MO01', h)]))
    a(P('06', '2.9.1.26', '3d3tt22.01.26', 'ud', 'Sirena exterior Ajax StreetSiren', 1, [('D15', 1), ('E21', 2), ('MO01', 0.75), ('MO02', 0.75)]))
    a(P('06', None, None, 'ud', 'OPCIONAL — Repetidor de señal Ajax ReX 2', None, [('D17', 1), ('MO01', 1)],
        cant=ajax['rex'], nueva=True, oculto=True, etiqueta='OPCIONAL · no suma en el total',
        motivo=f"Con {ajax['door'] + ajax['pir']} detectores repartidos por varias plantas, la radio del hub puede no llegar a todos (forjados de hormigón). Se recomienda una prueba de cobertura; si falla, {ajax['rex']} repetidores."))
    a(P('06', '2.9.1.28', '3d3tt22.01.28', 'ud', 'Soporte de pared exterior para cámara domo', soporte_orig,
        [('C23', 1), ('MO02', 0.5)], cant=soporte,
        motivo=f"Solo se miden {soporte_orig} soportes para {n_d3441 + n_d5442} domos. Si hay más domos en exterior o en fachada, harán falta más. Confirmar con planos."))
    return L


def tv_l5():
    L = []
    a = L.append
    a(P('07', '2.9.2.1.1', '3d3tt22.02.02.01', 'ud', 'Sistema de captación RTV (UHF, FM y DAB) con mástil y torreta', 1,
        [('T01', 1), ('T02', 1), ('T04A', 1), ('T04B', 1), ('T04C', 1), ('T04D', 1), ('T04E', 1), ('E15', 40), ('E16', 6), ('E21', 10), ('MO01', 10), ('MO02', 10)],
        long_desc='Antena UHF Ekselans EK BLUE y antena combinada FM + DAB Ekselans (equivalentes a las Televés de la medición), mástil de 3 m Ø45 y torreta autoestable serie 180, incluso cable coaxial hasta la cabecera; instalado.'))
    a(P('07', '2.9.2.1.2', '3d3tt22.02.02.03', 'ud', 'Equipo de cabecera terrestre Televés T12', 1,
        [('T05A', 1), ('T05C', 10), ('T05D', 1), ('T05E', 1), ('T18', 6), ('E16', 30), ('E21', 5), ('MO01', 6)],
        titulo_original='Cabecera T12 con amplificador FM 508212 y amplificador DAB 509912',
        motivo='El amplificador FM 508212 está descatalogado y el DAB 509912 ya no figura en la serie T12. Se presupuesta el módulo vigente 509012, que amplifica FM y DAB en uno.',
        long_desc='Cabecera programable Televés T12: 1 amplificador FM/DAB 509012, 10 monocanales UHF 509812, fuente conmutada 549812 y cofre mural 5069 para 14 módulos; cargas y conectores F; instalada y ajustada.'))
    a(P('07', '2.9.2.1.3', '3d3tt22.02.02.09', 'ud', 'Punto de distribución a toma de TV', 1,
        [('E15', 25), ('E11', 25), ('E16', 2), ('MO01', 1), ('MO02', 1)], titulo_original='Punto de distribución a toma TV (cable Televés T-100 ref. 215101)',
        motivo='La medición pide el cable Televés T-100 gris ref. 215101, que ya no figura en el catálogo de Televés ni se vende. Se usa el mismo cable de la red vertical, Televés T100plus 214122 (blanco, libre de halógenos, clase Dca).',
        long_desc='Punto de distribución a toma de televisión desde la red de distribución de planta, con cable coaxial Televés T100plus 214122 libre de halógenos (en lugar del T-100 215101 de la medición, ya descatalogado), canalizado en tubo flexible libre de halógenos, incluso conectores F de compresión; instalado.'))
    a(P('07', '2.9.2.1.4', '3d3tt22.02.02.10', 'ud', 'Toma TV+FM/SAT empotrable NEW UNICA antracita', 1,
        [('E14A', 1), ('E14B', 1), ('E13B', 1), ('E13C', 1), ('E12', 1), ('MO01', 0.4)],
        long_desc='Toma de TV+FM/SAT separada Televés 5226 en mecanismo NEW UNICA antracita, con bastidor, marco, embellecedor y caja de empotrar; instalada.'))
    a(P('07', '2.9.2.1.5', '3d3tt22.02.02.11', 'ud', 'Red de distribución vertical de TV (todo el edificio)', 1,
        [('E15', 60), ('T21', 6), ('T18', 6), ('E16', 20), ('E21', 10), ('MO01', 5), ('MO02', 4)],
        motivo='Partida a tanto alzado (1 ud) para «todo el edificio» sin metros ni plantas. Las habitaciones reciben la TV por IPTV (red de datos), así que se presupuesta solo el coaxial hasta la cabecera y las zonas comunes: 60 m de T100 y 6 derivadores. Si los planos piden coaxial a habitaciones, esta partida se multiplica.',
        nota='Partida sin medición en el proyecto: el precio cubre una red vertical de coaxial de unos 60 m. Si hubiera que llevar coaxial a cada habitación, se revisaría.'))
    a(P('07', None, None, 'ud', 'Sistema de captación de satélite (parabólica 82 cm y LNB quattro)', None,
        [('T20A', 1), ('T20B', 1), ('T20C', 1), ('E15', 30), ('E16', 6), ('E21', 5), ('MO01', 3), ('MO02', 3)], cant=1, nueva=True,
        motivo='L5 mide un multiswitch de 8 entradas de satélite y una cabecera IPTV con receptor DVB-S/S2, pero no mide la antena parabólica. Sin ella no hay canales de satélite. Se añade igual que en X5.',
        long_desc='Antena parabólica offset 82 cm, soporte de pared y LNB quattro, incluso cable coaxial hasta la cabecera; instalado y apuntado.'))
    a(P('07', '2.9.2.2.1', '3d3tt22.02.02.1', 'ud', 'Cabecera IPTV Ekselans (satélite y TDT a IP)', 1,
        [('T10', 1), ('T11', 1), ('T15', 1), ('T13', 1), ('E16', 10), ('E21', 5), ('MO01', 8)],
        long_desc='Cabecera IPTV Ekselans formada por chasis de rack CHR TR, fuente modular FA 524 KEY con telecontrol, transmodulador DVB-S/S2 a IP CM 8SH-IP (con entrada HDMI y reproductor USB, que hacen de módulo A/V) y transmodulador DVB-T/T2 a IP CM 8TC-IP (los módulos llevan la salida IP integrada); instalada, programada y puesta en marcha.',
        motivo='La medición nombra un «chasis EKS-IP-HE», un «módulo A/V» y un «módulo de salida IP» que no figuran en el catálogo actual de Ekselans. En la gama actual, la salida IP va dentro de cada transmodulador y la entrada de audio y vídeo propia la da el CM 8SH-IP (ficha de Ekselans: «1 HDMI input», «1 USB 2.0 input»): con él se puede emitir un canal propio del hotel sin módulos añadidos.'))
    a(P('07', '2.9.2.2.2', '3d3tt22.02.02.2', 'ud', 'Fuente de alimentación Ekselans FA 2600P 12 V', 1, [('T08', 1), ('MO01', 0.25)],
        motivo='Unidad en blanco en el original: se fija en «ud».', nota='El multiswitch MS QCF 916 ya trae su propia fuente de alimentación (la ficha del distribuidor lo indica: «con FA incluida»). Esta segunda fuente la mide la constructora y se mantiene; si la dirección facultativa confirma que no hace falta, se puede quitar.'))
    a(P('07', '2.9.2.2.3', '3d3tt22.02.02.3', 'ud', 'Multiswitch Ekselans MS QCF 916 (9 entradas, 16 salidas)', 1, [('T06', 1), ('E16', 18), ('MO01', 1)],
        motivo='Unidad en blanco en el original: se fija en «ud».'))
    a(P('07', None, None, 'ud', 'OPCIONAL — Configuración remota del sistema IPTV', None, [('MO01', 6)], cant=1, nueva=True, oculto=True,
        etiqueta='OPCIONAL · no suma en el total',
        motivo='X5 la mide (2.9.2.3); en L5 no figura. La programación y la puesta en marcha de la cabecera ya van en su partida (2.9.2.2.1). Solo se añade si la constructora pide además la configuración remota del sistema.'))
    a(P('07', None, None, 'ud', 'OPCIONAL — Configuración de Smart TV de habitación', None, [('MO01', 0.10)], cant=73, nueva=True, oculto=True,
        etiqueta='OPCIONAL · no suma en el total',
        motivo='X5 la mide; en L5 no figura. Los televisores no están en esta oferta y su configuración la suele hacer quien los suministra. Si la constructora la pide: 73 televisores, uno por habitación.'))
    a(P('07', None, None, 'ud', 'OPCIONAL — Puesta en marcha del sistema IPTV con los televisores', None, [('MO01', 6), ('MO02', 3)], cant=1, nueva=True, oculto=True,
        etiqueta='OPCIONAL · no suma en el total',
        motivo='X5 la mide; en L5 no figura. La puesta en marcha de la cabecera ya va en su partida; esta es la prueba con todos los televisores, si la constructora la pide.'))
    return L


def tv_x5():
    L = []
    a = L.append
    a(P('07', '2.9.2.1.1', '3d3tt22.02.02.01', 'ud', 'Sistema de captación RTV (UHF, FM y DAB) con mástil y torreta', 1,
        [('T01', 1), ('T02', 1), ('T04A', 1), ('T04B', 1), ('T04C', 1), ('T04D', 1), ('T04E', 1), ('E15', 40), ('E16', 6), ('E21', 10), ('MO01', 10), ('MO02', 10)],
        motivo='La descripción mezcla referencias de mástil y torreta de Televés con antenas Ekselans. Se presupuestan la antena UHF Ekselans EK BLUE indicada, una antena combinada FM + DAB de Ekselans en lugar de las dos separadas, y el mástil y la torreta Televés con las mismas referencias de la medición (3010, 3029, 3031, 3032 y 3038).',
        long_desc='Antena UHF Ekselans EK BLUE y antena combinada FM + DAB Ekselans (en lugar de las FM IN y DAB IN separadas); mástil de 3 m Ø45 y torreta autoestable serie 180, incluso cable coaxial hasta la cabecera; instalado.'))
    a(P('07', '2.9.2.1.2', '3d3tt22.02.02.03', 'ud', 'Equipo de cabecera terrestre (transmodulador CM 8SH-TC en chasis común)', 1,
        [('T12', 1), ('T10', 1), ('T11', 1), ('E16', 10), ('E21', 5), ('MO01', 4)],
        motivo='La medición incluye aquí un multiswitch MS QC 98 y una fuente FA 1210, y vuelve a medir en la cabecera IPTV otro multiswitch (MS QCF 916), otro chasis CHR TR y otra fuente FA 524 KEY. Un solo chasis CHR TR admite 5 módulos y 1 fuente: caben los 5 transmoduladores del edificio. Se deja aquí un chasis y una fuente, se usa el multiswitch de 16 salidas y se suprimen los duplicados (2.9.2.2.3 y 2.9.2.2.4).',
        long_desc='Transmodulador Ekselans CM 8SH-TC (satélite a COFDM/QAM), chasis de rack CHR TR para 5 módulos y fuente modular FA 524 KEY con telecontrol; instalado y programado.'))
    a(P('07', '2.9.2.1.3', '3d3tt22.02.02.09', 'ud', 'Punto de distribución a toma de TV', 1,
        [('E15', 25), ('E11', 25), ('E16', 2), ('MO01', 1), ('MO02', 1)], titulo_original='Punto de distribución a toma TV (cable Televés T-100 ref. 215101)',
        motivo='La medición pide el cable Televés T-100 gris ref. 215101, que ya no figura en el catálogo de Televés ni se vende. Se usa el mismo cable de la red vertical, Televés T100plus 214122 (blanco, libre de halógenos, clase Dca).',
        long_desc='Punto de distribución a toma de televisión desde la red de distribución de planta, con cable coaxial Televés T100plus 214122 libre de halógenos (en lugar del T-100 215101 de la medición, ya descatalogado), canalizado en tubo flexible libre de halógenos, incluso conectores F de compresión; instalado.'))
    a(P('07', '2.9.2.1.4', '3d3tt22.02.02.10', 'ud', 'Toma TV+FM/SAT empotrable NEW UNICA antracita', 1,
        [('E14A', 1), ('E14B', 1), ('E13B', 1), ('E13C', 1), ('E12', 1), ('MO01', 0.4)],
        long_desc='Toma de TV+FM/SAT separada Televés 5226 en mecanismo NEW UNICA antracita, con bastidor, marco, embellecedor y caja de empotrar; instalada.'))
    a(P('07', '2.9.2.1.5', '3d3tt22.02.02.11', 'ud', 'Red de distribución vertical de TV (todo el edificio)', 1,
        [('E15', 80), ('T21', 9), ('T18', 9), ('E16', 30), ('E21', 12), ('MO01', 7), ('MO02', 5.5)],
        motivo='Partida a tanto alzado (1 ud) para «todo el edificio» sin metros ni plantas. Las habitaciones reciben la TV por IPTV (156 Smart TV configuradas), así que se presupuesta solo el coaxial vertical y de zonas comunes: 80 m de T100 y 9 derivadores. Si los planos piden coaxial a habitaciones, esta partida se multiplica.',
        nota='Partida sin medición en el proyecto: el precio cubre una red vertical de coaxial de unos 80 m. Si hubiera que llevar coaxial a cada habitación, se revisaría.'))
    a(P('07', '2.9.2.1.6', '3d3tt22.02.02.12', 'ud', 'Sistema de captación de satélite (parabólica 82 cm y LNB quattro)', 1,
        [('T20A', 1), ('T20B', 1), ('T20C', 1), ('E15', 30), ('E16', 6), ('E21', 5), ('MO01', 3), ('MO02', 3)]))
    a(P('07', '2.9.2.2.1', '3d3tt22.02.2.1', 'ud', 'Fuente de alimentación Ekselans FA 2600P 12 V', 1, [('T08', 1), ('MO01', 0.25)], nota='El multiswitch MS QCF 916 ya trae su propia fuente de alimentación (la ficha del distribuidor lo indica: «con FA incluida»). Esta segunda fuente la mide la constructora y se mantiene; si la dirección facultativa confirma que no hace falta, se puede quitar.'))
    a(P('07', '2.9.2.2.2', '3d3tt22.02.2.2', 'ud', 'Multiswitch Ekselans MS QCF 916 (9 entradas, 16 salidas)', 1, [('T06', 1), ('E16', 18), ('MO01', 1)]))
    a(P('07', '2.9.2.2.3', '3d3tt22.02.2.3', 'ud', 'Chasis rack Ekselans CHR TR', 1, [('T10', 1), ('MO01', 0.5)],
        oculto=True, etiqueta='SUPRIMIDA · duplicada', motivo='Duplicada: el chasis ya está en el equipo de cabecera (2.9.2.1.2) y un solo chasis admite los 5 módulos.'))
    a(P('07', '2.9.2.2.4', '3d3tt22.02.2.4', 'ud', 'Fuente modular Ekselans FA 524 KEY', 1, [('T11', 1), ('MO01', 0.5)],
        oculto=True, etiqueta='SUPRIMIDA · duplicada', motivo='Duplicada: la fuente ya está en el equipo de cabecera (2.9.2.1.2).'))
    a(P('07', '2.9.2.2.5', '3d3tt22.02.2.5', 'ud', 'Transmodulador Ekselans CM 8TC-IP (TDT a IP)', 1, [('T13', 1), ('MO01', 2)]))
    a(P('07', '2.9.2.2.6', '3d3tt22.02.2.6', 'ud', 'Transmodulador Ekselans 1 entrada, 4 sintonizadores TDT con 2 CI, a IP', 1, [('T14', 1), ('MO01', 2)],
        motivo='En la medición esta línea no lleva referencia de fabricante; se añade la del modelo Ekselans que cumple la descripción.'))
    a(P('07', '2.9.2.2.7', '3d3tt22.02.2.7', 'ud', 'Transmodulador Ekselans CM 8SH-IP (satélite a IP)', 1, [('T15', 1), ('MO01', 2)]))
    a(P('07', '2.9.2.2.8', '3d3tt22.02.2.8', 'ud', 'Transmodulador Ekselans CM 8S 2CI-IP (satélite con 2 CI a IP)', 1, [('T16', 1), ('MO01', 2)]))
    a(P('07', '2.9.2.2.9', '3d3tt22.02.2.9', 'ud', 'Conector F macho roscado Ekselans CFR 6 EK', 100, [('T17', 1), ('MO01', 0.05)]))
    a(P('07', '2.9.2.2.10', '3d3tt22.02.2.10', 'ud', 'Carga terminal F 75 ohm', 50, [('T18', 1), ('MO01', 0.02)],
        titulo_original='Carga terminal F 75 Ohm Ekselans CF 2150',
        motivo='Se presupuesta una carga F de 75 ohm equivalente (Tecatel), de un proveedor que ya se usa en esta obra.'))
    a(P('07', '2.9.2.2.11', '3d3tt22.02.2.11', 'ud', 'Repartidor de 2 salidas 5-2400 MHz con paso de corriente', 1, [('T19', 1), ('MO01', 0.25)],
        titulo_original='Repartidor clase A de 2 salidas Ekselans RF 12',
        motivo='Se presupuesta el repartidor Televés 519502 (serie 5150): 5-2400 MHz, conector F y paso de corriente de las salidas a la entrada, como pide la medición. Sus pérdidas (4-5 dB) son parecidas a las del RF 12 (3,8 dB a 862 MHz y 4,9 dB a 2400 MHz); la ficha del distribuidor no indica la clase de apantallamiento.',
        long_desc='Repartidor de 2 salidas Televés 519502 (equivalente al Ekselans RF 12 de la medición), 5-2400 MHz, conectores F, con paso de corriente continua; instalado.'))
    a(P('07', '2.9.2.3.1', '3d3tt22.02.03.3', 'ud', 'Configuración remota del sistema IPTV', 1, [('MO01', 8)]))
    a(P('07', '2.9.2.3.2', '3d3tt22.02.03.4', 'ud', 'Configuración de Smart TV de habitación', 156, [('MO01', 0.10)]))
    a(P('07', '2.9.2.3.3', '3d3tt22.02.03.5', 'ud', 'Puesta en marcha del sistema IPTV', 1, [('MO01', 8), ('MO02', 4)]))
    return L


def legal(nueva, cobre, fibras, orden_leg=None, orden_cert=None, cert_orig_txt=False):
    dias = math.ceil(cobre / 200 + fibras / 100)
    L = [
        P('05', orden_leg, '3d3tt16.05.02' if orden_leg else None, 'ud', ('OPCIONAL — ' if nueva else '') + 'Legalización de la instalación de voz y datos', None if nueva else 1,
          [('LEG01', 1), ('MO01', 16)], cant=1, nueva=nueva, oculto=nueva, etiqueta=('OPCIONAL · no suma en el total' if nueva else None),
          motivo=('No figura en la hoja de L5 (X5 sí la mide, 2.3.5.2). Se deja como opcional: la legalización ante Industria solo es obligatoria si el edificio está sujeto al reglamento de ICT (por ejemplo, en propiedad horizontal o arrendado más de un año), y eso hay que confirmarlo con la propiedad.' if nueva else None),
          long_desc='Proyecto, visado colegial, presentación y seguimiento ante Industria y entidades colaboradoras, tasas, pruebas reglamentarias y documentación final de obra (planos as-built, protocolos, certificados y garantías).'),
        P('05', orden_cert, '3d3tt16.05.03' if orden_cert else None, 'ud', 'Certificación del cableado estructurado clase EA (Cat.6A) y de la fibra', None if nueva else 1,
          [('MO01', dias * 8), ('MO02', dias * 8)], cant=1, nueva=nueva,
          titulo_original=('Certificación clase E según 2ª revisión ISO/IEC 11801' if cert_orig_txt else None),
          motivo=(f"La medición pide certificar en clase E (Cat.6, 250 MHz) y toda la red es Cat.6A: hay que certificar en clase EA (500 MHz). " if cert_orig_txt else '') +
                 ("L5 no tiene partida de certificación, pero sus tomas se piden «verificadas y certificadas» (2.3.2.4 a 2.3.2.7): la certificación es obligatoria y se valora aquí. " if nueva else '') +
                 f"Se certifican {cobre} enlaces de cobre y {fibras // 2} fibras ({fibras} extremos), con certificador propio del instalador.",
          long_desc='Certificación de todos los enlaces de cobre en clase EA según ISO/IEC 11801 y de la fibra óptica, con certificador propio del instalador, con entrega de informes y del certificado de calibración del equipo.'),
    ]
    return L


def construir(EDIF):
    E = EDIF
    lista = partidas_comunes(E)
    # numeración y conversión al formato del presupuesto online
    dataCoste = []
    contador = {}
    for p in lista:
        contador[p['cap']] = contador.get(p['cap'], 0) + 1
        pid = f"{p['cap']}.{contador[p['cap']]:03d}"
        desc_rec = []
        mat_sum = 0.0      # material que se vende por unidad
        mat_lin = 0.0      # material que se vende por longitud (lleva mermas)
        mo_sum = 0.0
        for clave, rend in p['rec']:
            m = material(clave)
            tipo = 'mo' if clave.startswith('MO') else ('maq' if clave.startswith(('MQ', 'S0', 'LEG', 'SUB')) else 'mat')
            desc_rec.append({'tipo': tipo, 'codigo': clave, 'desc': m['desc'], 'ud': m['ud'],
                             'rend': round(rend, 4), 'precio': m['precio']})
            if tipo == 'mat' and m['ud'] != 'ud':
                mat_lin += rend * m['precio']
            elif tipo == 'mat':
                mat_sum += rend * m['precio']
            else:
                mo_sum += rend * m['precio']
        item = {
            'id': pid, 'cap': p['cap'], 'ud': p['ud'], 'titulo': p['titulo'], 'desc': p['titulo'],
            'cant': p['cant'], 'mo': r2(mo_sum), 'mat': round(r2(mat_lin) + r2(mat_sum), 2), 'mat_lineal': r2(mat_lin),
            'descompuesto': desc_rec,
            'longDesc': p['long_desc'] or p['titulo'],
        }
        if p['orden']:
            item['old_id'] = f"{p['orden']} · {p['codigo']}"
            item['cant_original'] = p['cant_orig']
        if p['motivo']:
            item['motivo'] = p['motivo']
        if p['nueva']:
            item['nueva'] = True
        if p['titulo_original']:
            item['cambio_modelo'] = True
            item['titulo_original'] = p['titulo_original']
        if p['oculto']:
            item['oculto'] = True
            item['etiqueta_oculto'] = p['etiqueta'] or 'No suma'
        if p['nota']:
            item['nota_cliente'] = p['nota']
        if p['cap'] in MARGEN_CAP:
            item['bi_modifier'] = MARGEN_CAP[p['cap']]
        dataCoste.append(item)

    # ---------- medios auxiliares, transporte y vehículos (según duración) ----------
    h_tec = sum(r['rend'] * it['cant'] for it in dataCoste if not it.get('oculto') for r in it['descompuesto'] if r['codigo'] == 'MO01')
    h_aux = sum(r['rend'] * it['cant'] for it in dataCoste if not it.get('oculto') for r in it['descompuesto'] if r['codigo'] == 'MO02')
    eq = E['equipo']
    horas_mes = 8 * 21
    meses = max(h_tec / (eq['tecnicos'] * horas_mes), h_aux / (eq['auxiliares'] * horas_mes))
    meses_obra = math.ceil(meses * 2) / 2 + 0.5   # + medio mes de puesta en marcha y remates
    furgos = eq['furgonetas']
    portes = E['portes']
    dec = lambda x: f"{x:.1f}".replace(".", ",").replace(",0", "") if abs(x - round(x)) < 1e-9 else f"{x:.1f}".replace(".", ",")
    mil = lambda x: f"{round(x):,}".replace(",", ".")
    resumen_plazo = (f"Mano de obra del presupuesto: {mil(h_tec)} h de técnico y {mil(h_aux)} h de auxiliar. "
                     f"Con un equipo de {eq['tecnicos']} técnicos y {eq['auxiliares']} auxiliares (8 h/día, 21 días/mes) son {dec(meses)} meses de trabajo; "
                     f"se cuentan {dec(meses_obra)} meses con la puesta en marcha y los remates.")
    meses_furgo = furgos * (meses_obra - 0.5) + 0.5   # en el medio mes de remates basta una furgoneta
    for (titulo, clave, cant, ld) in [
            ('Alquiler de furgonetas de obra', 'S03', meses_furgo,
             f"{furgos} furgonetas de carga mediana en alquiler de larga duración durante {dec(meses_obra - 0.5)} meses y una sola en el medio mes de remates ({dec(meses_furgo)} meses-furgoneta). {resumen_plazo}"),
            ('Combustible y aparcamiento en Madrid', 'S04', meses_furgo,
             f"Combustible (unos 1.200 km al mes por furgoneta, una sola obra fija) y aparcamiento regulado (SER), {dec(meses_furgo)} meses-furgoneta. Las furgonetas deben tener al menos etiqueta ambiental B: sin etiqueta no pueden circular por Madrid."),
            ('Portes de material desde distribuidor a obra', 'S05', portes,
             f"{portes} portes de material (envíos de distribuidor a obra y recogidas) a lo largo de la obra.")]:
        m = material(clave)
        dataCoste.append({
            'id': f"10.{len([x for x in dataCoste if x['cap'] == '10']) + 1:03d}", 'cap': '10', 'ud': m['ud'],
            'titulo': titulo, 'desc': titulo, 'cant': round(cant, 2), 'mo': m['precio'], 'mat': 0,
            'descompuesto': [{'tipo': 'maq', 'codigo': clave, 'desc': m['desc'], 'ud': m['ud'], 'rend': 1, 'precio': m['precio']}],
            'longDesc': ld, 'nueva': True,
            'motivo': 'Partida propia del instalador (no figura en la solicitud): en la oferta a la constructora este coste se reparte dentro de los precios unitarios.',
        })

    # ---------- hoja de materiales: cantidades = suma de rendimiento x medición ----------
    usos = {}
    for it in dataCoste:
        if it.get('oculto'):
            continue
        for r in it['descompuesto']:
            if r['tipo'] in ('mat', 'maq'):
                usos[r['codigo']] = usos.get(r['codigo'], 0) + r['rend'] * it['cant']
    grupos = [
        ('CAPÍTULO 1 · CANALIZACIÓN, TIERRAS Y CABLEADO ELÉCTRICO', lambda k: k.startswith('E')),
        ('CAPÍTULO 2 · CABLEADO ESTRUCTURADO, FIBRA Y ARMARIOS', lambda k: k.startswith('B')),
        ('CAPÍTULO 3 · ELECTRÓNICA DE RED, SAI Y SEGURIDAD', lambda k: k.startswith('D')),
        ('CAPÍTULO 4 · CCTV Y VIDEOPORTERO', lambda k: k.startswith('C')),
        ('CAPÍTULO 5 · TELEVISIÓN, IPTV, LLAMADA DE ASEOS Y SEMÁFOROS', lambda k: k.startswith(('T', 'SUB'))),
        ('CAPÍTULO 6 · ALQUILERES, VEHÍCULOS Y SERVICIOS', lambda k: k.startswith(('MQ', 'S0', 'LEG'))),
    ]
    dataMaterial = [{'id': 'TIT-MO', 'desc': 'MANO DE OBRA (COSTE EMPRESA, MADRID 2026)', 'ud': '', 'cant': 0, 'precio': 0, 'pvp': 0, 'tipo': 'titulo'}]
    for clave in ('MO01', 'MO02'):
        m = material(clave)
        dataMaterial.append({'id': clave, 'desc': m['desc'], 'ud': 'h', 'cant': 0, 'precio': m['precio'], 'pvp': m['precio'], 'tipo': 'mo'})
    en_medicion = {r['codigo'] for it in dataCoste if not it.get('nueva') for r in it['descompuesto']}
    for i, (tit, filtro) in enumerate(grupos):
        claves = [k for k in CAT if filtro(k) and k in usos and not k.startswith('MO')]
        if not claves:
            continue
        dataMaterial.append({'id': f'TIT-{i}', 'desc': tit, 'ud': '', 'cant': 0, 'precio': 0, 'pvp': 0, 'tipo': 'titulo'})
        for k in claves:
            m = material(k)
            reg = {'id': k, 'desc': m['desc'], 'ud': m['ud'], 'cant': round(usos[k], 3), 'precio': m['precio'],
                   'pvp': m['pvp'], 'tipo': 'maq' if k.startswith(('MQ', 'S0', 'LEG', 'SUB')) else 'mat',
                   'url': m['url'], 'proveedor': m['proveedor']}
            if m['ref_proveedor']:
                reg['ref_proveedor'] = m['ref_proveedor']
            if m['estimado']:
                reg['estimado'] = True
            if m['busqueda']:
                reg['busqueda'] = True
            if m['nombre_original']:
                reg['cambio'] = True
                reg['nombre_original'], reg['motivo_cambio'] = m['nombre_original'], m['motivo_cambio']
            elif k in CAMBIOS:
                reg['cambio'] = True
                reg['nombre_original'], reg['motivo_cambio'] = CAMBIOS[k]
            # el nombre «original» tiene que ser el de la hoja de este edificio; en partidas añadidas no hay original
            if reg.get('cambio') and k not in en_medicion:
                for c in ('cambio', 'nombre_original', 'motivo_cambio'):
                    reg.pop(c, None)
            if reg.get('cambio') and k in E.get('nombres_originales', {}):
                reg['nombre_original'] = E['nombres_originales'][k]
            if m['sin_ficha']:
                reg['sin_ficha'] = m['sin_ficha']
            if m['web']:
                reg['web'] = m['web']
            if m['oferta']:
                reg['oferta'] = m['oferta']
            dataMaterial.append(reg)
    capitulos = {k: v for k, v in CAPITULOS.items() if any(it['cap'] == k for it in dataCoste)}
    return dataCoste, dataMaterial, capitulos, {'h_tec': h_tec, 'h_aux': h_aux, 'meses': meses_obra, 'furgos': furgos}


if __name__ == '__main__':
    from edificios import EDIFICIOS, notas_para
    for bid, E in EDIFICIOS.items():
        dataCoste, dataMaterial, caps, plazo = construir(E)
        datos = {
            'info': E['info'],
            'config': {'GG': 0.15, 'BI': 0.10, 'IVA': 0, 'iva_isp': 0.21, 'mermas': 3, 'volatilidad': 3, 'ajuste2023': 0},
            # mermas y volatilidad en %, como los deslizadores de la web; GG y BI en tanto por uno.
            # IVA 0 en factura por inversión del sujeto pasivo (art. 84.Uno.2.º f LIVA); la constructora lo declara al 21 %:
            # el 10 % no se aplica a las subcontratas (AEAT) y un hotel no es vivienda.
            'capitulos': caps,
            'dataCoste': dataCoste,
            'dataMaterial': dataMaterial,
        }
        datos.update(notas_para(bid, E, plazo, dataCoste))
        carpeta = os.path.join(AQUI, bid, 'partidas')
        os.makedirs(carpeta, exist_ok=True)
        with open(os.path.join(carpeta, f'{bid}.json'), 'w', encoding='utf-8') as f:
            json.dump(datos, f, ensure_ascii=False, indent=1)
        with open(os.path.join(carpeta, 'index.json'), 'w', encoding='utf-8') as f:
            json.dump({'presupuestos': [
                {'id': 'l5', 'carpeta': 'l5', 'nombre': 'L5 · Hotel Labastida 5 — Instalaciones especiales',
                 'descripcion': 'Telecomunicaciones, CCTV, seguridad, TV/IPTV y llamada de aseos. 73 habitaciones.'},
                {'id': 'x5', 'carpeta': 'x5', 'nombre': 'X5 · Residencia Xaudaró 5 — Instalaciones especiales',
                 'descripcion': 'Telecomunicaciones, CCTV, seguridad, TV/IPTV, llamada de aseos y semáforos de garaje.'},
            ]}, f, ensure_ascii=False, indent=1)
        print(f"{bid}: {len(dataCoste)} partidas, {len([m for m in dataMaterial if m['tipo'] in ('mat', 'maq')])} suministros, "
              f"{plazo['h_tec']:.0f} h técnico / {plazo['h_aux']:.0f} h auxiliar, {plazo['meses']} meses")
