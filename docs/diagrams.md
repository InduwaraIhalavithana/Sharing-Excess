# Diagrams

Mermaid diagrams render on GitHub and in the docs site. They describe the **target v3 design**; they are updated when the
design changes.

## 1. Context (C4 level 1)

```mermaid
flowchart LR
  guest([Guest])
  donor([Donor])
  recipient([Recipient])
  ngo([NGO])
  admin([Admin])
  se[[Sharing Excess website]]
  mail[(Email: SMTP)]
  push[(Browser push services)]
  osm[(OpenStreetMap tiles)]
  ai([AI assistant via MCP])

  guest -- browses food, events, NGOs --> se
  donor -- posts food, answers requests --> se
  recipient -- finds and requests food --> se
  ngo -- requests food, runs events --> se
  admin -- moderates, approves NGOs --> se
  ai -- reads public data --> se
  se -- codes, alerts, replies --> mail
  se -- notifications --> push
  se -- map tiles in the browser --> osm
```

## 2. Containers (C4 level 2)

```mermaid
flowchart TB
  browser[Browser or installed PWA<br/>HTML + HTMX + Alpine + Tailwind]
  nginx[nginx<br/>TLS, static files, gzip]
  web[Django on Uvicorn<br/>pages, HTMX partials, Channels WebSockets, REST API, admin]
  worker[Celery worker<br/>email, push, images, alerts]
  beat[Celery beat<br/>schedules]
  db[(PostgreSQL 18 + PostGIS 3.6<br/>port 5433)]
  redis[(Redis 7<br/>cache, channel layer, broker<br/>port 6380)]
  media[(Media storage<br/>photos)]

  browser -- HTTPS / WSS --> nginx --> web
  web --> db
  web --> redis
  web --> media
  beat --> redis
  redis --> worker
  worker --> db
  worker --> media
```

## 3. Use cases

```mermaid
flowchart LR
  subgraph Everyone
    U1(Browse food nearest first)
    U2(View listing, events, NGOs)
    U3(Report content)
    U4(Switch language and theme)
  end
  subgraph Donor
    D1(Post food)
    D2(Accept or decline requests)
    D3(Mark collected / completed / no-show)
  end
  subgraph Recipient & approved NGO
    R1(Request food)
    R2(Cancel request)
  end
  subgraph Both sides after a handover
    B1(Rate the other side)
  end
  subgraph NGO
    N1(Publish events)
  end
  subgraph Admin
    A1(Approve NGOs)
    A2(Review reports and feedback)
    A3(Suspend users, remove content)
  end
```

## 4. Data model (ER)

```mermaid
erDiagram
  USER ||--o| NGO_PROFILE : "has (if NGO)"
  USER }o--|| DISTRICT : "lives in"
  DISTRICT }o--o{ DISTRICT : "borders"
  USER ||--o{ LISTING : "donates"
  LISTING }o--|| DISTRICT : "in"
  LISTING ||--o{ LISTING_IMAGE : "has 1-3"
  LISTING ||--o{ FOOD_REQUEST : "receives"
  USER ||--o{ FOOD_REQUEST : "makes"
  FOOD_REQUEST ||--o{ RATING : "rated after completion"
  USER ||--o{ RATING : "gives / receives"
  USER ||--o{ NOTIFICATION : "gets"
  USER ||--o{ PUSH_SUBSCRIPTION : "registers"
  USER ||--o{ COMMUNITY_EVENT : "publishes (NGO)"
  COMMUNITY_EVENT ||--o{ EVENT_SIGNUP : "has"
  USER ||--o{ EVENT_SIGNUP : "joins"
  USER ||--o{ REPORT : "files"
  USER ||--o{ FEEDBACK : "sends"
  USER ||--o{ CONSENT : "gives"
  USER ||--o{ AUDIT_LOG : "acts (admin)"

  LISTING {
    int id
    decimal quantity_total
    decimal quantity_available "CHECK 0 <= available <= total"
    point pickup_point "private"
    point public_point "grid-snapped"
    datetime expires_at
    string status
  }
  FOOD_REQUEST {
    int id
    decimal quantity
    string status "state machine"
    text decline_reason
  }
```

## 5. Request, hold, accept, contact reveal

```mermaid
sequenceDiagram
  actor R as Recipient
  participant W as Django (web)
  participant DB as PostgreSQL
  participant Q as Celery
  actor D as Donor

  R->>W: POST request (quantity, idempotency key)
  W->>DB: BEGIN; SELECT listing FOR UPDATE
  alt enough stock
    W->>DB: insert request (pending); available -= quantity; COMMIT
    W-->>R: "Held for you" (HTMX swap)
    W->>Q: on commit: notify donor (in-app, push, email)
    W-->>D: live fragment over WebSocket (new request)
  else not enough stock
    W->>DB: ROLLBACK
    W-->>R: "Only N left" (409)
  end
  D->>W: Accept
  W->>DB: lock listing then request; status = accepted
  W->>Q: notify recipient
  W-->>R: contact details now visible (address, phone)
```

## 6. Food request states

```mermaid
stateDiagram-v2
  [*] --> pending: request (stock held)
  pending --> accepted: donor accepts
  pending --> declined: donor declines (reason) / stock returned
  pending --> cancelled: recipient cancels / stock returned
  pending --> expired: listing expires / stock returned
  accepted --> collected: picked up
  accepted --> cancelled: either side cancels / stock returned
  accepted --> no_show: donor reports no-show / stock returned
  accepted --> completed: donor confirms the handover
  collected --> completed: handover confirmed
  note right of accepted: an agreed handover is not expired when the listing expires (as in v2)
  completed --> [*]: both sides may rate once
  declined --> [*]
  cancelled --> [*]
  expired --> [*]
  no_show --> [*]
```

## 7. New-listing alert fan-out

```mermaid
sequenceDiagram
  participant W as Django (web)
  participant Q as Celery worker
  participant DB as PostgreSQL + PostGIS
  participant C as Channels (Redis)
  participant M as Email / Web Push

  W->>Q: listing_created (after commit)
  Q->>DB: users whose alert radius covers public_point, or whose alert districts include it, and whose categories match
  loop each matching user (batched)
    Q->>DB: insert notification
    Q->>C: group_send user.<id> (bell fragment)
    Q->>M: email / push if switched on (retries with backoff)
  end
  Q->>C: group_send district.<code> (new card on find-food)
```

## 8. Deployment (local and future server)

```mermaid
flowchart LR
  subgraph PC["Windows PC (Docker Desktop)"]
    bat[setup.bat / start-services.bat / stop-services.bat]
    subgraph compose[docker compose project: sharing-excess-v3]
      web8004[web :8004]
      w[worker]
      b[beat]
      pg[(postgis :5433)]
      rd[(redis :6380)]
    end
    bat --> compose
  end
  subgraph Later["Server (Phase 9, when hosting is chosen)"]
    ng[nginx + Let's Encrypt] --> web2[web] --> pg2[(postgis)]
    web2 --> rd2[(redis)]
    w2[worker + beat] --> rd2
  end
```
