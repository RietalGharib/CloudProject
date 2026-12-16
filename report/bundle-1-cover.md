# BioLab Portal · Bundle 1: Architect & Integration

CSE363 Cloud Computing · Final deliverable for tasks 1.1–1.9 · Alamein International University, Faculty of Computer Science & Engineering

Bundle 1 lead: **Wessam Elhaddad** (ID 23101877) · Date: 15 December 2026 (first issued 5 December)

| Part | Content | Tasks |
|---|---|---|
| 1 | Status, how to run, and oral-defense points | all |
| 2 | Report section 1: Introduction | 1.8 |
| 3 | Report section 2: Architecture | 1.2, 1.8 |
| 4 | Report section 4: Research and trade-offs (decision records D1, D3 and D4, compiled) | 1.9 |
| 5 | Database schema (its diagram is Appendix A of the report) | 1.1 |
| 6 | Integration contracts | 1.3 |
| 7 | Integration reviews | 1.3 |
| 8 | User interface | 1.6, 1.7 |

**Verification:** 38 automated tests pass against PostgreSQL 16, covering booking rules, the SOP gate, 12 simultaneous booking requests, and the pages and API. The concurrency experiment behind decision record D4 is in `experiments/`. `scripts/integration_check.sh` verifies the deployment on EC2. Review 1 was pre-run on 12 December; its evidence is in `evidence/review1/`.

**Source code:** `app/` (Flask application), `db/` (schema and development data), `tests/`, `scripts/`, `experiments/`. All are in the project folder that accompanies this document.

**AI-assistance declaration:** Generative AI (Claude, by Anthropic) assisted with the Bundle 1 tasks. The Bundle 1 lead reviewed and verified all AI-assisted work.
