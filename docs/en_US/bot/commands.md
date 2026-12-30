# Bot commands

#### /help

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_13.png)

---

#### Menu

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_14.png)

---

#### /download
> **⚠️ Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.6.3` | Full support for resumable downloads during downloading (all upload scenarios supported), enhancing transfer stability and reliability in poor network conditions. |

- Method 1:
    - ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_15.png)
    - As long as a correct download command is sent, the terminal creates the corresponding download task, as shown below:
    - ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_16.png)

- Method 2:

    - This feature was added in version `≥v1.5.1` for range downloading of a **single link**, and requires specifying a **channel link**, **start ID**, and **end ID**:

        ```bash
        # The syntax format is as follows:
        /download channel_link start_ID end_ID
        # Example:
        /download https://t.me/test 1 500
        # Means download media from https://t.me/test with message ID=1 through end ID=500.
        ```

---

#### /table

Note that this table shows **real-time status**, not the **final** download **result**. Each time you use it, it updates according to the **current** download records.

The usage of the **link statistics table** is shown below:

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_17.png)

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_18.png)

**Note**: Due to early code design flaws, the **link statistics table** is a feature added later:

- The **link statistics table** only counts **all supported types** and does **not only count** the types **currently selected** by the user.

- For **comment section media**, the **link statistics table** has a **total count error**, manifesting as a **total** of `1` that is **less than** the current **download count** and a **completion rate** `>>100%` (this issue was fixed in `≥v1.5.9`).

- When the user has **not selected** to download **all supported types**, after the **selected types** finish downloading (or after sending the **link statistics table** via the bot), even though all files of the user-specified types have been downloaded, a `completion rate` that is not `100%` in the **link statistics table** means the link still has other file types not specified by the user. This is normal (this issue was adjusted in `≥v2.0.2`: download types defined as skipped in bot settings or the configuration file, and unsupported download types, are no longer counted in the total).
    
- Since version `≥v1.6.5`, the **export table** feature is supported. Through this command you can control **whether** to **export a specified type of table** after exiting.

The usage of the **count statistics table** is shown below:

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_19.png)

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_20.png)

---

#### /forward

> **⚠️ Note:**  
> Whether a message can be forwarded depends on whether the channel has `Restrict saving content` enabled.  
> If it **cannot be forwarded**, the **bot** provides a **download button** and a **download-then-upload button (`≥v1.6.7`)** in the **chat box**.  

> **⚠️ Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.6.9` | `/forward` supports filtering forward types. It can be changed through `[Help page]` -> `[Settings]` -> `[Forward settings]`. |
| `≥v1.7.5` | To ensure the "restricted forwarding" feature completes successfully, during **download-then-upload**, the download type restrictions set in the configuration file are **ignored** when creating the download task. At this time (in the "restricted forwarding" case), the `/forward` command **cannot filter types** according to `[Forward settings]`. |
| `≥v1.8.5` | To ensure the "restricted forwarding" feature completes successfully, during **download-then-upload**, the check for whether a link has been added twice is **ignored** when creating the download task. |

- Forward message syntax:
    ```bash
    /forward channel_A channel_B start_ID end_ID
    ```

- Example:

    - This example means forwarding messages in **channel** `https://t.me/test` from `message ID=1` to `end ID=500` to **channel** `https://t.me/test2`.

    ```bash
    /forward https://t.me/test https://t.me/test2 1 500
    ```

- Forward to Saved Messages (either command is fine):

    - Method 1, use `me` or `self` to point to Saved Messages (either command is fine):

        ```bash
        /forward https://t.me/test me 1 500
        ```

        ```bash
        /forward https://t.me/test self 1 500
        ```

    - Method 2, use `https://t.me/username`:

        - The username is the string after @ in your personal account information. The user must set it manually in advance, otherwise this method cannot be used.
        - For example, by checking personal information, you learn the currently set username is `@developer`. Then the link pointing to the individual is `https://t.me/developer`.

        ```bash
        /forward https://t.me/test https://t.me/developer 1 500
        ```

    - Whether using method 1 or method 2, it means forwarding messages in **channel** `https://t.me/test` from `message ID=1` to end `ID=500` to **Saved Messages**.

