# RP HUYE College admission recommendation system
1. `pip install -r requirements.txt`
2. Start MySQL, then `mysql -u root -p < database.sql`
3. Set `DB_PASSWORD` (and `DB_USER` if not root). PowerShell: `$env:DB_PASSWORD="..."`; Linux/macOS: `export DB_PASSWORD=...`
4. `python app.py` and open http://127.0.0.1:5000

Demo logins: officer / Officer@123 and admin / Admin@123.
If model.joblib fails to load, run all cells of training_notebook.ipynb again.
