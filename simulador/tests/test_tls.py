"""S-5 / DT-11: el modo --ca verifica la firma del certificado; --inseguro-dev no es una opción de producción."""
import ssl

from simulador.cliente import contexto_tls


def test_el_modo_ca_exige_certificado_verificado(tmp_path):
    import subprocess
    cert = tmp_path / "tls.crt"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=localhost",
                    "-days", "1", "-keyout", str(tmp_path / "k"), "-out", str(cert)],
                   check=True, capture_output=True)
    c = contexto_tls(str(cert), False)
    assert c.verify_mode == ssl.CERT_REQUIRED


