# Fayd Academy — Educational ERP, Bilingual Portals & OWL Theme (Odoo 20)

![Odoo](https://img.shields.io/badge/Odoo-20.0%20Community-714B67?style=flat-square&logo=odoo&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![OWL](https://img.shields.io/badge/Frontend-OWL%20%2F%20QWeb%20Portal-00A09D?style=flat-square)
![Docker](https://img.shields.io/badge/Deploy-Docker%20Compose-2496ED?style=flat-square&logo=docker&logoColor=white)

A full-stack **Educational Academy ERP & Portal Suite** built for **Odoo 20 Community**, featuring custom academic curriculum management, online booking workflows, dedicated Student/Parent and Teacher portals, gamification tracking, and an Enterprise-style full-screen **OWL App Dashboard Drawer Theme**.

---

## Live Odoo 20 Portal Screenshot

![Fayd Academy Live Student & Parent Portal](docs/screenshots/student_portal_live.png)

---

## Included Modules

| Module | Description |
| :--- | :--- |
| `fayd_academy` | Core Academy ERP: students, teachers, parents, curriculum tracks, class sessions, bookings, gamification points, QWeb reports, HTTP Portal controllers (`student_portal.py`, `teacher_portal.py`), and role-based security rules. |
| `fayd_enterprise_theme` | Custom Odoo 20 Community backend theme providing an Enterprise-style full-screen App Dashboard Drawer built with OWL & SCSS. |

---

## Architecture Highlights

- **Bilingual Arabic (RTL) / English Portals:** Dedicated controller routes and responsive QWeb templates for Students, Parents, and Teachers with secure CSRF-protected forms.
- **Role-Based Security:** Granular Odoo user groups, ACLs (`ir.access.csv`), and record rules separating Admin, Teacher, and Student data visibility.
- **Automated Account Provisioning:** Generates portal credentials, sequences, and seed data cleanly on module install.
- **Dockerized Deployment:** Production-ready `docker-compose.yml` running Odoo 20 + PostgreSQL 16.

---

## Quick Start with Docker

```bash
export POSTGRES_PASSWORD="strong_password_here"
docker compose up -d
```

Then open `http://localhost:8069`, install **Fayd Academy** and **Fayd Enterprise Theme** from Apps.

---

## Author

**Hashem Ahmed** — Odoo Developer  
[LinkedIn](https://www.linkedin.com/in/hashem-almahdi/) • [GitHub](https://github.com/hashdeveloper1) • hashemodoodeveloper@gmail.com
