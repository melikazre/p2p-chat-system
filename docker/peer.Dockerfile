FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY peer/ .

EXPOSE 5000-5100

ENV USERNAME=peer
ENV STUN_SERVER=http://stun-server:8000
ENV TCP_PORT=5000

CMD python client.py $USERNAME $STUN_SERVER $TCP_PORT
