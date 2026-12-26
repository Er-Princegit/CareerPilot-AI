# Installation Guide — CareerPilot AI

## Prerequisites
- Python **3.9+** (3.11 / 3.12 recommended)
- `pip` and `venv`
- Optional: MySQL **8.0+** or **9.x** for full MySQL deployment

## 1. Clone & Install Dependencies
```bash
git clone https://github.com/Er-Princegit/CareerPilot-AI.git
cd CareerPilot-AI

python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Configure Environment
```bash
cp .env.example .env
```
Update `SECRET_KEY` with a strong random value (e.g., `python3 -c "import secrets; print(secrets.token_hex(32))"`).

### Option A — Instant SQLite Mode (Default)
No external server needed. Just run `python3 run.py`; `instance/careerpilot.db` is created automatically with identical tables, foreign keys, constraints, and indexes.

### Option B — MySQL Mode
```bash
mysql -u root -p < migrations/schema_mysql.sql
```
Then set `DB_ENGINE=mysql`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` inside `.env`.

## 3. Optional Live AI Configuration
Set `AI_PROVIDER` (`openai`, `gemini`, or `custom`) and `AI_API_KEY` in `.env`. Leave blank to run in transparent **Rule-Based Fallback Mode**.

## 4. Run the Application
```bash
python3 run.py
```
Visit **`http://127.0.0.1:5050`**.
