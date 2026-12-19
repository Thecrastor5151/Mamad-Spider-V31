"""Local polling entrypoint; FastAPI, Uvicorn and PostgreSQL are not required."""
from runner import polling
if __name__ == '__main__':
    polling()
