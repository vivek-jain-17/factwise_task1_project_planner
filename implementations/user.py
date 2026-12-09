"""Concrete user-management implementation."""

from storage.common import new_id, now_iso
from storage.json_storage import storage
from storage.validators import (
    ConflictError,
    NotFoundError,
    ValidationError,
    json_response,
    optional_text,
    parse_request,
    required_text,
)
from base.user_base import UserBase


class UserService(UserBase):
    """Implements the UserBase API using local JSON persistence."""

    COLLECTION = "users"

    def _get_user(self, user_id: str) -> dict:
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValidationError("'id' must be a non-empty string")
        user = next((item for item in storage.read_all(self.COLLECTION) if item["id"] == user_id), None)
        if user is None:
            raise NotFoundError(f"User '{user_id}' does not exist")
        return user

    def create_user(self, request: str) -> str:
        data = parse_request(request, ("name", "display_name"))
        name = required_text(data["name"], "name", 64)
        display_name = required_text(data["display_name"], "display_name", 64)
        users = storage.read_all(self.COLLECTION)
        if any(user["name"].casefold() == name.casefold() for user in users):
            raise ConflictError(f"Username '{name}' already exists")

        user = {
            "id": new_id(),
            "name": name,
            "display_name": display_name,
            "description": "",
            "creation_time": now_iso(),
        }
        storage.insert(self.COLLECTION, user)
        return json_response({"id": user["id"]})

    def list_users(self) -> str:
        users = storage.read_all(self.COLLECTION)
        return json_response([
            {
                "name": user["name"],
                "display_name": user["display_name"],
                "creation_time": user["creation_time"],
            }
            for user in users
        ])

    def describe_user(self, request: str) -> str:
        data = parse_request(request, ("id",))
        user = self._get_user(data["id"])
        return json_response({
            "name": user["name"],
            "description": user.get("description", ""),
            "creation_time": user["creation_time"],
        })

    def update_user(self, request: str) -> str:
        data = parse_request(request, ("id", "user"))
        if not isinstance(data["user"], dict):
            raise ValidationError("'user' must be a JSON object")
        user = self._get_user(data["id"])
        updates = data["user"]

        if "name" in updates:
            requested_name = required_text(updates["name"], "name", 64)
            if requested_name != user["name"]:
                raise ValidationError("Username cannot be updated")
        if "display_name" in updates:
            user["display_name"] = required_text(updates["display_name"], "display_name", 128)
        else:
            # Preserve the existing value when no display_name is supplied.
            user["display_name"] = user["display_name"]

        records = storage.read_all(self.COLLECTION)
        for index, record in enumerate(records):
            if record["id"] == user["id"]:
                records[index] = user
                break
        storage.write_all(self.COLLECTION, records)
        return json_response({})

    def get_user_teams(self, request: str) -> str:
        data = parse_request(request, ("id",))
        user = self._get_user(data["id"])
        teams = storage.read_all("teams")
        return json_response([
            {
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"],
            }
            for team in teams
            if user["id"] in team.get("members", [])
        ])
