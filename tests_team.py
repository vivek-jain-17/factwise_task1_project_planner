"""Focused tests for TeamService."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from implementations.team import TeamService
from storage.json_storage import JSONStorage
from storage.validators import ConflictError, NotFoundError


class TeamServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_storage = JSONStorage(Path(self.temp_dir.name))
        self.patchers = [
            patch("implementations.team.storage", self.test_storage),
            patch("implementations.user.storage", self.test_storage),
        ]
        for patcher in self.patchers:
            patcher.start()
        from implementations.user import UserService
        self.users = UserService()
        self.teams = TeamService()
        self.admin_id = self.create_user("admin")

    def tearDown(self):
        for patcher in reversed(self.patchers):
            patcher.stop()
        self.temp_dir.cleanup()

    def create_user(self, name):
        result = self.users.create_user(json.dumps({"name": name, "display_name": name.title()}))
        return json.loads(result)["id"]

    def create_team(self, name="Engineering"):
        return json.loads(self.teams.create_team(json.dumps({
            "name": name, "description": "Build things", "admin": self.admin_id
        }))) ["id"]

    def test_create_team_adds_admin_as_member(self):
        team_id = self.create_team()
        members = json.loads(self.teams.list_team_users(json.dumps({"id": team_id})))
        self.assertEqual([member["id"] for member in members], [self.admin_id])

    def test_team_name_is_case_insensitively_unique(self):
        self.create_team("Engineering")
        with self.assertRaises(ConflictError):
            self.create_team("engineering")

    def test_add_and_list_team_users(self):
        team_id = self.create_team()
        second_id = self.create_user("member")
        self.teams.add_users_to_team(json.dumps({"id": team_id, "users": [second_id]}))
        members = json.loads(self.teams.list_team_users(json.dumps({"id": team_id})))
        self.assertEqual(len(members), 2)

    def test_admin_cannot_be_removed(self):
        team_id = self.create_team()
        with self.assertRaises(ConflictError):
            self.teams.remove_users_from_team(json.dumps({"id": team_id, "users": [self.admin_id]}))

    def test_nonexistent_user_cannot_be_added(self):
        team_id = self.create_team()
        with self.assertRaises(NotFoundError):
            self.teams.add_users_to_team(json.dumps({"id": team_id, "users": ["missing"]}))

    def test_describe_team(self):
        team_id = self.create_team()
        data = json.loads(self.teams.describe_team(json.dumps({"id": team_id})))
        self.assertEqual(data["name"], "Engineering")
        self.assertEqual(data["admin"], self.admin_id)


if __name__ == "__main__":
    unittest.main()
