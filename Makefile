.PHONY: up down generate load ask analyze

up:
	docker compose up -d

down:
	docker compose down

generate:
	python src/generate_tangle.py

load:
	python src/load_graph.py

ask:
	python src/ask.py

analyze:
	python src/analyze.py
