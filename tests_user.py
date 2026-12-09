"""Focused tests for the UserService contract."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from implementations.user import UserService
from storage.json_storage import JSONStorage
from storage.validators import ConflictError, NotFoundError, ValidationError


class UserServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_storage = JSONStorage(Path(self.temp_dir.name))
        self.storage_patch = patch("implementations.user.storage", self.test_storage)
        self.storage_patch.start()
        self.service = UserService()

    def tearDown(self):
        self.storage_patch.stop()
        self.temp_dir.cleanup()

    def create(self, name="vivek", display_name="Vivek"):
        return json.loads(self.service.create_user(json.dumps({"name": name, "display_name": display_name})))

    def test_create_and_list_user(self):
        self.create()
        users = json.loads(self.service.list_users())
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["name"], "vivek")
        self.assertIn("creation_time", users[0])

    def test_username_is_case_insensitively_unique(self):
        self.create("Vivek")
        with self.assertRaises(ConflictError):
            self.create("vivek")

    def test_describe_user(self):
        user_id = self.create()["id"]
        result = json.loads(self.service.describe_user(json.dumps({"id": user_id})))
        self.assertEqual(result["name"], "vivek")
        self.assertEqual(result["description"], "")

    def test_username_cannot_be_changed(self):
        user_id = self.create()["id"]
        request = json.dumps({"id": user_id, "user": {"name": "new-name"}})
        with self.assertRaises(ValidationError):
            self.service.update_user(request)

    def test_display_name_can_be_updated(self):
        user_id = self.create()["id"]
        self.service.update_user(json.dumps({"id": user_id, "user": {"display_name": "VJ"}}))
        users = self.test_storage.read_all("users")
        self.assertEqual(users[0]["display_name"], "VJ")

    def test_missing_user_raises_not_found(self):
        with self.assertRaises(NotFoundError):
            self.service.describe_user(json.dumps({"id": "missing"}))

    def test_invalid_json_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            self.service.create_user("not-json")


if __name__ == "__main__":
    unittest.main()
