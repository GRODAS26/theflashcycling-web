"""Tests del módulo de equipos, sobre un equipos.json mínimo en una carpeta temporal."""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'fuente'))
import equipos as E  # noqa: E402

URL = 'https://ejemplo.org/noticia'


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(os.path.join(self.root, 'fuente'))
        self.escribir({'temporada': 2027, 'ranking': {}, 'equipos': [
            {'slug': 'uno', 'nombre': 'Equipo Uno', 'corredores': [{'nombre': 'Íker Pérez', 'movimiento': 'renueva', 'fuente': URL}], 'bajas': []},
            {'slug': 'dos', 'nombre': 'Equipo Dos', 'corredores': [], 'bajas': []}]})

    def tearDown(self):
        self.tmp.cleanup()

    def escribir(self, datos):
        with open(E._ruta(self.root), 'w', encoding='utf-8') as f:
            json.dump(datos, f, ensure_ascii=False)

    def datos(self):
        return E._leer(self.root)


class Cargar(Base):
    def test_posicion_y_slug(self):
        d = E.cargar(self.root)
        self.assertEqual([eq['posicion'] for eq in d['equipos']], [1, 2])
        self.assertEqual(d['equipos'][0]['corredores'][0]['slug'], 'iker-perez')

    def test_corredor_en_dos_plantillas_falla(self):
        d = self.datos()
        d['equipos'][1]['corredores'].append({'nombre': 'Iker Perez', 'movimiento': 'ficha', 'fuente': URL})
        self.escribir(d)
        with self.assertRaises(E.DatoInvalido):
            E.cargar(self.root)

    def test_sin_fuente_falla(self):
        d = self.datos()
        d['equipos'][1]['corredores'].append({'nombre': 'Otro', 'movimiento': 'ficha', 'fuente': ''})
        self.escribir(d)
        with self.assertRaises(E.DatoInvalido):
            E.cargar(self.root)


class Corredor(Base):
    def test_anade(self):
        E.poner_corredor(self.root, 'dos', 'Ana López', 'ficha', URL, desde='Júnior')
        c = self.datos()['equipos'][1]['corredores'][0]
        self.assertEqual((c['nombre'], c['desde']), ('Ana López', 'Júnior'))

    def test_cambio_de_equipo_anota_baja_y_conserva_resultados(self):
        E.poner_resultado(self.root, 'Iker Pérez', '2027-03-01', 'Circuito del Guadiana', 1, URL)
        E.poner_corredor(self.root, 'dos', 'Iker Pérez', 'ficha', URL, desde='Equipo Uno')
        d = self.datos()
        self.assertEqual(d['equipos'][0]['corredores'], [])
        self.assertEqual(d['equipos'][0]['bajas'][0]['destino'], 'Equipo Dos')
        self.assertEqual(d['equipos'][1]['corredores'][0]['resultados'][0]['puesto'], 1)

    def test_equipo_inexistente(self):
        with self.assertRaises(E.DatoInvalido):
            E.poner_corredor(self.root, 'tres', 'X', 'ficha', URL)


class Resultado(Base):
    def test_resumen_de_temporada(self):
        E.poner_resultado(self.root, 'iker perez', '2027-03-01', 'Guadiana', 1, URL)
        E.poner_resultado(self.root, 'Iker Pérez', '2027-04-11', 'Torredonjimeno', 3, URL)
        E.poner_resultado(self.root, 'Iker Pérez', '2026-05-17', 'Vigo', 1, URL)
        c = E.cargar(self.root)['equipos'][0]['corredores'][0]
        self.assertEqual(E.resumen(c, 2027), (1, 2))
        self.assertEqual(c['resultados'][0]['fecha'], '2027-04-11')

    def test_duplicado_y_corredor_desconocido(self):
        E.poner_resultado(self.root, 'Iker Pérez', '2027-03-01', 'Guadiana', 1, URL)
        with self.assertRaises(E.DatoInvalido):
            E.poner_resultado(self.root, 'Iker Pérez', '2027-03-01', 'guadiana', 2, URL)
        with self.assertRaises(E.DatoInvalido):
            E.poner_resultado(self.root, 'Nadie', '2027-03-01', 'Guadiana', 1, URL)


class Perfil(Base):
    def test_perfil_y_trayectoria(self):
        E.poner_perfil(self.root, 'Iker Pérez', URL, completo='Iker Pérez Lucas', nacimiento='2005-05-07', altura='1.82', peso='68')
        E.poner_trayectoria(self.root, 'Iker Pérez', '2024', 'Equipo Júnior', URL)
        E.poner_trayectoria(self.root, 'Iker Pérez', '2025-2026', 'Equipo Uno', URL)
        c = E.cargar(self.root)['equipos'][0]['corredores'][0]
        self.assertEqual((c['perfil']['altura'], c['perfil']['peso']), (1.82, 68.0))
        self.assertEqual(c['trayectoria'][0]['temporadas'], '2025-2026')

    def test_datos_imposibles(self):
        for malo in ({'altura': '182'}, {'peso': '6.8'}, {'nacimiento': '1977-05-09'}):
            with self.assertRaises(E.DatoInvalido):
                E.poner_perfil(self.root, 'Iker Pérez', URL, **malo)

    def test_foto_sin_permiso_falla(self):
        d = self.datos()
        d['equipos'][0]['corredores'][0]['foto'] = {'src': 'media/corredores/x.jpg', 'credito': 'Equipo'}
        self.escribir(d)
        with self.assertRaises(E.DatoInvalido):
            E.cargar(self.root)


class Baja(Base):
    def test_quita_de_la_plantilla(self):
        E.poner_baja(self.root, 'uno', 'Iker Pérez', URL, destino='Profesional')
        d = self.datos()
        self.assertEqual(d['equipos'][0]['corredores'], [])
        self.assertEqual(d['equipos'][0]['bajas'][0]['destino'], 'Profesional')


if __name__ == '__main__':
    unittest.main()
