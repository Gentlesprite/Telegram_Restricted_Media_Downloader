# 机器人配置

!!! note
    大部分的使用需求都能通过配置机器人满足：   
    例如需要下载整个频道的内容亦或是监听、转发某个频道，根据实际需求查看对应机器人命令。   
    故可以将`TRMD`部署在`服务器`、`NAS`，无论是`Windows`、`Linux`还是`Docker`。



### 申请教程

1. 前往网站：https://t.me/BotFather 

2. 打开后会**提示**“要打开 Telegram Desktop 吗？”此时**点击**“打开Telegram Desktop”如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_1.png)

    如果没有这个弹窗，说明电脑没有安装**Telegram客户端**，安装后再重试即可。

3. **点击开始**，如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_2.png)

4. 然后在当前**聊天框**中输入`/newbot`后回车，如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_3.png)

    它会回复你`“Alright, a new bot. How are we going to call it? Please choose a name for your bot.”`意思是给机器人取一个名字，如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_4.png)

5. 这个名字是显示名称（display name），并不是唯一识别码，随便设置一下即可，之后可以通过`/setname`命令进行修改。

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_5.png)

6. 接着设置机器人的**唯一名称**。字符串必须以`bot`结尾，比如`HelloWorld_bot`或`HelloWorldbot`都是合法的。如果设置的名字已经被占用需要重新设置。如设置成了`trmd_bot`但是这个名字已经有人使用了，此时会提示`“Sorry, this username is already taken. Please try something different.”`意思是已经被使用了，需要拟定一个**不重复**的，如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_6.png)

    如果结果如**上图**所示，则就代表名字**重复**了，需要**重新拟定**一个。

7. 直到提示你`“Done! Congratulations on your new bot. . .”`如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_7.png)

    如果结果如**上图**所示，则代表`bot_token`申请成功了，箭头指的红框处就是你所申请的`bot_token`，**切记不要泄露给任何人！**

### 使用教程

1. 申请完成后，在软件配置时询问“是否启用「机器人」（需要提供bot_token）？ - 「y|n」（默认n）”选择`y`代表**需要**使用，如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_8.png)

    然后在**上图**箭头所指处填入“申请教程”第7步申请的`bot_token`后回车，即可配置完成。

2. 在一切配置完成，软件启动成功后等待提示“「机器人」启动成功。”，就代表机器人可以使用了，如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_9.png)

3. 在`Telegram`客户端中找到与`BotFather`的对话框，找到“申请教程”第7步对话的位置（或者用你自己的方式找到你的机器人的对话框），如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_10.png)

    然后在**上图**箭头所指处即可**跳转**到机器人对话框。

4. **点击**开始，如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_11.png)

    不出意外，会收到一条来自**机器人**发送的消息，如下图所示：

    ![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_2_12.png)

    **如果没收到**尝试给机器人发送任意命令。

---
