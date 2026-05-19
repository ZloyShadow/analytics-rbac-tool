"""
ClickHouse service for RBAC operations.
Connects via native TCP (clickhouse-driver) or resolves container IP via Docker socket.
"""
from clickhouse_driver import Client as CHClient
from ..utils.docker_client import DockerClient


class ClickHouseService:
    def __init__(self, host, port, username, password, database=None, use_ssl=False,
                 connection_mode="external", docker_socket=None):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.database = database
        self.use_ssl = use_ssl
        self.connection_mode = connection_mode
        self.docker_socket = docker_socket
        self._client = None

    def _resolve_host(self):
        if self.connection_mode == "docker" and self.docker_socket:
            dc = DockerClient(self.docker_socket)
            ip = dc.get_container_ip(self.host)
            if ip:
                return ip
        return self.host

    def _get_client(self):
        if self._client is None:
            host = self._resolve_host()
            self._client = CHClient(
                host=host,
                port=self.port,
                user=self.username,
                password=self.password,
                database=self.database or "default",
                secure=self.use_ssl,
                connect_timeout=10,
            )
        return self._client

    def test_connection(self):
        try:
            client = self._get_client()
            result = client.execute("SELECT 1")
            return len(result) > 0
        except Exception as e:
            raise RuntimeError(f"ClickHouse connection failed: {e}")

    def list_users(self):
        client = self._get_client()
        return client.execute("SELECT name, host, auth_type, storage FROM system.users")

    def create_user(self, username, password, host="%",
                    grants=None, settings=None):
        client = self._get_client()
        client.execute(f"CREATE USER IF NOT EXISTS {username}@'{host}' "
                       f"IDENTIFIED WITH sha256_password BY '{password}'")
        if grants:
            for grant in grants:
                client.execute(f"GRANT {grant} TO {username}@'{host}'")
        if settings:
            client.execute(f"ALTER USER {username}@{host} SETTINGS {_format_settings(settings)}")
        return True

    def drop_user(self, username, host="%"):
        client = self._get_client()
        client.execute(f"DROP USER IF EXISTS {username}@{host}")
        return True

    def list_roles(self):
        client = self._get_client()
        return client.execute("SELECT name, storage FROM system.roles")

    def create_role(self, role_name, grants=None, settings=None):
        client = self._get_client()
        client.execute(f"CREATE ROLE IF NOT EXISTS {role_name}")
        if grants:
            for grant in grants:
                client.execute(f"GRANT {grant} TO {role_name}")
        if settings:
            client.execute(f"ALTER ROLE {role_name} SETTINGS {_format_settings(settings)}")
        return True

    def drop_role(self, role_name):
        client = self._get_client()
        client.execute(f"DROP ROLE IF EXISTS {role_name}")
        return True

    def grant_role_to_user(self, role_name, username, host="%"):
        client = self._get_client()
        client.execute(f"GRANT {role_name} TO {username}@{host}")
        return True

    def revoke_role_from_user(self, role_name, username, host="%"):
        client = self._get_client()
        client.execute(f"REVOKE {role_name} FROM {username}@{host}")
        return True

    def list_grants(self, username, host="%"):
        client = self._get_client()
        return client.execute(f"SHOW GRANTS FOR {username}@{host}")

    def list_databases(self):
        client = self._get_client()
        return [r[0] for r in client.execute("SHOW DATABASES")]

    def list_tables(self, database):
        client = self._get_client()
        return [r[0] for r in client.execute(f"SHOW TABLES FROM {database}")]

    def grant_privilege(self, username, host, privilege, database, table="*", column=None):
        client = self._get_client()
        if column:
            client.execute(f"GRANT {privilege}({column}) ON {database}.{table} TO {username}@{host}")
        else:
            client.execute(f"GRANT {privilege} ON {database}.{table} TO {username}@{host}")

    def revoke_privilege(self, username, host, privilege, database, table="*", column=None):
        client = self._get_client()
        if column:
            client.execute(f"REVOKE {privilege}({column}) ON {database}.{table} FROM {username}@{host}")
        else:
            client.execute(f"REVOKE {privilege} ON {database}.{table} FROM {username}@{host}")

    def set_row_policy(self, policy_name, database, table, filter_expression,
                       users=None, roles=None, apply_for=None):
        client = self._get_client()
        target = ""
        if users:
            target = f" TO {', '.join(users)}"
        elif roles:
            target = f" TO {', '.join(roles)}"
        apply_for_clause = ""
        if apply_for:
            apply_for_clause = f" FOR {', '.join(apply_for)}"
        client.execute(
            f"CREATE ROW POLICY IF NOT EXISTS {policy_name} ON {database}.{table} "
            f"FOR SELECT USING {filter_expression}{apply_for_clause}{target}"
        )

    def drop_row_policy(self, policy_name, database, table):
        client = self._get_client()
        client.execute(f"DROP ROW POLICY IF EXISTS {policy_name} ON {database}.{table}")


def _format_settings(settings):
    return ", ".join(f"{k}={v}" for k, v in settings.items())
