# AlvaXpress auto-posting

Scheduled jobs that make and post AlvaXpress Instagram reels and Stories, reply to comments and check supplier stock. They talk to the store only through its API; the store code is kept elsewhere.

Needs one Actions secret: `ADMIN_PASSWORD` (Settings, Secrets and variables, Actions).

| Job | Times (India) |
|---|---|
| Voice reel (`voicereel.yml`) | 9:00 am, 1:00 pm, 6:00 pm |
| Story (`stories.yml`) | 11:00 am, 8:00 pm |
| Comment replies (`igreply.yml`) | 9:10 am, 12:10, 3:10, 6:10, 9:10 pm |
| Inventory check (`inventory.yml`) | every 3 hours |
| Keep schedules on (`keepalive.yml`) | 1st of each month |