- Forward content from Saved Messages to any channel:

    - Method 1:

        ```bash
        /forward me https://t.me/test 1 500
        ```

    - Method 2:

        ```bash
        /forward https://t.me/developer me 1 500
        ```

    - Whether using method 1 or method 2, it means forwarding messages in **Saved Messages** from `message ID=1` to end `ID=500` to **channel** `https://t.me/test`.


---

#### /exit

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_21.png)

---

#### /listen_download

- `/listen_download` is used for listen-and-download, monitoring the latest messages (any message) of a specified channel in real time and downloading them.
    - After the user sends a correct listen command, a success message from the bot is received.
    - When the monitored channel has downloadable content, a download command is automatically sent.

##### Register listen-and-download

```bash
/listen_download https://t.me/A
```

##### Cancel listen-and-download

###### Cancellation method

_Send the command used to create the listen to the bot again, and the bot will provide an inline keyboard for canceling the listen. Click to confirm._

**_At the same time, you can also cancel listen-and-download through the button provided in the `Listen` section of the `web panel` (≥v2.0.2)._**

```bash
/listen_download https://t.me/A
```

##### Register multiple listen-and-download tasks

```bash
/listen_download https://t.me/A https://t.me/B https://t.me/n
```

##### Cancel multiple listen-and-download tasks

```bash
/listen_download https://t.me/A https://t.me/B https://t.me/n
```

---

#### /listen_forward

> **⚠️ Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.6.7` | When "restricted forwarding" is detected, the "download-then-upload" method is used automatically (enabled by **default**). After **download and upload complete**, you can choose **whether to delete local files** (disabled by **default**). This can be changed through `[Help page]` -> `[Settings]` -> `[Upload settings]`. |
| `≥v1.6.9` | `/listen_forward` supports filtering forward types. It can be changed through `[Help page]` -> `[Settings]` -> `[Forward settings]`. |
| `≥v1.7.5` | To ensure the "restricted forwarding" feature completes successfully, the download type restrictions set in the configuration file are **ignored** when creating the download task during **download-then-upload**. |
| `≥v1.8.5` | To ensure the "restricted forwarding" feature completes successfully, the check for whether a link has been added twice is **ignored** when creating the download task during **download-then-upload**. |

- `/listen_forward` is used for listen-and-forward, monitoring the latest messages (any message) of a specified channel in real time and forwarding them.
    - Like the `/forward` command, whether a message can be forwarded depends on whether the channel has `Restrict saving content` enabled.
    - But since `≥v1.6.7`, "forwarding" can be done through download-then-upload.
    - After the user sends a correct listen command, a success message from the bot is received.
    - When the monitored channel has **any** new content, it is automatically forwarded to the channel specified by the user.

##### Listen behavior notes

- **Channel exclusivity principle:**
    - Each channel can have only one listen mode active **at the same time** (download or forward).
    - For the `/listen_forward` command, "same channel" specifically refers to the **monitored source channel**.
    - The forward target channel is **not subject to this restriction** and can still have a download task created through `/listen_download`.
- **Operation restrictions:**
    - When `channel A` is listen-forwarding `channel B`:
        - You can **simultaneously** set up listen-and-download on `channel B`.
        - But listen-and-download on `channel B` does not respond to listen-and-forward from `channel A`.
- **Listen switching process:**
    - You must first cancel the existing listen through the **same command** (the command used to register the listen).
    - Then you can create a **new listen** event.

##### Register listen-and-forward

```bash
/listen_forward https://t.me/A https://t.me/B
```

##### Cancel listen-and-forward

###### Cancellation method

_Send the command used to create the listen to the bot again, and the bot will provide an inline keyboard for canceling the listen. Click to confirm._

**_At the same time, you can also cancel listen-and-forward through the button provided in the `Listen` section of the `web panel` (≥v2.0.2)._**

```bash
/listen_forward https://t.me/A https://t.me/B
```

---

#### /listen_info

- `/listen_info` is used to view the **listen information** currently created. **Just send it directly**:

    ```bash
    /listen_info
    ```

---

#### /upload
> **⚠️ Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.7.9` | Full support for resumable uploads during uploading (all upload scenarios supported), enhancing transfer stability and reliability in poor network conditions. |
| `≥v1.8.4` | The `/upload` command supports `me` and `self` as target channel parameters (when `me` and `self` are used as the target channel parameter, they point to Saved Messages). |

