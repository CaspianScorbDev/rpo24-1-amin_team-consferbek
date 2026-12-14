from __future__ import annotations

from app.api.server import create_app
from app.config.settings import settings

app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.application.host,
        port=settings.application.port,
        reload=False,
    )


if __name__ == "__main__":
    main()
