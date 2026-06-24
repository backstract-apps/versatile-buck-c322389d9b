from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_integrations(
    request: Request,
    db: Session,
):

    query = db.query(models.Integrations)

    integrations_all = query.all()
    integrations_all = (
        [new_data.to_dict() for new_data in integrations_all]
        if integrations_all
        else integrations_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"integrations_all": integrations_all},
    }
    return res


async def get_integrations_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Integrations)
    query = query.filter(and_(models.Integrations.id == id))

    integrations_one = query.first()

    integrations_one = (
        (
            integrations_one.to_dict()
            if hasattr(integrations_one, "to_dict")
            else vars(integrations_one)
        )
        if integrations_one
        else integrations_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"integrations_one": integrations_one},
    }
    return res


async def post_integrations(
    request: Request,
    db: Session,
    raw_data: schemas.PostIntegrations,
):
    user_id: Union[int, float] = raw_data.user_id
    service_name: str = raw_data.service_name
    auth_token: str = raw_data.auth_token
    scopes: str = raw_data.scopes
    is_connected: Union[int, float] = raw_data.is_connected
    connected_at_dt: str = convert_to_datetime(raw_data.connected_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "scopes": scopes,
        "user_id": user_id,
        "auth_token": auth_token,
        "is_connected": is_connected,
        "service_name": service_name,
        "created_at_dt": created_at_dt,
        "connected_at_dt": connected_at_dt,
    }
    new_integrations = models.Integrations(**record_to_be_added)
    db.add(new_integrations)
    db.commit()
    db.refresh(new_integrations)
    integrations_inserted_record = new_integrations.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"integrations_inserted_record": integrations_inserted_record},
    }
    return res


