# Phase 9 — Reports & Analytics

## Architecture

```
/reports  and  /projects/[id]/analytics
        ↓
GET /api/v1/reports/overview   (combined dashboard payload)
GET /api/v1/reports/*          (individual series)
GET /api/v1/reports/export.csv
        ↓
AnalyticsService (owner-scoped PostgreSQL aggregations)
```

Quality trends use **completed** and **partial** reviews only.

## Export

CSV datasets:

- `project_summary`
- `review_summary`
- `finding_summary`

PDF export is deferred (`ReportService.generate_pdf`).

## Ownership

All queries join through `projects.owner_id = current_user.id`.

## Deferred

Streaming dashboards, Redis caching, PDF export, warehouse/OLAP.
