
_**Docker environment configuration file template reference (prerequisite: Docker must be started strictly following the commands provided in the tutorial below):**_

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

Since the `Docker` container's working directory is `/app`, paths in the configuration file should be **paths inside the container**. The actual files are mapped to host directories through the `-v` volume mounts of `docker run`:

| Configuration | Path inside container (write into config) | Corresponding host path |
| --- | --- | --- |
| `save_directory` | `/app/downloads/%CHAT_NAME%/%MIME_TYPE%` | `./downloads/%CHAT_NAME%/%MIME_TYPE%` |
| `session_directory` | `/app/sessions` | `./sessions` |
| `temp_directory` | `/app/temp` | `./temp` |
| `links` | `/app/TRMD/links.txt` | `./config/links.txt` |

- _*Also mount `./form:/app/form` as the program's internal statistics/form export directory (`/app/form`)._
- _*The proxy `hostname` (example `192.168.1.10`) is for reference only. In actual deployment, replace it with the `IP` address of your own proxy server (you can check your LAN `IP` with `ip addr` or `ifconfig`). If the running environment can already access `Telegram` servers directly, the proxy can be disabled: set `enable_proxy` to `false`._

Method 1:

- _Make sure `docker` is installed and the **environment variables** are configured._

- Use `docker` to pull the image from the remote repository. Note that the `TRMD` version must be `≥2.0.2`:

  ```bash
  docker pull gentlesprite/telegram_restricted_media_downloader:latest
  ```

- On first use, you need to enter the container to configure the file:

  ```bash
  docker run -it --rm \
    --name trmd \
    -v ./config:/app/TRMD \
    -v ./sessions:/app/sessions \
    -v ./downloads:/app/downloads \
    -v ./temp:/app/temp \
    -v ./form:/app/form \
    -p 2921:2921 \
    -e TZ=America/New_York \
    -e LANG=en_US.UTF-8 \
    gentlesprite/telegram_restricted_media_downloader:latest \
    python -m trmd --config /app/TRMD/config.yaml --port 2921
  ```

- If you run `docker` through `wsl2` on `Windows`:

  ```bash
  docker run -it --rm --name trmd -v ./config:/app/TRMD -v ./sessions:/app/sessions -v ./downloads:/app/downloads -v ./temp:/app/temp -v ./form:/app/form -p 2921:2921 -e TZ=America/New_York -e LANG=en_US.UTF-8 gentlesprite/telegram_restricted_media_downloader:latest python -m trmd --config /app/TRMD/config.yaml --port 2921
  ```

- If already configured, create and start the container directly:

  ```bash
  docker run -it -d \
    --name trmd \
    -v ./config:/app/TRMD \
    -v ./sessions:/app/sessions \
    -v ./downloads:/app/downloads \
    -v ./temp:/app/temp \
    -v ./form:/app/form \
    -p 2921:2921 \
    -e TZ=America/New_York \
    -e LANG=en_US.UTF-8 \
    gentlesprite/telegram_restricted_media_downloader:latest \
    python -m trmd --config /app/TRMD/config.yaml --port 2921
  ```

- If you run `docker` through `wsl2` on `Windows`:

  ```bash
  docker run -it -d --name trmd -v ./config:/app/TRMD -v ./sessions:/app/sessions -v ./downloads:/app/downloads -v ./temp:/app/temp -v ./form:/app/form -p 2921:2921 -e TZ=America/New_York -e LANG=en_US.UTF-8 gentlesprite/telegram_restricted_media_downloader:latest python -m trmd --config /app/TRMD/config.yaml --port 2921
  ```

Method 2:

- _Make sure `git`, `docker`, and `docker-compose` are installed and the **environment variables** are configured._

- Clone the repository with `git`:

  ```bash
  git clone https://github.com/Gentlesprite/Telegram_Restricted_Media_Downloader.git
  ```

- Enter the project folder:

  ```bash
  cd Telegram_Restricted_Media_Downloader
  ```

- On first use, you need to enter the container to configure the file:

  ```bash
  docker-compose run --rm --service-ports trmd
  ```

- If already configured, create and start the container directly:

  ```bash
  docker-compose up -d
  ```

After starting with either of the above methods, send the `/help` command to the bot in the terminal or in `Telegram` to view the `Web configuration` and access the web panel (including port, account, password, access link, and password-free login link), similar to the table below:

| Property | Value |
|----| ---- |
| Port | `2921` |
| Account | `cLJqKG3b` |
| Password | `AiJaKSObcRCZ` |
| Link | `http://127.0.0.1:2921` |
| Password-free login link | `http://127.0.0.1:2921/login?token=ky96K37u9LsgdRiwWDjAMjRv4cxx3nTb` |

!!! warning
    In the `Docker` environment, the `IP` in the link is the `container IP`, not the `host IP`. Please use the `host IP` plus `port` to access. The `http://127.0.0.1:2921` here is for demonstration only.


_The `account` and `password` are **randomly** generated by the system. Open [http://127.0.0.1:2921](http://127.0.0.1:2921) in your `browser`, enter the `account` and `password` to log in, or click the `password-free login link` to log in._

- **Only when the bot is configured**, you can also send the `/help` command to the bot in `Telegram` to view the above `Web configuration`.
- The web panel uses port `2921` by default. You can specify a custom port with the `-p` and `--port` parameters. When the port is occupied, an available port is assigned automatically.
- The web panel starts the web service in the background, and the terminal remains usable. **Closing the browser window does not affect the program**, and the panel closes automatically when the program exits.
- After the first successful login with the account and password, the panel issues a `Cookie` valid for `30` days to **this browser**, so subsequent visits from this browser remain password-free after the software restarts or is revisited.
- For remote access, check and replace the `ip` address with your public `ip`, and open port `2921` or the `custom` port.

Other commands:

- To view running logs:

  ```bash
  docker logs trmd
  ```

- When **no longer in use**, stop and remove the container:

  ```bash
  docker stop trmd && docker rm trmd
  ```
