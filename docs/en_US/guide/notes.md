# Notes

## `Telegram` link description

**How to get each type of link**:

| Link type | How to get |
| --- | --- |
| Normal channel, private channel | Right-click the message in the channel and select `Copy Message Link` |
| Topic channel, private topic channel | Right-click the message inside the topic and select `Copy Message Link` |
| Comment section | Right-click the message in the comment section and select `Copy Message Link` |

**Link composition**:

|  Channel type  |  Link composition  |  Example  |
| :----------: | :-----------------------------------------------: | :-------------------------------: |
|  Normal channel  |           `https://t.me/channel_name/message_ID`            |       https://t.me/xxx/111        |
|  Private channel  |    `https://t.me/c/channel_name_(10_digits)/message_ID`     |   https://t.me/c/xxxxxxxxxx/111   |
|  Topic channel  |        `https://t.me/channel_name/topic_ID/message_ID`        |     https://t.me/xxx/xxx/111      |
| Private topic channel | `https://t.me/c/channel_name_(10_digits)/topic_ID/message_ID` | https://t.me/c/xxxxxxxxxx/xxx/111 |
|  Comment section  |       `https://t.me/channel_name/message_ID?comment=comment_ID`       |   https://t.me/xxx/111?comment=666   |
| Private comment section  |  `https://t.me/c/channel_name_(10_digits)/message_ID?comment=comment_ID`  | https://t.me/c/xxxxxxxxxx/111?comment=666 |

**Fields and behavior**:

| Field | Meaning | Behavior | Example |
| --- | --- | --- | --- |
| None | Standard link | Downloads only the **message body**, without the comment section | `https://t.me/TEST/111` |
| `/c` | **Private** channel | The currently logged-in `Telegram` account must be in the private channel, otherwise the download fails | `https://t.me/c/1111111111/666` |
| `?comment` | **Comment section** | Downloads the **message body** and **all media in the comment section** below the link; without a comment section it behaves like a parameter-free link | `https://t.me/TEST/111?comment=666` |
| `?single` | **Single media** | Downloads only the **single media** corresponding to this message ID | `https://t.me/TEST/111?single` |
| `?single&comment` | **Single media in the comment section** | Downloads only the **single media** corresponding to this message ID in the **comment section** below the link | `https://t.me/TEST/111?single&comment=666` |

*_"All" means that files **sent together as a group** are all downloaded when given one link._

*_"Media" refers to the download types set by the `download_type` parameter in `config.yaml`._

**Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.5.8` | Added the `?single` and `?single&comment` parameters, enabling **single-file download mode** (download only a single media from a media group or the comment section) and fixing duplicate downloads when `/listen_download` listens to files sent together; older versions may ignore these parameters. |
| `≥v2.0.8` | Automatically handles resource competition caused by duplicate links; avoid submitting both the full version and the single-file version of the same message link. |

## Explanation of download behavior for private channel links

The currently logged-in `Telegram` account must be a member of the private channel, otherwise the download will fail.

This is determined by the `Telegram` server design, and no downloader can bypass it.