async def put_integrations_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutIntegrationsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    service_name: str = raw_data.service_name
    auth_token: str = raw_data.auth_token
    scopes: str = raw_data.scopes
    is_connected: Union[int, float] = raw_data.is_connected
    connected_at_dt: str = convert_to_datetime(raw_data.connected_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Integrations)
    query = query.filter(and_(models.Integrations.id == id))
    integrations_edited_record = query.first()

    if integrations_edited_record:
        for key, value in {
            "id": id,
            "scopes": scopes,
            "user_id": user_id,
            "auth_token": auth_token,
            "is_connected": is_connected,
            "service_name": service_name,
            "created_at_dt": created_at_dt,
            "connected_at_dt": connected_at_dt,
        }.items():
            setattr(integrations_edited_record, key, value)

        db.commit()

        db.refresh(integrations_edited_record)

        integrations_edited_record = (
            integrations_edited_record.to_dict()
            if hasattr(integrations_edited_record, "to_dict")
            else vars(integrations_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"integrations_edited_record": integrations_edited_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJuYWl5YXJhbnNhcmkzNzhAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiNzUwNGEwYjYwYTNkNDNkZDg1NjI5M2E4YWU2MWYyYzAiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjEwMSIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiTmF5eWFyQWxpcyIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4Mjg4MjY2NCwgImV4cGlyeV90aW1lIjogMTc4Mjg4MjY2NH1JyTUP_ZjkBxcCADPFrRCjwuxleeG4WHALZ7v-IqI0jjbrVsjkuKkZJGx4V8MGeI8qwVoUbvNPaZ7mxOpkB20B",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_9606de62f2ba45a99bb470158668d5a5",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """tJ69NAp04oFYPp4h0NJ_VHSpd5siR-1ffuYlC3BEiow="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_notifications(
    request: Request,
    db: Session,
):

    query = db.query(models.Notifications)

    notifications_all = query.all()
    notifications_all = (
        [new_data.to_dict() for new_data in notifications_all]
        if notifications_all
        else notifications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_all": notifications_all},
    }
    return res


async def get_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    notifications_one = query.first()

    notifications_one = (
        (
            notifications_one.to_dict()
            if hasattr(notifications_one, "to_dict")
            else vars(notifications_one)
        )
        if notifications_one
        else notifications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_one": notifications_one},
    }
    return res


async def post_notifications(
    request: Request,
    db: Session,
    raw_data: schemas.PostNotifications,
):
    user_id: Union[int, float] = raw_data.user_id
    message: str = raw_data.message
    is_read: Union[int, float] = raw_data.is_read
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_read": is_read,
        "message": message,
        "user_id": user_id,
        "sent_at_dt": sent_at_dt,
        "created_at_dt": created_at_dt,
    }
    new_notifications = models.Notifications(**record_to_be_added)
    db.add(new_notifications)
    db.commit()
    db.refresh(new_notifications)
    notifications_inserted_record = new_notifications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_inserted_record": notifications_inserted_record},
    }
    return res


async def get_automations(
    request: Request,
    db: Session,
):

    query = db.query(models.Automations)

    automations_all = query.all()
    automations_all = (
        [new_data.to_dict() for new_data in automations_all]
        if automations_all
        else automations_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"automations_all": automations_all},
    }
    return res


async def get_automations_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Automations)
    query = query.filter(and_(models.Automations.id == id))

    automations_one = query.first()

    automations_one = (
        (
            automations_one.to_dict()
            if hasattr(automations_one, "to_dict")
            else vars(automations_one)
        )
        if automations_one
        else automations_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"automations_one": automations_one},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """tJ69NAp04oFYPp4h0NJ_VHSpd5siR-1ffuYlC3BEiow="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def delete_integrations_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Integrations)
    query = query.filter(and_(models.Integrations.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        integrations_deleted = record_to_delete.to_dict()
    else:
        integrations_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"integrations_deleted": integrations_deleted},
    }
    return res


async def get_agent_actions(
    request: Request,
    db: Session,
):

    query = db.query(models.AgentActions)

    agent_actions_all = query.all()
    agent_actions_all = (
        [new_data.to_dict() for new_data in agent_actions_all]
        if agent_actions_all
        else agent_actions_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_actions_all": agent_actions_all},
    }
    return res


async def get_agent_actions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AgentActions)
    query = query.filter(and_(models.AgentActions.id == id))

    agent_actions_one = query.first()

    agent_actions_one = (
        (
            agent_actions_one.to_dict()
            if hasattr(agent_actions_one, "to_dict")
            else vars(agent_actions_one)
        )
        if agent_actions_one
        else agent_actions_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_actions_one": agent_actions_one},
    }
    return res


async def post_agent_actions(
    request: Request,
    db: Session,
    raw_data: schemas.PostAgentActions,
):
    task_id: Union[int, float] = raw_data.task_id
    automation_id: Union[int, float] = raw_data.automation_id
    action_type: str = raw_data.action_type
    status: str = raw_data.status
    input_payload: str = raw_data.input_payload
    output_payload: str = raw_data.output_payload
    reasoning_log: str = raw_data.reasoning_log
    executed_at_dt: str = convert_to_datetime(raw_data.executed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "status": status,
        "task_id": task_id,
        "action_type": action_type,
        "automation_id": automation_id,
        "created_at_dt": created_at_dt,
        "input_payload": input_payload,
        "reasoning_log": reasoning_log,
        "executed_at_dt": executed_at_dt,
        "output_payload": output_payload,
    }
    new_agent_actions = models.AgentActions(**record_to_be_added)
    db.add(new_agent_actions)
    db.commit()
    db.refresh(new_agent_actions)
    agent_actions_inserted_record = new_agent_actions.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_actions_inserted_record": agent_actions_inserted_record},
    }
    return res


async def get_agent_memories(
    request: Request,
    db: Session,
):

    query = db.query(models.AgentMemories)

    agent_memories_all = query.all()
    agent_memories_all = (
        [new_data.to_dict() for new_data in agent_memories_all]
        if agent_memories_all
        else agent_memories_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_memories_all": agent_memories_all},
    }
    return res


