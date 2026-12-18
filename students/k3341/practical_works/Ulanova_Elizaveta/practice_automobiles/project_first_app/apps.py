from django.apps import AppConfig


class ProjectFirstAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "project_first_app"
    # Сохраняет имена таблиц и историю уже применённых миграций.
    label = "registry"
