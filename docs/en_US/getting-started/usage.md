# First use

## Run

After downloading, **extract** the archive if it is compressed, then **double-click** the program to start it. The terminal prints the `Web configuration`; click the `passwordless login link` to open the web panel:

![image](../../img/getting_started_usage_web_config.png)

## Setup Guide

On first run, the `Setup Guide` opens. Fill in the parameters as prompted and save:

![image](../../img/getting_started_usage_setup_guide.png)

### Telegram API

| Parameter | Description |
| --- | --- |
| `API ID` | The `api_id` obtained from [Telegram API](api.md). |
| `API Hash` | The `api_hash` obtained from [Telegram API](api.md). |

---

### Bot Token

!!! warning "Exit behavior"
    - With no `Bot Token` filled in, `TRMD` will exit immediately after the media in the links finishes downloading.
    - With a `Bot Token` filled in, `TRMD` will keep running after the media in the links finishes downloading, with the bot always standing by.

| Parameter | Description |
| --- | --- |
| `Bot Token` | The `bot_token` obtained from [Apply for a Bot Token](bot_token.md) (optional). |

---

### Links

!!! tip "Tip"
    With a `Bot Token` filled in, send the copied message links to the bot; this field is not required.

| Parameter | Description |
| --- | --- |
| Links | Path to an existing `.txt` file, one link per line. |

Find the media file you want to save, right-click it, and select `Copy Message Link`, as shown below:

![image](../../img/getting_started_usage_copy_link.png)

Write the copied message links into the `.txt` file line by line, as shown below:

![image](../../img/getting_started_usage_links_write.png)

---

### Directory

| Parameter | Description |
| --- | --- |
| Save directory | Where downloaded media is saved; supports wildcards, see [Wildcard description](../configuration/user.md#wildcard_description). |
| Session directory | Where sessions are saved (optional). |
| Temp directory | Where temporary files are saved (optional). |

---

### Max tasks

| Parameter | Description |
| --- | --- |
| Download | Maximum concurrent download tasks, default `3` (`1`–`10`). |
| Upload | Maximum concurrent upload tasks, default `3` (`1`–`10`). |

---

### Max retries

| Parameter | Description |
| --- | --- |
| Download | Retry count for failed downloads, default `5`. |
| Upload | Retry count for failed uploads, default `3`. |

---

### Download type

| Parameter | Description |
| --- | --- |
| Download type | Media types to download; select as needed (Video, Photo, Document, Audio, Voice, Animation, Video note, Live photo). |

---

### Shutdown

!!! note "Note"
    With a `Bot Token` filled in, executes only after the `bot` is manually exited.

| Parameter | Description |
| --- | --- |
| Automatic shutdown on exit | Shut down on exit when checked. |

---

### Proxy

| Parameter | Description |
| --- | --- |
| Enable proxy | Toggle whether to enable the proxy. |
| Proxy source | `System` or `Manual`; click `Detect system proxy` to fill in automatically. |

_*Whether to enable the proxy is optional._

---

## Log in

After configuration, the login screen appears. You can log in with a `QR code` or a `phone number`.

Log in with a QR code:

![image](../../img/getting_started_usage_login_qr.png)

Log in with a phone number:

![image](../../img/getting_started_usage_login_phone.png)

With a `Bot Token` filled in, after logging in `TRMD` proactively sends the logged-in account a startup message (function menu) via the bot, as shown below:

![image](../../img/getting_started_usage_login_bot_message.png)
