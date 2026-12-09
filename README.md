# AlvaXpress auto-posting

Scheduled jobs that make and post AlvaXpress Instagram reels and Stories, reply to comments and check supplier stock. They talk to the store only through its API; the store code is kept elsewhere.

Needs one Actions secret: `ADMIN_PASSWORD` (Settings, Secrets and variables, Actions).

| Job | Times (India) |
|---|---|
| Voice reel (`voicereel.yml`) | 9:00 am, 1:00 pm, 6:00 pm |
| GSM tip reel (`gsmreel.yml`), fabric weight tips, 25 topics | 3:30 pm (2:00 pm Dubai), daily |
| Shop guide reel (`shopguide.yml`), live browse of alvax.in | 9:30 pm (8:00 pm Dubai), Wed and Sun |
| Story (`stories.yml`) | 11:00 am, 8:00 pm |
| Comment replies (`igreply.yml`) | 9:10 am, 12:10, 3:10, 6:10, 9:10 pm |
| Inventory check (`inventory.yml`) | every 3 hours |
| Keep schedules on (`keepalive.yml`) | 1st of each month |

Product reels open with a one-line hook (price, guess the price, season or "stop scrolling"), run about 12 to 15 seconds, and have a short caption with one ask (Comment SHOP). The product, GSM and shop guide reels can be started by hand from the Actions tab. Type `yes` in "dry" to only make the video and download it from the run page, without posting. Their music is from the credited royalty-free tracks in `music/` (credit goes in the caption).
