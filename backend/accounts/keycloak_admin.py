"""Thin Keycloak client: token grants for users, and admin calls through the service account."""
import time

import requests
from django.conf import settings

_token = {"value": None, "exp": 0}


class KeycloakError(Exception):
    def __init__(self, status, error="", description=""):
        super().__init__(f"{status} {error} {description}".strip())
        self.status, self.error, self.description = status, error, description

    @property
    def not_fully_set_up(self):
        return self.error == "invalid_grant" and "not fully set up" in self.description.lower()


def _base():
    return settings.KEYCLOAK_URL


def _realm_url():
    return f"{_base()}/realms/{settings.KEYCLOAK_REALM}/protocol/openid-connect"


def _admin_url():
    return f"{_base()}/admin/realms/{settings.KEYCLOAK_REALM}"


def _client():
    return {"client_id": settings.KEYCLOAK_ADMIN_CLIENT_ID, "client_secret": settings.KEYCLOAK_ADMIN_CLIENT_SECRET}


def _raise(r):
    try:
        j = r.json()
    except ValueError:
        j = {}
    raise KeycloakError(r.status_code, j.get("error", ""), j.get("error_description") or j.get("errorMessage", ""))


# --- grants made on behalf of a user -------------------------------------------------

def _grant(data):
    r = requests.post(f"{_realm_url()}/token", data={**_client(), **data}, timeout=10)
    if r.status_code != 200:
        _raise(r)
    return r.json()


def password_grant(username, password):
    return _grant({"grant_type": "password", "username": username, "password": password, "scope": "openid"})


def refresh_grant(refresh_token):
    return _grant({"grant_type": "refresh_token", "refresh_token": refresh_token})


def revoke(refresh_token):
    requests.post(f"{_realm_url()}/logout", data={**_client(), "refresh_token": refresh_token}, timeout=10)


# --- admin calls ---------------------------------------------------------------------

def _admin_token():
    if _token["value"] and _token["exp"] > time.time() + 10:
        return _token["value"]
    data = _grant({"grant_type": "client_credentials"})
    _token.update(value=data["access_token"], exp=time.time() + data["expires_in"])
    return _token["value"]


def _headers():
    return {"Authorization": f"Bearer {_admin_token()}"}


def find_user(email):
    r = requests.get(f"{_admin_url()}/users", headers=_headers(), params={"email": email, "exact": "true"}, timeout=10)
    if r.status_code != 200:
        _raise(r)
    users = r.json()
    return users[0] if users else None


def create_user(email, first_name, last_name, password, role="librarian", temporary=True):
    admin = _admin_url()
    r = requests.post(f"{admin}/users", headers=_headers(), timeout=10, json={
        "username": email, "email": email, "firstName": first_name, "lastName": last_name,
        "enabled": True, "emailVerified": True,
        "requiredActions": ["UPDATE_PASSWORD"] if temporary else [],
        "credentials": [{"type": "password", "value": password, "temporary": temporary}],
    })
    if r.status_code == 409:
        raise KeycloakError(409, "exists", "An account with this email already exists.")
    if r.status_code >= 400:
        _raise(r)
    user_id = r.headers["Location"].rsplit("/", 1)[-1]
    role_rep = requests.get(f"{admin}/roles/{role}", headers=_headers(), timeout=10)
    if role_rep.status_code >= 400:
        _raise(role_rep)
    m = requests.post(f"{admin}/users/{user_id}/role-mappings/realm", headers=_headers(), json=[role_rep.json()], timeout=10)
    if m.status_code >= 400:
        _raise(m)
    return user_id


def set_password(user_id, password, temporary=False):
    r = requests.put(f"{_admin_url()}/users/{user_id}/reset-password", headers=_headers(), timeout=10,
                     json={"type": "password", "value": password, "temporary": temporary})
    if r.status_code >= 400:
        _raise(r)


def clear_required_actions(user_id):
    url = f"{_admin_url()}/users/{user_id}"
    r = requests.get(url, headers=_headers(), timeout=10)
    if r.status_code >= 400:
        _raise(r)
    rep = r.json()
    rep["requiredActions"] = []
    u = requests.put(url, headers=_headers(), json=rep, timeout=10)
    if u.status_code >= 400:
        _raise(u)


def logout_sessions(user_id):
    requests.post(f"{_admin_url()}/users/{user_id}/logout", headers=_headers(), timeout=10)
