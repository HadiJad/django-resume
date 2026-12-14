# Seed data

The owner's real resume content lives in the idempotent management command
`resume/management/commands/seed_resume.py`.

```
python manage.py seed_resume          # first run: create content
python manage.py seed_resume          # later runs: no-op
python manage.py seed_resume --force  # re-apply the profile/site defaults
```

The command intentionally leaves email, phone, URL and date fields empty when
the real fact is unknown. Free-text placeholders are stored as `EDIT: …`
hints, shown only in the dashboard. The Overview page lists every missing fact
together with a direct link to fix it.
