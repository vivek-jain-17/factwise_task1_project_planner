"""Concrete project-board and task-management implementation."""

from pathlib import Path

from base.project_board_base import ProjectBoardBase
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


class ProjectBoardService(ProjectBoardBase):
    """Implements ProjectBoardBase using local JSON persistence."""

    BOARDS = "boards"
    TASKS = "tasks"
    VALID_TASK_STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETE"}

    def __init__(self, output_dir: str | Path | None = None):
        self.output_dir = Path(output_dir) if output_dir else Path(__file__).resolve().parents[1] / "out"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _get_board(self, board_id: str) -> dict:
        if not isinstance(board_id, str) or not board_id.strip():
            raise ValidationError("'id' must be a non-empty string")
        board = next((item for item in storage.read_all(self.BOARDS) if item["id"] == board_id), None)
        if board is None:
            raise NotFoundError(f"Board '{board_id}' does not exist")
        return board

    @staticmethod
    def _get_team(team_id: str) -> dict:
        if not isinstance(team_id, str) or not team_id.strip():
            raise ValidationError("'team_id' must be a non-empty string")
        team = next((item for item in storage.read_all("teams") if item["id"] == team_id), None)
        if team is None:
            raise NotFoundError(f"Team '{team_id}' does not exist")
        return team

    @staticmethod
    def _get_user(user_id: str) -> dict:
        if not isinstance(user_id, str) or not user_id.strip():
            raise ValidationError("'user_id' must be a non-empty string")
        user = next((item for item in storage.read_all("users") if item["id"] == user_id), None)
        if user is None:
            raise NotFoundError(f"User '{user_id}' does not exist")
        return user

    def _save_board(self, board: dict) -> None:
        records = storage.read_all(self.BOARDS)
        for index, record in enumerate(records):
            if record["id"] == board["id"]:
                records[index] = board
                storage.write_all(self.BOARDS, records)
                return
        raise NotFoundError(f"Board '{board['id']}' does not exist")

    def _save_task(self, task: dict) -> None:
        records = storage.read_all(self.TASKS)
        for index, record in enumerate(records):
            if record["id"] == task["id"]:
                records[index] = task
                storage.write_all(self.TASKS, records)
                return
        raise NotFoundError(f"Task '{task['id']}' does not exist")

    def create_board(self, request: str) -> str:
        data = parse_request(request, ("name", "description", "team_id"))
        name = required_text(data["name"], "name", 64)
        description = optional_text(data["description"], "description", 128)
        team = self._get_team(data["team_id"])
        boards = storage.read_all(self.BOARDS)
        if any(board["team_id"] == team["id"] and board["name"].casefold() == name.casefold() for board in boards):
            raise ConflictError(f"Board '{name}' already exists for this team")

        board = {
            "id": new_id(),
            "name": name,
            "description": description,
            "team_id": team["id"],
            "creation_time": optional_text(data.get("creation_time"), "creation_time", 64) or now_iso(),
            "status": "OPEN",
            "end_time": None,
        }
        storage.insert(self.BOARDS, board)
        return json_response({"id": board["id"]})

    def close_board(self, request: str) -> str:
        data = parse_request(request, ("id",))
        board = self._get_board(data["id"])
        if board["status"] == "CLOSED":
            raise ConflictError("Board is already CLOSED")
        tasks = [task for task in storage.read_all(self.TASKS) if task["board_id"] == board["id"]]
        incomplete = [task for task in tasks if task["status"] != "COMPLETE"]
        if incomplete:
            raise ConflictError("Cannot close a board while tasks are not COMPLETE")
        board["status"] = "CLOSED"
        board["end_time"] = now_iso()
        self._save_board(board)
        return json_response({})

    def add_task(self, request: str) -> str:
        data = parse_request(request, ("board_id", "title", "description", "user_id"))
        board = self._get_board(data["board_id"])
        if board["status"] != "OPEN":
            raise ConflictError("Tasks can only be added to an OPEN board")
        title = required_text(data["title"], "title", 64)
        description = optional_text(data["description"], "description", 128)
        user = self._get_user(data["user_id"])
        team = self._get_team(board["team_id"])
        if user["id"] not in team.get("members", []):
            raise ValidationError("Task assignee must be a member of the board's team")

        tasks = storage.read_all(self.TASKS)
        if any(task["board_id"] == board["id"] and task["title"].casefold() == title.casefold() for task in tasks):
            raise ConflictError(f"Task title '{title}' already exists on this board")
        task = {
            "id": new_id(),
            "board_id": board["id"],
            "title": title,
            "description": description,
            "user_id": user["id"],
            "creation_time": optional_text(data.get("creation_time"), "creation_time", 64) or now_iso(),
            "status": "OPEN",
        }
        storage.insert(self.TASKS, task)
        return json_response({"id": task["id"]})

    def update_task_status(self, request: str) -> str:
        data = parse_request(request, ("id", "status"))
        task_id = required_text(data["id"], "id", 64)
        status = required_text(data["status"], "status", 32).upper()
        if status not in self.VALID_TASK_STATUSES:
            raise ValidationError("'status' must be OPEN, IN_PROGRESS, or COMPLETE")
        tasks = storage.read_all(self.TASKS)
        task = next((item for item in tasks if item["id"] == task_id), None)
        if task is None:
            raise NotFoundError(f"Task '{task_id}' does not exist")
        board = self._get_board(task["board_id"])
        if board["status"] != "OPEN":
            raise ConflictError("Tasks on a CLOSED board cannot be updated")
        task["status"] = status
        self._save_task(task)
        return json_response({})

    def list_boards(self, request: str) -> str:
        data = parse_request(request, ("id",))
        team = self._get_team(data["id"])
        return json_response([
            {"id": board["id"], "name": board["name"]}
            for board in storage.read_all(self.BOARDS)
            if board["team_id"] == team["id"] and board["status"] == "OPEN"
        ])

    def export_board(self, request: str) -> str:
        data = parse_request(request, ("id",))
        board = self._get_board(data["id"])
        team = self._get_team(board["team_id"])
        users = {user["id"]: user for user in storage.read_all("users")}
        tasks = [task for task in storage.read_all(self.TASKS) if task["board_id"] == board["id"]]
        tasks.sort(key=lambda task: (task["creation_time"], task["title"].casefold()))

        lines = [
            "=" * 72,
            f"PROJECT BOARD: {board['name']}",
            "=" * 72,
            f"Team          : {team['name']}",
            f"Description   : {board['description'] or '-'}",
            f"Status        : {board['status']}",
            f"Created       : {board['creation_time']}",
            f"Closed        : {board['end_time'] or '-'}",
            "",
            f"TASKS ({len(tasks)})",
            "-" * 72,
        ]
        if not tasks:
            lines.append("No tasks have been added to this board.")
        for number, task in enumerate(tasks, start=1):
            assignee = users.get(task["user_id"], {}).get("display_name", "Unknown user")
            lines.extend([
                f"{number}. {task['title']} [{task['status']}]",
                f"   Assignee    : {assignee}",
                f"   Created     : {task['creation_time']}",
                f"   Description : {task['description'] or '-'}",
                "",
            ])
        lines.append("=" * 72)

        safe_name = "".join(char if char.isalnum() or char in "-_" else "_" for char in board["name"]).strip("_") or "board"
        filename = f"{safe_name}_{board['id'][:8]}.txt"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / filename).write_text("\n".join(lines), encoding="utf-8")
        return json_response({"out_file": filename})
