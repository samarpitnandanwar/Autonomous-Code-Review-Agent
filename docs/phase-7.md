# Phase 7 — Professional Code Review Interface

## Architecture

```
/reviews/[reviewId]
  → GET /api/v1/reviews/{id}          (poll while in-flight)
  → GET /api/v1/reviews/{id}/files
  → GET /api/v1/reviews/{id}/files/{path}
  → Monaco viewer (read-only) + finding details + suggested diff
```

Progress uses efficient polling (2.5s) and stops on terminal statuses:
`completed | partial | failed | cancelled`.

## Source storage

`ReviewSourceStorage` snapshots discovered files into durable local storage
under `projects/{project_id}/reviews/{review_id}/files/...` before the worker
temp workspace is cleaned up.

The UI never reads temporary worker directories.

## Security

- Authenticated owner checks on every review/file endpoint
- Path sanitization rejects `..`, absolute paths, and encoded traversal
- Manifest allow-list for known review files
- Max file size enforced (`MAX_REVIEW_FILE_SIZE`)

## Deferred

- Downloadable PDF/HTML reports
- GitHub/Azure cloning
- Automatic code fix application
- SSE/WebSocket live stream (polling is sufficient for Phase 7)
