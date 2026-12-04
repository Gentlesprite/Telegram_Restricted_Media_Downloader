FROM python:3.13.2-slim

# 设置工作目录。
WORKDIR /app

# 设置环境变量。
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    XDG_CONFIG_HOME=/app \
    LANG=zh_CN.UTF-8 \
    TERM=xterm-256color

# 安装系统依赖+Python依赖，编译后清理，全部合并为一个RUN层以减小镜像体积。
COPY requirements.txt .

RUN apt-get update && apt-get install -y --no-install-recommends \
        libmediainfo0v5 \
        gcc \
        g++ \
    && pip install --no-cache-dir -r requirements.txt \
    && apt-get purge -y gcc g++ \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*
# 创建配置目录、下载目录、会话目录、临时目录、可执行程序目录、统计表目录。
RUN mkdir -p /app/TRMD /app/downloads /app/sessions /app/temp /app/form

# 复制项目文件。
COPY main.py .
COPY module/ ./module/
COPY locale/ ./locale/

# 构建参数由CI传入,用于版本信息展示与镜像元数据。
ARG TRMD_COMMIT_HASH
ARG TRMD_BUILD_TIME

# 注入版本信息环境变量,使--version与网页面板显示提交哈希。
ENV TRMD_COMMIT_HASH=$TRMD_COMMIT_HASH \
    TRMD_BUILD_TIME=$TRMD_BUILD_TIME

# 添加镜像元数据标签,便于外部工具溯源。
LABEL org.opencontainers.image.title=Telegram_Restricted_Media_Downloader \
      org.opencontainers.image.source=https://github.com/Gentlesprite/Telegram_Restricted_Media_Downloader \
      org.opencontainers.image.revision=$TRMD_COMMIT_HASH \
      org.opencontainers.image.created=$TRMD_BUILD_TIME

# 设置挂载点。
VOLUME ["/app/TRMD", "/app/downloads", "/app/sessions", "/app/temp", "/app/form"]

# 声明网页面板的默认端口。
EXPOSE 2921

# 运行应用。
# --config: 用户配置存到挂载目录，容器重启不丢失。
# 网页面板默认启用，端口默认为2921，可通过--port指定。
# session_directory和temp_directory可在config.yaml中自行配置。
CMD ["python", "main.py", "--config", "/app/TRMD/config.yaml", "--port", "2921"]
