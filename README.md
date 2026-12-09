# Team Project Planner

A Django-based team project planner that provides APIs for managing users, teams, project boards and tasks. It follows the supplied abstract base classes and uses local JSON files for data persistence.

## 1. Requirements and approach

The assignment requires implementing all methods defined in the supplied base classes using Django, JSON-string inputs and outputs, and local file-based persistence.

The project follows a modular structure:

- `base/` – Supplied abstract classes and method contracts.
- `implementations/` – Concrete service implementations.
- `storage/` – JSON persistence, ID generation and validation.
- `planner/` and `planner_app/` – Django configuration, views and API routing.
- `templates/` – Browser dashboard.

This keeps business logic, storage and HTTP handling separate.

## 2. Technology and design choices

- **Django:** Provides the web application and HTTP API layer.
- **JSON file storage:** Stores each resource collection separately under `db/`.
- **UUID identifiers:** Provides unique IDs for resources.
- **UTC timestamps:** Uses ISO 8601 timestamps.
- **Modular services:** Keeps business logic independent of Django views.
- **TXT board export:** Generates readable board reports in `out/`.
- **API Testing:** Used Thunder Client in VS Code to test API endpoints, validate JSON requests and responses, and verify functionality.

## 3. Implemented APIs

All 18 methods declared in the supplied base classes are implemented. Service methods accept JSON strings and return JSON strings.

### User management

1. **Create User** – `POST /api/users/create/` – Creates a user and returns the user ID.
2. **List Users** – `GET /api/users/list/` – Retrieves all users.
3. **Describe User** – `POST /api/users/describe/` – Retrieves details of a user.
4. **Update User** – `PATCH / PUT /api/users/update/` – Updates permitted user details.
5. **Get User Teams** – `POST /api/users/teams/` – Lists teams associated with a user.

### Team management

1. **Create Team** – `POST /api/teams/create/` – Creates a team with an admin.
2. **List Teams** – `GET /api/teams/list/` – Retrieves all teams.
3. **Describe Team** – `POST /api/teams/describe/` – Retrieves team details.
4. **Update Team** – `PATCH / PUT /api/teams/update/` – Updates team details.
5. **Add Users** – `POST /api/teams/add-users/` – Adds users to a team.
6. **Remove Users** – `POST /api/teams/remove-users/` – Removes users from a team.
7. **List Team Users** – `POST /api/teams/users/` – Retrieves team members.

### Project boards and tasks

1. **Create Board** – `POST /api/boards/create/` – Creates a board for a team.
2. **Close Board** – `POST /api/boards/close/` – Closes a board after all tasks are complete.
3. **List Boards** – `POST /api/boards/list/` – Lists open boards for a team.
4. **Export Board** – `POST /api/boards/export/` – Generates a TXT report of a board.
5. **Add Task** – `POST /api/tasks/create/` – Adds a task to an open board and assigns it to a team member.
6. **Update Task Status** – `POST / PATCH / PUT /api/tasks/status/` – Updates a task's status.

### Request examples

Create a user:

```http
POST /api/users/create/
Content-Type: application/json

{
  "name": "vivek",
  "display_name": "Vivek Jain"
}
```

Create a team (use an existing user ID as `admin`):

```http
POST /api/teams/create/
Content-Type: application/json

{
  "name": "Planner Team",
  "description": "Project delivery team",
  "admin": "<user_id>"
}
```

Create a board:

```http
POST /api/boards/create/
Content-Type: application/json

{
  "name": "Website Launch",
  "description": "Tasks for the website launch",
  "team_id": "<team_id>"
}
```

Add a task:

```http
POST /api/tasks/create/
Content-Type: application/json

{
  "board_id": "<board_id>",
  "title": "Prepare homepage",
  "description": "Complete the homepage design",
  "user_id": "<team_member_user_id>"
}
```

Update a task status:

```http
PATCH /api/tasks/status/
Content-Type: application/json

{
  "id": "<task_id>",
  "status": "COMPLETE"
}
```

The examples show the principal fields. Refer to the method docstrings in `base/` for the original method contracts and response structures.

## 4. Validation and business rules

The implementation enforces the constraints documented in the supplied base classes, including:

- User names are unique and limited to 64 characters. A user's name cannot be changed through the update operation. Display names are limited to 64 characters on creation and 128 characters on update.
- Team names are unique and limited to 64 characters; descriptions are limited to 128 characters. A team is associated with an admin and can contain at most 50 members.
- Board names are unique within a team and limited to 64 characters; descriptions are limited to 128 characters.
- Task titles are unique within a board and limited to 64 characters; descriptions are limited to 128 characters. Tasks can only be added to open boards, and the assignee must belong to the board's team.
- Task statuses are `OPEN`, `IN_PROGRESS` and `COMPLETE`.
- A board can be closed only when all its tasks are `COMPLETE`. Closing records the board's `end_time`; tasks on a closed board cannot be updated.

Invalid input, missing resources and conflicting operations are handled by domain exceptions. The Django adapter translates these into HTTP 400, 404 and 409 responses respectively; unexpected errors return HTTP 500.

## 5. Assumptions

The following implementation decisions fill gaps or ambiguities in the supplied method contracts:

1. **Task-to-board association:** The `add_task` base-class example does not include a board identifier, although the operation is described as adding a task to a board. The implementation therefore requires `board_id` in the request.
2. **User description:** `describe_user` includes a description in its response, but user creation and update do not define a description input. The implementation returns an empty description for this field.
3. **Team admin membership:** The admin is automatically included in the team's member list when the team is created. The admin cannot be removed from that team.
4. **Member limit:** The maximum of 50 team members includes the admin.
5. **Task status updates:** Any of the three defined statuses may be set; the base contract does not define a required transition order.
6. **Timestamps:** If a creation timestamp is not supplied where the contract permits one, the implementation generates a UTC timestamp.

## 6. Browser dashboard

The project also includes a browser dashboard at `/`. It provides a UI for common user, team, board and task operations and calls the JSON APIs using browser `fetch` requests.

The dashboard uses the supplemental `GET /api/ui/data/` endpoint to populate its selection lists. This endpoint supports the UI and is separate from the 18 service methods required by the base interfaces.

## 7. Setup and run

Python 3.10+ is recommended. From the project root:

```bash
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install dependencies and run Django checks:

```bash
pip install -r requirements.txt
python manage.py check
python manage.py runserver
```

Open the dashboard at <http://127.0.0.1:8000/>. API endpoints are available under the same base URL.

## 8. Tests

Run the service-layer unit tests with:

```bash
python -m unittest tests_user tests_team tests_project_board -v
```

These tests cover user, team, board, task, validation, lifecycle and export behaviour. Install the dependencies from `requirements.txt` before running Django-related commands.

## 9. Project structure

```text
project-root/
├── base/                 # Supplied abstract base classes
├── implementations/      # Concrete service implementations
├── storage/              # JSON persistence and shared validation
├── planner/              # Django project configuration
├── planner_app/           # Django views, routes and app configuration
├── templates/             # Browser dashboard template
├── tests_user.py
├── tests_team.py
├── tests_project_board.py
├── manage.py
├── requirements.txt
└── README.md
```

Runtime data is created locally: JSON collections are stored in `db/`, and generated board reports are stored in `out/`.