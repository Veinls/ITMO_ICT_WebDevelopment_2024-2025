.PHONY: up down logs lint format test check hooks docs publish
PYTHON ?= python
PRACTICES := ../../../practical_works/Ulanova_Elizaveta/simple_drf_project

lint:
	$(PYTHON) -m ruff check . $(PRACTICES)
	$(PYTHON) -m ruff format --check . $(PRACTICES)
	$(PYTHON) -m bandit -c pyproject.toml -r club config $(PRACTICES)/practice_3_1 $(PRACTICES)/practice_3_2

format:
	$(PYTHON) -m ruff check --fix . $(PRACTICES)
	$(PYTHON) -m ruff format . $(PRACTICES)

test:
	$(PYTHON) manage.py test club
	$(PYTHON) $(PRACTICES)/practice_3_1/manage.py test registry
	$(PYTHON) $(PRACTICES)/practice_3_2/manage.py test warriors

check: lint test
	$(PYTHON) manage.py check
	$(PYTHON) manage.py makemigrations --check --dry-run
	$(PYTHON) $(PRACTICES)/practice_3_1/manage.py makemigrations --check --dry-run
	$(PYTHON) $(PRACTICES)/practice_3_2/manage.py makemigrations --check --dry-run
	$(PYTHON) -m mkdocs build --strict -f ../mkdocs.yml

hooks:
	$(PYTHON) -m pre_commit install --config "$(CURDIR)/.pre-commit-config.yaml"

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f web

docs:
	DOCS_SITE_URL=http://127.0.0.1:8004/ $(PYTHON) -m mkdocs serve -f ../mkdocs.yml -a 127.0.0.1:8004

publish:
	$(PYTHON) -m mkdocs gh-deploy -f ../mkdocs.yml --strict
