
!!! note
    自版本`≥v1.8.3`起：  
    用户可在**运行前**通过**命令行参数**对**软件运行配置**进行**更多自定义设置**。    



_**设置命令行运行参数**需先在**软件目录**打开**终端**，或**任意位置**打开终端**进入软件目录**（**经常**使用建议**配置环境变量**）。_

**目前支持的**命令行参数用法及解释如下表所示：

| 短参数  |     长参数     |            解释            |
|:----:|:-----------:| :------------------------: |
| `-h` |  `--help`   |          展示帮助          |
| `-v` | `--version` |        展示版本信息        |
| `-q` |  `--quiet`  | 跳过重新配置文件的确认提示 |
| `-c` | `--config`  |   设置用户配置文件的路径   |
| `-s` | `--session` |     设置会话文件的路径     |
| `-t` |  `--temp`   |     设置运行缓存的路径     |
| `-p` |  `--port`   |   设置网页面板的端口   |
| `-l` | `--language` | 设置界面语言 |

_**长参数与短参数最终结果一致。**_

---

## 4.1.参数

#### -h、--help

该参数用于展示帮助。


- 对于生产环境用户（**需要先完成前置步骤**[_“3.0.在生产环境中运行”_](../deployment/source.md)）：

     ```bash
     python3 -m trmd -h
     ```

     ```bash
     python3 -m trmd --help
     ```


- 对于Windows用户：

     ```bash
     TRMD.exe -h
     ```

     ```bash
     TRMD.exe --help
     ```


- 对于Linux用户：

     ```bash
     ./TRMD -h
     ```
    
     ```bash
     ./TRMD --help
     ```

---

#### -v、--version

该参数用于展示版本信息。


- 对于生产环境用户（**需要先完成前置步骤**[_“3.0.在生产环境中运行”_](../deployment/source.md)）：

     ```bash
     TRMD.exe -v
     ```

     ```bash
     TRMD.exe --version
     ```


- 对于Windows用户：

     ```bash
     TRMD.exe -v
     ```

     ```bash
     TRMD.exe --version
     ```


- 对于Linux用户：

     ```bash
     ./TRMD -v
     ```

     ```bash
     ./TRMD --version
     ```

---

#### -q、--quiet

| 使用须知                                         |
| ------------------------------------------------ |
| _1.该参数用于跳过重新配置文件的确认提示。_       |
| _2.用户配置文件缺少必要参数时，指定该参数无效。_ |
| _3.该参数为一次性设置，不记忆。_                 |

- 对于生产环境用户（**需要先完成前置步骤**[_“3.0.在生产环境中运行”_](../deployment/source.md)）：
    
     ```bash
     python3 -m trmd -q
     ```
    
     ```bash
     python3 -m trmd --quiet
     ```
    

- 对于Windows用户：
    
     ```bash
     TRMD.exe -q
     ```
    
     ```bash
     TRMD.exe --quiet
     ```
    

- 对于Linux用户：
    
     ```bash
     ./TRMD -q
     ```
    
     ```bash
     ./TRMD --quiet
     ```

---

#### -c、--config

| 使用须知                                                                                                                                                                                                                |
|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| _1.该参数用于设置用户配置文件的路径。_                                                                                                                                                                                               |
| _2.**该参数旨在解决多个实例（多开）场景下，避免重复部署软件本体而设计的配置分离方案。**_                                                                                                                                                                    |
| _3.该参数需指定一个**符合**[“2.3.配置文件说明（用户配置文件）”](../configuration/user.md)格式规范的文件，**并且后缀名需为`.yaml`**。_ |
| _4.当指定的**文件路径无效**时，将使用软件**默认**设置。_                                                                                                                                                                                  |
| _5.该参数为一次性设置，不记忆。_                                                                                                                                                                                                  |

