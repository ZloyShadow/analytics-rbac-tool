"""
Docker socket client for container mode connections.
"""
import json
import urllib.request
import urllib.error


class DockerClient:
    def __init__(self, socket_path="/var/run/docker.sock"):
        self.socket_path = socket_path

    def _request(self, method, path, body=None):
        url = f"http://localhost{path}"
        req = urllib.request.Request(url, method=method, data=body)
        req.add_header("Content-Type", "application/json")
        try:
            response = urllib.request.urlopen(req, timeout=10)
            return json.loads(response.read().decode())
        except urllib.error.HTTPError as e:
            return json.loads(e.read().decode()) if e.code != 404 else None
        except Exception as e:
            raise RuntimeError(f"Docker socket error: {e}")

    def get_container_ip(self, container_name):
        containers = self._request("GET", "/containers/json?all=true")
        if not containers:
            return None
        for c in containers:
            names = [n.lstrip("/") for n in c.get("Names", [])]
            if container_name in names or container_name == c.get("Id", "")[:12]:
                inspect = self._request("GET", f"/containers/{c['Id']}/json")
                if inspect:
                    net_settings = inspect.get("NetworkSettings", {})
                    networks = net_settings.get("Networks", {})
                    for net in networks.values():
                        ip = net.get("IPAddress")
                        if ip:
                            return ip
        return None

    def get_container_port(self, container_name, container_port):
        containers = self._request("GET", "/containers/json?all=true")
        if not containers:
            return None
        for c in containers:
            names = [n.lstrip("/") for n in c.get("Names", [])]
            if container_name in names or container_name == c.get("Id", "")[:12]:
                ports = c.get("Ports", [])
                for p in ports:
                    if p.get("PrivatePort") == container_port:
                        return p.get("PublicPort")
        return None
