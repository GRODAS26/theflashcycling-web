#!/usr/bin/env python3
"""Equipos élite y sub-23: plantillas, bajas y resultados por corredor.

Es el único sitio que conoce la forma de fuente/equipos.json. Lo usan build.py (para generar
/equipos/ y /corredores/) y la tarea programada (para ir completando plantillas y resultados).

Uso por línea de órdenes (desde la raíz del repo):
  python3 fuente/equipos.py estado
  python3 fuente/equipos.py sin-perfil [N]    corredores sin perfil, en orden de ranking (los siguientes a completar)
      equipos en orden de ranking, con corredores, bajas y resultados (para saber cuál completar)
  python3 fuente/equipos.py corredor EQUIPO "Nombre" renueva|ficha|continua URL [--desde "Equipo"] [--no-oficial] [--nacimiento AAAA]
  python3 fuente/equipos.py baja EQUIPO "Nombre" URL [--destino "Equipo"]
  python3 fuente/equipos.py resultado "Nombre" AAAA-MM-DD "Carrera" PUESTO URL
  python3 fuente/equipos.py destacado "Nombre" TEMPORADA "Texto" URL      (palmarés: victorias y títulos de temporadas pasadas)
  python3 fuente/equipos.py perfil "Nombre" URL [--completo "Nombre Apellido Apellido"] [--nacimiento AAAA-MM-DD]
                                   [--lugar "Ciudad"] [--nacionalidad "España"] [--altura 1.82] [--peso 68]
  python3 fuente/equipos.py trayectoria "Nombre" "2024-2025" "Equipo" URL   (equipos anteriores)

Antes de añadir datos de una ficha externa (ProCyclingStats, FirstCycling…), comprueba que es el mismo corredor:
el año de nacimiento debe cuadrar con élite/sub-23 y la ficha debe mostrar su equipo actual o el de procedencia.
Fotos: solo las que envíe el equipo o el corredor con permiso (campo «foto» con src en media/corredores/, crédito y permiso).

EQUIPO es el slug del equipo (lo muestra «estado»). Toda línea nueva necesita la URL de su fuente.
"""
import json, os, re, sys, unicodedata

MOVIMIENTOS = ('renueva', 'ficha', 'continua')


class DatoInvalido(ValueError):
    pass


def _ruta(root):
    return os.path.join(root, 'fuente', 'equipos.json')


def slug(texto):
    s = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    return '-'.join(re.findall(r'[a-z0-9]+', s))


def normaliza(texto):
    """Texto sin acentos ni mayúsculas, para buscar nombres dentro de las noticias."""
    s = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    return ' '.join(re.findall(r'[a-z0-9]+', s))


def _url(u, donde):
    if not (isinstance(u, str) and u.startswith(('https://', 'http://'))):
        raise DatoInvalido(f'Falta la fuente (URL) en {donde}')


def validar_perfil(c, donde):
    """Campos opcionales del perfil: si están, tienen que tener sentido y fuente."""
    p = c.get('perfil')
    if p:
        _url(p.get('fuente'), f'perfil de {donde}')
        if p.get('altura') is not None and not 1.4 <= float(p['altura']) <= 2.2:
            raise DatoInvalido(f'Altura imposible en {donde}: {p["altura"]} (en metros, p. ej. 1.82)')
        if p.get('peso') is not None and not 40 <= float(p['peso']) <= 110:
            raise DatoInvalido(f'Peso imposible en {donde}: {p["peso"]} (en kg)')
    nac = (p or {}).get('nacimiento') or c.get('nacimiento')
    if nac and not re.fullmatch(r'(19[89]\d|20[01]\d)(-\d{2}-\d{2})?', nac):
        raise DatoInvalido(f'Nacimiento no válido en {donde}: {nac} (AAAA o AAAA-MM-DD, entre 1980 y 2019)')
    for t in c.get('trayectoria', []):
        if not t.get('temporadas') or not t.get('equipo'):
            raise DatoInvalido(f'Trayectoria incompleta en {donde}: {t}')
        _url(t.get('fuente'), f'trayectoria de {donde}')
    f = c.get('foto')
    if f and not (f.get('src', '').startswith('media/corredores/') and f.get('credito') and f.get('permiso')):
        raise DatoInvalido(f'Foto de {donde}: necesita src en media/corredores/, crédito y permiso')