- 对于生产环境用户（**需要先完成前置步骤**[_“3.0.在生产环境中运行”_](../deployment/source.md)）：

    以`Linux`系统为例（`Winodws`系统同理），此处假设用户配置文件位于`/home/username/files/example.yaml`。

     ```bash
     python3 -m trmd -c /home/username/files/example.yaml
     ```

     ```bash
     python3 -m trmd --config /home/username/files/example.yaml
     ```


- 对于Windows用户：

    此处假设用户配置文件位于`C:\files\example.yaml`。

     ```bash
     TRMD.exe -c C:\files\example.yaml
     ```

     ```bash
     TRMD.exe --config C:\files\example.yaml
     ```


- 对于Linux用户：

    此处假设用户配置文件位于`/home/username/files/example.yaml`。

      ```bash
      ./TRMD -c /home/username/files/example.yaml
      ```

      ```bash
      ./TRMD --config /home/username/files/example.yaml
      ```

---

#### -s、--session

> **⚠️ 版本变更说明**：

| 版本 | 说明 |
| --- | --- |
| `≥v1.8.5` | `-s`、`--session`参数在设置后将被保存到用户配置文件的`session_directory`参数中，下次使用时无需重复指定，除非需要修改该设置。 |
| `≥v2.1.1` | `-s`、`--session`指定的会话目录中会新增`TRMDStorage.db`数据库文件，用于保存网页面板的下载与上传记录，删除或迁移该文件仅影响网页记录，不影响账号登录。 |

| 使用须知                                                                                                      |
|-----------------------------------------------------------------------------------------------------------|
| _1.该参数用于设置会话文件的路径。_                                                                                       |
| _2.软件会在用户登录成功时后，默认在运行目录下生成`sessions`文件夹，用于保存当前账号信息，以便后续快速登录。_                                             |
| _3.**该参数旨在**解决多账号登录场景下需**手动重命名**会话文件的问题，使用该参数用户可通过**直接**指定不同路径，选择对应账号进行登录。_                               |
| _4.该参数需指定一个**文件夹**，可包含已有的`.session`文件，指定为空文件夹或不存在时，登录后将在**该路径自动生成**会话文件。_                                 |
| _5.该参数设置后会被记忆，下次无需重复设置（`≥v1.8.5`）。_                                                                       |
| _6.会话文件夹内除`.session`会话文件外，还会生成`TRMDStorage.db`数据库文件（`≥v2.1.1`），用于保存网页面板的下载与上传记录；删除或迁移该文件仅清空网页记录，不影响账号登录。_ |

- 对于生产环境用户（**需要先完成前置步骤**"[_“3.0.在生产环境中运行”_](../deployment/source.md)）：

    以`Linux`系统为例（`Winodws`系统同理），此处假设会话文件位于`/home/username/files/session`。

     ```bash
     python3 -m trmd -s /home/username/files/session
     ```

     ```
     python3 -m trmd --session /home/username/session
     ```


- 对于Windows用户：

    此处假设会话文件位于`C:\files\session`。

     ```bash
     TRMD.exe -s C:\files\session
     ```

     ```bash
     TRMD.exe --session C:\files\session
     ```


- 对于Linux用户：

    此处假设会话文件位于`/home/username/files/session`。

     ```bash
     ./TRMD -s /home/username/files/session
     ```

     ```bash
     ./TRMD --session /home/username/files/session
     ```

---

#### -t、--temp

> **⚠️ 版本变更说明**：

| 版本 | 说明 |
| --- | --- |
| `≥v1.8.5` | `-t`、`--temp`参数在设置后将被保存到用户配置文件的`temp_directory`参数中，下次使用时无需重复指定，除非需要修改该设置。 |

