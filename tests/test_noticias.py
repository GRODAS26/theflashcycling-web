"""Tests del módulo de noticias, sobre una copia mínima del repo en una carpeta temporal.

Ejecutar desde la raíz:  python3 -m unittest discover -s tests
"""
import json, os, sys, tempfile, unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'fuente'))
import noticias as N  # noqa: E402

TEXTO = {'title': 'Pérez gana en Tomelloso', 'dek': 'Primera victoria del año.', 'category': 'Resultados',
         'paragraphs': ['Párrafo uno.', '  ', 'Párrafo dos.'], 'sources': [{'label': 'Ciclo21 · Crónica', 'url': 'https://ciclo21.com/x'}],
         'cover_alt': 'Pérez levanta los brazos en meta'}


class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.datos, self.pend, self.proc, self.slides = N._rutas(self.root)
        for d in (self.pend, os.path.join(self.root, 'contenido', 'imagenes')):
            os.makedirs(d)
        self.escribir(self.datos, [{'slug': 'antigua', 'title': 'Antigua', 'dek': 'x', 'date': '2026-11-01',
                                    'category': 'Actualidad', 'paragraphs': ['x']}])

    def tearDown(self):
        self.tmp.cleanup()

    def escribir(self, path, data):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)

    def pendiente(self, codigo, fecha, con_portada=True, diapositivas=False):
        post = {'codigo': codigo, 'permalink': f'https://www.instagram.com/p/{codigo}/', 'fecha': fecha, 'tipo': 'IMAGE', 'pie': 'pie'}
        if con_portada:
            post['portada'] = f'contenido/imagenes/ig-{codigo}.jpg'
            open(os.path.join(self.root, post['portada']), 'wb').close()
        if diapositivas:
            os.makedirs(os.path.join(self.slides, codigo))
            open(os.path.join(self.slides, codigo, '1.jpg'), 'wb').close()
        self.escribir(os.path.join(self.pend, f'{codigo}.json'), post)


class Publicar(Repo):
    def test_publica_al_principio_con_datos_del_pendiente(self):
        self.pendiente('ABC', '2026-12-01', diapositivas=True)
        slug = N.publicar(self.root, 'ABC', TEXTO)
        self.assertEqual(slug, 'perez-gana-en-tomelloso')
        primera = N._leer(self.datos)[0]
        self.assertEqual(primera['date'], '2026-12-01')
        self.assertEqual(primera['instagram_url'], 'https://www.instagram.com/p/ABC/')
        self.assertEqual(primera['cover'], {'src': 'contenido/imagenes/ig-ABC.jpg', 'alt': 'Pérez levanta los brazos en meta'})
        self.assertEqual(primera['paragraphs'], ['Párrafo uno.', 'Párrafo dos.'])
        self.assertFalse(os.path.exists(os.path.join(self.pend, 'ABC.json')))
        self.assertTrue(os.path.exists(os.path.join(self.proc, 'ABC.json')))
        self.assertFalse(os.path.exists(os.path.join(self.slides, 'ABC')))

    def test_slug_repetido_se_numera(self):
        self.pendiente('A1', '2026-12-01')
        self.pendiente('A2', '2026-12-02')
        self.assertEqual(N.publicar(self.root, 'A1', TEXTO), 'perez-gana-en-tomelloso')
        self.assertEqual(N.publicar(self.root, 'A2', TEXTO), 'perez-gana-en-tomelloso-2')

    def test_sin_portada_no_lleva_cover(self):
        self.pendiente('SINFOTO', '2026-12-01', con_portada=False)
        N.publicar(self.root, 'SINFOTO', TEXTO)
        self.assertNotIn('cover', N._leer(self.datos)[0])

    def test_texto_invalido_no_toca_nada(self):
        self.pendiente('MAL', '2026-12-01')
        antes = N._leer(self.datos)
        for malo in ({**TEXTO, 'category': 'Opinión'}, {**TEXTO, 'paragraphs': []}, {**TEXTO, 'title': ''}):
            with self.assertRaises(N.NoticiaInvalida):
                N.publicar(self.root, 'MAL', malo)
        self.assertEqual(N._leer(self.datos), antes)
        self.assertTrue(os.path.exists(os.path.join(self.pend, 'MAL.json')))

    def test_codigo_inexistente(self):
        with self.assertRaises(N.NoticiaInvalida):
            N.publicar(self.root, 'NOEXISTE', TEXTO)


class Descartar(Repo):
    def test_guarda_motivo_y_retira(self):
        self.pendiente('SORTEO', '2026-12-01', diapositivas=True)
        N.descartar(self.root, 'SORTEO', 'sorteo')
        self.assertEqual(N._leer(os.path.join(self.proc, 'SORTEO.json'))['descartado'], 'sorteo')
        self.assertFalse(os.path.exists(os.path.join(self.slides, 'SORTEO')))
        self.assertEqual(len(N._leer(self.datos)), 1)


class Pendientes(Repo):
    def test_recientes_primero_y_luego_del_mas_nuevo_al_mas_viejo(self):
        for codigo, fecha in (('VIEJO', '2025-01-01'), ('HOY', '2026-12-04'), ('MEDIO', '2026-06-01'), ('AYER', '2026-12-03')):
            self.pendiente(codigo, fecha)
        orden = [p['codigo'] for p in N.pendientes(self.root, hoy=date(2026, 12, 4))]
        self.assertEqual(orden, ['HOY', 'AYER', 'MEDIO', 'VIEJO'])


class Cargar(Repo):
    def test_ordena_por_fecha(self):
        self.pendiente('NUEVA', '2026-12-01')
        N.publicar(self.root, 'NUEVA', TEXTO)
        self.assertEqual([a['date'] for a in N.cargar(self.root)], ['2026-12-01', '2026-11-01'])

    def test_slug_repetido_falla(self):
        d = N._leer(self.datos)
        self.escribir(self.datos, d + d)
        with self.assertRaises(N.NoticiaInvalida):
            N.cargar(self.root)

    def test_imagen_que_falta(self):
        d = N._leer(self.datos)
        d[0]['cover'] = {'src': 'contenido/imagenes/no.jpg', 'alt': ''}
        self.escribir(self.datos, d)
        with self.assertRaises(N.NoticiaInvalida):
            N.cargar(self.root)
        self.assertEqual(len(N.cargar(self.root, comprobar_imagenes=False)), 1)


if __name__ == '__main__':
    unittest.main()
