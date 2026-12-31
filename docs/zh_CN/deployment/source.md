# 生产环境运行

!!! tip "提示"
    **推荐**使用`Python==3.13.2`作为该项目环境，避免使用其他`Python`版本导致运行时出现报错。

## 对于Windows用户

_需自行安装`python`与`git`并配置**环境变量**。_

```shell
git clone https://github.com/Gentlesprite/Telegram_Restricted_Media_Downloader.git
cd Telegram_Restricted_Media_Downloader
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m trmd
```
## 对于Linux用户

_克隆本项目并**进入项目目录**。_

```bash
git clone https://github.com/Gentlesprite/Telegram_Restricted_Media_Downloader.git
cd Telegram_Restricted_Media_Downloader
```
_**更新**`pip`版本（推荐）。_

```bash
python3 -m pip install --upgrade pip
```

_创建并使用**虚拟环境**（可选）。_

```bash
python3 -m venv venv
source venv/bin/activate
```

_安装程序运行**所需依赖**并等待全部安装完成。_

```bash
pip3 install -r requirements.txt
```

_运行程序（到这一步就安装完成并运行了，后面是注意事项）。_

```bash
python3 -m trmd
```

### 注意事项

**_如果选择创建虚拟环境运行，在下次运行时也需要先激活虚拟环境。_**

在项目目录下，**激活虚拟环境**后再运行程序。

```bash
source venv/bin/activate
python3 -m trmd
```

_如果提示**没有安装pip**使用如下命令进行安装：_

```bash
sudo apt update
sudo apt-get install python3-pip
```

## 关于更新

_在**项目目录**下打开终端使用如下命令拉取仓库当前的**最新版本**_：

```shell
git pull
```

_*如果过程中产生冲突，需自行解决。_

_**推荐**更新依赖以匹配新版本（**虚拟环境**需先激活）：_

```shell
pip3 install -r requirements.txt
```
