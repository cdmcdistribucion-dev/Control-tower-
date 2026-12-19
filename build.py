"""Genera data.json para el Control Tower a partir de la planilla "SIC Liberación CDM".

Publica número de cliente, razón social y localidad de los clientes de los viajes de hoy (para la descarga a Ventas).
No publica importes ni comentarios.
Cruce: Salida (reparto, Status CARGA, Hora REGRESO) -> 4-50 (reparto -> planilla) -> 3-30-8 (planilla -> clientes).
Uso: python build.py [archivo.xlsx]   (sin archivo, descarga la planilla de Google)
"""
import datetime as dt, io, json, sys, urllib.request, warnings
import openpyxl

warnings.filterwarnings('ignore')
SHEET_ID = '1pdu7wrsl1-TF0NSRohjG8AbpV7nFLbSAQL8w4wsTzsA'
AR = dt.timezone(dt.timedelta(hours=-3))

def norm(x):
    if x is None: return ''
    if isinstance(x, float) and x.is_integer(): x = int(x)
    return str(x).strip().upper()
def txt(x): return x.strip() if isinstance(x, str) else ''
def hhmm(x):
    if x is None or x == '': return ''
    if isinstance(x, dt.datetime): return x.strftime('%H:%M')
    s = str(x).strip()
    return s[-5:] if len(s) >= 5 and s[-3] == ':' else s

if len(sys.argv) > 1:
    src = open(sys.argv[1], 'rb').read()
else:
    url = f'https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=xlsx'
    src = urllib.request.urlopen(url, timeout=120).read()
wb = openpyxl.load_workbook(io.BytesIO(src), read_only=True, data_only=True)
now = dt.datetime.now(AR)
hoy = now.strftime('%Y-%m-%d')

rep = {}
for r in list(wb['4-50'].iter_rows(values_only=True))[1:]:
    if not r or r[0] is None: continue
    r = tuple(r) + (None,) * max(0, 26 - len(r))
    rep[norm(r[0])] = {'planilla': norm(r[14]), 'cam': norm(r[4]), 'patente': norm(r[6]),
                       'vuelta': txt(r[17]).title(), 'ol': txt(r[23]) or txt(r[5])}

viajes = []
for r in list(wb['Salida'].iter_rows(values_only=True))[4:]:
    if not r or r[1] is None or not isinstance(r[2], dt.datetime) or r[2].strftime('%Y-%m-%d') != hoy: continue
    k = norm(r[1]); x = rep.get(k, {})
    ok = norm(r[8]) == 'OK'
    reg = hhmm(r[9])
    viajes.append({'reparto': k, 'planilla': x.get('planilla', ''), 'cam': x.get('cam', ''),
                   'patente': norm(r[3]) or x.get('patente', ''), 'ol': txt(r[6]) or x.get('ol', ''),
                   'vuelta': txt(r[7]).title() or x.get('vuelta', ''), 'ok': ok,
                   'hora_salida': hhmm(r[4]) if ok else '', 'hora_regreso': reg,
                   'estado': 'Pendiente' if not ok else ('Regresó' if reg else 'En curso'), 'n_clientes': 0})
por_pl = {v['planilla']: v for v in viajes if v['planilla']}

cli_por_viaje = {}
for r in list(wb['3-30-8'].iter_rows(values_only=True))[1:]:
    if not r or not any(r): continue
    if isinstance(r[21], dt.datetime) and r[21].strftime('%Y-%m-%d') != hoy: continue
    v = por_pl.get(norm(r[17]))
    if not v or not norm(r[1]): continue
    d = cli_por_viaje.setdefault(v['reparto'], {})
    if norm(r[1]) not in d:
        d[norm(r[1])] = {'cliente_cod': norm(r[1]), 'razon_social': txt(r[2]), 'localidad': txt(r[5])}
pend_cli = set()
clientes = []
for v in viajes:
    d = cli_por_viaje.get(v['reparto'], {})
    v['n_clientes'] = len(d)
    if v['estado'] == 'Pendiente': pend_cli |= set(d)
    for c in d.values():
        clientes.append(dict(c, reparto=v['reparto'], planilla=v['planilla'], ol=v['ol'], estado=v['estado']))
clientes.sort(key=lambda c: (c['estado'] != 'Pendiente', c['reparto'], c['razon_social']))

ok = [v for v in viajes if v['ok']]
data = {'leido': now.strftime('%d/%m/%Y %H:%M'), 'dia': hoy,
        'kpis': {'salidos': len(ok), 'en_curso': sum(v['estado'] == 'En curso' for v in ok),
                 'regresaron': sum(v['estado'] == 'Regresó' for v in ok),
                 'pendientes': sum(v['estado'] == 'Pendiente' for v in viajes), 'clientes_pendientes': len(pend_cli)},
        'viajes': viajes, 'clientes': clientes}
json.dump(data, open('data.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(data['leido'], data['kpis'])
