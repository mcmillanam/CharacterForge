import logging
import os

from waitress import serve

from app.main import app


def main():
    """Start the CharacterForge application."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    host = os.getenv("APP_HOST", "127.0.0.1")
    port = int(os.getenv("APP_PORT", "8080"))

    app.logger.info("Starting CharacterForge on %s:%s", host, port)

    serve(
        app,
        host=host,
        port=port,
        threads=4,
    )


if __name__ == "__main__":
    main()