def validar(datos):
    slugs_eq, slugs_co = set(), {}
    for eq in datos['equipos']:
        for k in ('slug', 'nombre'):
            if not eq.get(k):
                raise DatoInvalido(f'Equipo sin «{k}»: {eq}')
        if eq['slug'] in slugs_eq:
            raise DatoInvalido(f'Equipo repetido: {eq["slug"]}')
        slugs_eq.add(eq['slug'])
        for c in eq.get('corredores', []):
            donde = f'{c.get("nombre")} ({eq["nombre"]})'
            if not c.get('nombre'):
                raise DatoInvalido(f'Corredor sin nombre en {eq["nombre"]}')
            if c.get('movimiento') not in MOVIMIENTOS:
                raise DatoInvalido(f'Movimiento no válido en {donde}: {c.get("movimiento")}')
            _url(c.get('fuente'), donde)
            s = slug(c['nombre'])
            if s in slugs_co:
                raise DatoInvalido(f'{c["nombre"]} aparece en dos plantillas: {slugs_co[s]} y {eq["nombre"]}')
            slugs_co[s] = eq['nombre']
            for r in c.get('resultados', []):
                if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', r.get('fecha', '')) or not r.get('carrera') or not isinstance(r.get('puesto'), int):
                    raise DatoInvalido(f'Resultado incompleto en {donde}: {r}')
                _url(r.get('fuente'), f'resultado de {donde}')
            for d in c.get('destacados', []):
                _url(d.get('fuente'), f'destacado de {donde}')
            validar_perfil(c, donde)
        for b in eq.get('bajas', []):
            _url(b.get('fuente'), f'baja {b.get("nombre")} ({eq["nombre"]})')


def cargar(root):
    """Datos validados. Añade a cada corredor su «slug» y a cada equipo su «posicion» en el ranking."""
    with open(_ruta(root), encoding='utf-8') as f:
        datos = json.load(f)
    validar(datos)
    for i, eq in enumerate(datos['equipos'], 1):
        eq['posicion'] = i
        for c in eq.get('corredores', []):
            c['slug'] = slug(c['nombre'])
            c.setdefault('resultados', [])
            c['resultados'].sort(key=lambda r: r['fecha'], reverse=True)
            c.get('trayectoria', []).sort(key=_ultimo_anio, reverse=True)
    return datos


def _guardar(root, datos):
    validar(datos)
    tmp = _ruta(root) + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
        f.write('\n')
    os.replace(tmp, _ruta(root))


def _leer(root):
    with open(_ruta(root), encoding='utf-8') as f:
        return json.load(f)


def _equipo(datos, slug_equipo):
    for eq in datos['equipos']:
        if eq['slug'] == slug_equipo:
            return eq
    raise DatoInvalido(f'No hay ningún equipo «{slug_equipo}». Mira los slugs con: python3 fuente/equipos.py estado')


def _corredor(datos, nombre):
    s = slug(nombre)
    for eq in datos['equipos']:
        for c in eq.get('corredores', []):
            if slug(c['nombre']) == s:
                return c
    raise DatoInvalido(f'{nombre} no está en ninguna plantilla. Añádelo antes con «corredor».')


def poner_corredor(root, slug_equipo, nombre, movimiento, fuente, desde=None, oficial=True, nacimiento=None):
    """Añade el corredor a la plantilla, o lo pasa de otra plantilla a esta (y lo anota como baja allí)."""
    datos = _leer(root)
    destino = _equipo(datos, slug_equipo)
    s = slug(nombre)
    previo = None
    for eq in datos['equipos']:
        for c in list(eq.get('corredores', [])):
            if slug(c['nombre']) == s:
                if eq is destino:
                    raise DatoInvalido(f'{nombre} ya está en {destino["nombre"]}')
                eq['corredores'].remove(c)
                eq.setdefault('bajas', []).append({'nombre': c['nombre'], 'destino': destino['nombre'], 'fuente': fuente})
                previo = c
    nuevo = {'nombre': nombre.strip(), 'movimiento': movimiento, 'fuente': fuente}
    if desde:
        nuevo['desde'] = desde
    if not oficial:
        nuevo['oficial'] = False
    if nacimiento:
        nuevo['nacimiento'] = nacimiento
    if previo:  # conserva su historial
        for k in ('resultados', 'destacados', 'nacimiento'):
            if previo.get(k):
                nuevo.setdefault(k, previo[k])
    destino.setdefault('corredores', []).append(nuevo)
    _guardar(root, datos)


def poner_baja(root, slug_equipo, nombre, fuente, destino=None):
    datos = _leer(root)
    eq = _equipo(datos, slug_equipo)
    eq['corredores'] = [c for c in eq.get('corredores', []) if slug(c['nombre']) != slug(nombre)]
    if any(slug(b['nombre']) == slug(nombre) for b in eq.get('bajas', [])):
        raise DatoInvalido(f'{nombre} ya figura como baja de {eq["nombre"]}')
    baja = {'nombre': nombre.strip(), 'fuente': fuente}
    if destino:
        baja['destino'] = destino
    eq.setdefault('bajas', []).append(baja)
    _guardar(root, datos)


def poner_resultado(root, nombre, fecha, carrera, puesto, fuente):
    datos = _leer(root)
    c = _corredor(datos, nombre)
    res = c.setdefault('resultados', [])
    if any(r['fecha'] == fecha and normaliza(r['carrera']) == normaliza(carrera) for r in res):
        raise DatoInvalido(f'Ese resultado de {nombre} ya está anotado')
    res.append({'fecha': fecha, 'carrera': carrera.strip(), 'puesto': int(puesto), 'fuente': fuente})
    _guardar(root, datos)


