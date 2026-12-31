# Run from source

!!! tip "Tip"
    **It is recommended** to use `Python==3.13.2` as the environment for this project, to avoid runtime errors caused by other `Python` versions.

## For Windows users

_Install `python` and `git` yourself and configure the **environment variables**._

```shell
git clone https://github.com/Gentlesprite/Telegram_Restricted_Media_Downloader.git
cd Telegram_Restricted_Media_Downloader
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m trmd
```
## For Linux users

_Clone this project and **enter the project directory**._

```bash
git clone https://github.com/Gentlesprite/Telegram_Restricted_Media_Downloader.git
cd Telegram_Restricted_Media_Downloader
```
_**Update** the `pip` version (recommended)._

```bash
python3 -m pip install --upgrade pip
```

_Create and use a **virtual environment** (optional)._

```bash
python3 -m venv venv
source venv/bin/activate
```

_Install the **dependencies required** to run the program and wait for all of them to finish installing._

```bash
pip3 install -r requirements.txt
```

_Run the program (at this point the installation is complete and the program is running; the rest is notes)._

```bash
python3 -m trmd
```

### Notes

**_If you choose to run in a virtual environment, you must activate the virtual environment again the next time you run it._**

In the project directory, **activate the virtual environment** before running the program.

```bash
source venv/bin/activate
python3 -m trmd
```

_If it reports that **pip is not installed**, use the following commands to install it:_

```bash
sudo apt update
sudo apt-get install python3-pip
```

## About updating

_Open a terminal in the **project directory** and use the following command to pull the current **latest version** of the repository_:

```shell
git pull
```

_*If conflicts occur during the process, resolve them yourself._

_**Recommended** to update dependencies to match the new version (activate the **virtual environment** first if used):_

```shell
pip3 install -r requirements.txt
```
