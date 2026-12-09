"""Concrete team-management implementation."""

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
from base.team_base import TeamBase


class TeamService(TeamBase):
    """Implements TeamBase using local JSON persistence."""

    COLLECTION = "teams"
    MAX_MEMBERS = 50

    def _get_team(self, team_id: str) -> dict:
        if not isinstance(team_id, str) or not team_id.strip():
            raise ValidationError("'id' must be a non-empty string")
        team = next((item for item in storage.read_all(self.COLLECTION) if item["id"] == team_id), None)
        if team is None:
            raise NotFoundError(f"Team '{team_id}' does not exist")
        return team

    @staticmethod
    def _get_user(user_id: str) -> dict:
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValidationError("User IDs must be non-empty strings")
        user = next((item for item in storage.read_all("users") if item["id"] == user_id), None)
        if user is None:
            raise NotFoundError(f"User '{user_id}' does not exist")
        return user

    def _save_team(self, team: dict) -> None:
        teams = storage.read_all(self.COLLECTION)
        for index, item in enumerate(teams):
            if item["id"] == team["id"]:
                teams[index] = team
                storage.write_all(self.COLLECTION, teams)
                return
        raise NotFoundError(f"Team '{team['id']}' does not exist")

    def create_team(self, request: str) -> str:
        data = parse_request(request, ("name", "description", "admin"))
        name = required_text(data["name"], "name", 64)
        description = optional_text(data["description"], "description", 128)
        admin_id = required_text(data["admin"], "admin", 64)
        self._get_user(admin_id)
        teams = storage.read_all(self.COLLECTION)
        if any(team["name"].casefold() == name.casefold() for team in teams):
            raise ConflictError(f"Team name '{name}' already exists")

        team = {
            "id": new_id(),
            "name": name,
            "description": description,
            "creation_time": now_iso(),
            "admin": admin_id,
            "members": [admin_id],
        }
        storage.insert(self.COLLECTION, team)
        return json_response({"id": team["id"]})

    def list_teams(self) -> str:
        return json_response([
            {
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"],
                "admin": team["admin"],
            }
            for team in storage.read_all(self.COLLECTION)
        ])

    def describe_team(self, request: str) -> str:
        data = parse_request(request, ("id",))
        team = self._get_team(data["id"])
        return json_response({
            "name": team["name"],
            "description": team["description"],
            "creation_time": team["creation_time"],
            "admin": team["admin"],
        })

    def update_team(self, request: str) -> str:
        data = parse_request(request, ("id", "team"))
        if not isinstance(data["team"], dict):
            raise ValidationError("'team' must be a JSON object")
        team = self._get_team(data["id"])
        updates = data["team"]
        if not updates:
            raise ValidationError("'team' must contain at least one field to update")

        if "name" in updates:
            name = required_text(updates["name"], "name", 64)
            all_teams = storage.read_all(self.COLLECTION)
            if any(item["id"] != team["id"] and item["name"].casefold() == name.casefold() for item in all_teams):
                raise ConflictError(f"Team name '{name}' already exists")
            team["name"] = name
        if "description" in updates:
            team["description"] = optional_text(updates["description"], "description", 128)
        if "admin" in updates:
            admin_id = required_text(updates["admin"], "admin", 64)
            self._get_user(admin_id)
            if admin_id not in team["members"]:
                if len(team["members"]) >= self.MAX_MEMBERS:
                    raise ConflictError("Team cannot contain more than 50 members")
                team["members"].append(admin_id)
            team["admin"] = admin_id

        self._save_team(team)
        return json_response({})

    def add_users_to_team(self, request: str):
        data = parse_request(request, ("id", "users"))
        team = self._get_team(data["id"])
        user_ids = data["users"]
        if not isinstance(user_ids, list) or not user_ids:
            raise ValidationError("'users' must be a non-empty list")
        if any(not isinstance(user_id, str) or not user_id.strip() for user_id in user_ids):
            raise ValidationError("Every entry in 'users' must be a non-empty user ID string")
        if len(user_ids) != len(set(user_ids)):
            raise ValidationError("'users' cannot contain duplicate IDs")
        for user_id in user_ids:
            self._get_user(user_id)
        new_members = [user_id for user_id in user_ids if user_id not in team["members"]]
        if len(team["members"]) + len(new_members) > self.MAX_MEMBERS:
            raise ConflictError("A team cannot have more than 50 members")
        team["members"].extend(new_members)
        self._save_team(team)
        return json_response({})

    def remove_users_from_team(self, request: str):
        data = parse_request(request, ("id", "users"))
        team = self._get_team(data["id"])
        user_ids = data["users"]
        if not isinstance(user_ids, list) or not user_ids:
            raise ValidationError("'users' must be a non-empty list")
        if any(not isinstance(user_id, str) or not user_id.strip() for user_id in user_ids):
            raise ValidationError("Every entry in 'users' must be a non-empty user ID string")
        if len(user_ids) != len(set(user_ids)):
            raise ValidationError("'users' cannot contain duplicate IDs")
        for user_id in user_ids:
            if user_id not in team["members"]:
                raise NotFoundError(f"User '{user_id}' is not a member of this team")
        if team["admin"] in user_ids:
            raise ConflictError("The team admin cannot be removed; assign another admin first")
        team["members"] = [member for member in team["members"] if member not in user_ids]
        self._save_team(team)
        return json_response({})

    def list_team_users(self, request: str):
        data = parse_request(request, ("id",))
        team = self._get_team(data["id"])
        users_by_id = {user["id"]: user for user in storage.read_all("users")}
        return json_response([
            {
                "id": user_id,
                "name": users_by_id[user_id]["name"],
                "display_name": users_by_id[user_id]["display_name"],
            }
            for user_id in team["members"]
            if user_id in users_by_id
        ])
