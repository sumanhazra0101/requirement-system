-- Runs once, when the Postgres volume is first created.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE DATABASE reqagent_test;
\connect reqagent_test
CREATE EXTENSION IF NOT EXISTS vector;
