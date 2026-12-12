# EC2 deployment session runbook

Owner: Bundle 4 (Rietal) · For: a joint session with Bundle 2 (Menna) and, for Part D, Bundle 3 (Eyad) · Status: ready to use

Every command below runs **on `biolab-ec2` in Menna's Learner Lab**. Each Learner Lab is a separate AWS account,
so the instance, the EBS volume and the S3 bucket all have to be in **her** account.

| Part | Needs | Time | Result |
|---|---|---|---|
| A. Before the session | nothing | 5 min | blockers cleared |
| B. Code and `.env` on the instance | instance running | 10 min | repository at `/opt/biolab-portal` |
| C. Trial run without EBS | Part B; port 80 fix for C4 | 15 min | image proven on EC2, NET-01 done; then removed |
| D. EBS volume | volume `biolab-data` | 10 min | volume mounted by UUID |
| E. Real deployment and tests | Part D | 30 min | T2, T3, T8 and the integration check on EC2 |
| F. Stop/start demo | Part E | 10 min | R4 "survives stop/start" |

Evidence: save every output into `evidence/<test>/` on the instance (the `tee` commands do this) **and** take a
screenshot of the terminal. Before screenshots, hide the account ID in the console's top-right corner.

---

## A. Before the session (checklist)

- [ ] **Port 80 open to everyone.** `biolab-web-sg` inbound HTTP source = `0.0.0.0/0` (contracts §1). SSH can stay
      on her IP. Without this, C4 and everything a visitor sees fail.
- [ ] **Learner Lab started** and `biolab-ec2` running (3/3 status checks).
- [ ] **For Part D:** agree who creates the EBS volume. It must be in Menna's account, in `us-east-1a`.
- [ ] **Decide about demo data on EC2** (team decision): load `db/seed_dev.sql` so there is equipment to book, or
      not. Without it there's no equipment, so the booking tests (T3) can't run until the technician pages exist.
      This runbook assumes the seed **is** loaded and its passwords are reset straight away (E3).

## B. Code and `.env` on the instance

