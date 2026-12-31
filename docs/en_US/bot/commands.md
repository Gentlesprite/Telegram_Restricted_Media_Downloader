# Bot commands

| Command | Usage | Explanation |
| :--- | :--- | :--- |
| `/help` | Just send `/help` to the bot. | Show **available** commands. |
| `/download` | `/download link1 link2 link3 linkn` or `/download channel_link 1 100` | Assign a **new** download task. |
| `/table` | Just send `/table` to the bot. | View or export current download and upload statistics. |
| `/forward` | `/forward https://t.me/A https://t.me/B 1 100` | Forward messages from **channel A** to **channel B**, where `1` is the **start ID** and `100` is the end `ID`. |
| `/exit` | Just send `/exit` to the bot. | **Exit** the software. |
| `/listen_download` | `/listen_download https://t.me/A https://t.me/B https://t.me/n` | **Monitor in real time** the **latest messages** (any message) of **channel A**, **channel B**, and **channel n** and download them. |
| `/listen_forward` | `/listen_forward https://t.me/A https://t.me/B` | **Monitor in real time** the **latest messages** (any message) of **channel A** and forward them to **channel B**. When **channel A** has `Restrict saving content`, it falls back to download-then-upload. |
| `/listen_info` | Just send `/listen_info` to the bot. | View the monitoring information currently created. |
| `/upload` | `/upload` `local_file` `target_channel` | Upload a local file to the specified channel. |
| `/upload_r` | `/upload_r local_folder target_channel` | Recursively upload a folder (including subfolders) to the specified channel. |
| `/download_chat` | `/download_chat channel_link` | Get all content of the specified channel (supports custom filtering). |
| `/auth` | `/auth` or `/auth user_ID` or `/auth @username` | Add/remove/view users authorized to use the bot, supporting user `ID` or `@username`. |

**Other features**:

(`≥v1.8.7`) Forward messages of type `video`, `photo`, `audio`, `voice`, `GIF`, `document`, `video note`, or `live photo` to the bot to create a download task.

- This feature is not restricted by the custom download types set by the user. Any supported media type forwarded to the bot will create a download task.
- This feature only applies to the logged-in user; authorized users cannot use it. It is designed for convenience in daily use. For messages that cannot be forwarded or downloaded, use the corresponding command as needed.
- When forwarding private chats, saved messages, or messages sent by the logged-in user to the bot, the source message reference cannot be obtained. The link and channel name will point to the bot's private chat box, and each forwarded message is treated as a new message with a new `message ID`. Therefore, duplicate file detection is not supported, and you need to manually manage the same content forwarded multiple times.
- When the sender information is hidden, the forwarded message cannot be recognized, so no download task is created. To successfully create a download task, do not hide the sender information when forwarding.

---

## /help

Send `/help` to the bot to view the help menu.

---

## /download

**Download syntax 1**:

**Directly** send the command to the bot:

```text
link
```

**Example**:

```text
https://t.me/test/1
```

**Download syntax 2**:

Used to download **single** or **multiple** specified links:

```bash
/download link1 link2 link3 linkn
```

**Example**:

```bash
/download https://t.me/test/1 https://t.me/test/2
```

**Download syntax 3**:

Used for range downloading of a **single link**, this method requires specifying a **channel link**, **start ID**, and **end ID**:

```bash
/download channel_link start_ID end_ID
```

**Example**:

```bash
/download https://t.me/test 1 500
```

_*This downloads media from https://t.me/test with message ID=1 through end ID=500._

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.5.1` | Added range downloading for a single link, supporting a specified channel link, start ID, and end ID, enhancing the ability to precisely download media within a specified message range. |
| `≥v1.6.3` | Full support for resumable downloads during downloading, enhancing transfer stability and reliability in poor network conditions. |
| `≥v2.2.1` | Switched downloads to chunked prefetching to improve download speed, with a theoretical maximum download speed of 8 times the original. |

---

## /table

Send `/table` to the bot to view the statistics tables.

---

## /forward

**Forward syntax**:

```bash
/forward channel_A channel_B start_ID end_ID
```

**Example**:

```bash
/forward https://t.me/test https://t.me/test2 1 500
```

_*This means forwarding messages in **channel** `https://t.me/test` from `message ID=1` to `end ID=500` to **channel** `https://t.me/test2`._

