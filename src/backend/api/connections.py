from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from ..app.database import get_db
from ..app.security import verify_token
from ..models.user import User
from ..models.connection import Connection
from ..schemas.connection import ConnectionCreate, ConnectionUpdate, ConnectionResponse
from ..models.base import BaseModel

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


@router.get("")
async def list_connections(
    type: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Connection)
    if type:
        query = query.filter(Connection.type == type)
    connections = query.all()
    return {"connections": [ConnectionResponse.model_validate(c) for c in connections], "total": len(connections)}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_connection(
    data: ConnectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conn = Connection(
        name=data.name,
        type=data.type,
        host=data.host,
        port=data.port,
        username=data.username,
        password_encrypted=data.password,
        database=data.database,
        use_ssl=data.use_ssl,
        connection_mode=data.connection_mode,
        docker_socket=data.docker_socket,
        created_by=current_user.id,
        is_active=data.is_active,
    )
    db.add(conn)
    db.commit()
    db.refresh(conn)
    return ConnectionResponse.model_validate(conn)


@router.get("/{connection_id}")
async def get_connection(
    connection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conn = db.query(Connection).filter(Connection.id == connection_id).first()
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")
    return ConnectionResponse.model_validate(conn)


@router.put("/{connection_id}")
async def update_connection(
    connection_id: int,
    data: ConnectionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conn = db.query(Connection).filter(Connection.id == connection_id).first()
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "password" and value:
            setattr(conn, "password_encrypted", value)
        elif value is not None:
            setattr(conn, field, value)

    db.commit()
    db.refresh(conn)
    return ConnectionResponse.model_validate(conn)


@router.delete("/{connection_id}")
async def delete_connection(
    connection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conn = db.query(Connection).filter(Connection.id == connection_id).first()
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")
    db.delete(conn)
    db.commit()
    return {"message": "Connection deleted successfully"}


@router.post("/{connection_id}/test")
async def test_connection(
    connection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conn = db.query(Connection).filter(Connection.id == connection_id).first()
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Connection not found")

    try:
        if conn.type == "clickhouse":
            from ..services.clickhouse_service import ClickHouseService
            service = ClickHouseService(conn.host, conn.port, conn.username, conn.password_encrypted,
                                        conn.database, conn.use_ssl, conn.connection_mode, conn.docker_socket)
            result = service.test_connection()
        elif conn.type == "superset":
            from ..services.superset_service import SupersetService
            service = SupersetService(conn.host, conn.port, conn.username, conn.password_encrypted,
                                      conn.use_ssl, conn.connection_mode, conn.docker_socket)
            result = service.test_connection()
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown connection type")

        return {"connected": result, "message": f"Successfully connected to {conn.type}"}
    except Exception as e:
        return {"connected": False, "message": str(e)}
