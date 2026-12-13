"""Tests du serveur : en-tête Host, lecture seule."""
import http.client, sys, threading, unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import zeta_projets                                             # noqa: E402


class Serveur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), zeta_projets.Handler)   # port libre au hasard
        cls.port = cls.srv.server_address[1]
        zeta_projets.Handler.port = cls.port
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def requete(self, methode="GET", chemin="/", hote=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.putrequest(methode, chemin, skip_host=True)
        c.putheader("Host", hote or f"127.0.0.1:{self.port}")
        c.endheaders()
        r = c.getresponse()
        r.read()
        c.close()
        return r.status

    def test_hote_refuse(self):
        self.assertEqual(self.requete(hote="exemple.invalid"), 403)

    def test_page_et_routes_inconnues(self):
        self.assertEqual(self.requete(), 200)
        self.assertEqual(self.requete(chemin="/../../etc/passwd"), 404)

    def test_pas_de_post(self):
        self.assertEqual(self.requete("POST"), 501)


if __name__ == "__main__":
    unittest.main()
