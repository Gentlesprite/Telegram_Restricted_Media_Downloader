# 🌟 Q&A: Common Issues and Solutions

---

#### **[Issue 1] ✦ Account forcibly logged out of all devices**
**🚨 Cause**

- The old client (pyrogram) was deprecated by Telegram, triggering a forced logout.

**🔧 Solution**

- **Update the software** → Upgrade to `≥v1.1.9`.
- **Sign in again** → Complete Telegram account verification on your phone.
- **Clear cache** → Delete the `sessions` folder in the software directory.
- **Version control** → Do not downgrade to old clients to avoid triggering it again. 

---

#### **[Issue 2] ✦ Error `[401 SESSION_REVOKED]`**
**🚨 Cause**

- The login session is invalid (e.g. the user terminated all sessions).

**🔧 Solution**

- **Upgrade the software** → Use `≥v1.1.9`.
- **Reset the session** → Delete the `sessions` folder.
- **Re-authenticate** → Enter the verification code sent to your phone.

---

#### **[Issue 3] ✦ Error `database is locked`**
**🚨 Cause**

- Multiple instances are running and a finished instance was not closed, causing a process conflict.

**🔧 Solution**

- **Close all finished software instances** → Ensure the current process runs normally.

---

#### **[Issue 4] ✦ Error `[16] The msg_id is too low` or `[17] The msg_id is too high`, or no response for a long time after configuration is complete**
**🚨 Cause**

- System time is not synchronized, causing abnormal message IDs.

**🔧 Solution**

- **Time calibration** (`Windows`):  
    - `Win + R` → type `timedate.cpl`  
    - Open `Internet Time`.
    - Find `time.windows.com` and click Update now.
    - Open the software again and retry.
- **Restart to apply** → Run the software again.
- Since `≥v1.5.2` a caption prompt has been added when this type of error occurs.

---

#### **[Issue 5] ✦ Error `expected str, bytes or os.PathLike object, not NoneType`**
**🚨 Cause**

- The video file has no title, causing the download to fail.
- A non-ASCII (Chinese) path triggers a Nuitka compatibility issue.

**🔧 Solution**

- **Version upgrade** → Update to `≥v1.2.8`.
- **Path convention** → Use an all-English path for the media save directory.

---

#### **[Issue 6] ✦ Error `FileNotFoundError`**
**🚨 Cause**

- An internal bug caused a download error.

**🔧 Solution**

- **Fix update** → Upgrade to `≥v1.2.9`.

---

#### **[Issue 7] ✦ Repeated configuration file prompts**
**🚨 Cause**

- A bug in the configuration file detection logic.

**🔧 Solution**

- **Logic fix** → Update to `≥v1.3.0`.

---

#### **[Issue 8] ✦ Error `The API key is required for new authorizations`**
**🚨 Cause**

- Network timeout or proxy issue (not a software defect).

**🔧 Solution**

- **Retry** → Restart the software several times until the verification screen appears.

---

#### **[Issue 9] ✦ Multi-task downloading not working**
**🚨 Cause**

- Old versions do not support multi-task downloading.

**🔧 Solution**

- **Feature upgrade** → Update to `≥v1.3.7`.

---

#### **[Issue 10] ✦ Progress bar forced to wrap**
**🚨 Cause**

- It is only a display issue and does not download the media twice. The software originally did not truncate long file names, so an overly long name forces the progress bar to wrap.

**🔧 Solution**

- **Fix update** → Update to `≥v1.4.1`.

---

#### **[Issue 11] ✦ Links like `https://t.me/xxx/xxx/111` or `https://t.me/c/xxxxxxxxxx/xxx/111` (**topic** channel media) cannot be downloaded**
**🚨 Cause**

- **Old versions** do not support downloading **topic** channels like `https://t.me/xxx/xxx/111` or `https://t.me/c/xxxxxxxxxx/xxx/111`.

**🔧 Solution**

- **Feature upgrade** → Update to `≥v1.4.8` (with **full** support for **topic** channel downloads).

---

#### **[Issue 12] ✦ Private `/c` links cannot be downloaded, including private `/c` links of topic channels**
**🚨 Cause**

- `v1.4.6` had a `/c` private link parsing error for **normal channels**, and `v1.4.7` had one for **topic channels**. Check first whether you are using `v1.4.6` or `v1.4.7`.
- The current account may not have joined the private channel.

