# User config

## Template

!!! note "Note"
    The user configuration file usually does not need to be configured manually. This section only describes the meaning of each parameter in the global configuration file.  
    The user configuration file automatically generates a `config.yaml` file in the software directory at startup and guides the user through configuring the parameters in detail.  
    When **manually editing** `config.yaml` to modify the configuration, please read the following carefully to understand the meaning of each parameter.  
    Note that the quotes and colons used in the configuration file are half-width, and a space is required after each colon.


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

---

## Parameter description

| Parameter           | Description                                                                                                                                                                                                                                    |
|---------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `api_hash`          | The `api_hash` you applied for (Telegram API credential).                                                                                                                                                                                      |
| `api_id`            | The `api_id` you applied for (Telegram API credential, must be quoted).                                                                                                                                                                        |
| `bot_token`         | Bot token (optional). Without it, the bot feature is unavailable. You can apply for one for free at [BotFather](https://t.me/BotFather).                                                                                                       |
| `download_type`     | Media types to download. See [media types supported by the `download_type` parameter](#media_types_supported_by_the_download_type_parameter).                                                                                                                                              |
| `is_shutdown`       | Whether to shut down automatically on exit. Supports `true` and `false`.                                                                                                                                                                       |
| `links`             | Path to the text file of links (one link per line, no quotes, prepared before running).                                                                                                                                                        |
| `max_retries`       | Task retry counts, including `download` (download task retries) and `upload` (upload task retries).                                                                                                                                            |
| `max_tasks`         | Maximum number of concurrent tasks, including `download` and `upload`.                                                                                                                                                                         |
| `proxy`             | Proxy configuration. See [`proxy` parameter configuration](#proxy_parameter_configuration) for sub-fields. When not using a proxy, set `enable_proxy` to `false` (note that a space must be kept after each colon in key-value pairs, otherwise `YAML` parsing fails). |
| `save_directory`    | Directory where downloaded media is saved (wildcards supported).                                                                                                                                                                               |
| `session_directory` | Directory where sessions are saved (wildcards supported).                                                                                                                                                                                      |
| `temp_directory`    | Directory where temporary files are saved (wildcards supported).                                                                                                                                                                               |

### Media types supported by the `download_type` parameter {#media_types_supported_by_the_download_type_parameter}

| Download type | Description |
| --------------- |----------------------------|
| `video` | Video. |
| `photo` | Photo. |
| `document` | Document. |
| `audio` | Audio. |
| `voice` | Voice message. |
| `animation` | Animation (GIF). |
| `video_note` | Video note. |
| `live_photo` | Live photo (treated as `photo` when unspecified and `photo` is present). |

### `proxy` parameter configuration {#proxy_parameter_configuration}

| Configuration | Description |
| ------------ | ------------------------------------------ |
| `enable_proxy` | Whether to enable the proxy. Supports `true` and `false`. |
| `scheme` | Proxy protocol, such as `socks5` and `http`. |
| `hostname` | Proxy server `IP` or domain name. |
| `port` | Proxy server port. |
| `username` | Proxy authentication username (optional). |
| `password` | Proxy authentication password (optional). |

---

## Wildcard description {#wildcard_description}

!!! note "Note"
    Wildcards allow storage paths to be generated dynamically. `TRMD` automatically replaces wildcards with the corresponding actual values when downloading, enabling automatic classified storage by rules.

### Wildcards supported by `save_directory`

|      Wildcard      |  Meaning  |
|:-------------:|:-----------------------------------------------------------------------------------:|
|  `%CHAT_ID%`  |  Filled with the actual `chat ID` as the specified path.  |
| `%CHAT_NAME%` |  Filled with the actual `chat name` as the specified path.  |
| `%MIME_TYPE%` |  Filled with the actual `file type` as the specified path.  |
| `%MESSAGE_ID%` | Filled with the actual `message ID` as the specified path; a `media group` uses the min-max range of member IDs (for example `123-129`). |
| `%MESSAGE_ID_WITH_ENTITIES%` | Same filling rule as `%MESSAGE_ID%`, and additionally serializes the message text and formatting entities into a `json` file (`{range or ID}_entities.json`) saved to disk. |

### Examples

Example 1:

```text
F:\directory\media\%CHAT_ID%
```

Example 2:

```text
F:\directory\media\%CHAT_NAME%
```

Example 3:

```text
F:\directory\media\%MIME_TYPE%
```

Example 4:

```text
F:\directory\media\%CHAT_NAME%\%CHAT_ID%\%MIME_TYPE%
```

### Version change notes

| Version | Description |
| --- | --- |
| `≥v1.7.4` | Added save path wildcards; the `save_directory` parameter supports wildcards, including `%CHAT_ID%` and `%MIME_TYPE%`. |
| `≥v1.9.6` | Added the `%CHAT_NAME%` wildcard, filled with the actual **chat name** as the specified path. |
| `≥v2.1.1` | Added save path wildcards: added the `%MESSAGE_ID%` wildcard, using the message `id` as the filename for a single message and the range of member `id`s as the filename for a media group; added the `%MESSAGE_ID_WITH_ENTITIES%` wildcard, which serializes the message text and formatting entities into a same-named `entities.json` file on disk, recording the `text` and `text formatting` attached to the corresponding media. |

---
