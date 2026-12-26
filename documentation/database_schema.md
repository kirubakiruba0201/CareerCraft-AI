# SQLite Database Schema

## users

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | Primary key, autoincrement |
| full_name | TEXT | Not null |
| email | TEXT | Not null, unique |
| password_hash | TEXT | Not null |
| created_at | TEXT | Not null |
| updated_at | TEXT | Not null |

## resumes

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | Primary key, autoincrement |
| user_id | INTEGER | Foreign key to users(id), not null |
| title | TEXT | Not null |
| template_name | TEXT | Not null |
| content_json | TEXT | Not null; complete editable resume content |
| created_at | TEXT | Not null |
| updated_at | TEXT | Not null |

The existing `idx_resumes_user_id` index is created during database initialization.

## cover_letters

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | Primary key, autoincrement |
| user_id | INTEGER | Foreign key to users(id), not null |
| title | TEXT | Not null |
| content_json | TEXT | Not null; complete editable cover-letter content |
| created_at | TEXT | Not null |
| updated_at | TEXT | Not null |

The existing `idx_cover_letters_user_id` index is created during database initialization.

## user_profiles

| Column | Type | Rules |
|---|---|---|
| id | INTEGER | Primary key, autoincrement |
| user_id | INTEGER | Foreign key to users(id), unique, not null |
| phone | TEXT | Nullable |
| location | TEXT | Nullable |
| linkedin_url | TEXT | Nullable |
| portfolio_url | TEXT | Nullable |
| updated_at | TEXT | Not null |

The `ON DELETE CASCADE` rule will remove a user's documents and profile if the
account is deleted. Email uniqueness will be enforced by SQLite and also checked
before registration to provide a clear user-facing error.
