"""Entry point for the Lab 06 Flask web app.

Run from the repository root:
    python run_web.py
Then open http://127.0.0.1:5000.
"""

import os

from src.web import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )
