# DataPilot AI

An Agentic Business Intelligence Platform powered by Generative AI.

## Project Overview

DataPilot AI aims to enable natural language-driven data analysis,
automated exploratory data analysis, intelligent SQL generation,
interactive visualizations and AI-generated business reports.

## Planned Technology Stack

- Python 3.12
- FastAPI
- LangChain
- LangGraph
- Google Gemini
- Pandas and NumPy
- DuckDB
- PostgreSQL
- SQLAlchemy
- SQLGlot
- React
- Tailwind CSS
- Plotly
- Docker
- Pytest

## Development Status

Currently under active development.

### Completed

- Project architecture
- Python virtual environment
- Backend dependency installation
- Environment configuration
- FastAPI initialization
- Health-check endpoint
- OpenAPI documentation

## Run the Backend

Install dependencies:

    python -m pip install -r backend/requirements.lock.txt

Create a local .env file using .env.example as a template.

Start the development server:

    python -m uvicorn backend.app.main:app --reload

## API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc