FROM python:3.13-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    coreutils \
    grep \
    sed \
    gawk \
    findutils \
    jq \
    tar \
    gzip \
    bzip2 \
    zip \
    unzip \
    file \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /app/logs

RUN mkdir -p /app/logs/level1/level2/level3 && \
    mkdir -p /app/logs/archives && \
    mkdir -p /app/logs/daily && \
    \
    echo '{"crime_location": "server-room", "crime_time": "2024-01-15T14:30:00Z", "time_window_minutes": 15}' > /app/logs/manifest.json && \
    \
    echo '{"jsmith": {"location": "cafeteria", "time": "2024-01-15T14:30:00Z"}, "mwilson": {"location": "home-office", "time": "2024-01-15T14:30:00Z"}, "alee": {"location": "parking-lot", "time": "2024-01-15T14:30:00Z"}, "bjones": {"location": "conference-room", "time": "2024-01-15T14:30:00Z"}}' > /app/logs/alibis.json && \
    \
    echo 'timestamp,username,location,action' > /app/logs/daily/badge_scans.csv && \
    echo '2024-01-15T14:28:00Z,mwilson,server-room,badge-scan' >> /app/logs/daily/badge_scans.csv && \
    echo '2024-01-15T14:30:00Z,jsmith,cafeteria,badge-scan' >> /app/logs/daily/badge_scans.csv && \
    echo '2024-01-15T14:29:00Z,alee,parking-lot,badge-scan' >> /app/logs/daily/badge_scans.csv && \
    echo '2024-01-15T14:31:00Z,bjones,conference-room,badge-scan' >> /app/logs/daily/badge_scans.csv && \
    echo '2024-01-15T14:25:00Z,admin,lobby,badge-scan' >> /app/logs/daily/badge_scans.csv && \
    \
    echo '{"timestamp": "2024-01-15T14:27:00Z", "username": "mwilson", "location": "server-room", "action": "login"}' > /app/logs/level1/access.json && \
    echo '{"timestamp": "2024-01-15T14:30:00Z", "username": "jsmith", "location": "cafeteria", "action": "wifi-connect"}' >> /app/logs/level1/access.json && \
    echo '{"timestamp": "2024-01-15T14:32:00Z", "username": "alee", "location": "parking-lot", "action": "car-unlock"}' >> /app/logs/level1/access.json && \
    \
    echo '192.168.1.100 - mwilson [15/Jan/2024:14:26:00 +0000] "GET /server-room/console HTTP/1.1" 200 1234' > /app/logs/level1/level2/apache_access.log && \
    echo '192.168.1.101 - jsmith [15/Jan/2024:14:30:00 +0000] "GET /cafeteria/menu HTTP/1.1" 200 5678' >> /app/logs/level1/level2/apache_access.log && \
    echo '192.168.1.102 - bjones [15/Jan/2024:14:31:00 +0000] "GET /conference-room/schedule HTTP/1.1" 200 9012' >> /app/logs/level1/level2/apache_access.log && \
    \
    echo '{"timestamp": "2024-01-15T14:29:30Z", "username": "mwilson", "location": "server-room", "action": "file-access"}' > /app/logs/level1/level2/level3/deep_log.json && \
    \
    echo 'timestamp,username,location,action' > /tmp/archived_scans.csv && \
    echo '2024-01-15T14:27:30Z,mwilson,server-room,door-open' >> /tmp/archived_scans.csv && \
    echo '2024-01-15T14:35:00Z,jsmith,cafeteria,purchase' >> /tmp/archived_scans.csv && \
    \
    tar -czf /app/logs/archives/backup1.tar.gz -C /tmp archived_scans.csv && \
    \
    echo '{"timestamp": "2024-01-15T14:28:30Z", "username": "mwilson", "location": "server-room", "action": "console-login"}' > /tmp/security_events.json && \
    echo '{"timestamp": "2024-01-15T14:33:00Z", "username": "alee", "location": "parking-lot", "action": "gate-exit"}' >> /tmp/security_events.json && \
    \
    cd /tmp && zip -q /app/logs/archives/security.zip security_events.json && \
    \
    echo '192.168.1.100 - mwilson [15/Jan/2024:14:29:00 +0000] "POST /server-room/admin HTTP/1.1" 200 2048' > /tmp/admin_access.log && \
    echo '192.168.1.103 - admin [15/Jan/2024:14:20:00 +0000] "GET /lobby/directory HTTP/1.1" 200 1024' >> /tmp/admin_access.log && \
    gzip -c /tmp/admin_access.log > /app/logs/archives/admin_access.log.gz && \
    \
    echo 'timestamp,username,location,action' > /tmp/nested_evidence.csv && \
    echo '2024-01-15T14:26:30Z,mwilson,server-room,keycard-swipe' >> /tmp/nested_evidence.csv && \
    tar -czf /tmp/inner_archive.tar.gz -C /tmp nested_evidence.csv && \
    mkdir -p /tmp/outer_contents && \
    mv /tmp/inner_archive.tar.gz /tmp/outer_contents/ && \
    echo '{"timestamp": "2024-01-15T14:34:00Z", "username": "bjones", "location": "conference-room", "action": "meeting-join"}' > /tmp/outer_contents/outer_log.json && \
    tar -czf /app/logs/archives/nested_backup.tar.gz -C /tmp/outer_contents . && \
    \
    echo '192.168.1.100 - mwilson [15/Jan/2024:14:30:30 +0000] "GET /server-room/logs HTTP/1.1" 200 4096' > /tmp/critical_access.log && \
    tar -cjf /app/logs/archives/critical.tar.bz2 -C /tmp critical_access.log && \
    \
    rm -rf /tmp/*.csv /tmp/*.json /tmp/*.log /tmp/outer_contents && \
    \
    echo 'timestamp,username,location,action' > /app/logs/daily/decoy.csv && \
    echo '2024-01-10T09:00:00Z,testuser,test-location,test-action' >> /app/logs/daily/decoy.csv && \
    echo '2024-01-10T10:00:00Z,demouser,demo-location,demo-action' >> /app/logs/daily/decoy.csv

RUN rm -f /app/answer.txt

CMD ["/bin/bash"]