**🔧 Solution**

- **Fix update** → Update to `≥v1.4.8` (with **full** support for **topic** channel downloads).
- **Make sure** the login account has joined the private group. Add the **account currently used to sign in** to the private channel and try downloading again.

---

#### **[Issue 13] ✦ Bot `/forward` forwarding failures**
**🔍 Summary**

- Forwarding requires version `≥v1.5.1`.
- Topic forwarding `/forward` and topic listen-and-forward `/listen_forward` require `≥v1.6.3`.
- Forwarding from `comments` is not supported yet.
- Whether a message can be forwarded depends on whether the channel has `Restrict saving content` enabled.
- If it **cannot be forwarded**, the **bot** provides a **download button** and a **download-then-upload button (`≥v1.6.7`)** in the chat.
- Since `≥v1.6.7`:
    - When "restricted forwarding" is detected, "download then upload" is used automatically (**enabled** by default).  
    - After the **download and upload finish**, you can choose **whether to delete the local file** (**disabled** by default).  
    - This can be changed via `[Help page]` -> `[Settings]` -> `[Upload settings]` (**takes effect after re-registering or deregistering listen-and-forward**).

---
#### **[Issue 14] ✦ ERROR: "0" `KeyError: 0` or `pyrogram.connection.connection.connect:68 - Unable to connect due to network issues:Connection timed out` or ERROR rich:run:1504 - error on login, reason: ""**
**🚨 Cause**

- The **proxy configured in the software** may be wrong, and whether the `VPN` software **allows** the configured proxy port (most likely cause).
- The local network is abnormal.
- The `VPN` is abnormal.


**🔧 Solution**

- Check that the **software proxy** is configured **correctly**, and in the `VPN` software check whether the configured proxy port **is allowed**.
  - **When the proxy is on the local machine:**
    - `≥v1.8.5` can automatically detect and fill in the system proxy (if one exists).
    - **View proxy** (`Windows`):  
    - `Win + R` → type `inetcpl.cpl`  
    - Find and click `Connections` in the dialog.
    - Find and click `LAN settings`.
    - Find `Proxy server` in the dialog.
    - `Address (E)` corresponds to the software `IP address` (`hostname` in `config.yaml`), and `Port (T)` corresponds to `Proxy port` (`port` in `config.yaml`).
    - Fill in the proxy type based on your proxy software: `http` or `socks5`, usually not `socks4`.
    - The password is usually unnecessary unless you set one manually in the proxy software.
    - It is **recommended** to enable `Allow connections from LAN` in the proxy software.
- Check that the local network is normal.
- Check that the `VPN` is available.
- Since `≥v1.5.3` a caption prompt has been added when this type of error occurs.

---
#### **[Issue 15] ✦ Wrong counts printed in the link statistics table (comment link statistics fixed in `≥v1.5.9`)**
**🚨 Cause**

**Note**: Due to an early design flaw, the **link statistics table** was added later:

- It only counts **all supported types** and does **not** count only the types the user **currently selected**.
- For **comment media**, the **total count** can be wrong: a **total** of `1` that is **less** than the **download count**, with a **completion rate** `>>100%` (fixed in `≥v1.5.9`).
- When the user has **not selected** all supported types, after the **selected types** finish downloading (or the bot sends the **link statistics table**), a **completion rate** below `100%` means the link still has other file types the user did not select, but the selected types are already downloaded — this is normal (changed in `≥v2.0.2`: download types defined as skipped in bot settings or the config file, and unsupported types, are no longer counted in the total).

---

#### **[Issue 16] ✦ Bot commands report errors after a correct channel link is sent**
**🚨 Cause**

- Versions before `v1.6.8` had a link parsing design flaw and consistently reported errors.

**🔧 Solution**

- **Fix update** → Update to `≥v1.6.8` (which uses a new link parsing method).

---

### 📌 Notes
1. **Version management** → Check for updates regularly and resolve version dependencies first.
2. **Path convention** → Avoid non-ASCII paths to prevent parsing errors.
3. **Network optimization** → Use a stable proxy with low latency.
4. **Time synchronization** → Calibrate the system time regularly to avoid ID errors.

> 🔗 **Further reading**:  
> Note: If the issue is still unresolved, refer to the contact information in the original document for further support.