async def put_agent_actions_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAgentActionsId,
):
    id: str = raw_data.id
    task_id: Union[int, float] = raw_data.task_id
    automation_id: Union[int, float] = raw_data.automation_id
    action_type: str = raw_data.action_type
    status: str = raw_data.status
    input_payload: str = raw_data.input_payload
    output_payload: str = raw_data.output_payload
    reasoning_log: str = raw_data.reasoning_log
    executed_at_dt: str = convert_to_datetime(raw_data.executed_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AgentActions)
    query = query.filter(and_(models.AgentActions.id == id))
    agent_actions_edited_record = query.first()

    if agent_actions_edited_record:
        for key, value in {
            "id": id,
            "status": status,
            "task_id": task_id,
            "action_type": action_type,
            "automation_id": automation_id,
            "created_at_dt": created_at_dt,
            "input_payload": input_payload,
            "reasoning_log": reasoning_log,
            "executed_at_dt": executed_at_dt,
            "output_payload": output_payload,
        }.items():
            setattr(agent_actions_edited_record, key, value)

        db.commit()

        db.refresh(agent_actions_edited_record)

        agent_actions_edited_record = (
            agent_actions_edited_record.to_dict()
            if hasattr(agent_actions_edited_record, "to_dict")
            else vars(agent_actions_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_actions_edited_record": agent_actions_edited_record},
    }
    return res


async def delete_agent_actions_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AgentActions)
    query = query.filter(and_(models.AgentActions.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        agent_actions_deleted = record_to_delete.to_dict()
    else:
        agent_actions_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_actions_deleted": agent_actions_deleted},
    }
    return res


async def post_automations(
    request: Request,
    db: Session,
    raw_data: schemas.PostAutomations,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    trigger_type: str = raw_data.trigger_type
    trigger_config: str = raw_data.trigger_config
    action_steps: str = raw_data.action_steps
    is_active: Union[int, float] = raw_data.is_active
    last_run_at_dt: str = convert_to_datetime(raw_data.last_run_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "user_id": user_id,
        "is_active": is_active,
        "action_steps": action_steps,
        "trigger_type": trigger_type,
        "created_at_dt": created_at_dt,
        "last_run_at_dt": last_run_at_dt,
        "trigger_config": trigger_config,
    }
    new_automations = models.Automations(**record_to_be_added)
    db.add(new_automations)
    db.commit()
    db.refresh(new_automations)
    automations_inserted_record = new_automations.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"automations_inserted_record": automations_inserted_record},
    }
    return res


async def get_tasks(
    request: Request,
    db: Session,
):

    query = db.query(models.Tasks)

    tasks_all = query.all()
    tasks_all = (
        [new_data.to_dict() for new_data in tasks_all] if tasks_all else tasks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_all": tasks_all},
    }
    return res


async def get_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))

    tasks_one = query.first()

    tasks_one = (
        (tasks_one.to_dict() if hasattr(tasks_one, "to_dict") else vars(tasks_one))
        if tasks_one
        else tasks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_one": tasks_one},
    }
    return res


async def post_tasks(
    request: Request,
    db: Session,
    raw_data: schemas.PostTasks,
):
    user_id: Union[int, float] = raw_data.user_id
    parent_task_id: Union[int, float] = raw_data.parent_task_id
    title: str = raw_data.title
    description: str = raw_data.description
    status: str = raw_data.status
    priority: str = raw_data.priority
    source: str = raw_data.source
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "title": title,
        "source": source,
        "status": status,
        "user_id": user_id,
        "priority": priority,
        "description": description,
        "due_date_dt": due_date_dt,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "parent_task_id": parent_task_id,
    }
    new_tasks = models.Tasks(**record_to_be_added)
    db.add(new_tasks)
    db.commit()
    db.refresh(new_tasks)
    tasks_inserted_record = new_tasks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_inserted_record": tasks_inserted_record},
    }
    return res


async def put_automations_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAutomationsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    trigger_type: str = raw_data.trigger_type
    trigger_config: str = raw_data.trigger_config
    action_steps: str = raw_data.action_steps
    is_active: Union[int, float] = raw_data.is_active
    last_run_at_dt: str = convert_to_datetime(raw_data.last_run_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Automations)
    query = query.filter(and_(models.Automations.id == id))
    automations_edited_record = query.first()

    if automations_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "user_id": user_id,
            "is_active": is_active,
            "action_steps": action_steps,
            "trigger_type": trigger_type,
            "created_at_dt": created_at_dt,
            "last_run_at_dt": last_run_at_dt,
            "trigger_config": trigger_config,
        }.items():
            setattr(automations_edited_record, key, value)

        db.commit()

        db.refresh(automations_edited_record)

        automations_edited_record = (
            automations_edited_record.to_dict()
            if hasattr(automations_edited_record, "to_dict")
            else vars(automations_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"automations_edited_record": automations_edited_record},
    }
    return res


