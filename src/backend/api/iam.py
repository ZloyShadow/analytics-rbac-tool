"""
IAM (Identity and Access Management) API endpoints for SAML/SCIM integration.
"""
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import desc

from ..app.database import get_db
from ..app.security import verify_token
from ..models.user import User
from ..models.iam import IAMConfiguration, IAMUser, ProvisioningTask
from ..schemas.iam import (
    IAMConfigurationCreate,
    IAMConfigurationUpdate,
    IAMConfigurationResponse,
    IAMConfigurationListResponse,
    IAMUserResponse,
    IAMUserListResponse,
    ProvisioningTaskResponse,
    ProvisioningTaskListResponse,
    SyncUsersRequest,
    ProvisionUsersRequest,
)
from ..schemas.common import SuccessResponse, PaginationParams
from ..services.encryption import EncryptionService
from ..services.saml import SAMLService
from ..services.scim import SCIMService

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token.
    """
    token_data = verify_token(token)
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = db.query(User).filter(User.id == token_data.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user


# --- IAM Configuration Endpoints ---

@router.get("/configurations", response_model=SuccessResponse[IAMConfigurationListResponse])
async def list_iam_configurations(
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all IAM configurations.
    """
    # Only superusers can manage IAM configurations
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    query = db.query(IAMConfiguration)
    total = query.count()
    
    items = query.order_by(desc(IAMConfiguration.created_at)) \
        .offset((pagination.page - 1) * pagination.per_page) \
        .limit(pagination.per_page) \
        .all()
    
    total_pages = (total + pagination.per_page - 1) // pagination.per_page
    
    return SuccessResponse(
        data=IAMConfigurationListResponse(
            items=items,
            total=total,
            page=pagination.page,
            per_page=pagination.per_page,
            total_pages=total_pages
        )
    )


@router.post("/configurations", response_model=SuccessResponse[IAMConfigurationResponse], status_code=status.HTTP_201_CREATED)
async def create_iam_configuration(
    config_data: IAMConfigurationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new IAM configuration.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    # Encrypt client secret if provided
    client_secret_encrypted = None
    if config_data.client_secret:
        encryption_service = EncryptionService()
        client_secret_encrypted = encryption_service.encrypt(config_data.client_secret)
    
    # Create configuration
    config = IAMConfiguration(
        name=config_data.name,
        iam_type=config_data.iam_type,
        endpoint_url=config_data.endpoint_url,
        entity_id=config_data.entity_id,
        metadata_url=config_data.metadata_url,
        client_id=config_data.client_id,
        client_secret_encrypted=client_secret_encrypted,
        tenant_id=config_data.tenant_id,
        mapping_rules=config_data.mapping_rules,
        is_active=config_data.is_active,
        sync_interval_minutes=config_data.sync_interval_minutes,
        created_by=current_user.id
    )
    
    db.add(config)
    db.commit()
    db.refresh(config)
    
    return SuccessResponse(
        data=config,
        message="IAM configuration created successfully"
    )


@router.get("/configurations/{config_id}", response_model=SuccessResponse[IAMConfigurationResponse])
async def get_iam_configuration(
    config_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific IAM configuration.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    config = db.query(IAMConfiguration).filter(IAMConfiguration.id == config_id).first()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="IAM configuration not found"
        )
    
    return SuccessResponse(data=config)


@router.put("/configurations/{config_id}", response_model=SuccessResponse[IAMConfigurationResponse])
async def update_iam_configuration(
    config_id: int,
    config_data: IAMConfigurationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update an IAM configuration.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    config = db.query(IAMConfiguration).filter(IAMConfiguration.id == config_id).first()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="IAM configuration not found"
        )
    
    # Update fields
    update_data = config_data.dict(exclude_unset=True)
    
    # Handle client secret encryption if provided
    if "client_secret" in update_data:
        if update_data["client_secret"] is None:
            config.client_secret_encrypted = None
        else:
            encryption_service = EncryptionService()
            config.client_secret_encrypted = encryption_service.encrypt(update_data["client_secret"])
        del update_data["client_secret"]
    
    for field, value in update_data.items():
        if value is not None:
            setattr(config, field, value)
    
    config.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(config)
    
    return SuccessResponse(
        data=config,
        message="IAM configuration updated successfully"
    )


@router.delete("/configurations/{config_id}", response_model=SuccessResponse[None])
async def delete_iam_configuration(
    config_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete an IAM configuration.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    config = db.query(IAMConfiguration).filter(IAMConfiguration.id == config_id).first()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="IAM configuration not found"
        )
    
    # Check if there are dependent users or tasks
    user_count = db.query(IAMUser).filter(IAMUser.iam_config_id == config_id).count()
    task_count = db.query(ProvisioningTask).filter(ProvisioningTask.iam_config_id == config_id).count()
    
    if user_count > 0 or task_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete configuration with dependent users or tasks"
        )
    
    db.delete(config)
    db.commit()
    
    return SuccessResponse(
        message="IAM configuration deleted successfully"
    )


