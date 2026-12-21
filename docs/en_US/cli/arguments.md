
!!! note
    Since version `≥v1.8.3`:  
    Users can make **more custom settings** to the **software runtime configuration** through **command-line parameters** **before running**.



_**Setting command-line parameters** requires opening a **terminal** in the **software directory**, or opening a terminal **anywhere** and **entering the software directory** (if used **frequently**, it is recommended to **configure environment variables**)._

**Currently supported** command-line parameters, their usage, and explanations are listed below:

| Short option | Long option | Explanation |
|:----:|:-----------:| :------------------------: |
| `-h` |  `--help`   |          Show help          |
| `-v` | `--version` |        Show version information        |
| `-q` |  `--quiet`  | Skip the confirmation prompt for reconfiguring the file |
| `-c` | `--config`  |   Set the path of the user configuration file   |
| `-s` | `--session` |     Set the path of the session file     |
| `-t` |  `--temp`   |     Set the path of the runtime cache     |
| `-p` |  `--port`   |   Set the port of the web panel   |
| `-l` | `--language` | Set the interface language |

_**Long options and short options produce the same final result.**_

---

## 4.1. Parameters

#### -h, --help

This parameter is used to show help.


- For production environment users (**the prerequisites must be completed first** [_"3.0. Running in a Production Environment"_](../deployment/source.md)):

     ```bash
     python3 -m trmd -h
     ```

     ```bash
     python3 -m trmd --help
     ```


- For Windows users:

     ```bash
     TRMD.exe -h
     ```

     ```bash
     TRMD.exe --help
     ```


- For Linux users:

     ```bash
     ./TRMD -h
     ```
    
     ```bash
     ./TRMD --help
     ```

---

#### -v, --version

This parameter is used to show version information.


- For production environment users (**the prerequisites must be completed first** [_"3.0. Running in a Production Environment"_](../deployment/source.md)):

     ```bash
     TRMD.exe -v
     ```

     ```bash
     TRMD.exe --version
     ```


- For Windows users:

     ```bash
     TRMD.exe -v
     ```

     ```bash
     TRMD.exe --version
     ```


- For Linux users:

     ```bash
     ./TRMD -v
     ```

     ```bash
     ./TRMD --version
     ```

---

#### -q, --quiet

| Usage notes |
| ------------------------------------------------ |
| _1. This parameter is used to skip the confirmation prompt for reconfiguring the file._ |
| _2. This parameter has no effect when the user configuration file is missing required parameters._ |
| _3. This parameter is a one-time setting and is not remembered._ |

- For production environment users (**the prerequisites must be completed first** [_"3.0. Running in a Production Environment"_](../deployment/source.md)):
    
     ```bash
     python3 -m trmd -q
     ```
    
     ```bash
     python3 -m trmd --quiet
     ```
    

- For Windows users:
    
     ```bash
     TRMD.exe -q
     ```
    
     ```bash
     TRMD.exe --quiet
     ```
    

- For Linux users:
    
     ```bash
     ./TRMD -q
     ```
    
     ```bash
     ./TRMD --quiet
     ```

---

#### -c, --config

| Usage notes |
|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| _1. This parameter is used to set the path of the user configuration file._ |
| _2. **This parameter is a configuration separation scheme designed to avoid repeatedly deploying the software itself in multi-instance (multi-open) scenarios.**_ |
| _3. This parameter must specify a file that **conforms** to the format specification of ["2.3. Configuration file description (user configuration file)"](../configuration/user.md) **and the extension must be `.yaml`**. |
| _4. When the specified **file path is invalid**, the software's **default** settings will be used._ |
| _5. This parameter is a one-time setting and is not remembered._ |

- For production environment users (**the prerequisites must be completed first** [_"3.0. Running in a Production Environment"_](../deployment/source.md)):

    Take the `Linux` system as an example (the same applies to `Winodws`). Here we assume the user configuration file is located at `/home/username/files/example.yaml`.

     ```bash
     python3 -m trmd -c /home/username/files/example.yaml
     ```

     ```bash
     python3 -m trmd --config /home/username/files/example.yaml
     ```


- For Windows users:

    Here we assume the user configuration file is located at `C:\files\example.yaml`.

     ```bash
     TRMD.exe -c C:\files\example.yaml
     ```

     ```bash
     TRMD.exe --config C:\files\example.yaml
     ```


- For Linux users:

    Here we assume the user configuration file is located at `/home/username/files/example.yaml`.

      ```bash
      ./TRMD -c /home/username/files/example.yaml
      ```

      ```bash
      ./TRMD --config /home/username/files/example.yaml
      ```

---

#### -s, --session

