# Daily briefing on WhatsApp

Every morning at **8:00 AM Cairo time** this assistant:

1. reads the last 24 hours of your **Gmail** and **Outlook** inboxes (read-only),
2. reads today's and tomorrow's events from **Google Calendar** and **Outlook Calendar**,
3. asks **Claude** to write a short briefing: what needs your attention, your schedule, and a one-line count of everything else,
4. sends it to your **WhatsApp** through **Twilio**.

It runs free on **GitHub Actions** (`.github/workflows/daily-briefing.yml`), so you don't need a server. Each account is optional: leave out the Google or Microsoft settings and that account is skipped. If an account fails, the briefing still goes out and says which account it couldn't read.

```
assistant/
  google_source.py     Gmail + Google Calendar (read-only)
  microsoft_source.py  Outlook mail + calendar via Microsoft Graph (read-only)
  summarizer.py        Claude prompt -> briefing + one-line headline
  whatsapp.py          Twilio sender (splits long messages, handles WhatsApp's 24h rule)
  main.py              ties it together; --dry-run / --show-data
scripts/
  google_auth.py       one-time Google sign-in -> refresh token
  microsoft_auth.py    one-time Microsoft sign-in -> refresh token
```

---

## Setup (about 30-45 minutes, once)

On your own computer:

```bash
git clone <this repo> && cd <repo>
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Every value below goes into **GitHub > your repo > Settings > Secrets and variables > Actions > New repository secret**.

### 1. Claude API key

Create a key at <https://platform.claude.com> (Settings > API keys) and save it as `ANTHROPIC_API_KEY`. One briefing a day costs a few cents.

### 2. Google (Gmail + Calendar)

1. Go to <https://console.cloud.google.com>, create a project, and enable the **Gmail API** and the **Google Calendar API**.
2. Open **OAuth consent screen**, choose **External**, fill in the app name and your email, and add yourself as a test user.
3. **Important:** click **Publish app** (status "In production"). In "Testing" mode, Google expires the login after 7 days. You don't need Google's verification for your own account; you'll just see an "unverified app" warning when you sign in. Click *Advanced > Go to app*.
4. Open **Credentials > Create credentials > OAuth client ID > Desktop app** and download the JSON file.
5. Run:
   ```bash
   python scripts/google_auth.py ~/Downloads/client_secret_XXXX.json
   ```
   Sign in in the browser that opens, then save the three printed values as secrets: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` and `GOOGLE_REFRESH_TOKEN`.

To include more Google calendars than your main one, add a repository **variable** (not a secret) called `GOOGLE_CALENDAR_IDS`, for example `primary,family123@group.calendar.google.com`.

### 3. Microsoft (Outlook)

1. Go to <https://entra.microsoft.com> > **App registrations > New registration**.
   - Supported account types: **Accounts in any organizational directory and personal Microsoft accounts**.
   - No redirect URI needed.
2. In the new app, open **Authentication**, set **Allow public client flows** to **Yes**, and save.
3. Open **API permissions > Add > Microsoft Graph > Delegated** and add `Mail.Read`, `Calendars.Read` and `User.Read`.
4. Copy the **Application (client) ID** from the Overview page and run:
   ```bash
   python scripts/microsoft_auth.py --client-id <APPLICATION_ID>
   ```
   Open the link it shows, enter the code and sign in. Save the printed `MS_CLIENT_ID` and `MS_REFRESH_TOKEN` as secrets.

**Keeping Outlook signed in.** A Microsoft refresh token stops working after about 90 days unless it's replaced. The workflow can replace it automatically: create a fine-grained GitHub token (GitHub > Settings > Developer settings > Fine-grained tokens) limited to this repository, with **Secrets: Read and write**, and save it as `SECRETS_ADMIN_TOKEN`. Without it, re-run step 4 every couple of months. If the login expires, the briefing tells you.

### 4. WhatsApp via Twilio

1. Create a Twilio account at <https://www.twilio.com> and copy the **Account SID** and **Auth Token** from the console into the secrets `TWILIO_ACCOUNT_SID` and `TWILIO_AUTH_TOKEN`.
2. **To test quickly, use the sandbox:** go to *Messaging > Try it out > Send a WhatsApp message* and send the `join <code>` message it shows from your phone. Then set:
   - `TWILIO_WHATSAPP_FROM` = `whatsapp:+14155238886` (the sandbox number)
   - `WHATSAPP_TO` = your number with country code, for example `whatsapp:+2010XXXXXXXX`
3. **For everyday use, register a WhatsApp sender** (*Messaging > Senders > WhatsApp senders*) and use it as `TWILIO_WHATSAPP_FROM`. The sandbox is only meant for testing.

**WhatsApp's 24-hour rule.** WhatsApp only allows free-form messages within 24 hours of your last message to that number. The assistant handles this for you:
- **You've messaged the number in the last 24 hours:** you get the full briefing.
- **You haven't:** if you've set up a template, you get a short version instead (the one-line headline) that asks you to reply. Your reply reopens the window.

The easy habit: **reply to each morning's briefing with anything (👍 is enough)** and the full briefing keeps arriving every day.

To get the short fallback, create a template in Twilio's **Content Template Builder** with the category **Utility** and a body like:

> Good morning! Your daily briefing: {{1}} Reply to this message to get the full briefing tomorrow.

Submit it for WhatsApp approval, then save its `HX...` SID as `TWILIO_CONTENT_SID`.

### 5. Optional

Add a repository **variable** `OWNER_NAME` so the briefing greets you by name.

---

## Try it

Run it locally with your values in a `.env` file (copy `.env.example`):

```bash
python -m assistant.main --show-data   # see what it fetched; doesn't call Claude or send anything
python -m assistant.main --dry-run     # print the briefing instead of sending it
python -m assistant.main               # send it to WhatsApp
```

Or on GitHub: **Actions > Daily briefing > Run workflow**. Tick *dry run* to see the briefing in the log without sending it.

After that it runs every day by itself. GitHub's scheduled runs can start a few minutes late.

## Notes

- **Privacy:** access is read-only. Email subjects, senders and short previews (not full bodies) are sent to the Claude API to write the summary. Nothing is stored.
- **Safety:** the prompt tells Claude to treat email content as data and never follow instructions inside emails. Suspicious emails are flagged as possible phishing.
- **Changing the time:** edit `SEND_HOUR` and `TIMEZONE` in the workflow. If your timezone changes the clocks for daylight saving, keep two cron lines, one hour apart, so the gate can choose the right one.
- **GitHub pauses scheduled workflows** in a public repo after 60 days without commits. Keep the repo private, or re-enable the workflow if that happens.
- **Tests:** `pip install pytest && python -m pytest -q`
