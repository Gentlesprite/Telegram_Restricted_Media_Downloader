# Bot setup

!!! note
    Most usage needs can be met by configuring the bot:   
    For example, to download an entire channel or to monitor and forward a channel, see the corresponding bot command for your actual needs.   
    Therefore, `TRMD` can be deployed on a `server` or `NAS`, whether on `Windows`, `Linux`, or `Docker`.



### Application tutorial

1. Go to the website: https://t.me/BotFather

2. When it opens, it will **prompt** "Open Telegram Desktop?" At this point **click** "Open Telegram Desktop", as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_1.png)

    If this pop-up does not appear, it means the **Telegram client** is not installed on your computer. Install it and try again.

3. **Click Start**, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_2.png)

4. Then type `/newbot` in the current **chat box** and press Enter, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_3.png)

    It will reply `"Alright, a new bot. How are we going to call it? Please choose a name for your bot."`, which means to give the bot a name, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_4.png)

5. This name is the display name, not the unique identifier. Just set any name; you can change it later with the `/setname` command.

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_5.png)

6. Next, set the bot's **unique name**. The string must end with `bot`, for example `HelloWorld_bot` or `HelloWorldbot` are both valid. If the name is already taken, you need to set a different one. For example, if you set it to `trmd_bot` but someone else has already used it, it will prompt `"Sorry, this username is already taken. Please try something different."`, meaning it is already in use and you need to come up with a **unique** one, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_6.png)

    If the result is as shown in the **image above**, it means the name is **duplicated** and you need to **come up with a new one**.

7. Continue until it prompts `"Done! Congratulations on your new bot. . ."`, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_7.png)

    If the result is as shown in the **image above**, it means the `bot_token` was successfully applied for. The `bot_token` you applied for is in the red box indicated by the arrow. **Never share it with anyone!**

### Usage tutorial

1. After applying, during software configuration, when asked "Whether to enable the bot (requires bot_token)? - y|n (default n)", select `y` to **use** it, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_8.png)

    Then fill in the `bot_token` applied for in step 7 of "Application tutorial" at the place indicated by the arrow in the **image above** and press Enter. The configuration is complete.

2. After everything is configured and the software starts successfully, wait for the message "Bot started successfully." Then the bot is ready to use, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_9.png)

3. In the `Telegram` client, find the conversation with `BotFather`, locate the message from step 7 of "Application tutorial" (or find your bot's conversation in your own way), as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_10.png)

    Then click the place indicated by the arrow in the **image above** to **jump** to the bot's conversation.

4. **Click** Start, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_11.png)

    If all goes well, you will receive a message sent by the **bot**, as shown below:

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_12.png)

    **If you do not receive it**, try sending any command to the bot.

5. The commands currently supported by the bot and their usage and explanations are listed below:

    | Command | Usage | Explanation |
    | :----------------- |:----------------------------------------------------------------|:-----------------------------------------------------------------------|
    | `/help` | Just send `/help` to the bot. | Show **available** commands. |
    | `/download` | `/download link1 link2 link3 linkn` or `/download channel_link 1 100` | Assign a **new** download task. Two methods are available (**download specified links** and **range download**; see the notes below for details). |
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

    Other features:

    - (`≥v1.8.7`) Forward messages of type `video`, `photo`, `audio`, `voice`, `GIF`, `document`, `video note`, or `live photo` to the bot to create a download task.
        - This feature is not restricted by the custom download types set by the user. Any supported media type forwarded to the bot will create a download task.
        - This feature only applies to the logged-in user; authorized users cannot use it. It is designed for convenience in daily use. For messages that cannot be forwarded or downloaded, use the corresponding command as needed.
        - When forwarding private chats, saved messages, or messages sent by the logged-in user to the bot, the source message reference cannot be obtained. The link and channel name will point to the bot's private chat box, and each forwarded message is treated as a new message with a new `message ID`. Therefore, duplicate file detection is not supported, and you need to manually manage the same content forwarded multiple times.
        - When the sender information is hidden, the forwarded message cannot be recognized, so no download task is created. To successfully create a download task, do not hide the sender information when forwarding.

---
