# FINAL generate_logs.py
import json
import os

def generate_logs():
    os.makedirs('/app/logs', exist_ok=True)
    
    # Clean
    import glob
    for f in glob.glob('/app/logs/*.log'):
        os.remove(f)
    
    # server1.log
    with open('/app/logs/server1.log', 'w') as f:
        entries = [
            {"timestamp": "2024-01-15T10:23:45Z", "service": "api", "response_time": 120, "status_code": 200},
            {"timestamp": "2024-01-15T10:24:12Z", "service": "api", "response_time": 145, "status_code": 200},
            {"timestamp": "2024-01-15T10:25:33Z", "service": "db", "response_time": 85, "status_code": 200},
            {"timestamp": "2024-01-15T10:26:44Z", "service": "api", "response_time": 2300, "status_code": 500},
            {"timestamp": "2024-01-15T10:27:55Z", "service": "payment", "response_time": 450, "status_code": 200},
            {"timestamp": "2024-01-15T11:15:22Z", "service": "api", "response_time": 890, "status_code": 404},
            {"timestamp": "2024-01-15T11:18:33Z", "service": "payment", "response_time": 520, "status_code": 200},
            {"timestamp": "2024-01-15T11:22:44Z", "service": "db", "response_time": 92, "status_code": 200},
        ]
        for e in entries:
            f.write(json.dumps(e) + '\n')
    
    # server2.log
    with open('/app/logs/server2.log', 'w') as f:
        entries = [
            {"timestamp": "2024-01-15T12:10:11Z", "service": "api", "response_time": 135, "status_code": 200},
            {"timestamp": "2024-01-15T12:11:22Z", "service": "db", "response_time": 88, "status_code": 200},
            {"timestamp": "2024-01-15T12:12:33Z", "service": "payment", "response_time": 612, "status_code": 200},
            {"timestamp": "2024-01-15T12:13:44Z", "service": "payment", "response_time": 3100, "status_code": 503},
        ]
        for e in entries:
            f.write(json.dumps(e) + '\n')
        f.write("malformed\n")
    
    # server3.log
    with open('/app/logs/server3.log', 'w') as f:
        entries = [
            {"timestamp": "2024-01-15T00:05:12Z", "service": "api", "response_time": 110, "status_code": 200},
            {"timestamp": "2024-01-15T00:06:23Z", "service": "api", "response_time": 0, "status_code": 200},
            {"timestamp": "2024-01-15T14:30:12Z", "service": "cache-v2", "response_time": 15, "status_code": 200},
            {"timestamp": "2024-01-15T14:31:23Z", "service": "cache-v2", "response_time": 12, "status_code": 200},
            {"timestamp": "2024-01-15T15:00:00+00:00", "service": "api", "response_time": 95, "status_code": 200},
            {"timestamp": "2024-01-15T23:55:34Z", "service": "api", "response_time": 430, "status_code": 429},
            {"timestamp": "2024-01-15T23:56:45Z", "service": "frontend", "response_time": 50, "status_code": 200},  # 50 <85
        ]
        for e in entries:
            f.write(json.dumps(e) + '\n')
    
    # empty.log
    with open('/app/logs/empty.log', 'w') as f:
        pass

if __name__ == '__main__':
    generate_logs()