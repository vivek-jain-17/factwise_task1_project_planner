"""HTTP adapters for the JSON-string service APIs."""

import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from implementations.project_board import ProjectBoardService
from implementations.team import TeamService
from implementations.user import UserService
from storage.validators import ConflictError, NotFoundError, ValidationError
from storage.json_storage import storage


users = UserService()
teams = TeamService()
boards = ProjectBoardService()


def home(request):
    """Simple browser-friendly API directory for the Project Planner."""
    sections = [
        ("User Management", [
            ("POST", "api/users/create/", "Create a user", False),
            ("GET", "api/users/list/", "List all users", True),
            ("POST", "api/users/describe/", "Describe a user", False),
            ("PATCH / PUT", "api/users/update/", "Update a user", False),
            ("POST", "api/users/teams/", "Get a user's teams", False),
        ]),
        ("Team Management", [
            ("POST", "api/teams/create/", "Create a team", False),
            ("GET", "api/teams/list/", "List all teams", True),
            ("POST", "api/teams/describe/", "Describe a team", False),
            ("PATCH / PUT", "api/teams/update/", "Update a team", False),
            ("POST", "api/teams/add-users/", "Add users to a team", False),
            ("POST", "api/teams/remove-users/", "Remove users from a team", False),
            ("POST", "api/teams/users/", "List team members", False),
        ]),
        ("Project Boards", [
            ("POST", "api/boards/create/", "Create a board", False),
            ("POST", "api/boards/close/", "Close a board", False),
            ("POST", "api/boards/list/", "List open boards for a team", False),
            ("POST", "api/boards/export/", "Export a board as TXT", False),
        ]),
        ("Task Management", [
            ("POST", "api/tasks/create/", "Add a task to a board", False),
            ("PATCH / PUT / POST", "api/tasks/status/", "Update task status", False),
        ]),
    ]

    cards = []
    for title, endpoints in sections:
        rows = []
        for method, path, description, is_link in endpoints:
            href = f'<a href="/{path}">/{path}</a>' if is_link else f'<code>/{path}</code>'
            method_class = "get" if method == "GET" else "write"
            rows.append(
                f'<tr><td><span class="method {method_class}">{method}</span></td>'
                f'<td>{href}</td><td>{description}</td></tr>'
            )
        cards.append(
            f'<section class="panel"><h2>{title}</h2>'
            '<div class="table-wrap"><table><thead><tr><th>Method</th>'
            '<th>Endpoint</th><th>Description</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table></div></section>'
        )

    html = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project Planner API</title>