- `/upload` is used to upload local files to a specified channel.

    - Folders are supported (when the specified path is a folder and the version is ≥v1.7.1).
    - _When the specified path is a **folder**, **all** files in the specified folder will be uploaded._

- Upload file syntax:

    ```bash
    /upload local_file_or_folder target_channel
    ```

##### Notes

`Telegram` sets **explicit limits** on the size of a **single uploaded file**:

- **Free users**: the maximum size of a **single file** is `2000 MiB` (about 2 GB).
- **Premium users (Telegram Premium)**: the maximum size of a **single file** is `4000 MiB` (about 4 GB).

##### For Windows users
###### Upload one file
```bash
/upload C:\files\video.mp4 https://t.me/test
```
###### Upload one folder
_Version must be `≥v1.7.1`._
```bash
/upload C:\files https://t.me/test
```
##### For Linux users
###### Upload one file
```
/upload /home/username/files/video.mp4 https://t.me/test
```
###### Upload one folder
_Version must be `≥v1.7.1`._
```
/upload /home/username/files https://t.me/test
```

---

#### /upload_r
> **⚠️ Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.8.4` | The `/upload_r` command supports `me` and `self` as target channel parameters (when `me` and `self` are used as the target channel parameter, they point to Saved Messages). |

- The `/upload_r` command is an extended version of `/upload`, designed for **batch file upload** scenarios. It supports recursively processing directory structures. Unlike `/upload`:

    - The `/upload_r` command takes a **folder path** as its second parameter and automatically **traverses that directory** and **all its subdirectories** for files.

        ```bash
        /upload_r C:\files https://t.me/test
        ```

    - When the **second parameter** is a **file path**, it automatically switches to `/upload`'s single-file upload mode.

        ```bash
        /upload_r C:\files\video.mp4 https://t.me/test
        ```

        ```bash
        /upload C:\files\video.mp4 https://t.me/test
        ```

        _The two commands above are functionally equivalent. The system automatically detects the file type and applies the corresponding upload strategy._

---

#### /download_chat

- `/download_chat` downloads a specified channel.

    - Unlike `/download`, `/download_chat` supports custom content filtering through the inline keyboard sent by the bot.
    - **This command supports downloading conversations whose specific request links cannot be copied.**
    - After using this command, you need to **operate the inline keyboard in the bot's reply** to set filters, execute the task, or cancel it.
    - Note that a new `/download_chat` command cannot be started to create a download task before the previous `/download_chat` command task has been executed or canceled.
    - Since version `≥v1.7.5`, the filter conditions of download tasks created by `/download_chat` fully follow the user's settings in the inline keyboard, meaning this command does not follow any rules in the configuration file (such as the download file type setting).

- Currently supported filter methods:

|  Filter method  |  Default value  |
| :--------: |:------------------------------------------------:|
|  Date range  |  `Send date of the first message` ~ `send date of the last message`  |
|  File type  | `Video`, `photo`, `document`, `audio`, `voice`, `animation (GIF)`, `video note`, `live photo` |
| Matching keyword |                     &ndash;                      |
| Include comment section |                       `Off`                        |
| Include topics |  For channels with `topics enabled`, an `include topics` button is shown. By default all fetched topics are included and can be individually turned off to filter   |

- Download specified channel syntax:

    ```bash
    /download_chat channel_link
    ```

    - After sending the command, you can **set filters as needed** (optional).

    - After setting, you must **manually click** "Execute task" or "Cancel task" to continue or terminate the process. Otherwise the command will **remain in a waiting state and block new `/download_chat` commands.**

- Download conversation media between a user and the bot:

    Conversations between a user and the bot cannot have their specific request links copied, so this method solves cases where forwarding or downloading is prohibited in some user-bot conversations.

    - First get the bot's username. Click the bot's name in the chat dialog to view its username. Here we assume the bot's name is `@developer_bot`.

    - Compose the bot's request link as `https://t.me/developer_bot`.

        ```bash
        /download_chat https://t.me/developer_bot
        ```

