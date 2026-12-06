"""S-5 / DT-11: el modo --ca verifica la firma del certificado; --inseguro-dev no es una opción de producción."""
import ssl
import subprocess


def test_el_modo_ca_exige_certificado_verificado(tmp_path):
    cert = tmp_path / "tls.crt"
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=localhost",
         "-days", "1", "-keyout", str(tmp_path / "k"), "-out", str(cert)],
        check=True, capture_output=True,
    )

    from simulador.cliente import contexto_tls

    c = contexto_tls(str(cert), False)
    assert c.verify_mode == ssl.CERT_REQUIRED
    assert c.check_hostname is True


def test_el_modo_inseguro_es_solo_de_desarrollo():
    from simulador.cliente import contexto_tls

    c = contexto_tls(None, True)
    assert c.verify_mode == ssl.CERT_NONE