async def get_agent_memories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AgentMemories)
    query = query.filter(and_(models.AgentMemories.id == id))

    agent_memories_one = query.first()

    agent_memories_one = (
        (
            agent_memories_one.to_dict()
            if hasattr(agent_memories_one, "to_dict")
            else vars(agent_memories_one)
        )
        if agent_memories_one
        else agent_memories_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_memories_one": agent_memories_one},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def post_agent_memories(
    request: Request,
    db: Session,
    raw_data: schemas.PostAgentMemories,
):
    user_id: Union[int, float] = raw_data.user_id
    memory_key: str = raw_data.memory_key
    memory_value: str = raw_data.memory_value
    category: str = raw_data.category
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "category": category,
        "memory_key": memory_key,
        "memory_value": memory_value,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_agent_memories = models.AgentMemories(**record_to_be_added)
    db.add(new_agent_memories)
    db.commit()
    db.refresh(new_agent_memories)
    agent_memories_inserted_record = new_agent_memories.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_memories_inserted_record": agent_memories_inserted_record},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def put_agent_memories_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAgentMemoriesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    memory_key: str = raw_data.memory_key
    memory_value: str = raw_data.memory_value
    category: str = raw_data.category
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.AgentMemories)
    query = query.filter(and_(models.AgentMemories.id == id))
    agent_memories_edited_record = query.first()

    if agent_memories_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "category": category,
            "memory_key": memory_key,
            "memory_value": memory_value,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(agent_memories_edited_record, key, value)

        db.commit()

        db.refresh(agent_memories_edited_record)

        agent_memories_edited_record = (
            agent_memories_edited_record.to_dict()
            if hasattr(agent_memories_edited_record, "to_dict")
            else vars(agent_memories_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_memories_edited_record": agent_memories_edited_record},
    }
    return res


async def put_notifications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNotificationsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    message: str = raw_data.message
    is_read: Union[int, float] = raw_data.is_read
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))
    notifications_edited_record = query.first()

    if notifications_edited_record:
        for key, value in {
            "id": id,
            "is_read": is_read,
            "message": message,
            "user_id": user_id,
            "sent_at_dt": sent_at_dt,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(notifications_edited_record, key, value)

        db.commit()

        db.refresh(notifications_edited_record)

        notifications_edited_record = (
            notifications_edited_record.to_dict()
            if hasattr(notifications_edited_record, "to_dict")
            else vars(notifications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_edited_record": notifications_edited_record},
    }
    return res


async def delete_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        notifications_deleted = record_to_delete.to_dict()
    else:
        notifications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_deleted": notifications_deleted},
    }
    return res


async def put_tasks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTasksId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    parent_task_id: Union[int, float] = raw_data.parent_task_id
    title: str = raw_data.title
    description: str = raw_data.description
    status: str = raw_data.status
    priority: str = raw_data.priority
    source: str = raw_data.source
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))
    tasks_edited_record = query.first()

    if tasks_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "source": source,
            "status": status,
            "user_id": user_id,
            "priority": priority,
            "description": description,
            "due_date_dt": due_date_dt,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "parent_task_id": parent_task_id,
        }.items():
            setattr(tasks_edited_record, key, value)

        db.commit()

        db.refresh(tasks_edited_record)

        tasks_edited_record = (
            tasks_edited_record.to_dict()
            if hasattr(tasks_edited_record, "to_dict")
            else vars(tasks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_edited_record": tasks_edited_record},
    }
    return res


async def delete_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Tasks)
    query = query.filter(and_(models.Tasks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        tasks_deleted = record_to_delete.to_dict()
    else:
        tasks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"tasks_deleted": tasks_deleted},
    }
    return res


async def delete_automations_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Automations)
    query = query.filter(and_(models.Automations.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        automations_deleted = record_to_delete.to_dict()
    else:
        automations_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"automations_deleted": automations_deleted},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def delete_agent_memories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AgentMemories)
    query = query.filter(and_(models.AgentMemories.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        agent_memories_deleted = record_to_delete.to_dict()
    else:
        agent_memories_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"agent_memories_deleted": agent_memories_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """tJ69NAp04oFYPp4h0NJ_VHSpd5siR-1ffuYlC3BEiow=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
