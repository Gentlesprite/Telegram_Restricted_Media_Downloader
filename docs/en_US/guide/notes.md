# Notes

### How to get a link

Right-click the media file you want to save and select **Copy message link**, as shown below:

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_4_1.png)

---

### How to write the content of the links parameter

As shown below, one line represents one link:

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_4_2.png)

---

### Common incorrect ways to write the content of the links parameter

As shown below:

![image](https://raw.githubusercontent.com/Gentlesprite/Telegram_Restricted_Media_Downloader/main/res/2_4_3.png)

---

### Download behavior for private channel links

- The currently logged-in `Telegram` account must be a member of the private channel, otherwise an error will occur and the download will fail.
- This is determined by the `Telegram` server design, and no downloader can bypass it.

---

### Duplicate link issue

#### Problem description

- As shown above, among the submitted download tasks there are multiple links with **the same prefix but different parameters** (such as `?comment`, `?single`, or `?single&comment`).

#### Cause

- When a link contains the `?comment` parameter, the **original message and its comment section** are downloaded automatically.
- If you also submit a link with **the same prefix but without `?comment`**, the **same resource is added to the download queue twice**.
- If the previous task has not finished, submitting the same resource again triggers a **task conflict**, which in turn causes download errors.

#### Solution

- **`≥v2.0.8` automatically handles resource competition caused by duplicate links.**
- **Submit only one complete link** (for example, the version with `?comment`). The system automatically handles the **original content and the comment section**, so there is no need to also submit the parameter-free version.
- **Avoid submitting the same resource more than once**. Make the `t.me/c/<channel>/<message_ID>` part of each link unique to prevent redundant tasks.
- Since these links have exactly the same **channel name** and **message ID**, they actually point to **different forms of the same resource**.
- However, note the functional differences of the following parameters:
    - `?comment` indicates whether to download the **comment section**.
    - `?single` specifies downloading only the single resource corresponding to that message ID in a **media group**.
    - `?single&comment` specifies downloading only the content corresponding to that message ID in the comment section.

---

### Explanation of `Telegram` fields

|                Field                |                     Explanation                     |
| :---------------------------------: | :-------------------------------------------: |
|             `?comment`              |              Link to the **comment section**.              |
|              `?single`              |               **Single** link.                |
|          `?single&comment`          |         **Single** link in the **comment section**.          |
|                `/c`                 |             Link to a **private** channel.              |
|     `https://t.me/TEST/111/666`     |        Link to **topic** `111` of channel `TEST`.        |
| `https://t.me/c/1111111111/333/666` | Link to **topic** `333` of **private** channel `1111111111`. |

#### Link explanation

##### `Telegram` link composition

|  Channel type  |  Link composition  |
| :----------: | :-----------------------------------------------: |
|  Normal channel  |           `https://t.me/channel_name/message_ID`            |
|  Private channel  |    `https://t.me/c/channel_name_(10_digits)/message_ID`     |
|  Topic channel  |        `https://t.me/channel_name/topic_ID/message_ID`        |
| Private topic channel | `https://t.me/c/channel_name_(10_digits)/topic_ID/message_ID` |

##### All `Telegram` link formats

"All" means that if files are **sent together as a group**, given one link, all **files sent together** will be downloaded.

"Media" refers to media of the types you set through the `download_type` parameter in the `config.yaml` file.

| Link | Actual channel name | Message ID | Explanation |
|:----------------------------------------:| :----: |:----:|:--------------------------------------------:|
| `https://t.me/TEST/111`                  | `TEST` | `111` | Download **all media** of this link. |
| `https://t.me/TEST/111?single`           | `TEST` | `111` | Download the **corresponding single media** of this link. |
| `https://t.me/TEST/111?comment=666`      | `TEST` | `111` | Download **all media** of this link and, at the same time, **all media in the comment section** below it (if the link has a comment section; otherwise it is treated as `https://t.me/TEST/111`). |
| `https://t.me/TEST/111?single&comment=666` | `TEST` | `111` | Download the **corresponding single media** in the **comment section** below this link. |
| `https://t.me/c/1111111111/666`          | `-1001111111111` | `666` | Download **all** media of this **private channel** link. |
| `https://t.me/TEST/111/666` | `TEST` | `666` | Download **all** media of this **topic** link. |
| `https://t.me/c/1111111111/333/666` | `-1001111111111` | `666` | Download all media of this **private topic** link. |

---

### How to download files from the comment section

#### When the copied link contains the `?comment` field

Usually you can just copy the link of any message in the comment section.

---

### Explanation of download behavior rules for comment section links

#### Standard link (without `?comment` parameter)

- Only the **message body content** is downloaded (the original message posted directly in the channel or group).
- **The comment section is not included**. Even if the original message has comments, they are not included in the download task.

#### Link with `?comment` parameter

- The **message body + all associated comment section content** is downloaded (the complete conversation structure).
- If the original message has **no comment section** (for example, a channel message or comments are disabled), **only the message body content is downloaded**, consistent with the parameter-free version.

---

#### Recommended format when not downloading the comment section

As shown in the table below:

|  Channel type  |  Link  |
| :----------: | :-------------------------------: |
|  Normal channel  |       https://t.me/xxx/111        |
|  Private channel  |   https://t.me/c/xxxxxxxxxx/111   |
|  Topic channel  |     https://t.me/xxx/xxx/111      |
| Private topic channel | https://t.me/c/xxxxxxxxxx/xxx/111 |

---

### Explanation of download behavior for the `?single` and `?single&comment` parameters

#### Overview of feature changes

Since version `≥v1.5.8`, when a link contains `?single` or `?single&comment`, the system enables **single-file download mode**. This mode is designed and optimized for the following scenarios:

- Solving the **duplicate download problem** in `/listen_download` when listening to files sent together since version `≥1.5.8`.
- When the user only needs to extract a **specific single file** from a media group sent together.
- When the user only needs to download a **single specified media** from the comment section (to avoid waiting a long time for the desired file when there are many media in the comment section).

#### Detailed parameter behavior

|  Parameter format  |  Download scope  |  Use case  |
| :------------------: | :------------------------------------: | :---------------------------: |
|     `xx?single`      |  Download only the **media file corresponding to xx** in the message body  |  Extract a single file from a combined photo/video group  |
| `?single&comment=xx` | Download only the **media file corresponding to xx** in the comment section | Get a single photo/video shared in the comment section |

#### Version compatibility

- This feature **only takes effect in version `≥v1.5.8`**.
- In older versions these parameters may be ignored, resulting in a full content download.

#### Best practice recommendations

##### Single file download

When a message contains multiple media files, appending the `?single` parameter to a standard link precisely gets the first file:

```
https://t.me/c/123456789/123?single
```

##### Single file download from the comment section

To download a file individually from the comment section, use the compound parameter format:

```
https://t.me/c/123456789/123?single&comment=xx
```

##### Parameter mutual exclusion principle

- Avoid submitting both the full version and the single-file version of a link for the same message (`≥v2.0.8` automatically handles resource competition caused by duplicate links).
- Single-file mode and comment-section download mode (`?comment`) cannot be mixed.
