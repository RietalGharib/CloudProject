# Container storage vs Docker volumes vs EBS (brief R4, finding F0-1)

Owner: Rietal Kamal (Bundle 4). Explained with the BioLab Portal stack as the example.

There are four places data can live, each wrapped around the one before it:

| Layer | What it is | Where it lives | Survives container recreation? | Survives instance stop/start? | Survives instance termination? | In our stack |
|---|---|---|---|---|---|---|
| **Container writable layer** | The thin read-write layer Docker puts on top of the read-only image layers for each container | Inside Docker's storage on the host disk | **No**: `docker compose up --force-recreate` or `down`/`up` creates a new container with a fresh, empty layer | Yes if the container is only stopped, no if it is removed | No | Nothing. The `app` container is even `read_only: true`, so it can't write there at all (only `/tmp`, a RAM tmpfs) |
| **Docker named volume** | Storage managed by Docker, referred to by name (`pgdata-local`) | `/var/lib/docker/volumes/<name>/_data` on the **host's root disk** | Yes: the volume is separate from the container | Yes | No: it is on the root disk, which is deleted with the instance by default | Local development only (`compose.local.yaml`), because a laptop has no EBS |
| **Bind mount** | A host directory mapped into the container at a path | Any host path we choose | Yes | Yes | Depends on the disk underneath | On EC2: `/mnt/biolab-data/pgdata` → `/var/lib/postgresql/data` in `db` |
| **EBS volume** | A network block device (a virtual disk) attached to one EC2 instance in the same AZ | AWS, replicated within the AZ | Yes | **Yes** | **Yes**: a separately attached volume is not deleted on termination by default | `biolab-data`, gp3 10 GiB, formatted ext4, mounted at `/mnt/biolab-data` |

## How they combine in BioLab Portal

```
PostgreSQL in the db container writes  /var/lib/postgresql/data
        |  bind mount (compose.yaml)
        v
host directory                         /mnt/biolab-data/pgdata
        |  mount by UUID in /etc/fstab
        v
EBS data volume biolab-data            (separate from the 8 GiB root volume)
```

So the database files are **not** in the container and **not** on the root disk. Recreating containers, rebuilding the image or even replacing the instance leaves them alone, and an **EBS snapshot** of `biolab-data` backs up exactly the database and nothing else.

## Why not just use a Docker named volume on EC2?

A named volume would survive container recreation (T3) too. But it sits on the **root** EBS volume, which (1) is deleted when the instance is terminated (`DeleteOnTermination=true` by default), (2) can't be snapshotted separately from the operating system, and (3) can't be detached and attached to a replacement instance on its own. A separate data volume gives us all three, which is what R4 and the T5 snapshot/restore test need.

## Why a subdirectory (`pgdata`) and not the mount root?

A freshly formatted ext4 volume contains `lost+found`. PostgreSQL's `initdb` refuses to initialise a non-empty directory, so the container would fail on first start (finding F0-3).

## Why `create_host_path: false` on the bind mount?

After an EC2 stop/start, Docker restarts the containers by itself (`restart: unless-stopped`). If the EBS volume failed to mount (`nofail` lets the boot continue), the usual `src:dst` syntax would make Docker create an empty `/mnt/biolab-data/pgdata` **on the root disk**, and PostgreSQL would start a brand-new empty database. That looks exactly like data loss. With `create_host_path: false` the `db` container refuses to start instead ("bind source path does not exist"), and the problem is obvious.

## What S3 adds

SOP PDFs don't belong on EBS at all: they are written once, read through the browser, versioned, and shared via presigned URLs. S3 gives object versioning and HTTP access without our server in the download path (decision D2).

## Commands that show the difference (for the demo)

```bash
docker compose up -d --force-recreate      # new containers; the booking is still there (T3)
docker volume ls                           # named volumes (none used for db on EC2)
docker compose exec db df -h /var/lib/postgresql/data   # shows the EBS device, not the root disk
findmnt /mnt/biolab-data                   # which device is mounted there
lsblk                                      # root volume vs data volume
```
