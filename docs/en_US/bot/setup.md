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

---
