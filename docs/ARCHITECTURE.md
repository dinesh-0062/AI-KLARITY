# Architecture

## Current state

The browser app is a React/Vite single-page application under `frontend/frontend`. It uses React Router and Firebase client authentication. The FastAPI app under `backend/app` exposes versioned auth synchronization and resume endpoints. Resume text is extracted in memory; the analysis service can use deterministic mock feedback or a configured Gemini-compatible adapter. Existing persistence models use SQLAlchemy.

## Intended destination

The target architecture from the product brief is a React client, FastAPI async API, provider interfaces for LLM/speech/market/code execution, and MongoDB collections keyed by user ownership. A migration should replace the current synchronous SQLAlchemy/Firebase integration as a coherent change, including indexes, auth, tests, and data migration. Do not assume the destination has been reached merely because MongoDB is available in Docker.

## Data boundaries

Resume contents and candidate answers are untrusted user data. Treat them as quoted input to model prompts, validate model responses against Pydantic schemas, and never use model output as authorization or an executable command. The current analyzer limits prompt input to 12,000 characters. Uploads are parsed in memory and are not saved as files by the current resume route.
