"""
Superset service for RBAC operations via REST API.
"""
import requests
from ..utils.docker_client import DockerClient


class SupersetService:
    def __init__(self, host, port, username, password, use_ssl=False,
                 connection_mode="external", docker_socket=None):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.use_ssl = use_ssl
        self.connection_mode = connection_mode
        self.docker_socket = docker_socket
        self._session = None
        self._base_url = None

    def _resolve_host(self):
        if self.connection_mode == "docker" and self.docker_socket:
            dc = DockerClient(self.docker_socket)
            ip = dc.get_container_ip(self.host)
            if ip:
                return ip
        return self.host

    def _get_session(self):
        if self._session is None:
            host = self._resolve_host()
            scheme = "https" if self.use_ssl else "http"
            self._base_url = f"{scheme}://{host}:{self.port}"

            session = requests.Session()
            session.verify = False
            resp = session.post(
                f"{self._base_url}/api/v1/security/login",
                json={
                    "username": self.username,
                    "password": self.password,
                    "provider": "db",
                    "refresh": True,
                },
                timeout=10,
            )
            resp.raise_for_status()
            token = resp.json().get("access_token")
            session.headers.update({
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            })
            self._session = session
        return self._session

    def _get(self, path, params=None):
        s = self._get_session()
        resp = s.get(f"{self._base_url}{path}", params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def _post(self, path, data=None):
        s = self._get_session()
        resp = s.post(f"{self._base_url}{path}", json=data or {}, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def _put(self, path, data=None):
        s = self._get_session()
        resp = s.put(f"{self._base_url}{path}", json=data or {}, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def _delete(self, path):
        s = self._get_session()
        resp = s.delete(f"{self._base_url}{path}", timeout=10)
        resp.raise_for_status()
        return resp.json()

    def test_connection(self):
        try:
            self._get_session()
            return True
        except Exception as e:
            raise RuntimeError(f"Superset connection failed: {e}")

    def list_users(self):
        data = self._get("/api/v1/security/users")
        return data.get("result", [])

    def create_user(self, username, password, email, first_name="", last_name="",
                    roles=None, active=True):
        payload = {
            "username": username,
            "password": password,
            "email": email or f"{username}@example.com",
            "first_name": first_name or username,
            "last_name": last_name or "",
            "active": active,
            "roles": roles or [],
        }
        return self._post("/api/v1/security/users", payload)

    def delete_user(self, user_id):
        self._delete(f"/api/v1/security/users/{user_id}")

    def list_roles(self):
        data = self._get("/api/v1/security/roles", params={"q": "(page_size:100)"})
        return data.get("result", [])

    def create_role(self, name, permissions=None):
        payload = {"name": name, "permissions": permissions or []}
        return self._post("/api/v1/security/roles", payload)

    def update_role(self, role_id, name=None, permissions=None):
        payload = {}
        if name:
            payload["name"] = name
        if permissions is not None:
            payload["permissions"] = permissions
        return self._put(f"/api/v1/security/roles/{role_id}", payload)

    def delete_role(self, role_id):
        self._delete(f"/api/v1/security/roles/{role_id}")

    def assign_roles_to_user(self, user_id, role_ids):
        user = self._get(f"/api/v1/security/users/{user_id}")
        current_roles = [r["id"] for r in user.get("roles", [])]
        merged = list(set(current_roles + role_ids))
        return self._put(f"/api/v1/security/users/{user_id}", {"roles": merged})

    def list_databases(self):
        data = self._get("/api/v1/database/", params={"q": "(page_size:100)"})
        return data.get("result", [])

    def list_datasets(self):
        data = self._get("/api/v1/dataset/", params={"q": "(page_size:100)"})
        return data.get("result", [])

    def list_dashboards(self):
        data = self._get("/api/v1/dashboard/", params={"q": "(page_size:100)"})
        return data.get("result", [])

    def list_charts(self):
        data = self._get("/api/v1/chart/", params={"q": "(page_size:100)"})
        return data.get("result", [])