**B1. Connect.** EC2 console → `biolab-ec2` → Connect → Session Manager → Connect. SSM opens a shell as
`ssm-user`. Switch to `ec2-user` (the user that's in the `docker` group):

```bash
sudo su - ec2-user
docker compose version            # expect v2.40.3 (installed by bootstrap_ec2.sh)
```

**B2. Clone the repository.**

```bash
sudo mkdir -p /opt/biolab-portal && sudo chown ec2-user: /opt/biolab-portal
git clone https://github.com/RietalGharib/CloudProject.git /opt/biolab-portal
cd /opt/biolab-portal
git log --oneline -1               # note the commit for the evidence
```

**B3. Create the real `.env`.** The password is generated on the instance and never leaves it.

```bash
cp .env.example .env
PW=$(openssl rand -hex 16)
sed -i "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$PW|; s|biolab:change-me@|biolab:$PW@|" .env
sed -i "s|^SECRET_KEY=.*|SECRET_KEY=$(openssl rand -hex 32)|" .env
sed -i "s|^S3_BUCKET=.*|S3_BUCKET=biolab-sops-<team-suffix>|" .env     # Eyad's real bucket name
unset PW
grep -E '^(ENABLE_DEV_LOGIN|S3_BUCKET|APP_TIMEZONE)=' .env            # check; don't print the whole file
chmod 600 .env
```

Never `cat .env` in a screenshot: it contains the database password and the session key.

## C. Trial run without EBS

Purpose: prove the image builds and runs on Amazon Linux **before** the real volume exists. `deploy.sh` refuses to
run without the volume (by design), so this uses Compose directly with a temporary data folder on the root disk.
**Nothing from this part counts as final evidence, and it's all deleted in C5.**

```bash
mkdir -p ~/pgdata-trial
export PGDATA_DIR=$HOME/pgdata-trial
docker compose up -d --build               # C1: first build takes a few minutes
docker compose ps                          # C2: both "healthy" after ~30 s; db shows 5432/tcp with NO host port
curl -i http://127.0.0.1/health            # C3: 200 {"database":"ok","status":"ok"}
```

**C4. NET-01 (Menna's test 2.5).** From a laptop **outside** AWS, open `http://<public-ip>/`. The login page should
appear. Get the IP from the console or with
`curl -s http://checkip.amazonaws.com`. Screenshot the browser with the address bar visible.

**C5. Remove the trial.**

```bash
docker compose down
sudo rm -rf ~/pgdata-trial                 # owned by the postgres user, so sudo
unset PGDATA_DIR
```

If anything fails in C1–C3, stop here and run `docker compose logs app` and `docker compose logs db`. Fixing it now
is the whole point of the trial.

## D. EBS volume (Eyad's part; anyone in the session can do it)

**D1. Create and attach** (console, Menna's account): EC2 → Volumes → Create volume: gp3, 10 GiB, **Availability
Zone `us-east-1a`** (same as the instance), tags `Name=biolab-data`, `Project=biolab-portal`. Then Actions → Attach
volume → `biolab-ec2`.

**D2. Format and mount by UUID** (on the instance):

```bash
lsblk                                         # the new 10 GiB disk, usually nvme1n1, with no partitions
DEV=/dev/nvme1n1                              # change if lsblk shows another name
sudo file -s $DEV                             # must say "data" (empty). If it shows a filesystem, STOP: not a new volume
sudo mkfs -t ext4 $DEV
sudo mkdir -p /mnt/biolab-data
UUID=$(sudo blkid -s UUID -o value $DEV)
echo "UUID=$UUID /mnt/biolab-data ext4 defaults,nofail 0 2" | sudo tee -a /etc/fstab
sudo mount -a
findmnt /mnt/biolab-data                      # SOURCE must be /dev/nvme1n1, not the root disk
df -h /mnt/biolab-data                        # ~10G
```

`mkfs` erases the disk: run it only on the new, empty volume. Mounting by UUID with `nofail` matters because
device names can change after stop/start, and a missing volume must not stop the instance from booting.

## E. Real deployment and tests

```bash
cd /opt/biolab-portal
mkdir -p evidence/{T2,T3,T8,integration}
bash scripts/deploy.sh 2>&1 | tee evidence/T2/deploy.txt     # ends with "Deployed: app healthy at http://<ip>/"
```

**E1. T2 (containers, health, no database port).**

```bash
docker compose ps                                  2>&1 | tee evidence/T2/ps.txt
curl -si http://127.0.0.1/health                   2>&1 | tee evidence/T2/health.txt
docker inspect biolab-portal-db-1 --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}' \
                                                   | tee evidence/T2/db-on-ebs.txt       # /mnt/biolab-data/pgdata -> ...
df -h /mnt/biolab-data                             | tee -a evidence/T2/db-on-ebs.txt    # that folder is on the EBS device
docker compose exec app id                         2>&1 | tee evidence/T2/non-root.txt   # uid=10001(biolab)
```

**E2. Integration check.** Every line should be PASS. The S3 lines can only pass once Eyad's bucket exists.

```bash
bash scripts/integration_check.sh | tee evidence/integration/check-$(date +%Y%m%d-%H%M).txt
```

**E3. Demo data and accounts.**

```bash
docker compose exec -T db psql -q -v ON_ERROR_STOP=1 -U biolab -d biolab < db/seed_dev.sql
for u in student.omar student.laila student.youssef tech.amira; do
    docker compose exec app flask --app wsgi set-password "$u@biolab.test"      # prompts twice, hidden
done
docker compose exec app flask --app wsgi list-users
```

The seed password `biolab-dev-only` is public in the repository, so the reset is not optional. Keep the new
passwords in the team's private chat, never in the repository.

**E4. T3 (data survives container recreation).**

1. In the browser: sign in as Omar, acknowledge the SOP if asked, book a free slot (for example 16:00–17:00
   tomorrow). Screenshot *My bookings*.
2. On the instance:
   ```bash
   docker compose ps -q | tee evidence/T3/ids-before.txt
   docker compose up -d --force-recreate        2>&1 | tee evidence/T3/recreate.txt
   docker compose ps -q | tee evidence/T3/ids-after.txt                    # different IDs
   ```
3. Reload *My bookings*: the booking is still there. Screenshot.

**E5. T8a (crash → automatic restart).**

```bash
docker inspect biolab-portal-app-1 --format '{{.RestartCount}}' | tee evidence/T8/restarts-before.txt
docker exec biolab-portal-app-1 python -c "import os,signal; os.kill(1, signal.SIGTERM)"
sleep 15
docker inspect biolab-portal-app-1 --format '{{.RestartCount}}' | tee evidence/T8/restarts-after.txt    # +1
docker compose ps | tee evidence/T8/after-crash.txt                                                    # healthy again
```

Don't use `docker kill` for this: Docker treats it as a manual stop and doesn't restart the container.

**E6. T8b (database outage: break, diagnose, recover).**

```bash
docker compose stop db
curl -si http://127.0.0.1/health        2>&1 | tee evidence/T8/health-db-down.txt     # 503 degraded
docker compose logs --tail 20 app       2>&1 | tee evidence/T8/logs-db-down.txt       # "failed to resolve host 'db'"
docker compose start db && sleep 10
curl -si http://127.0.0.1/health        2>&1 | tee evidence/T8/health-recovered.txt   # 200 ok
```

## F. Stop/start demo (R4)

1. Note the public IP and that the T3 booking exists.
2. Console: Instance state → **Stop**, wait for *stopped*, then **Start**, wait for 3/3 checks. Screenshot both.
3. Reconnect (B1), then:
   ```bash
   cd /opt/biolab-portal
   findmnt /mnt/biolab-data                        | tee evidence/T3/after-start-mount.txt   # remounted from fstab
   docker compose ps                               | tee evidence/T3/after-start-ps.txt      # both back on their own
   curl -s http://checkip.amazonaws.com            | tee evidence/T3/after-start-ip.txt      # a NEW public IP
   ```
4. Open `http://<new-ip>/`, sign in, and show the booking is still there. Screenshot.

No manual `docker compose up` should be needed after the start: Docker starts at boot and the containers come back
because of `restart: unless-stopped`. If they don't, that is a finding: write it down before fixing it.

## G. Getting the evidence off the instance

The instance has no GitHub credentials, and none should be stored on it. At the end:

```bash
cd /opt/biolab-portal && for f in evidence/*/*.txt; do echo "===== $f"; cat "$f"; done
```

Copy that output into the same files in a local clone, add the screenshots next to them, then commit and push from
the laptop. Check that no output contains `.env` values before committing.

## If something goes wrong

| Symptom | Fix |
|---|---|
| `permission denied ... docker.sock` | You're `ssm-user`: run `sudo su - ec2-user` |
| `DEPLOY FAILED: /mnt/biolab-data is not a mount point` | Part D not done, or `sudo mount -a` failed: check `/etc/fstab` |
| Browser can't reach the site, `curl` on the instance works | Port 80 rule still limited to one IP (Part A) or wrong public IP |
| `db` unhealthy, log says `directory exists but is not empty` | `PGDATA_DIR` points at the mount root (has `lost+found`); it must be `/mnt/biolab-data/pgdata` |
| S3 lines FAIL in the integration check | Bucket not created yet, or wrong name in `.env` |

More in the README's Troubleshooting section.
