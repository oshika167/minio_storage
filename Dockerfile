FROM python:3.9.6
WORKDIR /app

RUN sed -i 's#http://deb.debian.org#https://mirrors.aliyun.com#g' /etc/apt/sources.list
RUN apt update && apt-get install -y \
    supervisor \
    telnet \
    curl \
    gcc \
    g++ \
    make \
    libssl-dev \
    libffi-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*





COPY requirements.txt .
RUN pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple/
COPY . .


CMD ["supervisord", "-c", "/app/supervisor/supervisord.conf", "-n"]