**Forward to Saved Messages** (either command is fine):

Method 1, use `me` or `self` to point to Saved Messages (either command is fine):

```bash
/forward https://t.me/test me 1 500
```

```bash
/forward https://t.me/test self 1 500
```

Method 2, use `https://t.me/username`:

- The username is the string after @ in your personal account information. The user must set it manually in advance, otherwise this method cannot be used.
- For example, by checking personal information, you learn the currently set username is `@developer`. Then the link pointing to the individual is `https://t.me/developer`.

```bash
/forward https://t.me/test https://t.me/developer 1 500
```

_*Whether using method 1 or method 2, this means forwarding messages in **channel** `https://t.me/test` from `message ID=1` to end `ID=500` to **Saved Messages**._

**Forward content from Saved Messages to any channel**:

Method 1:

```bash
/forward me https://t.me/test 1 500
```

Method 2:

```bash
/forward https://t.me/developer me 1 500
```

_*Whether using method 1 or method 2, this means forwarding messages in **Saved Messages** from `message ID=1` to end `ID=500` to **channel** `https://t.me/test`._

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.6.7` | When forwarding is not possible, the bot provides a download button and a download-then-upload button in the chat box. |
| `≥v1.6.9` | `/forward` supports filtering forward types. It can be changed through `[Help page]` -> `[Settings]` -> `[Forward settings]`. |
| `≥v1.7.5` | To ensure the "restricted forwarding" feature completes successfully, during **download-then-upload**, the download type restrictions set in the configuration file are **ignored** when creating the download task. At this time (in the "restricted forwarding" case), the `/forward` command **cannot filter types** according to `[Forward settings]`. |
| `≥v1.8.5` | To ensure the "restricted forwarding" feature completes successfully, during **download-then-upload**, the check for whether a link has been added twice is **ignored** when creating the download task. |
| `≥v1.9.2` | Improved the forwarding method to bypass the restriction on forwarding `Porn` content. |
| `≥v1.9.7` | The `/forward` command now has independent notification logic and its global notifications are removed, resolving unnecessary `FloodWait` caused by frequent notifications when forwarding many messages; optimized the concatenation of invalid chat `ID`s to avoid `FloodWait` from frequent message edits. |
| `≥v1.9.8` | Adapted the bot's download and forwarding settings for the `video_note` (video note) type. |
| `≥v1.9.9` | Added support for forwarding `video_note` (video note) messages to create download tasks for the bot. |
| `≥v2.0.1` | Added support for forwarding `live_photo` (live photo) messages to create download tasks for the bot; added the `live_photo` parameter to the `forward_type` configuration option. |
| `≥v2.0.8` | Added a forwarding rate limit to `/forward` to mitigate risk control, and added `FloodWait` and `FloodPremiumWait` handling for forwarded media groups. |
| `≥v2.0.9` | Optimized media group forwarding in `/forward` so media groups are no longer split into separate messages; when any forward type filter is set, it falls back to forwarding one by one. |
| `≥v2.1.1` | When forwarding falls back to download-then-upload, the original message text and its formatting are appended after uploading to the template channel; optimized the `me` and `self` parameters: the downloader normalizes them to the current user `ID`, and the bot's button-guided mode supports passing `me` and `self` as parameters. |
| `≥v2.1.2` | When forwarding text messages directly with `/forward`, the original text formatting of the message is preserved. |
| `≥v2.1.4` | Adjusted how the bot's `Menu` buttons handle command clicks: instead of sending the command syntax, they now guide the user step by step to create a task. |
| `≥v2.2.4` | Adjusted the source information reference strategy when forwarding messages to create download tasks. |

---

## /exit

Send `/exit` to the bot to stop the program.

---

## /listen_download

`/listen_download` is used for listen-and-download, monitoring the latest messages (any message) of a specified channel in real time and downloading them.

After the user sends a correct listen command, a success message from the bot is received; when the monitored channel has downloadable content, it is downloaded automatically.

**Listen-and-download syntax**:

```bash
/listen_download channel_link
```

**Register listen-and-download**:

```bash
/listen_download https://t.me/A
```

**Cancel listen-and-download**:

_Send the command used to create the listen to the bot again, and the bot will provide an inline keyboard for canceling the listen. Click to confirm._

**_At the same time, you can also cancel listen-and-download through the button provided in the `Listen` section of the `web panel`._**

```bash
/listen_download https://t.me/A
```

**Register multiple listen-and-download tasks**:

```bash
/listen_download https://t.me/A https://t.me/B https://t.me/n
```

**Cancel multiple listen-and-download tasks**:

```bash
/listen_download https://t.me/A https://t.me/B https://t.me/n
```

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v2.0.2` | Added the web panel, where registered listen-and-download tasks can be canceled through the `Listen` section. |

