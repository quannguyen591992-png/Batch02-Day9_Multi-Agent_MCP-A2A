"""Start the Stage 5 workflow web interface on port 8080."""

import uvicorn

from web_ui.app import app


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8080, log_level="info")