> **⚠️ Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.8.5` | After the `-s` and `--session` parameters are set, they will be saved to the `session_directory` parameter of the user configuration file, so they do not need to be specified again next time unless the setting needs to be changed. |
| `≥v2.1.1` | A `TRMDStorage.db` database file is added to the session directory specified by `-s` and `--session` to store the download and upload records of the web panel. Deleting or migrating this file only affects web records, not account login. |

| Usage notes |
|-----------------------------------------------------------------------------------------------------------|
| _1. This parameter is used to set the path of the session file._ |
| _2. After a successful user login, the software creates a `sessions` folder in the runtime directory by default to save the current account information for quick login later._ |
| _3. **This parameter is designed** to solve the problem of having to **manually rename** session files in multi-account login scenarios. With this parameter, the user can **directly** specify different paths to select the corresponding account for login._ |
| _4. This parameter must specify a **folder**, which can contain existing `.session` files. If an empty folder or a non-existent one is specified, the session file will be **automatically generated at that path** after login._ |
| _5. This parameter is remembered after being set and does not need to be set again next time (`≥v1.8.5`)._ |
| _6. In addition to `.session` session files, a `TRMDStorage.db` database file is generated in the session folder (`≥v2.1.1`) to store the download and upload records of the web panel. Deleting or migrating this file only clears web records, not account login._ |

- For production environment users (**the prerequisites must be completed first** [_"3.0. Running in a Production Environment"_](../deployment/source.md)):

    Take the `Linux` system as an example (the same applies to `Winodws`). Here we assume the session file is located at `/home/username/files/session`.

     ```bash
     python3 -m trmd -s /home/username/files/session
     ```

     ```
     python3 -m trmd --session /home/username/session
     ```


- For Windows users:

    Here we assume the session file is located at `C:\files\session`.

     ```bash
     TRMD.exe -s C:\files\session
     ```

     ```bash
     TRMD.exe --session C:\files\session
     ```


- For Linux users:

    Here we assume the session file is located at `/home/username/files/session`.

     ```bash
     ./TRMD -s /home/username/files/session
     ```

     ```bash
     ./TRMD --session /home/username/files/session
     ```

---

#### -t, --temp

> **⚠️ Version change notes**:

| Version | Description |
| --- | --- |
| `≥v1.8.5` | After the `-t` and `--temp` parameters are set, they will be saved to the `temp_directory` parameter of the user configuration file, so they do not need to be specified again next time unless the setting needs to be changed. |

| Usage notes |
| ------------------------------------------------------------ |
| _1. This parameter is used to set the path of the runtime cache._ |
| _2. The cache is a **storage transfer station** that records **download and upload** information during software runtime._ |
| _3. The implementation of **resumable transfer** also relies on the design of the cache mechanism. Users can **customize the cache storage path according to their actual needs**._ |
| _4. This parameter must specify a **folder**. If an empty folder or a non-existent one is specified, cache files will be **automatically generated at that path** at runtime._ |
| _5. This parameter is remembered after being set and does not need to be set again next time (`≥v1.8.5`)._ |

- For production environment users (**the prerequisites must be completed first** [_"3.0. Running in a Production Environment"_](../deployment/source.md)):
    
    Take the `Linux` system as an example (the same applies to `Winodws`). Here we assume the cache file is located at `/home/username/files/temp`.
    
     ```bash
     python3 -m trmd -t /home/username/files/temp
     ```
    
     ```bash
     python3 -m trmd --temp /home/username/temp
     ```
    

- For Windows users:
    
    Here we assume the cache file is located at `C:\files\temp`.
    
     ```bash
     TRMD.exe -t C:\files\temp
     ```
    
     ```bash
     TRMD.exe --temp C:\files\temp
     ```
    

- For Linux users:
    
    Here we assume the cache file is located at `/home/username/files/temp`.
    
     ```bash
     ./TRMD -t /home/username/files/temp
     ```
    
     ```bash
     ./TRMD --temp /home/username/files/temp
     ```

---

#### -p, --port

| Usage notes |
|--------------------------------------------------------------|
| _1. The web panel is enabled by default. Download progress can be viewed through a browser._ |
| _2. The web panel starts the web service in the background, and the terminal remains usable._ |
| _3. `Web configuration` information is provided in the running terminal so you can enter the account and password when opening the webpage._ |
| _4. **Closing the browser window does not affect the program**, and the panel closes automatically when the program exits._ |
| _5. This parameter is used to specify the **port number** of the web panel, ranging from `0` to `65535`. If not specified, port `2921` is used, and an available port is assigned automatically when it is occupied._ |
| _6. This parameter is a one-time setting and is not remembered._ |
  
  - For production environment users (**the prerequisites must be completed first** [_"3.0. Running in a Production Environment"_](../deployment/source.md)):
  
    Here we assume port `1024` is used.
  
    ```bash
    python3 -m trmd -p 1024
    ```
  
    ```bash
    python3 -m trmd --port 1024
    ```
  

  - For Windows users:
  
    Here we assume port `1024` is used.
  
    ```bash
    TRMD.exe -p 1024
    ```
  
    ```bash
    TRMD.exe --port 1024
    ```
  

  - For Linux users:
  
    Here we assume port `1024` is used.
  
    ```bash
    ./TRMD -p 1024
    ```
  
    ```bash
    ./TRMD --port 1024
    ```

---

#### -l, --language

| Usage notes |
|------------------------------------------|
| _1. This parameter is used to set the interface language._ |
| _2. If not specified, the current system language is detected and set automatically._ |
| _3. Command-line parameters take precedence over the `language` parameter in the global configuration file._ |
| _4. This parameter is remembered after being set._ |
| _5. Currently `en_US` and `zh_CN` are supported. Other languages default to `en_US`._ |

  - For production environment users (**the prerequisites must be completed first** [_"3.0. Running in a Production Environment"_](../deployment/source.md)):

    Here we assume the `zh_CN` language is used.

    ```bash
    python3 -m trmd -l zh_CN
    ```

    ```bash
    python3 -m trmd --language zh_CN
    ```


  - For Windows users:

    Here we assume the `zh_CN` language is used.

    ```bash
    TRMD.exe -l zh_CN
    ```

    ```bash
    TRMD.exe --language zh_CN
    ```


  - For Linux users:

    Here we assume the `en_US` language is used.

    ```bash
    ./TRMD -l en_US
    ```

    ```bash
    ./TRMD --language en_US
    ```
