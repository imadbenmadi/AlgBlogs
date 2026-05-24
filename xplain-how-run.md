# Quickstart (local + AWS)

Start here for the full DevOps run/deploy guide:

- `explaanation.md`

## Local (recommended)

```bash
docker compose -f docker-compose.local.yml up --build
```

- Users UI: http://localhost:3000
- API docs: http://localhost:8000/docs

## AWS (CI/CD)

- Configure GitHub Secrets + AWS OIDC role (see `explaanation.md`)
- Push to `main` to trigger `.github/workflows/deploy_aws.yml`
