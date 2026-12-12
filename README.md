# DailyDesk – Personal Life Organizer

DailyDesk is a responsive personal organizer built with Python, Flask, Flask-SQLAlchemy, Flask-Login, SQLite/PostgreSQL, HTML, CSS, JavaScript and Chart.js.

## Features
- Register, log in and log out (passwords are securely hashed).
- Dashboard with task, grocery, note and monthly expense summaries.
- Add, complete and delete daily tasks with due dates and priorities.
- Create reminders with date/time and optional details.
- Track expenses by category and visualize monthly spending.
- Maintain a grocery list and mark items as bought.
- Save personal notes.
- Calendar view of task deadlines and reminders.
- Each signed-in user sees only their own records.

## Run locally (Windows)
1. Install Python 3.10 or newer from https://www.python.org/downloads/.
2. Extract the ZIP and open the `DailyDesk` folder in VS Code.
3. Open Terminal in that folder and run:

   ```bash
   py -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```

4. Open http://127.0.0.1:5000 in your browser.
5. Register your own account. The SQLite database is created automatically.

If `py` does not work, use `python` instead. On macOS/Linux activate with `source venv/bin/activate`.

## Deploy free/low-cost on Render
The included `render.yaml` creates a web service and a PostgreSQL database when deployed as a Blueprint.

1. Create a GitHub account and a Render account.
2. Create a new GitHub repository named `DailyDesk`.
3. Upload the contents of this folder to the repository (the `app.py` file should be at the repository root).
4. In Render, choose **New + → Blueprint** and connect the GitHub repository.
5. Review the `render.yaml` resources and deploy. Render will install dependencies and start Gunicorn.
6. When deployment finishes, open the `https://...onrender.com` URL and register an account.

The app uses SQLite automatically on your computer and PostgreSQL when Render supplies `DATABASE_URL`. This avoids losing your live data when a free web service restarts. Check Render's current pricing and free-instance/database limits before deployment; free PostgreSQL databases may have time/retention limits.

## Important before sharing
- Set a strong, private `SECRET_KEY` in production (Render generates one through `render.yaml`).
- Do not commit `.env`, passwords, or database files to GitHub.
- Use HTTPS (Render provides it).
- This is a learning/demo project. Add CSRF protection, email verification, password reset, backups and stronger validation before using it for sensitive personal records.

## Project structure
```
DailyDesk/
├── app.py
├── requirements.txt
├── Procfile
├── render.yaml
├── README.md
├── static/
│   ├── css/style.css
│   └── js/app.js
└── templates/
    ├── base.html
    ├── login.html
    ├── register.html
    ├── dashboard.html
    ├── tasks.html
    ├── reminders.html
    ├── expenses.html
    ├── groceries.html
    ├── notes.html
    ├── calendar.html
    └── 404.html
```
