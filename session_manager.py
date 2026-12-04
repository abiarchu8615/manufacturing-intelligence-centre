"""Per-browser session controller. Never cache or share instances."""
import time
from cloud_client import APIError

class SessionManager:
    def __init__(self, client, clock=time.monotonic):
        self.client, self.clock = client, clock
        self._token = None
        self._identity = None
        self._deadline = 0
        self._workspace = {}

    def _clear(self):
        self._token = self._identity = None
        self._deadline = 0
        self._workspace.clear()

    def logout(self):
        token = self._token
        self._clear()
        if token is not None:
            try: self.client.logout(token)
            except Exception: return False
        return True

    def login(self, username, password):
        if not self.logout(): raise APIError('Previous revocation not confirmed')
        start = self.clock()
        try:
            result = self.client.login(username, password)
            self._token = result['token']
            self._deadline = start + result['expires_in']
            self._identity = (username, result['role'])
            return self.validate()
        except Exception:
            self.logout()
            raise APIError('Login or identity verification failed') from None

    def validate(self):
        try:
            if self._token is None or self.clock() >= self._deadline: raise APIError('Session expired or absent')
            status = self.client.status(self._token)
            if (status['username'],status['role']) != self._identity or status['role'] not in ('researcher','reviewer') or status['retrieval_allowed'] is not False or status['public_deployment_allowed'] is not False or status['status'] != 'BLOCKED_PENDING_SECURITY_ACCEPTANCE' or self.clock() >= self._deadline:
                raise APIError('Identity or policy mismatch')
            return {'username':status['username'],'role':status['role']}
        except Exception:
            self.logout()
            raise APIError('Session invalid; access cleared') from None

    def require_researcher(self):
        identity = self.validate()
        if identity['role'] != 'researcher': raise APIError('Permission denied')
        return identity

    def ask(self, *args, **kwargs):
        raise APIError('Remote retrieval disabled')
