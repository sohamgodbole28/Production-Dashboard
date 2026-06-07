import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def check_postgres():
    try:
        # First connect to default 'postgres' database to check connection
        conn = psycopg2.connect(
            dbname='postgres',
            user='postgres',
            password='postgres',
            host='localhost',
            port='5432'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        print("Successfully connected to default 'postgres' database.")
        
        # Check if 'manufacturing_db' exists
        cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = 'manufacturing_db'")
        exists = cursor.fetchone()
        if not exists:
            print("Database 'manufacturing_db' does not exist. Creating it...")
            cursor.execute("CREATE DATABASE manufacturing_db")
            print("Database 'manufacturing_db' created successfully.")
        else:
            print("Database 'manufacturing_db' already exists.")
            
        cursor.close()
        conn.close()
    except Exception as e:
        print("Failed to connect or create database:", e)

if __name__ == '__main__':
    check_postgres()
