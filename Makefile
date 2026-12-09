.PHONY: up down build restart logs ps migrate seed test shell check

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose up -d --build

restart:
	docker compose restart

logs:
	docker compose logs -f

ps:
	docker compose ps

migrate:
	docker compose exec web python manage.py migrate

seed:
	docker compose exec web python manage.py seed_demo

test:
	docker compose exec web python -m pytest -v

shell:
	docker compose exec web python manage.py shell

check:
	docker compose exec web python manage.py check