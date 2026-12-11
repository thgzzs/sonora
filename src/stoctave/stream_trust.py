"""Give the portable GStreamer HTTP source the Windows server trust roots."""
from __future__ import annotations

from pathlib import Path

SERVER_AUTH = "1.3.6.1.5.5.7.3.1"


def windows_bundle(bundled):
    import ssl
    from tempfile import TemporaryDirectory

    trusted = ssl.enum_certificates("ROOT")
    try:
        denied = {data for data, kind, _trust in ssl.enum_certificates("Disallowed") if kind == "x509_asn"}
    except OSError:
        denied = set()
    roots = {data for data, kind, trust in trusted if kind == "x509_asn" and data not in denied
             and (trust is True or isinstance(trust, (set, frozenset)) and SERVER_AUTH in trust)}
    previous = Path(bundled).read_bytes() if bundled else b""
    directory = TemporaryDirectory(prefix="stoctave-stream-trust-")
    path = Path(directory.name) / "anchors.pem"
    try:
        with path.open("wb") as file:
            if previous:
                file.write(previous.rstrip() + b"\n")
            for root in sorted(roots):
                cert = ssl.DER_cert_to_PEM_cert(root).encode("ascii")
                if cert.strip() not in previous:
                    file.write(cert)
    except OSError:
        directory.cleanup()
        raise
    return path, directory
