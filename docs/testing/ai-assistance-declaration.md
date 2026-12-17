# AI-Assistance Declaration (Task 6.3)

Project: **BioLab Portal** (CSE363 Cloud Computing, Alamein International University)  
Owner: Bundle 6 — Testing & Documentation (Ammar Mahmoud, 23102389)

## Declaration

Generative AI tools (including Claude by Anthropic and Replit Agent) were used as development and documentation assistants during this project. In accordance with course academic integrity guidelines:

1. **Human ownership and verification:** Every code change, SQL constraint, infrastructure configuration, Dockerfile, CI workflow, test case, and report section produced with AI assistance was reviewed, tested, and verified by the responsible team member before being committed or merged via pull request.
2. **No fabricated evidence:** All measurements (booking concurrency race in D4, Docker image sizes in D3), automated test runs (`pytest`), local verification runs, and AWS cloud evidence (`evidence/T1`–`T8`) were executed on real local or AWS Academy Learner Lab environments by the team. Pending tests are explicitly marked as pending rather than assumed.
3. **Attribution:** Commits created with AI assistance carry `Assisted-by:` trailers where applicable, and individual task ownership is tracked weekly in `CONTRIBUTIONS.md`.

## Summary of AI-assisted areas

| Area | How AI was used | How the team verified it |
|---|---|---|
| Application & schema (Bundle 1) | Drafting Flask blueprints, templates, PostgreSQL constraints, and initial pytest suite | Ran `pytest` against PostgreSQL 16 and concurrency benchmark (`experiments/booking_race.py`) |
| Networking & EC2 docs (Bundle 2) | Structuring deployment documentation and verification checklists | Executed VPC, SG, EC2, SSM, and network tests directly in AWS Academy Learner Lab |
| Identity & storage (Bundle 3) | Drafting IAM/EBS/S3 documentation and S3 integration boilerplate | Verified live against AWS IAM `LabInstanceProfile`, EBS volumes, and S3 bucket versioning |
| Docker & deployment (Bundle 4) | Reviewing multi-stage Dockerfile, Compose hardening, and `deploy.sh` pre-flight checks | Built and ran locally and on EC2; measured image sizes (`experiments/docker/measure_images.sh`) |
| Automation & cost (Bundle 5) | Assisting with AWS CLI script structure and cost-analysis templates | Executed CLI scripts against live AWS resources and verified pricing with AWS Pricing Calculator |
| Testing, CI/CD & docs (Bundle 6) | Setting up GitHub Actions CI, SonarCloud config, additional pytest & bonus contract cases (`tests/test_bonus_contracts.py`, `tests/test_aws_ops.py`), `scripts/aws_ops.sh`, T1–T8 test sheet, demo script, Report Sections 3/5/6, and final Word report assembly | Executed all automated tests locally and in GitHub Actions CI (10/10 green); verified Word report build (`scripts/md_to_docx.py`) and reviewed all docs against `docs/integration/contracts.md` |
