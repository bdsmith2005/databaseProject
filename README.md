# Database Project - Phase 2

### 1. Clone the repository

First, create a new folder on your Desktop (whatever you like it to be named)

Open that folder in VSCode, then open a terminal and run:

```bash
git clone https://github.com/bdsmith2005/databaseProject.git
```

Navigate to the project folder:

```bash
cd databaseProject
```

### 2. Install Dependencies

In the VSCode Terminal run:

```bash
pip install -r requirements.txt
```

This installs the python packages required to run the application.

### 3. Configure the Database Connection

Open `app.py` and locate the `db_config`.

Update the information that was put into the "Project Document" on Google Docs. It is under the tables with all of the credentials used for logging in.

For example:

```python
db_config = {
    "host": "dbdev.cs.kent.edu",
    "port": "3306",
    "user": "...",
    "password": "...",
    "database": "..."
}
```

Replace the "..." with the info that is on the doc.

### 4. Run the application

In the VSCode terminal run:

```bash
python app.py
```

You should get a link in the terminal after running the app, navigate to it in a new tab. It should open up with a login page.