@router.post("/configurations/{config_id}/sync", response_model=SuccessResponse[ProvisioningTaskResponse])
async def sync_iam_users(
    config_id: int,
    sync_request: SyncUsersRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Trigger user synchronization from IAM.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    config = db.query(IAMConfiguration).filter(IAMConfiguration.id == config_id).first()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="IAM configuration not found"
        )
    
    if not config.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="IAM configuration is not active"
        )
    
    # Create provisioning task
    task = ProvisioningTask(
        iam_config_id=config_id,
        task_type="sync_users",
        status="pending",
        parameters={"force_full_sync": sync_request.force_full_sync},
        created_by=current_user.id
    )
    
    db.add(task)
    db.commit()
    db.refresh(task)
    
    # TODO: Start background sync task (Celery)
    # For now, we'll just update the task as completed with a mock result
    task.status = "completed"
    task.result = {"message": "Sync not implemented yet"}
    task.completed_at = datetime.utcnow()
    db.commit()
    
    return SuccessResponse(
        data=task,
        message="User synchronization started"
    )


@router.post("/configurations/{config_id}/provision", response_model=SuccessResponse[ProvisioningTaskResponse])
async def provision_users(
    config_id: int,
    provision_request: ProvisionUsersRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Trigger user provisioning to target systems.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    config = db.query(IAMConfiguration).filter(IAMConfiguration.id == config_id).first()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="IAM configuration not found"
        )
    
    # Validate user IDs
    users = db.query(IAMUser).filter(
        IAMUser.id.in_(provision_request.user_ids),
        IAMUser.iam_config_id == config_id
    ).all()
    
    if len(users) != len(provision_request.user_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some user IDs are invalid or belong to different IAM configuration"
        )
    
    # Create provisioning task
    task = ProvisioningTask(
        iam_config_id=config_id,
        task_type="provision_users",
        status="pending",
        parameters=provision_request.dict(),
        total_items=len(users),
        created_by=current_user.id
    )
    
    db.add(task)
    db.commit()
    db.refresh(task)
    
    # TODO: Start background provisioning task (Celery)
    # For now, we'll just update the task as completed with a mock result
    task.status = "completed"
    task.result = {"message": "Provisioning not implemented yet"}
    task.completed_at = datetime.utcnow()
    db.commit()
    
    return SuccessResponse(
        data=task,
        message="User provisioning started"
    )


# --- IAM User Endpoints ---

@router.get("/users", response_model=SuccessResponse[IAMUserListResponse])
async def list_iam_users(
    config_id: Optional[int] = None,
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List IAM users (optionally filtered by configuration).
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    query = db.query(IAMUser)
    
    if config_id is not None:
        query = query.filter(IAMUser.iam_config_id == config_id)
    
    total = query.count()
    
    items = query.order_by(desc(IAMUser.created_at)) \
        .offset((pagination.page - 1) * pagination.per_page) \
        .limit(pagination.per_page) \
        .all()
    
    total_pages = (total + pagination.per_page - 1) // pagination.per_page
    
    return SuccessResponse(
        data=IAMUserListResponse(
            items=items,
            total=total,
            page=pagination.page,
            per_page=pagination.per_page,
            total_pages=total_pages
        )
    )


@router.get("/users/{user_id}", response_model=SuccessResponse[IAMUserResponse])
async def get_iam_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific IAM user.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    user = db.query(IAMUser).filter(IAMUser.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="IAM user not found"
        )
    
    return SuccessResponse(data=user)


# --- Provisioning Task Endpoints ---

@router.get("/tasks", response_model=SuccessResponse[ProvisioningTaskListResponse])
async def list_provisioning_tasks(
    config_id: Optional[int] = None,
    status: Optional[str] = None,
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List provisioning tasks (optionally filtered by configuration and status).
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    query = db.query(ProvisioningTask)
    
    if config_id is not None:
        query = query.filter(ProvisioningTask.iam_config_id == config_id)
    
    if status is not None:
        query = query.filter(ProvisioningTask.status == status)
    
    total = query.count()
    
    items = query.order_by(desc(ProvisioningTask.created_at)) \
        .offset((pagination.page - 1) * pagination.per_page) \
        .limit(pagination.per_page) \
        .all()
    
    total_pages = (total + pagination.per_page - 1) // pagination.per_page
    
    return SuccessResponse(
        data=ProvisioningTaskListResponse(
            items=items,
            total=total,
            page=pagination.page,
            per_page=pagination.per_page,
            total_pages=total_pages
        )
    )


@router.get("/tasks/{task_id}", response_model=SuccessResponse[ProvisioningTaskResponse])
async def get_provisioning_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific provisioning task.
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    
    task = db.query(ProvisioningTask).filter(ProvisioningTask.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provisioning task not found"
        )
    
    return SuccessResponse(data=task)