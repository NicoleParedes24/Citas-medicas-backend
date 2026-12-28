import unittest
from unittest.mock import MagicMock

from app.core.exceptions import NoAutorizadoError
from app.core.security import decode_access_token, hash_password
from app.modules.configuracion.models import Perfil, Permiso, Usuario
from app.modules.configuracion.service import ConfiguracionService


class LoginTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hash = hash_password("clave-segura")

    def setUp(self):
        self.servicio = ConfiguracionService(MagicMock())
        self.servicio.repo = MagicMock()
        self.usuario = Usuario(id=7, username="ana", password_hash=self.hash, activo=True)
        self.servicio.repo.get_usuario_username.return_value = self.usuario

    def test_token_incluye_los_permisos_del_perfil(self):
        self.usuario.perfil = Perfil(nombre="Admin", permisos=[Permiso(recurso="pacientes", accion="ver")])
        claims = decode_access_token(self.servicio.login("ana", "clave-segura"))
        self.assertEqual(claims["sub"], "7")
        self.assertEqual(claims["permisos"], ["pacientes:ver"])

    def test_usuario_sin_perfil_no_tiene_permisos(self):
        claims = decode_access_token(self.servicio.login("ana", "clave-segura"))
        self.assertEqual(claims["permisos"], [])

    def test_rechaza_clave_incorrecta(self):
        with self.assertRaises(NoAutorizadoError):
            self.servicio.login("ana", "otra-clave")

    def test_rechaza_usuario_inexistente(self):
        self.servicio.repo.get_usuario_username.return_value = None
        with self.assertRaises(NoAutorizadoError):
            self.servicio.login("nadie", "clave-segura")

    def test_rechaza_usuario_inactivo(self):
        self.usuario.activo = False
        with self.assertRaisesRegex(NoAutorizadoError, "inactivo"):
            self.servicio.login("ana", "clave-segura")