---

## /listen_forward

`/listen_forward` is used for listen-and-forward, monitoring the latest messages (any message) of a specified channel in real time and forwarding them.

After the user sends a correct listen command, a success message from the bot is received; when the monitored channel has **any** new content, it is automatically forwarded to the channel specified by the user.

**Listen-and-forward syntax**:

```bash
/listen_forward source_channel target_channel
```

**Register listen-and-forward**:

```bash
/listen_forward https://t.me/A https://t.me/B
```

**Cancel listen-and-forward**:

_Send the command used to create the listen to the bot again, and the bot will provide an inline keyboard for canceling the listen. Click to confirm._

**_At the same time, you can also cancel listen-and-forward through the button provided in the `Listen` section of the `web panel`._**

```bash
/listen_forward https://t.me/A https://t.me/B
```

**Channel exclusivity principle**:

Each channel can have only one listen mode active **at the same time** (download or forward). For the `/listen_forward` command, "same channel" specifically refers to the **monitored source channel**; the forward target channel is **not subject to this restriction** and can still have a download task created through `/listen_download`.

**Operation restrictions**:

When `channel A` is listen-forwarding `channel B`, you can **simultaneously** set up listen-and-download on `channel B`, but listen-and-download on `channel B` does not respond to listen-and-forward from `channel A`.

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.6.7` | When "restricted forwarding" is detected, the "download-then-upload" method is used automatically (enabled by **default**). After **download and upload complete**, you can choose **whether to delete local files** (disabled by **default**). This can be changed through `[Help page]` -> `[Settings]` -> `[Upload settings]`. |
| `≥v1.6.9` | `/listen_forward` supports filtering forward types. It can be changed through `[Help page]` -> `[Settings]` -> `[Forward settings]`. |
| `≥v1.7.5` | To ensure the "restricted forwarding" feature completes successfully, during **download-then-upload**, the download type restrictions set in the configuration file are **ignored** when creating the download task. At this time (in the "restricted forwarding" case), the `/listen_forward` command **cannot filter types** according to `[Forward settings]`. |
| `≥v1.8.5` | To ensure the "restricted forwarding" feature completes successfully, during **download-then-upload**, the check for whether a link has been added twice is **ignored** when creating the download task. |
| `≥v1.9.2` | Improved the forwarding method to bypass the restriction on forwarding `Porn` content. |
| `≥v1.9.8` | Adapted the bot's download and forwarding settings for the `video_note` (video note) type. |
| `≥v1.9.9` | Added support for forwarding `video_note` (video note) messages to create download tasks for the bot. |
| `≥v2.0.1` | Added support for forwarding `live_photo` (live photo) messages to create download tasks for the bot; added the `live_photo` parameter to the `forward_type` configuration option. |
| `≥v2.0.2` | Added the web panel, where registered listen-and-forward tasks can be canceled through the `Listen` section. |
| `≥v2.0.8` | Added a forwarding rate limit to `/listen_forward` to mitigate risk control, and added `FloodWait` and `FloodPremiumWait` handling for forwarded media groups. |
| `≥v2.1.1` | When forwarding falls back to download-then-upload, the original message text and its formatting are appended after uploading to the template channel; optimized the `me` and `self` parameters: the downloader normalizes them to the current user `ID`, and the bot's button-guided mode supports passing `me` and `self` as parameters. |
| `≥v2.1.2` | When forwarding text messages directly with `/listen_forward`, the original text formatting of the message is preserved. |
| `≥v2.1.4` | Adjusted how the bot's `Menu` buttons handle command clicks: instead of sending the command syntax, they now guide the user step by step to create a task. |
| `≥v2.2.4` | Adjusted the source information reference strategy when forwarding messages to create download tasks. |

---

## /listen_info

Send `/listen_info` to the bot to view the **listen information** currently created.

---

## /upload

!!! note "Note"
    `Telegram` sets **explicit limits** on the size of a **single uploaded file**:

    - **Free users**: the maximum size of a **single file** is `2000 MiB` (about 2 GB).
    - **Premium users (Telegram Premium)**: the maximum size of a **single file** is `4000 MiB` (about 4 GB).

`/upload` is used to upload local files to a specified channel. Folders are supported; when the specified path is a **folder**, **all** files in the specified folder will be uploaded.

**Upload syntax**:

```bash
/upload local_file_or_folder target_channel
```

**For Windows users**:

Upload one file:

```bash
/upload C:\files\video.mp4 https://t.me/test
```

Upload one folder:

```bash
/upload C:\files https://t.me/test
```

**For Linux users**:

Upload one file:

```bash
/upload /home/username/files/video.mp4 https://t.me/test
```

Upload one folder:

```bash
/upload /home/username/files https://t.me/test
```

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.7.1` | Added folder upload support to the `/upload` command. |
| `≥v1.7.9` | Full support for resumable uploads during uploading, enhancing transfer stability and reliability in poor network conditions. |
| `≥v1.8.4` | The `/upload` command supports `me` and `self` as target channel parameters (when `me` and `self` are used as the target channel parameter, they point to Saved Messages). |

