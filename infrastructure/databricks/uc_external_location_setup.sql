-- Unity Catalog: S3 External Location setup for AlgBlogs
--
-- Purpose:
-- - Allow serverless compute to READ/WRITE to the lakehouse S3 bucket used in table LOCATION clauses
-- - Required for paths like: s3://algblogs-lakehouse-prod/staged/posts_clean/
--
-- IMPORTANT:
-- - Requires UC metastore admin / account admin privileges.
-- - Replace placeholders (<...>) before running.
-- - Prefer scoping the role permissions to this bucket prefix only.

-- 1) Create a storage credential backed by an AWS IAM role
--    The IAM role must trust Databricks and allow S3 access to the bucket.
CREATE STORAGE CREDENTIAL IF NOT EXISTS algblogs_storage_credential
WITH IAM_ROLE '<AWS_IAM_ROLE_ARN>';

-- 2) Create an external location pointing to the bucket root
CREATE EXTERNAL LOCATION IF NOT EXISTS algblogs_lakehouse_prod
URL 's3://algblogs-lakehouse-prod/'
WITH (STORAGE CREDENTIAL algblogs_storage_credential);

-- 3) Grant permissions to the principal that will run serverless workloads
--    Use one of:
--      - `account users` (broad)
--      - a specific user: `user@domain.com`
--      - a group: `my-team`
--      - a service principal: `spn:<application-id>`
GRANT READ FILES, WRITE FILES ON EXTERNAL LOCATION algblogs_lakehouse_prod TO `<PRINCIPAL>`;
GRANT CREATE EXTERNAL TABLE ON EXTERNAL LOCATION algblogs_lakehouse_prod TO `<PRINCIPAL>`;

-- 4) (Recommended) Ensure the principal can use the catalog/schemas
GRANT USE CATALOG ON CATALOG algblogs_catalog TO `<PRINCIPAL>`;
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA algblogs_catalog.raw TO `<PRINCIPAL>`;
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA algblogs_catalog.staged TO `<PRINCIPAL>`;
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA algblogs_catalog.enriched TO `<PRINCIPAL>`;
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA algblogs_catalog.curated TO `<PRINCIPAL>`;
GRANT USE SCHEMA, CREATE TABLE ON SCHEMA algblogs_catalog.metadata TO `<PRINCIPAL>`;
