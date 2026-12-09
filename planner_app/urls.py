from django.urls import path

from . import views

urlpatterns = [
    # Browser-based workspace data feed
    path("", views.dashboard, name="home"),
    path("api/ui/data/", views.ui_data, name="ui_data"),
    # Users
    path("api/users/create/", views.create_user, name="create_user"),
    path("api/users/list/", views.list_users, name="list_users"),
    path("api/users/describe/", views.describe_user, name="describe_user"),
    path("api/users/update/", views.update_user, name="update_user"),
    path("api/users/teams/", views.get_user_teams, name="get_user_teams"),
    # Teams
    path("api/teams/create/", views.create_team, name="create_team"),
    path("api/teams/list/", views.list_teams, name="list_teams"),
    path("api/teams/describe/", views.describe_team, name="describe_team"),
    path("api/teams/update/", views.update_team, name="update_team"),
    path("api/teams/add-users/", views.add_users_to_team, name="add_users_to_team"),
    path("api/teams/remove-users/", views.remove_users_from_team, name="remove_users_from_team"),
    path("api/teams/users/", views.list_team_users, name="list_team_users"),
    # Boards and tasks
    path("api/boards/create/", views.create_board, name="create_board"),
    path("api/boards/close/", views.close_board, name="close_board"),
    path("api/boards/list/", views.list_boards, name="list_boards"),
    path("api/boards/export/", views.export_board, name="export_board"),
    path("api/tasks/create/", views.add_task, name="add_task"),
    path("api/tasks/status/", views.update_task_status, name="update_task_status"),
]