- Download Saved Messages (either command is fine):

    - Method 1 (either command is fine):

        ```bash
        /download_chat me
        ```

        ```bash
        /download_chat self
        ```

    - Method 2:

        - First get the username. Here we assume the username has been set. View the username in personal information as `@developer`.
        - Compose the Saved Messages request link as `https://t.me/developer`.

        ```bash
        /download_chat https://t.me/developer
        ```

- Since version `≥v1.8.8`, the `/download_chat` command adds downloading by matching keywords. Keyword matching notes:
    - This command filters and downloads conversation content containing the set keywords based on the message's `text` and `caption` information.
    - After using this command, click [`🔑Set matching keywords`]. At this point, the bot enters keyword-receiving mode.
    - Keywords can be one or more. When there are multiple keywords, separate them with spaces, for example:

        `My favorites`

        `Study materials health nutrition`

    - When the user sends an already-added keyword again, the bot provides a [`⌨️inline keyboard`] button to [`🗑️remove`] or [`👁️‍🗨️ignore`] that keyword.
    - When multiple identical already-added keywords are sent in the same period, only the first one triggers the remove option, and subsequent duplicates do not trigger again.
    - In the [`🔑Set matching keywords`] interface:
        - Clicking [`✅Confirm keywords`] adds all set keywords.
        - Clicking [`❌Cancel`] clears all set keywords.
        - Clicking [`🔙Back`] does nothing and only returns to the main page.

- Including comment section settings:
    - Comment section switch:
        - Disabled by default.
        - When enabled, the button state is [`✅Include comment section`]. For matched messages, if a comment section module exists, the comment section is further matched.
        - When disabled, the button state is [`❌Include comment section`]. For matched messages, if a comment section module exists, the comment section content is ignored.
    - Comment section feature applicability:
        - Some platform channels have a comment section module below messages. This feature is an optional extension. Users decide whether to fetch comment section content based on their actual needs.
        Comment section matching and filtering rules:
        - With include comment section enabled, even if a message is filtered out by `media type` and not downloaded, **as long as the message has a comment section**, its comments are still fetched (`≥v2.0.8`).
        - **The comment section filter follows only the `media type` specified by the user in this task as the filter condition. All other filter conditions are ignored (such as date).**
    - Task processing timeliness:
        - With include comment section enabled, the comment sections of matched messages need to be read. When there are many messages, the time from task creation to completion may be longer, so please wait patiently.

- Since version `≥v2.1.7`, the `/download_chat` command adds downloading by including topics. Including topics notes:
    - The `include topics` option only takes effect for channels with `topics enabled`. Normal channels do not have a topic structure and will not show this option.
    - For channels with `topics enabled`, all topic content is downloaded by default, consistent with `≤v2.1.7` behavior, but older versions lack the ability to filter individual topics.
    - Click the [`🗂️Include topics`] button to enter the topics panel. Each topic is shown as [`✅topic name`] / [`❌topic name`], and clicking toggles inclusion or filtering.
    - A topic in [`❌topic name`] state has all its messages filtered during download (determined by the message's `message_thread_id (topic id)`).

---

#### /auth

> **⚠️ Permission notes**:
> The `/auth` command is **root-only** (`root` is the logged-in user). A non-`root` user sending this command will receive the message "This command is only available to root".

- `/auth` is used to manage **users authorized to use the bot**. It supports adding authorization by `user ID` or `@username`, and supports viewing and removing authorized users.

- View the currently authorized user list (send directly without any parameters):

    ```bash
    /auth
    ```

- Add an authorized user (`root` adds by specifying `user ID` or `@username`):

    ```bash
    /auth 1234567890
    ```

    ```bash
    /auth @username
    ```

- Remove an authorized user: go to the bot menu `[🔐Authorized users]` -> `[🔑Add/remove authorized users]`, and click the corresponding [`🗑️Remove authorization`] inline button in the authorized user list to remove.
