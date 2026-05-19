from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from pydantic import BaseModel

from ..app.database import get_db
from ..app.security import verify_token
from ..models.user import User
from ..models.connection import Connection

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    token_data = verify_token(token)
    if not token_data:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    user = db.query(User).filter(User.id == token_data.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


def _get_service(connection_id: int, db: Session):
    conn = db.query(Connection).filter(Connection.id == connection_id).first()
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")
    if conn.type != "clickhouse":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a ClickHouse connection")
    from ..services.clickhouse_service import ClickHouseService
    return ClickHouseService(
        host=conn.host, port=conn.port, username=conn.username,
        password=conn.password_encrypted, database=conn.database,
        use_ssl=conn.use_ssl, connection_mode=conn.connection_mode,
        docker_socket=conn.docker_socket,
    )


class CreateUserRequest(BaseModel):
    username: str
    password: str
    host: str = "%"
    grants: list[str] = []
    settings: dict = {}


class GrantRequest(BaseModel):
    username: str
    host: str = "%"
    privilege: str
    database: str
    table: str = "*"
    column: str | None = None


class RoleRequest(BaseModel):
    role_name: str
    grants: list[str] = []
    settings: dict = {}


class GrantRoleRequest(BaseModel):
    username: str
    host: str = "%"


@router.get("/{connection_id}/users")
def list_users(connection_id: int, db: Session = Depends(get_db),
               current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    users = svc.list_users()
    return {"users": [{"name": u[0], "host": u[1], "auth_type": u[2], "storage": u[3]} for u in users]}


@router.post("/{connection_id}/users", status_code=status.HTTP_201_CREATED)
def create_user(connection_id: int, req: CreateUserRequest,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.create_user(req.username, req.password, req.host, req.grants, req.settings)
    return {"message": f"User {req.username} created"}


@router.delete("/{connection_id}/users/{username}")
def delete_user(connection_id: int, username: str, host: str = "%",
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.drop_user(username, host)
    return {"message": f"User {username} deleted"}


@router.get("/{connection_id}/roles")
def list_roles(connection_id: int, db: Session = Depends(get_db),
               current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    roles = svc.list_roles()
    return {"roles": [{"name": r[0], "storage": r[1]} for r in roles]}


@router.post("/{connection_id}/roles", status_code=status.HTTP_201_CREATED)
def create_role(connection_id: int, req: RoleRequest,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.create_role(req.role_name, req.grants, req.settings)
    return {"message": f"Role {req.role_name} created"}


@router.delete("/{connection_id}/roles/{role_name}")
def delete_role(connection_id: int, role_name: str,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.drop_role(role_name)
    return {"message": f"Role {role_name} deleted"}


@router.post("/{connection_id}/roles/{role_name}/grant")
def grant_role(connection_id: int, role_name: str, req: GrantRoleRequest,
               db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.grant_role_to_user(role_name, req.username, req.host)
    return {"message": f"Role {role_name} granted to {req.username}"}


@router.post("/{connection_id}/roles/{role_name}/revoke")
def revoke_role(connection_id: int, role_name: str, req: GrantRoleRequest,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.revoke_role_from_user(role_name, req.username, req.host)
    return {"message": f"Role {role_name} revoked from {req.username}"}


@router.get("/{connection_id}/grants/{username}")
def list_grants(connection_id: int, username: str, host: str = "%",
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    grants = svc.list_grants(username, host)
    return {"grants": [g[0] for g in grants]}


@router.get("/{connection_id}/databases")
def list_databases(connection_id: int, db: Session = Depends(get_db),
                   current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    return {"databases": svc.list_databases()}


@router.get("/{connection_id}/databases/{database}/tables")
def list_tables(connection_id: int, database: str,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    return {"tables": svc.list_tables(database)}


@router.post("/{connection_id}/grants")
def grant_privilege(connection_id: int, req: GrantRequest,
                    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.grant_privilege(req.username, req.host, req.privilege, req.database, req.table, req.column)
    return {"message": f"Granted {req.privilege} on {req.database}.{req.table}"}


@router.post("/{connection_id}/revoke")
def revoke_privilege(connection_id: int, req: GrantRequest,
                     db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.revoke_privilege(req.username, req.host, req.privilege, req.database, req.table, req.column)
    return {"message": f"Revoked {req.privilege} on {req.database}.{req.table}"}
