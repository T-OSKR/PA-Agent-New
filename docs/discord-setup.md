# Discord Setup

Step-by-step guide to create the server, bot, and get all the IDs you need.

---

## 1. Enable Developer Mode

You need Developer Mode to copy channel and server IDs.

User Settings (gear icon) → Advanced → Developer Mode → ON

---

## 2. Create the Discord server

1. Click the **+** button in the server list → Create My Own → For me and my friends
2. Name it something like `[Your Name]'s Brain`
3. Skip the template

---

## 3. Create the channels

Create these channels in this structure:

**Category: Input**
- `#inbox`

**Category: Categories**
- `#ai`
- `#hacking`
- `#astrology`
- `#other`

**Category: System**
- `#digest`
- `#reporter`
- `#failed`

To create a category: right-click the server name → Create Category. Then right-click the category → Create Channel.

---

## 4. Get channel IDs

Right-click each channel → Copy Channel ID. Save all 8 IDs — you'll add them as GitHub secrets.

---

## 5. Create the bot application

1. Go to [discord.com/developers/applications](https://discord.com/developers/applications)
2. Click **New Application** → name it `PA-Agent` → Create
3. Go to **Bot** in the left sidebar
4. Click **Add Bot** → Yes, do it!
5. Under **Token**, click **Reset Token** → copy and save it (this is `DISCORD_BOT_TOKEN`)
6. Under **Privileged Gateway Intents**, enable:
   - **Message Content Intent** ← critical, without this the bot reads empty messages
7. Click **Save Changes**

---

## 6. Set bot permissions

1. Go to **OAuth2** → **URL Generator** in the left sidebar
2. Under **Scopes**, check: `bot`
3. Under **Bot Permissions**, check:
   - Read Messages / View Channels
   - Send Messages
   - Add Reactions
   - Read Message History
4. Copy the generated URL at the bottom

---

## 7. Invite the bot to your server

1. Open the generated URL in your browser
2. Select your server from the dropdown
3. Click **Authorize**
4. Complete the CAPTCHA

The bot should now appear in your server's member list (offline — it only connects during workflow runs).

---

## 8. Add secrets to GitHub

Go to your repo → Settings → Secrets and variables → Actions → New repository secret.

Add each of these:

| Secret name | Value |
|-------------|-------|
| `DISCORD_BOT_TOKEN` | The token from step 5 |
| `DISCORD_INBOX_CHANNEL_ID` | #inbox ID |
| `DISCORD_AI_CHANNEL_ID` | #ai ID |
| `DISCORD_HACKING_CHANNEL_ID` | #hacking ID |
| `DISCORD_ASTROLOGY_CHANNEL_ID` | #astrology ID |
| `DISCORD_OTHER_CHANNEL_ID` | #other ID |
| `DISCORD_DIGEST_CHANNEL_ID` | #digest ID |
| `DISCORD_REPORTER_CHANNEL_ID` | #reporter ID |
| `DISCORD_FAILED_CHANNEL_ID` | #failed ID |

---

## 9. Verify the setup

Drop a test URL in #inbox, then go to Actions → Ingest → Run workflow (manual trigger).

After the run completes:
- Check the workflow logs for `[discord_reader] Found: https://...`
- Check `queue/unprocessed.json` in the repo — your link should be there
- After digest runs, the link should appear in the appropriate category channel

---

## Troubleshooting

**Bot reads empty messages / finds no links**
→ Message Content Intent is not enabled. Go to Developer Portal → Bot → Privileged Gateway Intents → enable Message Content Intent.

**403 Forbidden errors in logs**
→ Bot is missing channel permissions. Check that the bot role has Read Messages, Send Messages, Add Reactions, and Read Message History in each channel.

**Bot not appearing in server**
→ Re-run the OAuth2 invite URL from step 6. Make sure you selected the right server.

**Reactions not being added**
→ The bot needs Add Reactions permission. Also check that the bot isn't being rate-limited — the workflow adds reactions with a 0.3s delay between each.
