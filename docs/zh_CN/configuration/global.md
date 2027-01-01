# 全局配置文件

## 模板

!!! note "注意"
    全局配置文件通常无需自行配置，此处旨在介绍全局配置文件中各参数的含义。  
    部分参数支持通过机器人设置进行修改。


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

## 参数说明

| 参数 | 说明                                                                                                           |
| --- |--------------------------------------------------------------------------------------------------------------|
| `authorized_users` | 通过`/auth`命令设置的记录有权限使用机器人的用户。                                                                                 |
| `console_log_level` | 终端显示的最低日志级别（如`WARNING`）。                                                                                     |
| `export_table` | 运行结束时是否导出统计表，含`count`（控制运行结束时是否导出下载计数统计表）、`link`（控制运行结束时是否导出下载链接统计表）、`upload`（控制运行结束时是否导出上传统计表）。             |
| `file_log_level` | `TRMD_LOG.log`文件中记录的最低日志级别（如`INFO`）。                                                                         |
| `forward_type` | 控制`/listen_forward`与`/forward`命令可转发的文件类型，详见[`forward_type`参数支持转发的媒体类型](#media_types_supported_by_the_forward_type_parameter)。                                        |
| `language` | 控制界面语言，目前支持`en_US`、`zh_CN`，不指定时检测当前系统语言自动设置，其他系统语言默认使用`en_US`，可通过`-l`、`--language`参数设置。                   |
| `notice` | 控制机器人启动时是否向用户发送启动提示（欢迎语）。                                                                                    |
| `upload` | 控制转发时，频道中受保护内容的处理方式，含`delete`（控制频道中受保护内容在下载上传完成后是否删除本地文件，默认关闭）与`download_upload`（控制频道中受保护内容是否回退至下载后上传，默认开启）。 |

### `forward_type`参数支持转发的媒体类型 {#media_types_supported_by_the_forward_type_parameter}

| 下载类型         | 说明                             |
|--------------|--------------------------------|
| `text`       | 文本。                            |
| `video`      | 视频。                            |
| `photo`      | 图片。                            |
| `document`   | 文档。                            |
| `audio`      | 音频。                            |
| `voice`      | 语音。                            |
| `animation`  | 动画（GIF）。                       |
| `video_note` | 视频笔记。                          |
| `live_photo` | 实况照片（未指定且`photo`存在时视为`photo`）。 |

---

## 存放路径

### 对于Windows用户

```text
%APPDATA%/TRMD/.CONFIG.yaml
```

### 对于Linux用户

```text
~/.config/TRMD/.CONFIG.yaml
```

---
