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

5. 目前机器人支持的命令用法及解释如下表所示：

    | 命令               | 用法                                                              | 解释                                                                     |
    | :----------------- |:----------------------------------------------------------------|:-----------------------------------------------------------------------|
    | `/help`            | 向机器人发送`/help`即可。                                                | 展示**可用**命令。                                                            |
    | `/download`        | `/download 链接1 链接2 链接3 链接n`或`/download 频道链接 1 100`              | 分配**新的**下载任务，两种方式可选（**指定链接下载**和**范围下载**，具体使用方法请见下方说明）。                 |
    | `/table`           | 向机器人发送`/table`即可。                                               | 查看或导出**当前**下载、上传情况的**统计信息**。                                          |
    | `/forward`         | `/forward https://t.me/A https://t.me/B 1 100`                  | 将**频道A**的消息转发至**频道B**，其中`1`代表`起始ID`，`100`代表截止`ID`。                     |
    | `/exit`            | 向机器人发送`/exit`即可。                                                | **退出**软件。                                                              |
    | `/listen_download` | `/listen_download https://t.me/A https://t.me/B https://t.me/n` | **实时**监听**频道A**、**频道B**和**频道n**的**最新消息**（任意消息）进行下载。                    |
    | `/listen_forward`  | `/listen_forward https://t.me/A https://t.me/B`                 | **实时**监听**频道A**的**最新消息**（任意消息）转发至**频道B**。当**频道A**存在`内容保护限制`时，回退至下载后上传。 |
    | `/listen_info`     | 向机器人发送`/listen_info`即可。                                         | 查看当前已经创建的监听信息。                                                         |
    | `/upload`          | `/upload` `本地文件` `目标频道`                                         | 上传**本地的文件**到**指定频道**。                                                  |
    | `/upload_r`        | `/upload_r 本地文件夹 目标频道`                                          | **递归**上传文件夹（**包含子文件夹**）到**指定频道**。                                      |
    | `/download_chat`   | `/download_chat 频道链接`                                           | 获取**指定频道全部内容**（支持**自定义过滤**）。                              |
    | `/auth`            | `/auth`或`/auth 用户ID`或`/auth @用户名`                               | 添加/移除/查看授权使用机器人的用户，支持用户`ID`或`@用户名`。                                    |

    其他功能：

    - （`≥v1.8.7`）转发`视频`、`图片`、`音频`、`语音`、`GIF`、`文档`、`视频笔记`、`实况图片`类型的消息给机器人，即可创建下载任务。
        - 此项功能不受用户设置的自定义下载类型所限制，任意支持下载的媒体类型，转发到机器人都会创建下载任务。
        - 此项功能仅适用于登录用户，授权用户无法使用，设计为便利用户日常使用，对于无法被转发、下载的消息，请根据实际需求使用对应的命令。
        - 转发私聊、个人收藏夹以及登录用户自己发出的消息到机器人时，无法获取源消息引用，链接与频道名将指向机器人私聊框，转发的每条消息都会视为新消息并生成新的`消息ID`。因此不支持重复文件识别，需手动管理多次转发的相同内容。
        - 隐藏转发者信息时，将无法识别该转发消息，因此不会创建下载任务。若要成功创建下载任务，转发时不能隐藏转发者信息。

---
