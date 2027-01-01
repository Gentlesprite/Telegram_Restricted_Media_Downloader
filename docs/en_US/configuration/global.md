# Global config

## Template

!!! note "Note"
    The global configuration file usually does not need to be configured manually. This section only describes the meaning of each parameter in the global configuration file.  
    Some parameters can be modified through the bot settings.


```yaml
authorized_users: []
console_log_level: WARNING
export_table:
  count: false
  link: false
file_log_level: INFO
forward_type:
  animation: true
  audio: true
  document: true
  photo: true
  text: true
  video: true
  voice: true
  video_note: true
  live_photo: true
language: en_US
notice: false
upload:
  delete: false
  download_upload: true
```

---

## Parameter description

| Parameter | Description |
| --- | --- |
| `authorized_users` | Users authorized to use the bot, recorded via the `/auth` command. |
| `console_log_level` | The minimum log level displayed in the terminal (for example, `WARNING`). |
| `export_table` | Whether to export statistics tables when the program exits. Includes `count` (whether to export the download count table on exit), `link` (whether to export the download link table on exit), and `upload` (whether to export the upload statistics table on exit). |
| `file_log_level` | The minimum log level recorded in the `TRMD_LOG.log` file (for example, `INFO`). |
| `forward_type` | Controls which file types the `/listen_forward` and `/forward` commands can forward. See [media types supported by the `forward_type` parameter](#media_types_supported_by_the_forward_type_parameter). |
| `language` | Controls the interface language. Currently `en_US` and `zh_CN` are supported. If not specified, the system language is detected and set automatically; other system languages default to `en_US`. It can be set with `-l` and `--language`. |
| `notice` | Controls whether the bot sends a startup message (welcome message) to the user when it starts. |
| `upload` | Controls how protected content in a channel is handled when forwarding. Includes `delete` (whether to delete local files after protected content is downloaded and uploaded, disabled by default) and `download_upload` (whether protected content falls back to download-then-upload, enabled by default). |

### Media types supported by the `forward_type` parameter {#media_types_supported_by_the_forward_type_parameter}

| Download type | Description |
|--------------|----------------|
| `text` | Text. |
| `video` | Video. |
| `photo` | Photo. |
| `document` | Document. |
| `audio` | Audio. |
| `voice` | Voice message. |
| `animation` | Animation (GIF). |
| `video_note` | Video note. |
| `live_photo` | Live photo (treated as `photo` when unspecified and `photo` is present). |

---

## Storage path

### For Windows users

```text
%APPDATA%/TRMD/.CONFIG.yaml
```

### For Linux users

```text
~/.config/TRMD/.CONFIG.yaml
```

---
