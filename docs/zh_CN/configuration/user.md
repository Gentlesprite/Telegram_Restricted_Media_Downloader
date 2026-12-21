
### 用户配置文件

!!! note
    用户配置文件通常无需自行配置，此处旨在介绍全局配置文件中各参数的含义。  
    用户配置文件会在软件启动时自动在软件目录下生成`config.yaml`文件，并详细地引导用户配置参数。  
    **手动编辑**`config.yaml`对配置进行修改时，请仔细阅读下面内容理解各参数含义。  
    需注意配置文件使用的引号、冒号均为半角，冒号后需有一个空格。  


```yaml
api_hash: xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
api_id: 'xxxxxxxx'
bot_token: 123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
download_type:
  - video
  - photo
  - document
  - audio
  - voice
  - animation
  - video_note
  - live_photo
is_shutdown: true
links: D:\path\where\your\link\files\save\content.txt
max_retries:
  download: 5
  upload: 3
max_tasks:
  download: 3
  upload: 3
proxy:
  enable_proxy: true
  hostname: 127.0.0.1
  scheme: socks5
  port: 10808
  username: null
  password: null
save_directory: F:\directory\media\where\you\save
session_directory: F:\directory\session\where\you\save
temp_directory: F:\directory\temp\where\you\save
```

#### 参数说明

| 参数 | 说明                                                                                                                                                                                                                                          |
| --- |---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `api_hash` | 申请的`api_hash`（Telegram API 凭据）。                                                                                                                                                                                                             |
| `api_id` | 申请的`api_id`（Telegram API 凭据，需加引号）。                                                                                                                                                                                                          |
| `bot_token` | 机器人令牌（选填）；不填则无法使用机器人功能，可前往[BotFather](https://t.me/BotFather)免费申请。                                                                                                                                                                          |
| `download_type` | 需要下载的媒体类型，详见`download_type`参数支持下载的媒体类型表。                                                                                                                                                                                                      |
| `is_shutdown` | 下载完成后是否自动关机，支持`true`、`false`。                                                                                                                                                                                                               |
| `links` | 链接地址文本文件路径（一个链接一行，不要加引号，运行前准备好）。                                                                                                                                                                                                            |
| `max_retries` | 任务重试次数，含`download`（下载任务重试次数）与`upload`（上传任务重试次数）。                                                                                                                                                                                            |
| `max_tasks` | 最大并发任务数，含`download`与`upload`。                                                                                                                                                                                                               |
| `proxy` | 代理配置，子字段详见`proxy`参数配置项表；不使用代理时请将`enable_proxy`设为`false`（注意键值间冒号后需保留空格，否则`YAML`解析报错）。 |
| `save_directory` | 下载媒体保存目录（支持通配符）。                                                                                                                                                                                                                            |
| `session_directory` | 会话保存目录（支持通配符）。                                                                                                                                                                                                                              |
| `temp_directory` | 缓存保存目录（支持通配符）。                                                                                                                                                                                                                              |

##### `download_type`参数支持下载的媒体类型

| 下载类型        | 说明                         |
| --------------- |----------------------------|
| `video`         | 视频。                        |
| `photo`         | 图片。                        |
| `document`      | 文档。                        |
| `audio`         | 音频。                        |
| `voice`         | 语音。                        |
| `animation`     | 动画（GIF）。                   |
| `video_note`    | 视频笔记。                      |
| `live_photo`    | 实况照片（未指定且`photo`存在时视为`photo`）。 |

##### `proxy`参数配置项

| 配置项       | 说明                                       |
| ------------ | ------------------------------------------ |
| `enable_proxy` | 是否启用代理，支持`true`、`false`。          |
| `scheme`      | 代理协议，如`socks5`、`http`。               |
| `hostname`    | 代理服务器`IP`或域名。                       |
| `port`        | 代理服务器端口。                             |
| `username`    | 代理认证用户名（选填）。                     |
| `password`    | 代理认证密码（选填）。                       |

### 通配符说明

自版本`≥v1.7.4`起，`save_directory`参数将支持通配符，通配符允许用户动态生成存储路径。系统会在下载时自动将通配符替换为对应的实际值，实现按规则自动分类存储。

- 目前`save_directory`支持的通配符如下表所示：
  
|      通配符      |                                         意义                                          |
|:-------------:|:-----------------------------------------------------------------------------------:|
|  `%CHAT_ID%`  |                                 以实际`频道ID`作为指定路径填充。                                  |
| `%CHAT_NAME%` |                             以实际`频道名`作为指定路径填充（≥v1.9.6）。                              |
| `%MIME_TYPE%` |                                 以实际`文件类型`作为指定路径填充。                                  |
| `%MESSAGE_ID%` |             以实际`消息ID`作为指定路径填充（≥v2.1.1）；`媒体组`使用成员ID最小-最大区间（如`123-129`）。              |
| `%MESSAGE_ID_WITH_ENTITIES%` | 同`%MESSAGE_ID%`填充规则，并额外将消息文本与格式化实体序列化为`json`文件（`{区间或ID}_entities.json`）落盘（≥v2.1.1）。 |

- 用法示例1：

  ```bash
  F:\directory\media\%CHAT_ID%
  ```

- 用法示例2（≥v1.9.6）：

  ```bash
  F:\directory\media\%CHAT_NAME%
  ```
- 用法示例3：

  ```bash
  F:\directory\media\%MIME_TYPE%
  ```

- 用法示例4：

  ```bash
  F:\directory\media\%CHAT_NAME%\%CHAT_ID%\%MIME_TYPE%
  ```