| 使用须知                                                     |
| ------------------------------------------------------------ |
| _1.该参数用于设置运行缓存的路径。_                           |
| _2.缓存即软件运行过程中，记录**下载和上传**信息的**存储中转站**。_ |
| _3.**断点续传**的实现同样离不开缓存机制的设计，用户可**根据实际需求自定义缓存存放的路径**。_ |
| _4.该参数需指定一个**文件夹**，指定为空文件夹或不存在时，运行时将在**该路径自动生成**生成缓存文件。_ |
| _5.该参数设置后会被记忆，下次无需重复设置（`≥v1.8.5`）。_    |

- 对于生产环境用户（**需要先完成前置步骤**[_“3.0.在生产环境中运行”_](../deployment/source.md)）：
    
    以`Linux`系统为例（`Winodws`系统同理），此处假设缓存文件位于`/home/username/files/temp`。
    
     ```bash
     python3 -m trmd -t /home/username/files/temp
     ```
    
     ```bash
     python3 -m trmd --temp /home/username/temp
     ```
    

- 对于Windows用户：
    
    此处假设缓存文件位于`C:\files\temp`。
    
     ```bash
     TRMD.exe -t C:\files\temp
     ```
    
     ```bash
     TRMD.exe --temp C:\files\temp
     ```
    

- 对于Linux用户：
    
    此处假设缓存文件位于`/home/username/files/temp`。
    
     ```bash
     ./TRMD -t /home/username/files/temp
     ```
    
     ```bash
     ./TRMD --temp /home/username/files/temp
     ```

---

#### -p、--port

| 使用须知                                                         |
|--------------------------------------------------------------|
| _1.网页面板默认启用，通过浏览器查看下载进度。_                                        |
| _2.网页面板会在后台启动网页服务，终端仍可正常操作。_ |
| _3.`Web配置`信息会在运行的终端提供，以便打开网页时输入账号密码。_                          |
| _4.**关闭浏览器窗口不会影响程序运行**，程序退出时面板自动关闭。_                          |
| _5.该参数用于指定网页面板的**端口号**，范围为`0`~`65535`，若不指定，将使用`2921`端口，端口被占用时自动分配。_       |
| _6.该参数为一次性设置，不记忆。_                                           |
  
  - 对于生产环境用户（**需要先完成前置步骤**"[_“3.0.在生产环境中运行”_](../deployment/source.md)）：
  
    此处假设使用`1024`端口。
  
    ```bash
    python3 -m trmd -p 1024
    ```
  
    ```bash
    python3 -m trmd --port 1024
    ```
  

  - 对于Windows用户：
  
    此处假设使用`1024`端口。
  
    ```bash
    TRMD.exe -p 1024
    ```
  
    ```bash
    TRMD.exe --port 1024
    ```
  

  - 对于Linux用户：
  
    此处假设使用`1024`端口。
  
    ```bash
    ./TRMD -p 1024
    ```
  
    ```bash
    ./TRMD --port 1024
    ```

---

#### -l、--language

| 使用须知                                     |
|------------------------------------------|
| _1.该参数用于设置界面语言。_                         |
| _2.不指定时，将检测当前系统语言自动设置。_                  |
| _3.命令行参数优先级大于全局配置文件中的`language`参数。_      |
| _4.该参数设置后会被记忆，下次无需重复设置。_                 |
| _5.目前支持`en_US`、`zh_CN`，其他语言默认使用`en_US`。_ |

  - 对于生产环境用户（**需要先完成前置步骤**"[_“3.0.在生产环境中运行”_](../deployment/source.md)）：

    此处假设使用`zh_CN`语言。

    ```bash
    python3 -m trmd -l zh_CN
    ```

    ```bash
    python3 -m trmd --language zh_CN
    ```


  - 对于Windows用户：

    此处假设使用`zh_CN`语言。

    ```bash
    TRMD.exe -l zh_CN
    ```

    ```bash
    TRMD.exe --language zh_CN
    ```


  - 对于Linux用户：

    此处假设使用`en_US`语言。

    ```bash
    ./TRMD -l en_US
    ```

    ```bash
    ./TRMD --language en_US
    ```
