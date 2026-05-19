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
    if conn.type != "superset":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a Superset connection")
    from ..services.superset_service import SupersetService
    return SupersetService(
        host=conn.host, port=conn.port, username=conn.username,
        password=conn.password_encrypted, use_ssl=conn.use_ssl,
        connection_mode=conn.connection_mode, docker_socket=conn.docker_socket,
    )


class CreateUserRequest(BaseModel):
    username: str
    password: str
    email: str = ""
    first_name: str = ""
    last_name: str = ""
    roles: list[int] = []


class CreateRoleRequest(BaseModel):
    name: str
    permissions: list[dict] = []


class AssignRolesRequest(BaseModel):
    role_ids: list[int]


@router.get("/{connection_id}/users")
def list_users(connection_id: int, db: Session = Depends(get_db),
               current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    return {"users": svc.list_users()}


@router.post("/{connection_id}/users", status_code=status.HTTP_201_CREATED)
def create_user(connection_id: int, req: CreateUserRequest,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    result = svc.create_user(req.username, req.password, req.email,
                             req.first_name, req.last_name, req.roles)
    return {"message": f"User {req.username} created", "data": result}


@router.delete("/{connection_id}/users/{user_id}")
def delete_user(connection_id: int, user_id: int,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.delete_user(user_id)
    return {"message": f"User {user_id} deleted"}


@router.get("/{connection_id}/roles")
def list_roles(connection_id: int, db: Session = Depends(get_db),
               current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    return {"roles": svc.list_roles()}


@router.post("/{connection_id}/roles", status_code=status.HTTP_201_CREATED)
def create_role(connection_id: int, req: CreateRoleRequest,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    result = svc.create_role(req.name, req.permissions)
    return {"message": f"Role {req.name} created", "data": result}


@router.delete("/{connection_id}/roles/{role_id}")
def delete_role(connection_id: int, role_id: int,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.delete_role(role_id)
    return {"message": f"Role {role_id} deleted"}


@router.post("/{connection_id}/users/{user_id}/roles")
def assign_roles(connection_id: int, user_id: int, req: AssignRolesRequest,
                 db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    svc.assign_roles_to_user(user_id, req.role_ids)
    return {"message": f"Roles assigned to user {user_id}"}


@router.get("/{connection_id}/databases")
def list_databases(connection_id: int, db: Session = Depends(get_db),
                   current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    return {"databases": svc.list_databases()}


@router.get("/{connection_id}/dashboards")
def list_dashboards(connection_id: int, db: Session = Depends(get_db),
                    current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    return {"dashboards": svc.list_dashboards()}


@router.get("/{connection_id}/charts")
def list_charts(connection_id: int, db: Session = Depends(get_db),
                current_user: User = Depends(get_current_user)):
    svc = _get_service(connection_id, db)
    return {"charts": svc.list_charts()}
