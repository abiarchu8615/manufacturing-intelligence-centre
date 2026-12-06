"""No environment fallback, no default credentials, no secret logging."""
from secure_connection import SecureConnection, HOST, ConnectionError
def connection_factory(secrets):
    try:
        cfg=secrets['mic']
        if set(cfg.keys()) != {'approved_host','service_secret'}:
            raise ValueError()
        return SecureConnection(cfg['approved_host'],cfg['service_secret'])
    except Exception:
        raise ConnectionError('Cloud authentication configuration unavailable') from None
