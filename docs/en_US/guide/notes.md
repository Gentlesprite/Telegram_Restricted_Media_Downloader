# Notes

## `Telegram` link description

**How to get each type of link**:

| Link type | How to get |
| --- | --- |
| Normal channel, private channel | Right-click the message in the channel and select `Copy Message Link` |
| Topic channel, private topic channel | Right-click the message inside the topic and select `Copy Message Link` |
| Comment section | Right-click the message in the comment section and select `Copy Message Link` |

**Link composition**:

|  Channel type  |  Link composition  |  Example  |
| :----------: | :-----------------------------------------------: | :-------------------------------: |
|  Normal channel  |           `https://t.me/channel_name/message_ID`            |       https://t.me/xxx/111        |
|  Private channel  |    `https://t.me/c/channel_name_(10_digits)/message_ID`     |   https://t.me/c/xxxxxxxxxx/111   |
|  Topic channel  |        `https://t.me/channel_name/topic_ID/message_ID`        |     https://t.me/xxx/xxx/111      |
| Private topic channel | `https://t.me/c/channel_name_(10_digits)/topic_ID/message_ID` | https://t.me/c/xxxxxxxxxx/xxx/111 |
|  Comment section  |       `https://t.me/channel_name/message_ID?comment=comment_ID`       |   https://t.me/xxx/111?comment=666   |
| Private comment section  |  `https://t.me/c/channel_name_(10_digits)/message_ID?comment=comment_ID`  | https://t.me/c/xxxxxxxxxx/111?comment=666 |

**Fields and behavior**:

| Field | Meaning | Behavior | Example |
| --- | --- | --- | --- |
| None | Standard link | Downloads only the **message body**, without the comment section | `https://t.me/TEST/111` |
| `/c` | **Private** channel | The currently logged-in `Telegram` account must be in the private channel, otherwise the download fails | `https://t.me/c/1111111111/666` |
| `?comment` | **Comment section** | Downloads the **message body** and **all media in the comment section** below the link; without a comment section it behaves like a parameter-free link | `https://t.me/TEST/111?comment=666` |
| `?single` | **Single media** | Downloads only the **single media** corresponding to this message ID | `https://t.me/TEST/111?single` |
| `?single&comment` | **Single media in the comment section** | Downloads only the **single media** corresponding to this message ID in the **comment section** below the link | `https://t.me/TEST/111?single&comment=666` |

