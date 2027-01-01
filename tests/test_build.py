"""Tests de las reglas de build.py que afectan a AdSense (fichas escasas sin indexar)."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'fuente'))
_argv, sys.argv = sys.argv, ['build.py', os.path.join(os.path.dirname(__file__), '..')]
import build as B  # noqa: E402
sys.argv = _argv


class FichaCompleta(unittest.TestCase):
    def test_solo_nombre_y_equipo_es_escasa(self):
        self.assertFalse(B.ficha_completa({'nombre': 'X', 'resultados': [], 'trayectoria': [{'temporadas': '2026', 'equipo': 'A'}]}))

    def test_con_resultados_palmares_o_trayectoria(self):
        self.assertTrue(B.ficha_completa({'resultados': [{'puesto': 1}]}))
        self.assertTrue(B.ficha_completa({'resultados': [], 'destacados': [{'temporada': 2026}]}))
        self.assertTrue(B.ficha_completa({'resultados': [], 'trayectoria': [{}, {}]}))

    def test_paginas_sin_anuncios(self):
        for carpeta in ('foro', 'normas', 'privacidad', 'creditos', 'quienes-somos'):
            self.assertIn(carpeta, B.SIN_ANUNCIOS)


class Estadisticas(unittest.TestCase):
    def test_paginas_privadas_sin_contador_ni_anuncios(self):
        for carpeta in ('admin', 'estadisticas', 'baja'):
            self.assertIn(carpeta, B.SIN_CONTADOR)
        self.assertIn('estadisticas', B.SIN_ANUNCIOS)

    def test_contador_sin_cookies_ni_almacenamiento(self):
        js = open(os.path.join(os.path.dirname(__file__), '..', 'js', 'visitas.js'), encoding='utf-8').read()
        for prohibido in ('document.cookie', 'localStorage', 'sessionStorage'):
            self.assertNotIn(prohibido, js)
        self.assertIn('doNotTrack', js)

    def test_analitica_inserta_el_contador_con_su_ruta(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, 'noticias', 'x')); os.makedirs(os.path.join(t, 'admin'))
            for ruta in ('index.html', 'noticias/x/index.html', 'admin/index.html'):
                open(os.path.join(t, ruta), 'w').write('<html><body>hola</body></html>')
            viejo, B.ROOT = B.ROOT, t
            try:
                B.analitica()
            finally:
                B.ROOT = viejo
            self.assertIn('src="js/visitas.js"', open(os.path.join(t, 'index.html')).read())
            self.assertIn('src="../../js/visitas.js"', open(os.path.join(t, 'noticias/x/index.html')).read())
            self.assertNotIn('visitas.js', open(os.path.join(t, 'admin/index.html')).read())


if __name__ == '__main__':
    unittest.main()
