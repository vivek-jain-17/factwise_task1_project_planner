"""Focused tests for ProjectBoardService."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from implementations.project_board import ProjectBoardService
from implementations.team import TeamService
from implementations.user import UserService
from storage.json_storage import JSONStorage
from storage.validators import ConflictError, NotFoundError, ValidationError


class ProjectBoardServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_dir = Path(self.temp_dir.name) / "out"
        self.test_storage = JSONStorage(Path(self.temp_dir.name) / "db")
        self.patchers = [
            patch("implementations.user.storage", self.test_storage),
            patch("implementations.team.storage", self.test_storage),
            patch("implementations.project_board.storage", self.test_storage),
        ]
        for patcher in self.patchers:
            patcher.start()
        self.users = UserService()
        self.teams = TeamService()
        self.boards = ProjectBoardService(self.output_dir)
        self.user_id = json.loads(self.users.create_user(json.dumps({
            "name": "vivek", "display_name": "Vivek Jain"
        }))) ["id"]
        self.team_id = json.loads(self.teams.create_team(json.dumps({
            "name": "Engineering", "description": "Build products", "admin": self.user_id
        }))) ["id"]

    def tearDown(self):
        for patcher in reversed(self.patchers):
            patcher.stop()
        self.temp_dir.cleanup()

    def create_board(self, name="Sprint 1"):
        return json.loads(self.boards.create_board(json.dumps({
            "name": name, "description": "First sprint", "team_id": self.team_id
        }))) ["id"]

    def create_task(self, board_id, title="Build API"):
        return json.loads(self.boards.add_task(json.dumps({
            "board_id": board_id,
            "title": title,
            "description": "Implement endpoints",
            "user_id": self.user_id,
        }))) ["id"]

    def test_create_board_and_list_open_boards(self):
        board_id = self.create_board()
        listed = json.loads(self.boards.list_boards(json.dumps({"id": self.team_id})))
        self.assertEqual(listed, [{"id": board_id, "name": "Sprint 1"}])

    def test_board_name_unique_within_team(self):
        self.create_board("Sprint 1")
        with self.assertRaises(ConflictError):
            self.create_board("sprint 1")

    def test_task_creation_and_status_update(self):
        board_id = self.create_board()
        task_id = self.create_task(board_id)
        self.boards.update_task_status(json.dumps({"id": task_id, "status": "IN_PROGRESS"}))
        task = self.test_storage.read_all("tasks")[0]
        self.assertEqual(task["status"], "IN_PROGRESS")

    def test_duplicate_task_title_rejected(self):
        board_id = self.create_board()
        self.create_task(board_id, "Build API")
        with self.assertRaises(ConflictError):
            self.create_task(board_id, "build api")

    def test_cannot_close_board_with_incomplete_task(self):
        board_id = self.create_board()
        self.create_task(board_id)
        with self.assertRaises(ConflictError):
            self.boards.close_board(json.dumps({"id": board_id}))

    def test_complete_tasks_then_close_board(self):
        board_id = self.create_board()
        task_id = self.create_task(board_id)
        self.boards.update_task_status(json.dumps({"id": task_id, "status": "COMPLETE"}))
        self.boards.close_board(json.dumps({"id": board_id}))
        board = self.test_storage.read_all("boards")[0]
        self.assertEqual(board["status"], "CLOSED")
        self.assertTrue(board["end_time"])
        self.assertEqual(json.loads(self.boards.list_boards(json.dumps({"id": self.team_id}))), [])

    def test_cannot_add_task_to_closed_board(self):
        board_id = self.create_board()
        self.boards.close_board(json.dumps({"id": board_id}))
        with self.assertRaises(ConflictError):
            self.create_task(board_id)

    def test_assignee_must_belong_to_board_team(self):
        other_user = json.loads(self.users.create_user(json.dumps({
            "name": "other", "display_name": "Other User"
        }))) ["id"]
        board_id = self.create_board()
        with self.assertRaises(ValidationError):
            self.boards.add_task(json.dumps({
                "board_id": board_id, "title": "Task", "description": "Desc", "user_id": other_user
            }))

    def test_export_board_creates_readable_text_file(self):
        board_id = self.create_board()
        self.create_task(board_id)
        result = json.loads(self.boards.export_board(json.dumps({"id": board_id})))
        export_path = self.output_dir / result["out_file"]
        self.assertTrue(export_path.exists())
        content = export_path.read_text(encoding="utf-8")
        self.assertIn("PROJECT BOARD: Sprint 1", content)
        self.assertIn("Build API", content)
        self.assertIn("Vivek Jain", content)

    def test_missing_board_raises_not_found(self):
        with self.assertRaises(NotFoundError):
            self.boards.export_board(json.dumps({"id": "missing"}))


if __name__ == "__main__":
    unittest.main()
