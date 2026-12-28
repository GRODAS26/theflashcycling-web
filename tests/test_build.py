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


if __name__ == '__main__':
    unittest.main()