*_"Media" refers to the download types set by the `download_type` parameter in `config.yaml`._

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.5.8` | Added the `?single` and `?single&comment` parameters, enabling **single-file download mode** (download only a single media from a media group or the comment section) and fixing duplicate downloads when `/listen_download` listens to files sent together; older versions may ignore these parameters. |
| `≥v2.0.8` | Automatically handles resource competition caused by duplicate links; avoid submitting both the full version and the single-file version of the same message link. |

## Explanation of download behavior for private channel links

The currently logged-in `Telegram` account must be a member of the private channel, otherwise the download will fail.

This is determined by the `Telegram` server design, and no downloader can bypass it.

## Major version changes

Summary of the issues resolved in each version. See [Updates](update.md) for how to update.

| Version | Changes |
| --- | --- |
| `v1.1.9` | Upgraded the client to fix forced logout of all devices and `[401 SESSION_REVOKED]` session invalidation caused by Telegram deprecating `pyrogram`. |
| `v1.2.8` | Fixed download failures caused by videos without titles and `Nuitka` compatibility issues caused by Chinese paths. |
| `v1.2.9` | Fixed `FileNotFoundError` caused by an internal bug. |
| `v1.3.0` | Fixed a configuration file detection logic bug that caused repeated configuration file prompts. |
| `v1.3.4` | The release executable was changed from `Telegram Restricted Media Downloader` to the `TRMD` abbreviation. |
| `v1.3.7` | Added multi-task downloading. |
| `v1.4.1` | Fixed the progress bar being forced to wrap when filenames are too long. |
| `v1.4.8` | Fully supported topic channel downloads; fixed private `/c` link parsing errors for normal channels in `v1.4.6` and topic channels in `v1.4.7`. |
| `v1.5.1` | Added the bot `/forward` forwarding feature; added range downloading for a single link, supporting specified channel link, start ID, and end ID, enhancing precise media downloading by specifying a message range. |
| `v1.5.2` | Added caught prompts for errors such as `[16] The msg_id is too low` or `[17] The msg_id is too high`. |
| `v1.5.3` | Added caught prompts for proxy or network connection errors. |
| `v1.5.8` | Added the `?single` and `?single&comment` parameters, enabling **single-file download mode** (download only a single media from a media group or the comment section) and fixing duplicate downloads when `/listen_download` listens to files sent together; older versions may ignore these parameters. |
| `v1.5.9` | Fixed incorrect comment section media statistics in the link statistics table (total smaller than download count, completion rate above `100%`). |
| `v1.6.3` | Supported topic forwarding with `/forward` and topic listen forwarding with `/listen_forward`; fully supported resumable downloads, enhancing transfer stability and reliability in poor network conditions. |
| `v1.6.7` | When forwarding detects protected content that prevents forwarding, automatically uses the download-then-upload method, and supports choosing whether to delete local files (configurable in Help -> Settings -> Upload settings); when forwarding fails, the bot provides a download button and a download-then-upload button in the chat. |
| `v1.6.8` | Adopted the new link parsing method, fixing errors when bot commands correctly send channel links. |
| `v1.6.9` | `/forward` and `/listen_forward` support filtering forward types. It can be changed through `[Help page]` -> `[Settings]` -> `[Forward settings]`. |
| `v1.7.1` | Added folder upload support to the `/upload` command. |
| `v1.7.4` | Added save path wildcards; the `save_directory` parameter supports wildcards, including `%CHAT_ID%` and `%MIME_TYPE%`. |
| `v1.7.5` | To ensure the "restricted forwarding" feature completes successfully, during **download-then-upload**, the download type restrictions set in the configuration file are **ignored** when creating the download task. At this time (in the "restricted forwarding" case), the `/forward` and `/listen_forward` commands **cannot filter types** according to `[Forward settings]`; the filter conditions of download tasks created by `/download_chat` fully follow the user's settings in the inline keyboard, meaning this command does not follow any rules in the configuration file (such as the download file type setting). |
| `v1.7.9` | Full support for resumable uploads during uploading, enhancing transfer stability and reliability in poor network conditions. |
| `v1.8.3` | Users can make **more custom settings** to the **software runtime configuration** through **command-line parameters** **before running**. |
| `v1.8.4` | The `/upload` and `/upload_r` commands support `me` and `self` as target channel parameters (when `me` and `self` are used as the target channel parameter, they point to Saved Messages). |
| `v1.8.5` | Supported automatically obtaining and filling system proxy settings; to ensure the "restricted forwarding" feature completes successfully, during **download-then-upload**, the check for whether a link has already been added is **ignored** when creating the download task. |
| `v1.8.7` | Forward messages of type `video`, `photo`, `audio`, `voice`, `GIF`, `document`, `video note`, or `live photo` to the bot to create a download task. |
| `v1.8.8` | Optimized the `/download_chat` command, adding keyword filtering and an include-comment-section option, with support for further matching the comment section of matched messages. |
| `v1.8.9` | Added the `-w`/`--web` command-line parameters for running via a browser; added an automatic reconnection mechanism for network errors. |
| `v1.9.0` | Added a download task progress bar, real-time status updates, and task status buttons. |
| `v1.9.1` | Added `FloodWait` and `FloodPremiumWait` exception handling during downloads; fixed the issue where an expired file reference during download caused all downloading tasks (including the following queue) to fail and the retry mechanism to stop working, and added an automatic retry mechanism for the `FileReferenceExpired` exception. |
| `v1.9.2` | Improved the forwarding method to bypass the restriction on forwarding `Porn` content. |
| `v1.9.3` | Added the `-m`/`--mode` command-line parameters for setting the run mode; added `Docker` support. |
| `v1.9.5` | Removed the "Execute task" and "Cancel task" buttons inside the `/download_chat` filter options to avoid race conditions caused by clicking too quickly. |
| `v1.9.6` | Added the `%CHAT_NAME%` wildcard, filled with the actual **chat name** as the specified path. |
| `v1.9.7` | The `/forward` command now has independent notification logic and its global notifications are removed, resolving unnecessary `FloodWait` caused by frequent notifications when forwarding many messages; optimized the concatenation of invalid chat `ID`s to avoid `FloodWait` from frequent message edits. |
| `v1.9.8` | Added support for downloading the `video_note` (video note) type; adapted bot downloading and forwarding settings for the `video_note` (video note) type. |
| `v1.9.9` | Added support for forwarding `video_note` (video note) messages to create download tasks for the bot. |
| `v2.0.1` | Added support for the `live_photo` (live photo) type; due to a **stack-too-small** overflow issue with `Nuitka`, switched the release build tool from `Nuitka` to `PyInstaller`; added support for forwarding `live_photo` (live photo) messages to create download tasks for the bot, and added the `live_photo` parameter to the `forward_type` configuration item. |
| `v2.0.2` | Added the web panel with download, upload, and listen sections; removed the `tty` terminal solution, deprecated the `-w`/`--web` and `-m`/`--mode` parameters, and added the `-p`/`--port` parameter to specify the panel port; adjusted the link statistics total, so skipped and unsupported download types are no longer counted. |
| `v2.0.3` | Changed the license from `MIT License` to `GPL-3.0-or-later`. |
| `v2.0.8` | `Nuitka` fixed the stack overflow issue in [#4052](https://github.com/Nuitka/Nuitka/issues/4052), so the build tool was switched from `PyInstaller` to `Nuitka`; added forwarding rate limits to `/forward` and `/listen_forward` to mitigate risk control, with `FloodWait` and `FloodPremiumWait` handling for forwarded media groups; automatically handles resource competition caused by duplicate links, avoiding submitting both the full version and the single-file version of the same message link; optimized command performance and stability, and continued to display matched message count statistics after all tasks were assigned. |
| `v2.0.9` | Optimized media group forwarding in `/forward` so media groups are no longer split into separate messages; when any forward type filter is set, it falls back to forwarding one by one. |
| `v2.1.1` | Added the `/auth` command for authorized user management; added web panel features for modifying the configuration, global pause/resume, and a storage section (with data persistence); added save path wildcards; when forwarding falls back to download-then-upload, the original message text and formatting are attached after uploading to the template channel; optimized `me` and `self` parameters: the downloader normalizes them to the current user `ID`, and the bot button-guided mode supports sending `me` and `self` as parameters; optimized the inline keyboard progress bar to track real completion based on task member status; refactored media group packaging to avoid splitting one album into multiple links. |
| `v2.1.2` | When forwarding text messages directly with `/forward` or `/listen_forward`, the original text formatting of the message is preserved. |
| `v2.1.3` | Reworked the notification system to use the web panel notification section, resolving the risk control caused by frequently sending notifications via the bot; created download tasks immediately during retrieval instead of waiting for all messages to be retrieved, added year selection and highlighting of selected dates to the date range, and dynamically adjusted the progress update interval based on the number of messages. |
| `v2.1.4` | Adjusted the handling of bot `Menu` button clicks to guide users step by step when creating tasks; simplified the use of the `/auth` command, which now supports argument-free operation. |
| `v2.1.7` | Added forum topic filtering to the `/download_chat` command with topic toggle filtering, paginated display, and keeping at least one topic enabled. |
| `v2.1.8` | Topic filter buttons are sorted by topic `id` in ascending order, with new "enable all" and "disable all" batch toggles. |
| `v2.2.0` | Fully reworked based on `gettext` to implement internationalization; added QR code login authorization. |
| `v2.2.1` | Adjusted downloads to chunked prefetching to improve download speed, with the theoretical download speed limit being 8 times the original; optimized the keyword filtering of the `/download_chat` command, changing the keyword matching basis to be user-defined — matching can be configured by message title or filename as needed, with independent case-sensitivity toggles, and deprecated the invalid `text` matching; switched the bot interface to rich text display, unifying interface titles, prompts, and display styles, with listen information presented in a table; optimized date filtering; fixed the issue where channel state persisted when no messages matched, preventing creating a new download task for that channel again. |
| `v2.2.3` | Optimized date selection by offering month selection after choosing a year to reduce interaction steps. |
| `v2.2.4` | Added the ability to cancel download and upload tasks in the web panel; added the documentation site and deprecated the `Wiki`; renamed the package from `module` to `trmd`, changing the production startup command from `python main.py` to `python -m trmd`; changed the release archive from `rar` to `zip`; adjusted the source information reference strategy when forwarding messages to create download tasks. |
| `v2.2.5` | Added the web configuration wizard and `Telegram` web login, removing the terminal configuration wizard and login logic along with the `-q`/`--quiet` parameters; added a full configuration page to the web panel that distinguishes real-time effective items from restart-required items with hot-applied download types, and proxy configuration changes now take effect in real time; the configuration wizard automatically enables and switches the proxy source when a system proxy is detected; limited the web panel to a maximum of 20 sessions and added periodic automatic reconnection probing in the `unavailable` state for self-healing; made `links` optional when only `bot_token` is configured, allowing empty `links` and skipping the link content table printout; fixed skipped download tasks remaining in the queue forever when recreated and inaccurate completion counts after media group retries; `max_tasks` values manually modified outside `1`–`10` are now clamped at startup and written back to the configuration file; reworked the documentation site. |
| `v2.2.6` | Optimized the web login interaction experience: after loading the QR code or sending the phone number verification code times out, an Edit configuration button is provided, and after login times out, the configuration can be modified at runtime; added a `KeyboardInterrupt` confirmation mechanism during the web configuration wizard stage; fixed response delays when switching to phone number login during QR code loading, including for the Send code button after entering a correct phone number and for pressing `Change phone number` during the transition after clicking `Send code`; fixed the issue where the lack of timeout waiting during the configuration wizard stage made `KeyboardInterrupt` unresponsive (triggering `KeyboardInterrupt` during the configuration wizard stage had no response and required force-ending the process; after configuration completed, `KeyboardInterrupt` responded again, but on exit the front end displayed "Save failed. Please check your input and try again."). |
