from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AgentActions(BaseModel):
    task_id: Optional[Union[int, float]]=None
    automation_id: Optional[Union[int, float]]=None
    action_type: str
    status: str
    input_payload: Optional[str]=None
    output_payload: Optional[str]=None
    reasoning_log: Optional[str]=None
    executed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadAgentActions(BaseModel):
    task_id: Optional[Union[int, float]]=None
    automation_id: Optional[Union[int, float]]=None
    action_type: str
    status: str
    input_payload: Optional[str]=None
    output_payload: Optional[str]=None
    reasoning_log: Optional[str]=None
    executed_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class AgentMemories(BaseModel):
    user_id: Optional[Union[int, float]]=None
    memory_key: str
    memory_value: Optional[str]=None
    category: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadAgentMemories(BaseModel):
    user_id: Optional[Union[int, float]]=None
    memory_key: str
    memory_value: Optional[str]=None
    category: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Automations(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    trigger_type: str
    trigger_config: Optional[str]=None
    action_steps: Optional[str]=None
    is_active: int
    last_run_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadAutomations(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    trigger_type: str
    trigger_config: Optional[str]=None
    action_steps: Optional[str]=None
    is_active: int
    last_run_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Integrations(BaseModel):
    user_id: Optional[Union[int, float]]=None
    service_name: str
    auth_token: Optional[str]=None
    scopes: Optional[str]=None
    is_connected: int
    connected_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadIntegrations(BaseModel):
    user_id: Optional[Union[int, float]]=None
    service_name: str
    auth_token: Optional[str]=None
    scopes: Optional[str]=None
    is_connected: int
    connected_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Notifications(BaseModel):
    user_id: Optional[Union[int, float]]=None
    message: str
    is_read: int
    sent_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadNotifications(BaseModel):
    user_id: Optional[Union[int, float]]=None
    message: str
    is_read: int
    sent_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Tasks(BaseModel):
    user_id: Optional[Union[int, float]]=None
    parent_task_id: Optional[Union[int, float]]=None
    title: str
    description: Optional[str]=None
    status: str
    priority: str
    source: str
    due_date_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadTasks(BaseModel):
    user_id: Optional[Union[int, float]]=None
    parent_task_id: Optional[Union[int, float]]=None
    title: str
    description: Optional[str]=None
    status: str
    priority: str
    source: str
    due_date_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostIntegrations(BaseModel):
    user_id: Optional[Union[int, float]]=None
    service_name: str = Field(..., max_length=50)
    auth_token: Optional[str]=None
    scopes: Optional[str]=None
    is_connected: Union[int, float] = Field(...)
    connected_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutIntegrationsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    service_name: str = Field(..., max_length=50)
    auth_token: Optional[str]=None
    scopes: Optional[str]=None
    is_connected: Union[int, float] = Field(...)
    connected_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostNotifications(BaseModel):
    user_id: Optional[int]=None
    message: str = Field(..., max_length=100)
    is_read: int = Field(...)
    sent_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAgentActions(BaseModel):
    task_id: Optional[int]=None
    automation_id: Optional[int]=None
    action_type: str = Field(..., max_length=100)
    status: str = Field(..., max_length=50)
    input_payload: Optional[str]=None
    output_payload: Optional[str]=None
    reasoning_log: Optional[str]=None
    executed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAgentActionsId(BaseModel):
    id: str = Field(..., max_length=100)
    task_id: Optional[int]=None
    automation_id: Optional[int]=None
    action_type: str = Field(..., max_length=100)
    status: str = Field(..., max_length=50)
    input_payload: Optional[str]=None
    output_payload: Optional[str]=None
    reasoning_log: Optional[str]=None
    executed_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAutomations(BaseModel):
    user_id: Optional[int]=None
    name: str = Field(..., max_length=255)
    trigger_type: str = Field(..., max_length=50)
    trigger_config: Optional[str]=None
    action_steps: Optional[str]=None
    is_active: int = Field(...)
    last_run_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTasks(BaseModel):
    user_id: Optional[int]=None
    parent_task_id: Optional[int]=None
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    status: str = Field(..., max_length=50)
    priority: str = Field(..., max_length=50)
    source: str = Field(..., max_length=50)
    due_date_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAutomationsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    name: str = Field(..., max_length=255)
    trigger_type: str = Field(..., max_length=50)
    trigger_config: Optional[str]=None
    action_steps: Optional[str]=None
    is_active: int = Field(...)
    last_run_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAgentMemories(BaseModel):
    user_id: Optional[int]=None
    memory_key: str = Field(..., max_length=255)
    memory_value: Optional[str]=None
    category: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAgentMemoriesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    memory_key: str = Field(..., max_length=255)
    memory_value: Optional[str]=None
    category: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    message: str = Field(..., max_length=100)
    is_read: Union[int, float] = Field(...)
    sent_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTasksId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    parent_task_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    status: str = Field(..., max_length=50)
    priority: str = Field(..., max_length=50)
    source: str = Field(..., max_length=50)
    due_date_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetIntegrationsIdQueryParams(BaseModel):
    """Query parameter validation for get_integrations_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAutomationsIdQueryParams(BaseModel):
    """Query parameter validation for get_automations_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteIntegrationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_integrations_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAgentActionsIdQueryParams(BaseModel):
    """Query parameter validation for get_agent_actions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAgentActionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_agent_actions_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTasksIdQueryParams(BaseModel):
    """Query parameter validation for get_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAgentMemoriesIdQueryParams(BaseModel):
    """Query parameter validation for get_agent_memories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTasksIdQueryParams(BaseModel):
    """Query parameter validation for delete_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAutomationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_automations_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAgentMemoriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_agent_memories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
