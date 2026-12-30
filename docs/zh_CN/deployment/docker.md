# Docker运行

_**Docker环境运行配置文件模板参考（前提：需完全按照后续教程提供的命令启动Docker）：**_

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
is_shutdown: false
links: /app/TRMD/links.txt
max_retries:
  download: 5
  upload: 3
max_tasks:
  download: 3
  upload: 3
proxy:
  enable_proxy: true
  hostname: 192.168.1.10
  scheme: socks5
  port: 10808
  username: null
  password: null
save_directory: /app/downloads/%CHAT_NAME%/%MIME_TYPE%
session_directory: /app/sessions
temp_directory: /app/temp
```

由于`Docker`容器的工作目录为`/app`，配置文件中的路径应填写**容器内路径**，实际文件通过`docker run`的`-v`卷挂载映射至宿主机目录：

| 配置项 | 容器内路径（写入配置） | 对应的主机路径 |
| --- | --- | --- |
| `save_directory` | `/app/downloads/%CHAT_NAME%/%MIME_TYPE%` | `./downloads/%CHAT_NAME%/%MIME_TYPE%` |
| `session_directory` | `/app/sessions` | `./sessions` |
| `temp_directory` | `/app/temp` | `./temp` |
| `links` | `/app/TRMD/links.txt` | `./config/links.txt` |

- _*另挂载`./form:/app/form`为程序内部统计/表单导出目录（`/app/form`）。_
- _*代理`hostname`（示例`192.168.1.10`）仅作为参考，实际部署时需替换为各自代理服务器的`ip`地址（可通过`ip addr`或`ifconfig`查看本机局域网`IP`）。若运行环境已可直接访问`Telegram`服务器，则可不启用代理：将`enable_proxy`设为`false`。_

方式1：

- _确保`docker`已安装并配置**环境变量。**_

- 使用`docker`从远程仓库拉取镜像，注意`TRMD`版本需要`≥2.0.2`：

  ```bash
  docker pull gentlesprite/telegram_restricted_media_downloader:latest
  ```

- 创建并启动容器：

  ```bash
  docker run -it -d \
    --name trmd \
    -v ./config:/app/TRMD \
    -v ./sessions:/app/sessions \
    -v ./downloads:/app/downloads \
    -v ./temp:/app/temp \
    -v ./form:/app/form \
    -p 2921:2921 \
    -e TZ=Asia/Shanghai \
    -e LANG=zh_CN.UTF-8 \
    gentlesprite/telegram_restricted_media_downloader:latest \
    python -m trmd --config /app/TRMD/config.yaml --port 2921
  ```

- 如果是通过`Windows`使用`wsl2`运行`docker`：

  ```bash
  docker run -it -d --name trmd -v ./config:/app/TRMD -v ./sessions:/app/sessions -v ./downloads:/app/downloads -v ./temp:/app/temp -v ./form:/app/form -p 2921:2921 -e TZ=Asia/Shanghai -e LANG=zh_CN.UTF-8 gentlesprite/telegram_restricted_media_downloader:latest python -m trmd --config /app/TRMD/config.yaml --port 2921
  ```

方式2：

- _确保`git`、`docker`、`docker-compose`已安装并配置**环境变量。**_

- 使用`git`克隆仓库：

  ```bash
  git clone https://github.com/Gentlesprite/Telegram_Restricted_Media_Downloader.git
  ```

- 进入项目文件夹：

  ```bash
  cd Telegram_Restricted_Media_Downloader
  ```

- 创建并启动容器：

  ```bash
  docker-compose up -d
  ```

以上两种方式启动后，通过在终端或在`Telegram`中向机器人发送`/help`命令查看`Web配置`以访问网页面板（包含端口、账号、密码、访问链接与免密登录链接），类似下表：

| 属性 | 内容 |
|----| ---- |
| 端口 | `2921` |
| 账号 | `cLJqKG3b` |
| 密码 | `AiJaKSObcRCZ` |
| 链接 | `http://127.0.0.1:2921` |
| 免密登录链接 | `http://127.0.0.1:2921/login?token=ky96K37u9LsgdRiwWDjAMjRv4cxx3nTb` |

!!! warning
    `Docker`环境下链接中的`IP`为`容器IP`并非`宿主机IP`，请使用`宿主机IP`加`端口`访问，此处的`http://127.0.0.1:2921`仅作为演示。


_`账号`、`密码`由系统`随机`生成，使用`浏览器`打开[http://127.0.0.1:2921](http://127.0.0.1:2921)网页输入`账号`、`密码`即可登录，亦可点击`免密登录链接`登录。_

- **仅在已配置机器人的情况下**，也可在`Telegram`中向机器人发送`/help`命令查看上述`Web配置`。
- 网页面板默认使用`2921`端口，可通过`-p`、`--port`参数指定自定义端口，端口被占用时自动分配可用端口。
- 网页面板在后台启动网页服务，终端仍可正常操作；**关闭浏览器窗口不会影响程序运行**，程序退出时面板自动关闭。
- 首次通过账号密码登录成功后，面板会向**此浏览器**下发一个有效期`30`天的`Cookie`，使用此浏览器的访问行为在软件重启或重新访问后依然免密。
- 如需远程访问，请自行查看并替换`ip`地址为公网`ip`，并开放`2921`或`自定义`的端口。

其他命令：

- 查看运行日志：

  ```bash
  docker logs trmd
  ```

- 下次使用时，启动已停止的容器：

  ```bash
  docker start trmd
  ```

  _*`trmd`为创建容器时`--name trmd`或`container_name: trmd`指定的容器名。_

- 停止容器：

  ```bash
  docker stop trmd
  ```

- 删除容器：

  ```bash
  docker rm trmd
  ```

  _*删除容器后下次需重新执行上方方式1或方式2的创建命令；配置文件、下载与会话数据保存在挂载目录中，不会随容器删除而丢失。_

- 更新镜像：

  方式1：

  _*如果旧容器存在，先停止并删除：_

  ```bash
  docker stop trmd && docker rm trmd
  ```

  _拉取最新镜像：_

  ```bash
  docker pull gentlesprite/telegram_restricted_media_downloader:latest
  ```

  _创建并启动容器：_

  ```bash
  docker run -it -d \
    --name trmd \
    -v ./config:/app/TRMD \
    -v ./sessions:/app/sessions \
    -v ./downloads:/app/downloads \
    -v ./temp:/app/temp \
    -v ./form:/app/form \
    -p 2921:2921 \
    -e TZ=Asia/Shanghai \
    -e LANG=zh_CN.UTF-8 \
    gentlesprite/telegram_restricted_media_downloader:latest \
    python -m trmd --config /app/TRMD/config.yaml --port 2921
  ```

  方式2：

  _*同步仓库（推荐）：_

  ```bash
  git pull
  ```

  _*如果过程中产生冲突，需自行解决。_

  _拉取最新镜像：_

  ```bash
  docker-compose pull
  ```

  _创建并启动容器：_

  ```bash
  docker-compose up -d
  ```