---

## /upload_r

The `/upload_r` command is an extended version of `/upload`, designed for **batch file upload** scenarios. It supports recursively processing directory structures.

**Upload a folder**:

The `/upload_r` command takes a **folder path** as its second parameter and automatically **traverses that directory** and **all its subdirectories** for files.

```bash
/upload_r C:\files https://t.me/test
```

**Upload a single file**:

When the **second parameter** is a **file path**, it automatically switches to `/upload`'s single-file upload mode.

```bash
/upload_r C:\files\video.mp4 https://t.me/test
```

```bash
/upload C:\files\video.mp4 https://t.me/test
```

_The two commands above are functionally equivalent. `TRMD` automatically detects the file type and applies the corresponding upload strategy._

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.8.4` | The `/upload_r` command supports `me` and `self` as target channel parameters (when `me` and `self` are used as the target channel parameter, they point to Saved Messages). |

---

## /download_chat

!!! note "Note"
    This command supports downloading conversations whose specific request links cannot be copied.

`/download_chat` downloads a specified channel. Unlike `/download`, `/download_chat` supports custom content filtering through the inline keyboard sent by the bot.

After using this command, you need to **operate the inline keyboard in the bot's reply** to set filters, execute the task, or cancel it.

**Currently supported filter methods**:

|  Filter method  |  Default value  |
| :--------: |:------------------------------------------------:|
|  Date range  |  `Send date of the first message` ~ `send date of the last message`  |
|  File type  | `Video`, `photo`, `document`, `audio`, `voice`, `animation (GIF)`, `video note`, `live photo` |
| Matching keyword |                     &ndash;                      |
| Include comment section |                       `Off`                        |
| Include topics |  For channels with `topics enabled`, an `include topics` button is shown. By default all fetched topics are included and can be individually turned off to filter   |

**Download specified channel syntax**:

```bash
/download_chat channel_link
```

After sending the command, you can **set filters as needed** (optional).

**Download conversation media between a user and the bot**:

Conversations between a user and the bot cannot have their specific request links copied, so this method solves cases where forwarding or downloading is prohibited in some user-bot conversations.

First get the bot's username. Click the bot's name in the chat dialog to view its username. Here we assume the bot's name is `@developer_bot`, and compose the bot's request link as `https://t.me/developer_bot`.