<style>
:root{color-scheme:dark;--bg:#0b1120;--panel:#121c2e;--line:#26354b;--muted:#9aabc2;--text:#edf3fb;--accent:#77a9ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 Inter,Segoe UI,Arial,sans-serif}
.wrap{width:min(1120px,calc(100% - 36px));margin:0 auto;padding:54px 0 64px}
.hero{padding:30px 32px;border:1px solid var(--line);border-radius:18px;background:linear-gradient(130deg,#172844,#111a2b 68%);margin-bottom:26px}
.eyebrow{color:var(--accent);font-size:12px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase}
h1{font-size:clamp(30px,5vw,44px);line-height:1.1;margin:10px 0}.subtitle{color:var(--muted);max-width:680px;margin:0}
.stats{display:flex;flex-wrap:wrap;gap:12px;margin-top:24px}.stat{padding:10px 14px;border:1px solid var(--line);border-radius:10px;background:#0e192a;color:var(--muted)}.stat strong{color:var(--text);font-size:18px;margin-right:5px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.panel{min-width:0;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px}
h2{font-size:18px;margin:0 0 14px}.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th{text-align:left;color:var(--muted);font-weight:600;padding:9px 8px;border-bottom:1px solid var(--line)}td{padding:11px 8px;border-bottom:1px solid #202d40;vertical-align:top}tr:last-child td{border-bottom:0}td:nth-child(2){min-width:185px}td:last-child{color:var(--muted)}code{color:#c6d9ff;overflow-wrap:anywhere}a{color:#9fc2ff;text-decoration:none}a:hover{text-decoration:underline}.method{display:inline-block;border-radius:6px;padding:3px 7px;font-size:10px;font-weight:800;white-space:nowrap;letter-spacing:.3px}.get{background:#123d32;color:#8ce0bb}.write{background:#233b61;color:#a9caff}
.note{margin-top:20px;padding:16px 18px;border:1px solid var(--line);border-radius:12px;color:var(--muted);background:#101a2a}.note strong{color:var(--text)}.footer{margin-top:24px;color:#71839d;font-size:12px;text-align:center}
@media(max-width:760px){.grid{grid-template-columns:1fr}.wrap{padding-top:26px}.hero{padding:24px 20px}}
</style></head><body><main class="wrap">
<header class="hero"><div class="eyebrow">Backend API Directory</div>
<h1>Project Planner</h1><p class="subtitle">A Django-powered API for managing users, teams, project boards and tasks. Use this page as a quick directory of the available endpoints.</p>
<div class="stats"><div class="stat"><strong>18</strong> API endpoints</div><div class="stat"><strong>4</strong> modules</div><div class="stat"><strong>JSON</strong> request / response</div></div></header>
<div class="grid">''' + "".join(cards) + '''</div>
<aside class="note"><strong>How to use:</strong> GET endpoints can be opened directly in your browser. For POST, PUT and PATCH endpoints, send a JSON request body using Postman, Insomnia or another API client. Refer to the project README and base-class method docstrings for request fields and constraints.</aside>
<div class="footer">Project Planner · Django API</div></main></body></html>'''
    return HttpResponse(html, content_type="text/html; charset=utf-8")



def dashboard(request):
    """Render the browser-based Project Planner workspace."""
    return render(request, "dashboard.html")


def ui_data(request):
    """Return IDs and relationships needed by the dashboard dropdowns."""
    if request.method != "GET":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    return JsonResponse({
        "users": storage.read_all("users"),
        "teams": storage.read_all("teams"),
        "boards": storage.read_all("boards"),
        "tasks": storage.read_all("tasks"),
    })


def _response(payload: str, status: int = 200) -> HttpResponse:
    return HttpResponse(payload, status=status, content_type="application/json; charset=utf-8")


def _dispatch(method_name: str, service, request, *, body_required: bool = True):
    """Call a service method and translate domain exceptions into HTTP responses."""
    try:
        body = request.body.decode("utf-8") if request.body else "{}"
        if body_required and request.method in {"POST", "PUT", "PATCH", "DELETE"} and not body.strip():
            raise ValidationError("A JSON request body is required")
        method = getattr(service, method_name)
        result = method(body) if body_required else method()
        return _response(result)
    except NotFoundError as exc:
        return _response(json.dumps({"error": str(exc)}), 404)
    except ConflictError as exc:
        return _response(json.dumps({"error": str(exc)}), 409)
    except ValidationError as exc:
        return _response(json.dumps({"error": str(exc)}), 400)
    except (UnicodeDecodeError, ValueError) as exc:
        return _response(json.dumps({"error": str(exc)}), 400)
    except Exception:
        return _response(json.dumps({"error": "Internal server error"}), 500)


def _endpoint(service, method_name: str, allowed_methods: tuple[str, ...], *, body_required: bool = True):
    @csrf_exempt
    def view(request):
        if request.method not in allowed_methods:
            response = _response(json.dumps({"error": "Method not allowed"}), 405)
            response["Allow"] = ", ".join(allowed_methods)
            return response
        return _dispatch(method_name, service, request, body_required=body_required)
    view.__name__ = f"{service.__class__.__name__}_{method_name}"
    return view


# User APIs
create_user = _endpoint(users, "create_user", ("POST",))
list_users = _endpoint(users, "list_users", ("GET",), body_required=False)
describe_user = _endpoint(users, "describe_user", ("POST",))
update_user = _endpoint(users, "update_user", ("PATCH", "PUT"))
get_user_teams = _endpoint(users, "get_user_teams", ("POST",))

# Team APIs
create_team = _endpoint(teams, "create_team", ("POST",))
list_teams = _endpoint(teams, "list_teams", ("GET",), body_required=False)
describe_team = _endpoint(teams, "describe_team", ("POST",))
update_team = _endpoint(teams, "update_team", ("PATCH", "PUT"))
add_users_to_team = _endpoint(teams, "add_users_to_team", ("POST",))
remove_users_from_team = _endpoint(teams, "remove_users_from_team", ("POST",))
list_team_users = _endpoint(teams, "list_team_users", ("POST",))

# Project board and task APIs
create_board = _endpoint(boards, "create_board", ("POST",))
close_board = _endpoint(boards, "close_board", ("POST",))
add_task = _endpoint(boards, "add_task", ("POST",))
update_task_status = _endpoint(boards, "update_task_status", ("PATCH", "PUT", "POST"))
list_boards = _endpoint(boards, "list_boards", ("POST",))
export_board = _endpoint(boards, "export_board", ("POST",))
