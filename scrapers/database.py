from sqlalchemy import create_engine, MetaData, Table, Column, String, BigInteger, DateTime, text
import os


DB_NAME = os.getenv('POSTGRES_DB')
DB_HOST = os.getenv('POSTGRES_HOST', "postgres")
DB_PASS = os.getenv('POSTGRES_PASSWORD')
DB_USER = os.getenv("POSTGRES_USER")

engine = create_engine(F'postgresql_psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:5432/{DB_NAME}')

