Smart Placement Management System with Company Verification

Quick start (MySQL required):

1. Create and populate the database:

   - Edit DB credentials in `server/app.py` (DB_CONFIG).
   - Run the SQL to create schema and sample data:

```sql
-- from project root
mysql -u root -p < server/sql/sample_data.sql
```

2. Install Python deps and run:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python "server/app.py"
```

3. Open http://127.0.0.1:5000

Notes:
- Admin credentials (from sample SQL): `admin` / `adminpass`.
- Company verification: trust score computed when company registers. Admin must approve before jobs are visible.
- This is a beginner-friendly skeleton; extend validations and security (password hashing) for production.