```bash
/download_chat https://t.me/developer_bot
```

**Download Saved Messages** (either command is fine):

Method 1 (either command is fine):

```bash
/download_chat me
```

```bash
/download_chat self
```

Method 2:

First get the username. Here we assume the username has been set. View the username in personal information as `@developer`, and compose the Saved Messages request link as `https://t.me/developer`.

```bash
/download_chat https://t.me/developer
```

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.7.5` | The filter conditions of download tasks created by `/download_chat` fully follow the user's settings in the inline keyboard, meaning this command does not follow any rules in the configuration file (such as the download file type setting). |
| `≥v1.8.8` | Added keyword filtering and an include-comment-section option, with support for further matching the comment sections of matched messages. |
| `≥v1.9.0` | Added a download task progress bar, real-time status updates, and task status buttons. |
| `≥v1.9.5` | Removed the "Execute task" and "Cancel task" buttons inside the `/download_chat` filter options to avoid race conditions caused by clicking too quickly. |
| `≥v2.0.8` | Optimized command performance and stability; continued to display the matched message count after all tasks were assigned. |
| `≥v2.1.1` | Optimized the inline keyboard progress bar to track real completion based on task member status; refactored media group packaging to avoid splitting the same album into multiple links. |
| `≥v2.1.3` | Download tasks are created immediately during the retrieval phase, without waiting for all messages to be retrieved; added year selection and highlighting of selected dates to the date range, and made the progress update interval scale dynamically with the message count. |
| `≥v2.1.7` | Added forum topic filtering, supporting filtering by topic toggle, paginated display, and keeping at least one topic enabled. |
| `≥v2.1.8` | Topic filter buttons are sorted by topic `id` in ascending order, with new "enable all" and "disable all" batch toggles. |
| `≥v2.2.1` | Optimized keyword filtering: the matching basis is now user-configurable, allowing matches by message title or filename with a case-sensitivity toggle, deprecating the ineffective `text` match, and requiring at least one of title or filename to be enabled; optimized date filtering; fixed an issue where residual channel state when `/download_chat` matched no messages prevented creating a new download task for that channel. |
| `≥v2.2.3` | Optimized date selection by offering month selection after choosing a year to reduce interaction steps. |

---

## /auth

!!! note "Note"
    The `/auth` command is **root-only** (`root` is the logged-in user). A non-`root` user sending this command will receive the message "This command is only available to root".

`/auth` is used to manage **users authorized to use the bot**. It supports adding authorization by `user ID` or `@username`, and supports viewing and removing authorized users.

**View the currently authorized user list** (send directly without any parameters):

```bash
/auth
```

**Add an authorized user** (`root` adds by specifying `user ID` or `@username`):

```bash
/auth 1234567890
```

```bash
/auth @username
```

**Remove an authorized user**:

Go to the bot menu `[🔐Authorized users]` -> `[🔑Add/remove authorized users]`, and click the corresponding [`🗑️Remove authorization`] inline button in the authorized user list to remove.

---