def poner_destacado(root, nombre, temporada, texto, fuente):
    datos = _leer(root)
    _corredor(datos, nombre).setdefault('destacados', []).append({'temporada': int(temporada), 'texto': texto.strip(), 'fuente': fuente})
    _guardar(root, datos)


def _ultimo_anio(t):
    anios = re.findall(r'\d{4}', t['temporadas'])
    return max(map(int, anios)) if anios else 0


def sin_perfil(root):
    """Corredores sin perfil, en orden de ranking de su equipo: los primeros son los que hay que completar antes."""
    return [(eq['slug'], c['nombre']) for eq in cargar(root)['equipos'] for c in eq.get('corredores', []) if not c.get('perfil')]


def poner_perfil(root, nombre, fuente, **campos):
    """Datos personales (nombre completo, nacimiento, lugar, nacionalidad, altura, peso) con su fuente."""
    datos = _leer(root)
    c = _corredor(datos, nombre)
    perfil = c.setdefault('perfil', {})
    for k, v in campos.items():
        if v not in (None, ''):
            perfil[k] = float(v) if k in ('altura', 'peso') else v.strip()
    perfil['fuente'] = fuente
    _guardar(root, datos)


def poner_trayectoria(root, nombre, temporadas, equipo, fuente):
    datos = _leer(root)
    t = _corredor(datos, nombre).setdefault('trayectoria', [])
    if any(x['temporadas'] == temporadas and normaliza(x['equipo']) == normaliza(equipo) for x in t):
        raise DatoInvalido('Esa etapa ya está anotada')
    t.append({'temporadas': temporadas.strip(), 'equipo': equipo.strip(), 'fuente': fuente})
    t.sort(key=_ultimo_anio, reverse=True)
    _guardar(root, datos)


def resumen(c, temporada):
    """Victorias y podios de la temporada en curso."""
    res = [r for r in c.get('resultados', []) if r['fecha'].startswith(str(temporada))]
    return sum(r['puesto'] == 1 for r in res), sum(r['puesto'] <= 3 for r in res)


def _opcion(args, nombre):
    if nombre in args:
        i = args.index(nombre)
        valor = args[i + 1]
        del args[i:i + 2]
        return valor
    return None


def _main(argv):
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    args = argv[1:]
    orden = args.pop(0) if args else ''
    try:
        if orden == 'estado':
            datos = cargar(root)
            for eq in datos['equipos']:
                res = sum(len(c['resultados']) for c in eq.get('corredores', []))
                print(f'{eq["posicion"]:>2}. {eq["slug"]:<36} corredores: {len(eq.get("corredores", [])):>2}  bajas: {len(eq.get("bajas", [])):>2}  resultados: {res}')
        elif orden == 'corredor':
            oficial = '--no-oficial' not in args
            if not oficial:
                args.remove('--no-oficial')
            desde, nac = _opcion(args, '--desde'), _opcion(args, '--nacimiento')
            eq, nombre, mov, url = args
            if mov not in MOVIMIENTOS:
                raise DatoInvalido(f'Movimiento no válido: {mov} (usa {", ".join(MOVIMIENTOS)})')
            poner_corredor(root, eq, nombre, mov, url, desde, oficial, nac)
            print('Añadido:', nombre)
        elif orden == 'baja':
            destino = _opcion(args, '--destino')
            eq, nombre, url = args
            poner_baja(root, eq, nombre, url, destino)
            print('Baja anotada:', nombre)
        elif orden == 'resultado':
            nombre, fecha, carrera, puesto, url = args
            poner_resultado(root, nombre, fecha, carrera, puesto, url)
            print('Resultado anotado:', nombre, carrera, puesto)
        elif orden == 'sin-perfil':
            lista = sin_perfil(root)
            for eq, nombre in lista[:int(args[0]) if args else len(lista)]:
                print(f'{eq:<36} {nombre}')
            print(f'Sin perfil: {len(lista)}')
        elif orden == 'perfil':
            campos = {k: _opcion(args, '--' + k) for k in ('completo', 'nacimiento', 'lugar', 'nacionalidad', 'altura', 'peso')}
            nombre, url = args
            poner_perfil(root, nombre, url, **campos)
            print('Perfil actualizado:', nombre)
        elif orden == 'trayectoria':
            nombre, temporadas, equipo, url = args
            poner_trayectoria(root, nombre, temporadas, equipo, url)
            print('Trayectoria anotada:', nombre, temporadas, equipo)
        elif orden == 'destacado':
            nombre, temporada, texto, url = args
            poner_destacado(root, nombre, temporada, texto, url)
            print('Destacado anotado:', nombre)
        else:
            sys.exit(__doc__)
    except (DatoInvalido, ValueError) as err:
        sys.exit(f'Error: {err}')


if __name__ == '__main__':
    _main(sys.argv)
