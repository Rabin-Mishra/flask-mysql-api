# Local DevOps Pipeline: Terraform + Jenkins + Flask + RDS, entirely on Floci

A complete, hands-on DevOps project that mirrors a real AWS Terraform/Jenkins CI/CD
setup — but runs entirely on [Floci](https://github.com/floci-io/floci), a local
AWS-compatible emulator, so it costs nothing and never touches a real cloud account.

Built while working through Rahul Wagh's
[DevOps Project 1 tutorial](https://youtu.be/otQqd7GRVK0), adapted from scratch to
run against Floci instead of real AWS.

## What's actually running

| Layer | Real or emulated | Notes |
|---|---|---|
| VPC, subnets, IGW, route tables | Emulated (Floci) | Fully functional Terraform, no real network |
| Security groups | Emulated (Floci) | |
| Jenkins EC2 instance | Emulated (Floci) | Created via Terraform, but not a real bootable VM — see below |
| Application Load Balancer + target group | Emulated (Floci) | HTTP listener only (see "What's out of scope") |
| Route53 hosted zone | Emulated (Floci) | Own zone (`floci-infra.local`), not a real domain |
| RDS (MySQL) | **Emulated via a real Docker container** | Floci actually spins up `mysql:8.0` — genuinely queryable |
| Terraform state backend | Emulated (Floci S3) | |
| **Jenkins itself** | **Real** | Runs as a standalone Docker container (`jenkins/jenkins:lts`), not the emulated EC2 |
| **Flask REST API** | **Real** | Runs on the host, connects to the RDS-emulated MySQL container over Docker networking |

## Repositories

- **[floci-terraform-infra](https://github.com/Rabin-Mishra/floci-terraform-infra)** —
  all infrastructure as code: networking, security groups, Jenkins EC2 placeholder,
  ALB, target group, Route53, RDS. Includes a working `Jenkinsfile`.
- **[flask-mysql-api](https://github.com/Rabin-Mishra/flask-mysql-api)** — the Flask
  REST API (GET/POST/PATCH/DELETE) plus a small working CRUD UI, connecting to
  whichever RDS instance Terraform provisioned.

## Architecture

**Phase 1 — Infrastructure**
```
GitHub (floci-terraform-infra)
  -> Jenkins (Docker container, localhost:8080)
  -> Terraform init/plan/apply
  -> Floci (localhost:4566, AWS API emulator)
  -> provisions VPC, subnets, security groups, EC2, ALB, target group, Route53
```

**Phase 2 — Application**
```
GitHub (flask-mysql-api)
  -> manually deployed to host
  -> Flask app (127.0.0.1:5000)
  -> connects to RDS-emulated MySQL container (Floci-managed Docker container)
  -> full CRUD via /data, /insert_record, /data/<id>
```

## What's automated vs. manual

**Automated (Jenkins pipeline):**
- Checking out `floci-terraform-infra` from GitHub
- Loading `terraform.tfvars` from a Jenkins secret-file credential
- `terraform init` against Floci's S3-emulated backend
- `terraform plan` / `terraform apply`
- Printing the resulting RDS endpoint

**Manual (not yet wired into CI):**
- Deploying `flask-mysql-api` — no Jenkins stage clones or runs the Flask repo
- Generating the Flask app's `.env` from Terraform outputs — done by hand via a
  shell one-liner (`terraform output -raw db_host`, etc.)
- Running/testing the Flask app itself

This split is intentional and disclosed here rather than glossed over: the
infrastructure provisioning is genuinely automated end-to-end; the application
deployment is a manual step that would be the natural next stage to add to the
pipeline.

## What's deliberately out of scope

- **HTTPS / ACM certificates** — dropped to avoid a circular Terraform dependency
  (ALB → ACM → Route53 → ALB) that isn't worth solving for a local-only setup with
  no real domain or TLS need.
- **Real EC2 for Jenkins** — Floci's EC2 emulation doesn't boot a real VM or run
  `user_data` scripts, so a real Jenkins container is used instead. The
  Terraform-created EC2 instance exists purely to exercise the IaC pattern.
- **NAT Gateway** — the private subnet (reserved for RDS) has no outbound internet
  route, matching the original tutorial's architecture; RDS doesn't need it.

## Key things learned building this

- Floci requires `group_add: ["984"]` (host's `docker` gid) on its service for
  RDS/Lambda emulation to work — without it, Docker-socket calls fail with
  `Permission denied`.
- The `elasticloadbalancing` and `elasticloadbalancingv2` provider endpoint keys
  are both required for ALB/target group resources — missing either one silently
  leaks calls to real AWS instead of Floci.
- Terraform's S3 backend never creates its own bucket — it must exist before the
  first `terraform init`.
- Docker context matters: if `docker context ls` shows `desktop-linux` active
  instead of `default`, containers become invisible to the CLI even though they're
  running fine.

## Running it yourself

```bash
# 1. Start Floci
cd floci-ui && docker compose up -d

# 2. Provision infrastructure
cd ../floci-terraform-infra
terraform init
terraform apply -auto-approve

# 3. Generate the Flask app's .env
DB_HOST=$(terraform output -raw db_host)
DB_PORT=$(terraform output -raw db_port)
cat > ../flask-mysql-api/.env << EOF
DB_HOST=$DB_HOST
DB_PORT=$DB_PORT
DB_USER=admin
DB_PASSWORD=password123
DB_NAME=devprojdb
EOF

# 4. Run the app
cd ../flask-mysql-api
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Visit `http://127.0.0.1:5000` for the CRUD UI, or hit the API directly:
```bash
curl http://localhost:5000/health
curl http://localhost:5000/data
```