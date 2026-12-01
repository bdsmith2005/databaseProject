# Database Project - Phase 2

### 1. Clone the repository

Open a terminal in VSCode and run:

```bash
git clone https://github.com/bdsmith2005/databaseProject.git
```

Navigate to the project folder:

```bash
cd databaseProject
```

### 2. Open the Project in VSCode

Open the cloned `databaseProject` folder in VSCode.

### 3. Install Dependencies

In the VSCode Terminal run:

```bash
pip install -r requirements.txt
```

This installs the python packages required to run the application.

### 4. Configure the Database Connection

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

### 5. Run the application

In the VSCode terminal run:

```bash
python app.py
```

You should get a link after running the app, then navigate to it in a new tab. It should open up with a login page.