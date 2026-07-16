# Database Schema

## users

| Column | Type | Notes |
|---|---|---|
| id | int | PK |
| email | string | unique login |
| password_hash | string | PBKDF2 hash |
| firm_name | string | CA/firm workspace |
| role | string | firm_admin in MVP |
| plan | string | starter/pro/business placeholder |
| created_at | datetime | UTC |

## clients

| Column | Type | Notes |
|---|---|---|
| id | int | PK |
| firm_id | int | FK users.id |
| name | string | client/employee name |
| email | string | contact |
| pan | string | optional PAN |
| assessment_year | string | e.g. AY 2026-27 |
| status | string | workflow status |
| readiness_score | int | 0-100 |
| invite_token | string | upload portal token |
| created_at/updated_at | datetime | UTC |

## documents

| Column | Type | Notes |
|---|---|---|
| id | int | PK |
| client_id | int | FK clients.id |
| kind | string | FORM16, AIS, FORM26AS, SALARY_SLIP, SUPPORTING |
| original_filename | string | sanitized display name |
| content_type | string | upload MIME type |
| encrypted_path | text | local encrypted blob path |
| sha256 | string | raw byte hash |
| size_bytes | int | size |
| parse_status | string | uploaded, parsed, needs_review |
| parse_error | text | parser error if any |
| extracted_json | JSON | canonical extraction snapshot |
| created_at | datetime | UTC |

## findings

| Column | Type | Notes |
|---|---|---|
| id | int | PK |
| client_id | int | FK clients.id |
| code | string | rule code |
| severity | string | info/low/medium/high |
| title | string | human-readable |
| description | text | detailed explanation |
| source | string | document/rule source |
| suggested_action | text | CA/client next step |
| amount_delta | int | optional rupee difference |
| created_at | datetime | UTC |

## checklist_items

| Column | Type | Notes |
|---|---|---|
| id | int | PK |
| client_id | int | FK clients.id |
| title | string | request title |
| reason | text | why requested |
| status | string | open/closed |
| requested_document | string | document/proof needed |
| created_at | datetime | UTC |

## audit_logs

| Column | Type | Notes |
|---|---|---|
| id | int | PK |
| actor_user_id | int | nullable for client-upload portal |
| client_id | int | nullable |
| action | string | event type |
| details | text | no sensitive full document contents |
| ip_address | string | request IP |
| created_at | datetime | UTC |
